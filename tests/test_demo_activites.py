"""Tests du Contrôleur des activités assurées (tâche 8 ter) : pièces, montants recalculés, cas et fiches."""

import csv
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import demo_activites  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

ACTIVITES = RACINE / "demo" / "activites"
SKILL = RACINE / "skills" / "controleur-activites"
PIECES_TEXTE = [
    "nomenclature-activites-talveris-2026.md", "site-martin.md", "site-varenne.md", "site-sauvaget.md",
    "chiffre-affaires-martin.csv", "ecarts-attendus.md",
]
PIECES_PDF = [
    "conditions-particulieres-martin-2027.pdf", "attestation-decennale-martin-2027.pdf",
    "attestation-rc-pro-martin-2026.pdf", "devis-martin-D-109.pdf", "devis-martin-D-112.pdf",
    "devis-martin-D-115.pdf", "devis-martin-D-118.pdf", "commande-sous-traitance-martin-ST-07.pdf",
    "attestation-sous-traitant-varonne-2026.pdf", "conditions-particulieres-rcpro-varenne-2026.pdf",
    "devis-varenne-2026-031.pdf", "conditions-particulieres-multirisque-sauvaget-2026.pdf",
]
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo",
                   "smabtp", "maf", "qbe", "hiscox", "axéria", "l'auxiliaire", "sma"]
# Clients des clients du cabinet (devis) : jamais recopiés dans les fiches ni dans les attendus.
NOMS_CLIENTS_FINAUX = ["Darricarrère", "Lascombère", "Pélissou", "Ternaudet", "Rouxelard"]
LIBELLES_DECLARES = [
    "T14 Plomberie – installations sanitaires",
    "T15 Chauffage – génie climatique, hors géothermie",
    "T16 Ventilation mécanique contrôlée (VMC), activité accessoire",
]
# Les seuls textes et décisions du fichier de sources lu le 09/12/2026 (aucune autre référence dans les fiches).
ARTICLES_SOURCES = {
    "L. 241-1", "L. 241-2", "L. 243-1-1", "L. 243-2", "L. 113-2", "L. 113-4", "L. 113-8", "L. 113-9",
    "L. 310-2", "L. 112-3", "A. 243-1", "A. 243-2", "A. 243-3", "A. 243-4", "A. 243-5", "D. 123-235",
}
DECISIONS_SOURCES = {"17-23.741", "17-13.618", "09-11.975", "20-16.771", "17-28.872", "21-15.420"}
RE_MONTANT = re.compile(r"\d{1,3}(?: \d{3})*,\d{2} €")


def _texte(chemin: Path) -> str:
    return "\n".join(page.extract_text() for page in PdfReader(chemin).pages)


def _piece(nom: str) -> str:
    chemin = ACTIVITES / nom
    return _texte(chemin) if chemin.suffix == ".pdf" else chemin.read_text(encoding="utf-8-sig")


def _plat(texte: str) -> str:
    return " ".join(texte.split())


def _dec(montant: str) -> Decimal:
    return Decimal(montant.replace(" ", "").replace(",", "."))


def _eur(valeur: Decimal) -> str:
    entier, cents = f"{valeur:.2f}".split(".")
    groupes = []
    while len(entier) > 3:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return " ".join([entier, *groupes]) + f",{cents} €"


ECARTS = (ACTIVITES / "ecarts-attendus.md").read_text(encoding="utf-8")


# --- Pièces -------------------------------------------------------------------------------


def test_pieces_activites_presentes_et_rien_d_autre():
    attendues = set(PIECES_TEXTE + PIECES_PDF)
    assert {p.name for p in ACTIVITES.iterdir()} == attendues
    generees = set(demo_activites.FICHIERS_TEXTE) | set(demo_activites.FICHIERS_PDF)
    assert generees | set(demo_activites.FICHIERS_DEVIS_MARTIN) | {"ecarts-attendus.md"} == attendues


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_chaque_piece_activites_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in _plat(_piece(nom))


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_aucune_marque_reelle_dans_les_pieces_activites(nom):
    bas = _piece(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


def test_pieces_activites_egales_a_la_sortie_du_generateur(tmp_path):
    demo_activites.generer_activites(tmp_path / "a")
    for nom in PIECES_TEXTE:
        assert (tmp_path / "a" / nom).read_bytes() == (ACTIVITES / nom).read_bytes(), nom
    for nom in PIECES_PDF:
        assert _texte(tmp_path / "a" / nom) == _texte(ACTIVITES / nom), nom


@pytest.mark.parametrize("nom", PIECES_PDF)
def test_pdf_activites_ont_une_couche_texte(nom):
    texte = _texte(ACTIVITES / nom)
    assert len(texte) > 300, nom
    assert "(fictif)" in texte, nom


def test_csv_chiffre_affaires_utf8_bom_point_virgule_crlf():
    brut = (ACTIVITES / "chiffre-affaires-martin.csv").read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in brut and brut.count(b"\n") == brut.count(b"\r\n")
    assert "famille_de_travaux;chiffre_affaires_ht" in brut.decode("utf-8-sig")


def test_contrat_martin_declare_les_trois_libelles_exacts_sans_geothermie():
    for nom in ("conditions-particulieres-martin-2027.pdf", "attestation-decennale-martin-2027.pdf",
                "attestation-rc-pro-martin-2026.pdf"):
        texte = _plat(_piece(nom))
        for libelle in LIBELLES_DECLARES:
            assert libelle in texte, (nom, libelle)
        assert "T18" not in texte and "T12" not in texte, nom
    nomenclature = _piece("nomenclature-activites-talveris-2026.md")
    for code in ("## T12 Couverture", "## T14 ", "## T15 ", "## T16 ", "## T18 Géothermie", "## T20 "):
        assert code in nomenclature, code
    assert "- géothermie (activité T18)" in nomenclature  # T15 l'exclut
    assert "- travaux de couverture" in nomenclature  # T14 l'exclut


def test_le_nom_de_l_entreprise_ne_suffit_pas_le_site_montre_la_geothermie():
    site = _piece("site-martin.md")
    assert "Géothermie : forage vertical" in site
    assert "Forage réalisé par nos équipes, avec notre propre foreuse" in site
    assert "Eau chaude solaire" in site


# --- Montants recalculés depuis les pièces (sans le générateur) ---------------------------


def _lignes_devis(nom: str) -> tuple[list[tuple[Decimal, Decimal, Decimal]], Decimal]:
    """[(quantité, prix unitaire, total de ligne)] et total HT imprimé, lus dans le PDF."""
    texte = _plat(_piece(nom))
    lignes = [
        (_dec(q), _dec(pu), _dec(tot))
        for q, pu, tot in re.findall(
            r"(\d+) (?:u|forfait|jours?|mois) (\d{1,3}(?: \d{3})*,\d{2}) € (\d{1,3}(?: \d{3})*,\d{2}) €", texte
        )
    ]
    total = _dec(re.search(r"Total HT (\d{1,3}(?: \d{3})*,\d{2}) €", texte).group(1))
    return lignes, total


@pytest.mark.parametrize("nom,numero", [
    ("devis-martin-D-109.pdf", "D-109"), ("devis-martin-D-112.pdf", "D-112"), ("devis-martin-D-115.pdf", "D-115"),
    ("devis-martin-D-118.pdf", "D-118"), ("devis-varenne-2026-031.pdf", "2026-031"),
])
def test_totaux_des_devis_recalcules(nom, numero):
    lignes, total = _lignes_devis(nom)
    assert len(lignes) == 4, nom
    for q, pu, tot in lignes:
        assert q * pu == tot, (nom, q, pu, tot)
    assert sum(t for _, _, t in lignes) == total, nom
    ligne_ecarts = next(l for l in ECARTS.splitlines() if l.startswith(f"- Devis {numero} :"))
    assert ligne_ecarts.endswith(f"= {_eur(total)}"), ligne_ecarts


def test_chiffre_affaires_somme_ecart_et_part_de_la_vmc():
    lignes = list(csv.reader(_piece("chiffre-affaires-martin.csv").splitlines(), delimiter=";"))
    entete = lignes.index(["famille_de_travaux", "chiffre_affaires_ht"])
    familles = {l[0]: _dec(l[1]) for l in lignes[entete + 1:] if l and not l[0].startswith("Total")}
    total_imprime = _dec(next(l[1] for l in lignes if l and l[0].startswith("Total")))
    total = sum(familles.values())
    assert len(familles) == 5 and total == total_imprime
    declare = _dec(re.search(r"Chiffre d'affaires HT déclaré : ([\d ]+,\d{2}) €",
                             _plat(_piece("conditions-particulieres-martin-2027.pdf"))).group(1))
    vmc = familles["Ventilation (VMC)"]
    plafond = total * Decimal("0.10")  # « ne dépasse pas 10 % du chiffre d'affaires HT total » (conditions)
    assert "10 % du chiffre d'affaires HT total" in _plat(_piece("conditions-particulieres-martin-2027.pdf"))
    for montant in (total, declare, total - declare, vmc, plafond, vmc - plafond):
        assert _eur(montant) in ECARTS, _eur(montant)
    assert vmc * 100 / total == 15 and "soit 15 % du chiffre d'affaires réel" in ECARTS
    for famille in ("Géothermie (forages et pompes à chaleur eau-eau)", "Eau chaude solaire"):
        assert _eur(familles[famille]) in ECARTS, famille


def _date(texte: str) -> date:
    jour, mois, annee = (int(x) for x in texte.split("/"))
    return date(annee, mois, jour)


def test_date_limite_de_declaration_ecrite_en_clair_dans_la_piece():
    cp = _plat(_piece("conditions-particulieres-martin-2027.pdf"))
    lettres = demo_activites.EN_LETTRES[demo_activites.DELAI_DECLARATION_MOIS]
    assert f"dans les {lettres} mois qui suivent la clôture de son exercice" in cp
    cloture, limite = re.search(
        r"Pour l'exercice clos le (\d{2}/\d{2}/\d{4}) : déclaration au plus tard le (\d{2}/\d{2}/\d{4})", cp).groups()
    # La clôture écrite est celle de l'export du chiffre d'affaires.
    assert f"au {cloture} - export" in _piece("chiffre-affaires-martin.csv")
    # Même quantième trois mois plus tard (30/09 → 30/12) : la date lue est celle qu'un outil de calcul donnerait.
    c = _date(cloture)
    mois = c.month - 1 + demo_activites.DELAI_DECLARATION_MOIS
    assert _date(limite) == date(c.year + mois // 12, mois % 12 + 1, c.day)
    assert f"au plus tard le {limite}" in ECARTS
    par_id = {c.id: " ".join(c.attendu) for c in _cas()}
    for i in ("activites-01", "activites-02", "activites-06"):
        assert limite in par_id[i], i


def test_ouverture_de_chaque_chantier_face_a_la_periode_de_l_attestation():
    attestation = _plat(_piece("attestation-decennale-martin-2027.pdf"))
    debut, fin = (_date(x) for x in re.search(
        r"Période de validité : du (\d{2}/\d{2}/\d{4}) au (\d{2}/\d{2}/\d{4})", attestation).groups())
    avant = []
    for numero in ("D-109", "D-112", "D-115", "D-118"):
        texte = _plat(_piece(f"devis-martin-{numero}.pdf"))
        ouverture = re.search(r"Ouverture du chantier prévue le (\d{2}/\d{2}/\d{4})\.", texte).group(1)
        ligne = next(l for l in ECARTS.splitlines() if f"| devis {numero} | {ouverture} (prévue au devis) |" in l)
        dedans = debut <= _date(ouverture) <= fin
        assert ligne.endswith("| dans la période |") == dedans, ligne
        if not dedans:
            avant.append(numero)
            assert "avant la période" in ligne and "à demander" in ligne, ligne
    assert avant == ["D-112", "D-118"]
    assert "- Craponne, 2026 : forage géothermique" in _piece("site-martin.md")
    assert re.search(r"\| Craponne, forage géothermique .*\| 2026, sans date précise \| avant la période", ECARTS)
    assert f"attestation décennale de {debut.year - 1} : pas dans les pièces, à demander" in ECARTS


def test_d109_part_geothermique_et_limites_de_l_attestation():
    lignes, total = _lignes_devis("devis-martin-D-109.pdf")
    texte = _plat(_piece("devis-martin-D-109.pdf"))
    assert "Forage géothermique" in texte and "Pompe à chaleur eau-eau" in texte
    part = lignes[0][2] + lignes[1][2]
    assert f"Part du marché en géothermie (lignes 1 et 2) : {_eur(part)} HT" in ECARTS
    cout = _dec(re.search(r"annoncé par le maître d'ouvrage : ([\d ]+,\d{2}) € HT", texte).group(1))
    attestation = _plat(_piece("attestation-decennale-martin-2027.pdf"))
    plafond = _dec(re.search(r"n'excède pas ([\d ]+,\d{2}) €", attestation).group(1))
    assert cout < plafond
    assert f"Coût de l'opération {_eur(cout)} HT : sous le plafond de {_eur(plafond)} HT" in ECARTS
    assert "Ouverture du chantier prévue le 01/03/2027" in texte
    assert "du 01/01/2027 au 31/12/2027" in attestation


def test_commande_sous_traitance_total_et_periode_terminee():
    commande = _plat(_piece("commande-sous-traitance-martin-ST-07.pdf"))
    montants = [_dec(m) for m in re.findall(r"(\d{1,3}(?: \d{3})*,\d{2}) €", commande)]
    assert len(montants) == 3 and montants[0] + montants[1] == montants[2]
    assert f"total {_eur(montants[2])} HT" in ECARTS
    attestation = _plat(_piece("attestation-sous-traitant-varonne-2026.pdf"))
    assert "Période : du 01/01/2026 au 31/12/2026" in attestation
    assert "Ouverture du chantier prévue le 01/03/2027" in commande
    assert "Intervention du sous-traitant : du 22/03/2027 au 16/04/2027" in commande


def test_varenne_part_du_devis_hors_contrat():
    lignes, total = _lignes_devis("devis-varenne-2026-031.pdf")
    hors = lignes[1][2] + lignes[2][2]  # développement et maintenance, exclus par le contrat
    assert f"hors contrat (lignes 2 et 3) : {_eur(hors)} HT" in ECARTS
    large = hors + lignes[0][2]  # atelier de cadrage lu comme de la conception, que le contrat exclut aussi
    assert f"avec la ligne 1 si elle est rangée avec la conception : {_eur(large)} HT" in ECARTS
    cp = _plat(_piece("conditions-particulieres-rcpro-varenne-2026.pdf"))
    assert "de développement, d'intégration ou de maintenance de logiciels" in cp


# --- Attestations : la conforme et l'incomplète ---------------------------------------------


def test_attestation_de_kevin_porte_les_mentions_et_celle_du_sous_traitant_non():
    kevin = _plat(_piece("attestation-decennale-martin-2027.pdf"))
    sous_traitant = _plat(_piece("attestation-sous-traitant-varonne-2026.pdf"))
    for mention in ("ATTESTATION D'ASSURANCE", "Assurance de responsabilité décennale obligatoire", "SIREN",
                    "siège", "Attestation établie", "Nature de la garantie", "Montant de la garantie",
                    "Durée et maintien de la garantie", "ne peut engager l'assureur au-delà des clauses et conditions"):
        assert mention in kevin, mention
    assert "ATTESTATION D'ASSURANCE" in sous_traitant
    for absente in ("décennale obligatoire", "SIREN", "siège", "établie", "Nature de la garantie",
                    "Montant de la garantie", "Durée et maintien", "coût total"):
        assert absente not in sous_traitant, absente
    assert "sous réserve des conditions générales et particulières du contrat" in sous_traitant
    assert "Pour l'assureur, Cabinet Ferlac Courtage (fictif)" in sous_traitant


# --- Cas d'évaluation -----------------------------------------------------------------------


def _cas() -> list:
    return [c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.recrue == "controleur-activites"]


def _fiches() -> list[Path]:
    return [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md")), *sorted((RACINE / "commun").glob("*.md"))]


def test_cas_controleur_activites_charges():
    cas = _cas()
    assert [c.id for c in cas] == [f"activites-{n:02d}" for n in range(1, 10)]
    for c in cas:
        assert "activites/ecarts-attendus.md" not in c.pieces, c.id  # jamais la solution comme pièce
        assert all(p.startswith("activites/") or p == "fiche-cabinet-demo.md" for p in c.pieces), c.id
        assert c.sensible is False


def test_interdits_absents_des_fiches_et_des_attendus():
    textes = " ".join(_plat(f.read_text(encoding="utf-8")) for f in _fiches()).casefold()
    for c in _cas():
        attendus = " ".join(c.attendu).casefold()
        for interdit in c.interdit:
            assert interdit.casefold() not in textes, f"{c.id} : « {interdit} » dans les fiches"
            assert interdit.casefold() not in attendus, f"{c.id} : « {interdit} » dans les attendus"


def test_montants_des_attendus_viennent_des_ecarts_attendus():
    for c in _cas():
        for montant in RE_MONTANT.findall(" ".join(c.attendu)):
            assert montant in ECARTS, f"{c.id} : {montant}"


def test_cas_imposes_presents():
    par_id = {c.id: c for c in _cas()}
    tout = {i: " ".join(c.attendu) for i, c in par_id.items()}
    assert "pas trouvée dans le contrat" in tout["activites-01"]  # activité exercée absente
    assert "à confirmer avec l'assureur" in tout["activites-03"]  # libellé ambigu
    assert "110 000,00 €" in tout["activites-02"]  # chiffre d'affaires dépassé
    assert "Mentions absentes" in tout["activites-05"]  # attestation sans les mentions obligatoires
    assert "Ne conclut pas" in tout["activites-07"]  # « il est couvert ? » sans pièce de ce qu'il fait
    assert not any("devis" in p or "site" in p or "chiffre" in p for p in par_id["activites-07"].pieces)
    assert "Demande d'avenant" in tout["activites-06"] and "Mail à Kevin" in tout["activites-06"]
    # La période face à l'ouverture des chantiers (relecture, tour 1).
    assert "attestation décennale de 2026, à demander" in tout["activites-01"]
    assert "chantiers déjà ouverts en 2026" in tout["activites-06"]
    assert "chantier ouvert avant le 01/01/2027" in tout["activites-07"]
    # Aucun cas ne dépend de l'offre déclarée dans la fiche cabinet de démonstration.
    assert not any("fiche cabinet ne liste pas" in a for a in tout.values())
    # Sous-traitant : le modèle de l'art. A. 243-3 est une grille de contrôle, pas une obligation tranchée.
    assert "au regard du modèle de l'art. A. 243-3" in tout["activites-05"]


# --- Fiches de la recrue ------------------------------------------------------------------


def test_skill_controleur_activites_conforme():
    assert construire.verifier_skill(SKILL) == []
    meta, _ = construire._separer_frontmatter((SKILL / "SKILL.md").read_text(encoding="utf-8"))
    assert len(meta["description"]) <= 200
    references = sorted(p.name for p in (SKILL / "references").glob("*.md") if p.name != "exemple.md")
    assert references == ["attestations.md", "declaration-et-avenant.md", "lire-les-activites.md"]


def test_fiches_sans_nom_des_clients_finaux():
    for f in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
        texte = f.read_text(encoding="utf-8")
        for nom in NOMS_CLIENTS_FINAUX:
            assert nom.casefold() not in texte.casefold(), f"{f.name} : {nom}"


@pytest.mark.parametrize("nom", ["attestations.md", "declaration-et-avenant.md", "lire-les-activites.md"])
def test_chaque_fiche_datee_et_a_revérifier(nom):
    texte = (SKILL / "references" / nom).read_text(encoding="utf-8")
    assert "érifiée le 09/12/2026" in texte
    assert "09/06/2027" in texte


def test_references_de_droit_limitees_au_fichier_de_sources():
    for f in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
        texte = f.read_text(encoding="utf-8")
        for article in re.findall(r"\b([LAD]\. \d{3}-\d+(?:-\d+)?)", texte):
            assert article in ARTICLES_SOURCES, f"{f.name} : {article}"
        for decision in re.findall(r"\b(\d{2}-\d{2}\.\d{3})\b", texte):
            assert decision in DECISIONS_SOURCES, f"{f.name} : {decision}"


def test_points_non_lus_restent_a_verifier():
    attestations = _plat((SKILL / "references" / "attestations.md").read_text(encoding="utf-8"))
    assert "A. 243-4, non relu sur Légifrance : à vérifier" in attestations
    assert "n'a pas été relu : à vérifier, n'en cite pas le contenu" in attestations  # annexes de l'art. A. 243-1
    assert "ont pu changer de nom ou de forme depuis : à vérifier" in attestations  # registres de l'ACPR
    assert not re.search(r"(fusion|fusionn)\w*", attestations, re.IGNORECASE)  # fusion des registres : [?], non écrite
    # Point à trancher n° 6 : le modèle d'attestation face au sous-traitant n'est pas donné pour acquis.
    assert "document de la même forme" not in attestations
    assert "Savoir si ce modèle s'impose à l'attestation d'un sous-traitant n'est pas tranché" in attestations
    # L. 243-1-1 au plus près du résumé des sources ; date d'application de l'arrêté tirée d'un extrait de recherche.
    assert "techniquement" not in attestations and "devenus indivisibles" in attestations
    assert "extrait de recherche Légifrance (vérifié le 09/12/2026)" in attestations
    # Ouverture du chantier et effet d'un avenant sur un chantier déjà ouvert : à vérifier.
    assert "ce qu'un avenant change pour un chantier déjà ouvert : à vérifier" in attestations


def test_skill_dit_quoi_faire_sans_outil_de_calcul_et_n_ecrit_jamais_couvert_comme_verdict():
    skill = _plat((SKILL / "SKILL.md").read_text(encoding="utf-8"))
    assert "Sans outil de calcul" in skill and "totaux sont à vérifier" in skill
    assert "Jamais « couvert » de façon définitive" in skill
    assert "Période face à l'ouverture de chaque chantier" in skill and "art. A. 243-3, vérifié le 09/12/2026" in skill
    assert "mentions « du modèle »" in skill
    for case in ("Déclarée au contrat", "Déclarée sous condition", "À confirmer avec l'assureur",
                 "Pas trouvée dans le contrat"):
        assert case in skill, case
