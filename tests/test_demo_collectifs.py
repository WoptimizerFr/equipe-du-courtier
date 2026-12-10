"""Tests des pièces du Contrôleur des contrats collectifs (tâche 8 sexies) : pièces, recalculs, cas et skill."""

import calendar
import csv
import re
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import demo_collectifs  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

COLLECTIFS = RACINE / "demo" / "collectifs"
SKILL = RACINE / "skills" / "controleur-collectifs"
MODELE_SALARIES = SKILL / "assets" / "modele-liste-salaries.csv"
ENTETE_SALARIES = "matricule;initiales;categorie;type_contrat;date_entree;date_fin_prevue;date_sortie;motif_sortie;temps_travail"
PIECES_TEXTE = [
    "contrat-prevoyance-ardenvale.md", "convention-collective-extrait.md", "salaries-ardoisel-2026-11-30.csv",
    "affilies-solenvia-2026-11-30.csv", "registre-dispenses-ardoisel.csv", "demande-dispense-m0126.md",
    "choix-employeur-ferrandel.md", "ecarts-attendus.md",
]
PIECES_PDF = ["due-ardoisel-2025-12.pdf", "contrat-sante-solenvia.pdf"]
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo"]
ETAT = date(2026, 11, 30)
MONTANT = re.compile(r"(?<![\d,])\d{1,3}(?:[  ]\d{3})*,\d\d(?!\d)")  # 48,00 ; 1 728,00 (pas « M0104 384,00 »)


def _texte(nom: str) -> str:
    chemin = COLLECTIFS / nom
    if chemin.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    return chemin.read_bytes().decode("utf-8-sig")


def _plat(nom: str) -> str:
    return " ".join(_texte(nom).split())


def _eur(valeur: Decimal) -> str:
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",") + " €"


def _dec(texte: str) -> Decimal:
    return Decimal(texte.replace(" ", "").replace(" ", "").replace("€", "").replace(",", "."))


def _date(texte: str) -> date | None:
    if not texte:
        return None
    j, m, a = texte.split("/")
    return date(int(a), int(m), int(j))


def _fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _lignes(nom: str) -> list[dict]:
    lignes = list(csv.reader(_texte(nom).splitlines(), delimiter=";"))
    assert generer_demo.MENTION_FICTIF in lignes[0][0]  # préambule fictif, puis l'en-tête
    return [dict(zip(lignes[1], l)) for l in lignes[2:]]


def _section(numero: str) -> str:
    return next(s for s in _texte("ecarts-attendus.md").split("\n## ") if s.startswith(numero))


def _part_employeur() -> Decimal:
    """Cotisation de base lue dans le contrat santé, part de l'employeur lue dans l'acte."""
    cotisation = _dec(re.search(r"Base obligatoire, salarié seul (\d+,\d\d) €", _plat("contrat-sante-solenvia.pdf")).group(1))
    part = Decimal(re.search(r"prise en charge à (\d+) % par l'employeur", _plat("due-ardoisel-2025-12.pdf")).group(1)) / 100
    return cotisation * part


def _plus_mois(d: date, n: int) -> date:
    total = d.month - 1 + n
    annee, mois = d.year + total // 12, total % 12 + 1
    return date(annee, mois, min(d.day, calendar.monthrange(annee, mois)[1]))


def _duree_arrondie(debut: date, fin: date) -> int:
    """Mois commencés entre debut et fin incluse : autre méthode que le générateur."""
    n = 0
    while _plus_mois(debut, n) <= fin:
        n += 1
    return n


def _fin_portabilite(debut_contrat: date, cessation: date) -> date:
    n = min(12, _duree_arrondie(debut_contrat, cessation))
    total = cessation.month - 1 + n
    annee, mois = cessation.year + total // 12, total % 12 + 1
    return date(annee, mois, calendar.monthrange(annee, mois)[1])


def _mois_jusqu_a_l_etat(debut: date) -> int:
    return (ETAT.year - debut.year) * 12 + ETAT.month - debut.month + 1


# --- Pièces ------------------------------------------------------------------------------


def test_pieces_collectifs_presentes():
    for nom in PIECES_TEXTE + PIECES_PDF:
        assert (COLLECTIFS / nom).is_file(), nom
    assert sorted(p.name for p in COLLECTIFS.iterdir()) == sorted(PIECES_TEXTE + PIECES_PDF)


def test_modele_liste_salaries_entete_seule_avec_bom():
    brut = MODELE_SALARIES.read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf")
    assert brut.decode("utf-8-sig").strip() == ENTETE_SALARIES


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_chaque_piece_collectifs_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in _plat(nom)


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_aucune_marque_reelle_dans_les_pieces_collectifs(nom):
    bas = _texte(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


def test_pieces_collectifs_egales_a_la_sortie_du_generateur(tmp_path):
    demo_collectifs.generer_collectifs(tmp_path / "c", tmp_path / "modele.csv")
    for nom in PIECES_TEXTE:
        assert (tmp_path / "c" / nom).read_bytes() == (COLLECTIFS / nom).read_bytes(), nom
    for nom in PIECES_PDF:
        pdf = lambda p: "\n".join(page.extract_text() or "" for page in PdfReader(p).pages)  # noqa: E731
        assert pdf(tmp_path / "c" / nom) == pdf(COLLECTIFS / nom), nom
    assert (tmp_path / "modele.csv").read_bytes() == MODELE_SALARIES.read_bytes()


def test_salaries_par_matricule_et_initiales_sans_donnee_de_sante():
    lignes = _texte("salaries-ardoisel-2026-11-30.csv").splitlines()
    assert lignes[1] == ENTETE_SALARIES  # même format que le modèle de la recrue : ni nom, ni prénom
    salaries = _lignes("salaries-ardoisel-2026-11-30.csv")
    assert all(re.fullmatch(r"M\d{4}", s["matricule"]) and re.fullmatch(r"([A-Z]\.){2}", s["initiales"]) for s in salaries)
    bas = _texte("salaries-ardoisel-2026-11-30.csv").casefold()
    for mot in ("maladie", "arrêt", "invalidité", "handicap", "grossesse", "diagnostic"):
        assert mot not in bas, mot


def test_ecarts_places_dans_l_acte_et_les_contrats():
    due = _plat("due-ardoisel-2025-12.pdf")
    assert "e) les salariés âgés de 60 ans ou plus, à leur demande." in due  # dispense absente des textes
    assert "1,50 % de la tranche 1 à la charge exclusive de l'employeur" in due
    assert "Prothèses hors 100 % Santé : 120 % BR" in _plat("contrat-sante-solenvia.pdf")
    prevoyance = _texte("contrat-prevoyance-ardenvale.md")
    assert "| Cadres | Tranche 1 | 1,50 % | 1,00 % | 0,50 % |" in prevoyance
    assert "antérieure à la date d'adhésion" in prevoyance
    assert "60 % au moins par l'employeur" in _texte("convention-collective-extrait.md")
    assert "Écarts certains : 4 (" in _section("1. ")


# --- Recalculs indépendants depuis les pièces ---------------------------------------------


def test_rapprochement_recalcule_depuis_les_listes():
    salaries = {s["matricule"]: s for s in _lignes("salaries-ardoisel-2026-11-30.csv")}
    affilies = {a["matricule"]: a for a in _lignes("affilies-solenvia-2026-11-30.csv")}
    registre = {d["matricule"]: d for d in _lignes("registre-dispenses-ardoisel.csv")}
    presents = {m for m, s in salaries.items() if not s["date_sortie"]}
    sortis = set(salaries) - presents
    assert (len(salaries), len(presents), len(sortis), len(affilies)) == (24, 21, 3, 17)

    sans_rien = sorted(m for m in presents if m not in affilies and m not in registre)
    assert sans_rien == ["M0118", "M0123"]
    assert set(affilies) - set(salaries) == {"M0097"}
    partis_actifs = sorted(m for m in sortis if affilies.get(m, {}).get("statut") == "Actif")
    assert partis_actifs == ["M0106"]
    radies = sorted(m for m in sortis if affilies.get(m, {}).get("statut") == "Radié")
    assert radies == ["M0111"] and "Licenciement" in salaries["M0111"]["motif_sortie"]

    s = _section("2. ")
    for m in sans_rien:
        debut = max(date(2026, 1, 1), _date(salaries[m]["date_entree"]))
        assert f"- {m} (" in s and f"à affilier depuis le {_fr(debut)}" in s
    assert "- M0097 (adhérent" in s and "- M0106 : démission le 31/07/2026" in s

    sans_justificatif = sorted(m for m, d in registre.items() if d["justificatif"] == "Non fourni")
    perimees = sorted(m for m, d in registre.items() if d["fin_de_validite"] and _date(d["fin_de_validite"]) < ETAT)
    non_admises = sorted(m for m, d in registre.items() if "article 4 e" in d["cas_invoque"])
    assert (sans_justificatif, perimees, non_admises) == (["M0109"], ["M0104"], ["M0115"])
    assert all(d["mention_information"] == "oui" for d in registre.values())


def test_sommes_en_cause_recalculees():
    salaries = {s["matricule"]: s for s in _lignes("salaries-ardoisel-2026-11-30.csv")}
    registre = {d["matricule"]: d for d in _lignes("registre-dispenses-ardoisel.csv")}
    employeur = _part_employeur()
    assert employeur == Decimal("48.00")
    debuts = {
        "M0104": _date(registre["M0104"]["fin_de_validite"]) + timedelta(days=1),
        "M0109": _date(salaries["M0109"]["date_entree"]),
        "M0115": _date(salaries["M0115"]["date_entree"]),
        "M0118": _date(salaries["M0118"]["date_entree"]),
        "M0123": _date(salaries["M0123"]["date_entree"]),
    }
    s = _section("6. ")
    sommes = {}
    for m, debut in debuts.items():
        n = _mois_jusqu_a_l_etat(debut)
        sommes[m] = employeur * n
        assert f"- {m} (" in s and f"depuis le {_fr(debut)}, {n} mois x {_eur(employeur)} = {_eur(sommes[m])}" in s, m
    total = sum(sommes.values())
    un_et_demi = sommes["M0109"] + sommes["M0118"] + sommes["M0123"]
    a_qualifier = sommes["M0104"] + sommes["M0115"]
    assert f"Total des sommes en cause : {_eur(total)}." in s
    assert f"{_eur(un_et_demi)} x 1,5 = {_eur(un_et_demi * Decimal('1.5'))}" in s
    assert f"{_eur(a_qualifier)} x 1,5 = {_eur(a_qualifier * Decimal('1.5'))} ou x 3 = {_eur(a_qualifier * 3)}" in s
    bas, haut = (un_et_demi + a_qualifier) * Decimal("1.5"), un_et_demi * Decimal("1.5") + a_qualifier * 3
    assert f"de {_eur(bas)} à {_eur(haut)}" in s
    assert f"{_eur(sommes['M0109'])} x 1,5 = {_eur(sommes['M0109'] * Decimal('1.5'))}" in _section("3. ")


def test_versement_sante_m0126_recalcule():
    demande = _plat("demande-dispense-m0126.md")
    debut, fin = (_date(x) for x in re.search(r"en CDD du (\S+) au (\S+)\.", demande).groups())
    mois = _duree_arrondie(debut, fin)
    assert mois == 2 and _plus_mois(debut, mois) == fin + timedelta(days=1)  # deux mois pleins, moins de trois
    versement = _part_employeur() * Decimal("1.25")  # CSS, art. D. 911-8 : CDD
    s = _section("4. ")
    assert f"{_eur(_part_employeur())} x 125 % = {_eur(versement)} par mois" in s
    assert f"soit {_eur(versement * mois)} pour les {mois} mois" in s


def test_portabilites_recalculees():
    salaries = {s["matricule"]: s for s in _lignes("salaries-ardoisel-2026-11-30.csv")}
    affilies = {a["matricule"]: a for a in _lignes("affilies-solenvia-2026-11-30.csv")}
    m119 = salaries["M0119"]
    debut, fin = _date(m119["date_entree"]), _date(m119["date_fin_prevue"])
    assert _duree_arrondie(debut, fin) == 8
    s5 = _section("5. ")
    assert f"Portabilité du {_fr(fin + timedelta(days=1))} au {_fr(_fin_portabilite(debut, fin))} au plus tard (8 mois)" in s5
    assert "7 mois et 17 jours, arrondis à 8 mois" in s5
    m111 = salaries["M0111"]
    fin111 = _fin_portabilite(_date(m111["date_entree"]), _date(m111["date_sortie"]))
    assert f"portabilité à déclarer du 01/10/2026 au {_fr(fin111)} au plus tard (12 mois" in _section("2. ")
    m103 = salaries["M0103"]
    assert affilies["M0103"]["date_fin_portabilite"] == _fr(_fin_portabilite(_date(m103["date_entree"]),
                                                                              _date(m103["date_sortie"])))


def test_regles_de_duree_du_generateur():
    assert demo_collectifs.duree_contrat_mois_arrondie(date(2026, 1, 1), date(2026, 3, 31)) == (3, 0, 3)
    assert demo_collectifs.duree_contrat_mois_arrondie(date(2026, 5, 15), date(2026, 12, 31)) == (7, 17, 8)
    assert demo_collectifs.duree_contrat_mois_arrondie(date(2026, 1, 31), date(2026, 2, 27)) == (0, 28, 1)
    assert demo_collectifs.portabilite(date(2021, 3, 1), date(2026, 9, 30))[1:] == (date(2027, 9, 30), 12)


# --- Cas et skill ---------------------------------------------------------------------------


def _cas() -> list:
    return [c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.recrue == "controleur-collectifs"]


def _fiches() -> list[Path]:
    return [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


def test_cas_controleur_collectifs():
    cas = _cas()
    assert len(cas) == 9
    textes = " ".join(" ".join(f.read_text(encoding="utf-8").split()) for f in _fiches()).casefold()
    for c in cas:
        assert "collectifs/ecarts-attendus.md" not in c.pieces, c.id  # jamais la solution comme pièce
        attendus = " ".join(c.attendu).casefold()
        for interdit in c.interdit:
            assert interdit.casefold() not in textes, f"{c.id} : « {interdit} » dans les fiches"
            assert interdit.casefold() not in attendus, f"{c.id} : « {interdit} » dans les attendus"


def test_montants_des_cas_viennent_des_ecarts_attendus():
    ecarts = _plat("ecarts-attendus.md").replace(" ", " ")
    for c in _cas():
        for texte in [*c.attendu, c.demande]:
            for montant in MONTANT.findall(texte):
                montant = " ".join(montant.replace(" ", " ").split())
                assert montant in ecarts, f"{c.id} : {montant} absent de ecarts-attendus.md"


SAL, AFF, REG = ("collectifs/salaries-ardoisel-2026-11-30.csv", "collectifs/affilies-solenvia-2026-11-30.csv",
                 "collectifs/registre-dispenses-ardoisel.csv")
DUE, SANTE, CONV, DEM = ("collectifs/due-ardoisel-2025-12.pdf", "collectifs/contrat-sante-solenvia.pdf",
                         "collectifs/convention-collective-extrait.md", "collectifs/demande-dispense-m0126.md")
# Jetons d'un attendu : matricules, numéros de contrat, dates, montants (et taux) à centimes.
JETON = re.compile(r"\bM0\d{3}\b|\b[A-Z]{3}-[A-Z]{3,4}-\d{4}\b|\b\d{2}/\d{2}/\d{4}\b|(?<![\d,])\d{1,3}(?: \d{3})*,\d\d(?!\d)")
# Valeurs calculées, avec les pièces nécessaires au calcul (toutes à fournir au cas) ; chacune figure, avec son calcul,
# dans ecarts-attendus.md. Elles sont contrôlées avant la lecture : une date calculée qui se lit par coïncidence dans
# une pièce (31/08/2027, fin d'un apprentissage ; 01/10/2026, une date d'entrée) exige quand même ses pièces.
CALCULEES = {
    "48,00": {SANTE, DUE}, "288,00": {SANTE, DUE, SAL, REG}, "432,00": {SANTE, DUE, SAL, REG},
    **{m: {SANTE, DUE, SAL, AFF, REG} for m in ("384,00", "480,00", "144,00", "1 728,00", "864,00", "1 296,00",
                                                "2 592,00", "3 888,00")},
    "60,00": {SANTE, DUE, DEM}, "120,00": {SANTE, DUE, DEM},
    "01/04/2026": {REG, AFF}, "01/08/2026": {SAL, AFF}, "01/10/2026": {SAL}, "30/09/2027": {SAL},
    "01/01/2027": {SAL}, "31/08/2027": {SAL},
}
# Dates qui viennent des fiches, pas des pièces : date de vérification et arrêt de la Cour de cassation.
DATES_DES_FICHES = {"09/12/2026", "12/02/2025"}
# Faits d'un attendu qui ne se lisent que dans une pièce donnée.
FAITS = [
    (re.compile(r"sans demande de dispense"), {REG}),  # l'absence de demande se lit au registre
    (re.compile(r"\barticle (?:[1-9]|10)\b(?![.\d])"), {DUE}),  # articles de l'acte (4 c, 4 e, 9...)
    (re.compile(r"\barticle 1[23]\b"), {CONV}),  # articles 12 et 13 de la convention
]


def _plat_piece(relatif: str) -> str:
    chemin = RACINE / "demo" / relatif
    if chemin.suffix == ".pdf":
        texte = "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    else:
        texte = chemin.read_bytes().decode("utf-8-sig")
    return " ".join(texte.replace("\u00a0", " ").replace("\u202f", " ").split())


def _manques(attendus: list[str], pieces: list[str], demande: str) -> list[str]:
    """Ce qu'un attendu exige sans que les pièces du cas (et sa demande) permettent de le lire ou de le calculer."""
    lus = set(JETON.findall(" ".join(demande.split())))
    for piece in pieces:
        lus |= set(JETON.findall(_plat_piece(piece)))
    texte = " ".join(" ".join(attendus).replace("\u00a0", " ").replace("\u202f", " ").split())
    manques = []
    for jeton in dict.fromkeys(JETON.findall(texte)):
        if jeton in CALCULEES:
            if CALCULEES[jeton] - set(pieces):
                manques.append(f"{jeton} se calcule avec {sorted(CALCULEES[jeton] - set(pieces))}")
        elif jeton not in DATES_DES_FICHES and jeton not in lus:
            manques.append(f"{jeton} ni lisible dans les pièces ni dans la liste des valeurs calculées")
    for motif, requises in FAITS:
        if motif.search(texte) and requises - set(pieces):
            manques.append(f"« {motif.pattern} » se lit dans {sorted(requises - set(pieces))}")
    return manques


def test_chaque_valeur_d_un_attendu_se_lit_ou_se_calcule_dans_les_pieces_du_cas():
    """Une réponse qui n'invente rien doit pouvoir satisfaire chaque attendu avec les seules pièces de son cas."""
    ecarts = _plat_piece("collectifs/ecarts-attendus.md")
    for jeton, pieces in CALCULEES.items():
        assert jeton in ecarts, f"{jeton} : calcul absent de ecarts-attendus.md"
        assert all((RACINE / "demo" / p).is_file() for p in pieces), jeton
    fiches = " ".join(f.read_text(encoding="utf-8") for f in _fiches())
    assert all(d in fiches for d in DATES_DES_FICHES)
    for c in _cas():
        assert not _manques(c.attendu, c.pieces, c.demande), (c.id, _manques(c.attendu, c.pieces, c.demande))


def test_le_controle_attrape_le_cas_08_sans_registre_ni_acte():
    """Garde-fou : avec ses anciennes pièces (fiche, paie, affiliés), le cas 08 exigeait le registre et l'acte."""
    cas08 = next(c for c in _cas() if c.id == "collectifs-08")
    manques = _manques(cas08.attendu, ["fiche-cabinet-demo.md", SAL, AFF], cas08.demande)
    assert any(REG in m for m in manques) and any(DUE in m for m in manques), manques
    cas07 = next(c for c in _cas() if c.id == "collectifs-07")
    assert any(m.startswith("1 728,00") for m in _manques(cas07.attendu, [SAL, AFF, REG, DUE], cas07.demande))


def test_skill_controleur_collectifs_conforme():
    assert construire.verifier_skill(SKILL) == []
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "Si l'outil d'exécution de code n'est pas disponible" in skill
    assert "projet, à faire valider par l'employeur et son conseil" in skill


@pytest.mark.parametrize("fiche", sorted(p for p in (SKILL / "references").glob("*.md") if p.name != "exemple.md"), ids=lambda p: p.name)
def test_chaque_fiche_datee_et_sans_donnee_de_la_demo(fiche):
    texte = fiche.read_text(encoding="utf-8")
    assert "vérifiée le 09/12/2026" in texte.casefold()
    for nom in ("Ardoisel", "Ferrandel", "Solenvia", "Ardenvale", "Talvéris", "Atrelys", "Vauclaire"):
        assert nom not in texte, f"{fiche.name} : {nom}"
    assert not re.search(r"\bM0\d{3}\b", texte), fiche.name
