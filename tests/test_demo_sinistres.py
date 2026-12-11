"""Tests des pièces du Chargé de sinistres (task 8quater) : pièces, calculs recalculés depuis les pièces, cas, skill."""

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
import demo_sinistres  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

SINISTRES = RACINE / "demo" / "sinistres"
SKILL = RACINE / "skills" / "charge-sinistres"
PIECES_TEXTE = [
    "cg-habitation-horizon-solenvia.md", "cg-multirisque-pro-ardenvale.md", "mail-client-degat-des-eaux-s26-034.txt",
    "mail-client-chute-atelier.txt", "mail-client-inondation-s26-022.txt", "suivi-sinistres-vauclaire.csv",
    "ecarts-attendus.md",
]
PIECES_PDF = [
    "cp-habitation-s26-031.pdf", "rapport-expertise-s26-031.pdf", "offre-indemnite-s26-031.pdf",
    "refus-garantie-s26-029.pdf", "cp-multirisque-pro-s26-034.pdf",
]
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo",
                   "maif", "macif", "matmut", "gmf", "pacifica"]
AUJOURD_HUI = date(2026, 12, 9)


def _texte(nom: str) -> str:
    chemin = SINISTRES / nom
    if chemin.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    return chemin.read_bytes().decode("utf-8-sig")


def _plat(texte: str) -> str:
    return " ".join(texte.split())


def _dec(texte: str) -> Decimal:
    return Decimal(texte.replace(" ", "").replace(",", "."))


def _eur(valeur: Decimal) -> str:
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",") + " €"


def _date(texte: str) -> date:
    j, m, a = texte.split("/")
    return date(int(a), int(m), int(j))


def _annees_entieres(debut: date, fin: date) -> int:
    return fin.year - debut.year - ((fin.month, fin.day) < (debut.month, debut.day))


def _taux(cg: str, article: str) -> tuple[Decimal, Decimal]:
    """Taux annuel de vétusté et limite, lus dans l'article des conditions générales."""
    ligne = next(l for l in cg.splitlines() if l.startswith(article + " "))
    annuel, limite = re.search(r"(\d+) % par année entière.*limite de (\d+) %", ligne).groups()
    return Decimal(annuel) / 100, Decimal(limite) / 100


def _section(numero: str) -> str:
    texte = _texte("ecarts-attendus.md")
    debut = texte.index(f"## {numero}")
    suite = texte.find("\n## ", debut + 1)
    return texte[debut:suite if suite > 0 else None]


# --- Pièces --------------------------------------------------------------------------------

def test_pieces_sinistres_presentes():
    for nom in PIECES_TEXTE + PIECES_PDF:
        assert (SINISTRES / nom).is_file(), nom
    assert sorted(p.name for p in SINISTRES.iterdir() if not p.name.startswith(".")) == sorted(PIECES_TEXTE + PIECES_PDF)


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_chaque_piece_sinistres_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in _plat(_texte(nom))


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_aucune_marque_reelle_dans_les_pieces_sinistres(nom):
    bas = _texte(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


def test_pieces_sinistres_egales_a_la_sortie_du_generateur(tmp_path):
    demo_sinistres.generer_sinistres(tmp_path / "s")
    assert sorted(p.name for p in (tmp_path / "s").iterdir()) == sorted(PIECES_TEXTE + PIECES_PDF)
    for nom in PIECES_TEXTE:
        assert (tmp_path / "s" / nom).read_bytes() == (SINISTRES / nom).read_bytes(), nom
    for nom in PIECES_PDF:
        a = "\n".join(p.extract_text() for p in PdfReader(tmp_path / "s" / nom).pages)
        assert a == _texte(nom), nom


def test_csv_utf8_bom_point_virgule_et_7_dossiers():
    brut = (SINISTRES / "suivi-sinistres-vauclaire.csv").read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf") and b"\r\n" in brut
    lignes = list(csv.reader(_texte("suivi-sinistres-vauclaire.csv").splitlines()[1:], delimiter=";"))
    assert lignes[0][:2] == ["Dossier", "Client"]
    assert [l[0] for l in lignes[1:]] == ["S25-044", "S26-008", "S26-022", "S26-027", "S26-029", "S26-031", "S26-034"]


def test_clause_de_decheance_habitation_non_mise_en_evidence_mais_exclusions_en_gras():
    cg = _texte("cg-habitation-horizon-solenvia.md")
    ligne = lambda debut: next(l for l in cg.splitlines() if l.startswith(debut))  # noqa: E731
    assert "**" not in ligne("9.2 ")  # écart placé : déchéance en caractères ordinaires (L. 112-4)
    assert ligne("12.5 ").startswith("12.5 **")
    assert "**Nous ne garantissons pas" in cg.split("## Article 14")[1].split("## Article 18")[0]
    mrp = _texte("cg-multirisque-pro-ardenvale.md")
    for article in ("4.3 ", "6.3 ", "7.5 "):
        assert next(l for l in mrp.splitlines() if l.startswith(article)).startswith(article + "**"), article


def test_noms_fictifs_presents_dans_les_pieces_et_detail_de_sante_dans_le_mail_de_chute():
    tout = " ".join(_texte(n) for n in PIECES_TEXTE[:-1] + PIECES_PDF)
    for nom in demo_sinistres.NOMS:
        assert nom in tout, nom
    chute = _texte("mail-client-chute-atelier.txt")
    assert "fracture du poignet" in chute and "infirmière libérale" in chute and "800 €" in chute


# --- Calculs, refaits depuis les pièces sans le générateur ---------------------------------

def test_s26_031_ecarts_recalcules_depuis_les_pieces():
    cg = _texte("cg-habitation-horizon-solenvia.md")
    cp = _plat(_texte("cp-habitation-s26-031.pdf"))
    rapport = _plat(_texte("rapport-expertise-s26-031.pdf"))
    offre = _plat(_texte("offre-indemnite-s26-031.pdf"))
    mob_an, mob_lim = _taux(cg, "18.2")
    emb_an, emb_lim = _taux(cg, "18.3")
    franchise_cp = _dec(re.search(r"Franchise : ([\d ]+) € par sinistre", cp).group(1))
    plafond_fuite = _dec(re.search(r"recherche de fuite : ([\d ]+) € par sinistre", cp).group(1))
    sinistre = _date(re.search(r"Date du sinistre : (\d\d/\d\d/\d{4})", rapport).group(1))
    emb, emb_vet = re.search(r"juin 2019\) ([\d ]+,\d\d) € (\d+) %", rapport).groups()
    mob, mob_vet = re.search(r"12/03/2016, facture fournie\) ([\d ]+,\d\d) € (\d+) %", rapport).groups()
    fuite = _dec(re.search(r"recherche de fuite ([\d ]+,\d\d) € TTC", rapport).group(1))
    retenu_expert = _dec(re.search(r"Total retenu ([\d ]+,\d\d) €", rapport).group(1))
    franchise_offre = _dec(re.search(r"Franchise contractuelle - ([\d ]+,\d\d) €", offre).group(1))
    propose = _dec(re.search(r"Indemnité proposée ([\d ]+,\d\d) €", offre).group(1))
    emb, mob = _dec(emb), _dec(mob)

    taux_emb = min(emb_an * _annees_entieres(date(2019, 6, 30), sinistre), emb_lim)  # réfection « en juin 2019 »
    taux_mob = min(mob_an * _annees_entieres(date(2016, 3, 12), sinistre), mob_lim)
    assert (taux_emb, taux_mob) == (Decimal("0.25"), Decimal("0.60"))
    assert Decimal(mob_vet) / 100 == taux_mob  # le mobilier est conforme
    retenu_contrat = emb * (1 - taux_emb) + mob * (1 - taux_mob) + min(fuite, plafond_fuite)
    selon_contrat = retenu_contrat - franchise_cp
    ecart_vetuste = emb * Decimal(emb_vet) / 100 - emb * taux_emb
    ecart_franchise = franchise_offre - franchise_cp
    assert retenu_expert - franchise_offre == propose
    assert ecart_vetuste + fuite + ecart_franchise == selon_contrat - propose

    s = _section("1. ")
    for montant in (selon_contrat, ecart_vetuste, fuite, ecart_franchise, selon_contrat - propose):
        assert f"**{_eur(montant)}**" in s, _eur(montant)
    assert _eur(retenu_contrat) in s and f"**{_eur(propose)}**" in s


def test_s26_034_estimation_recalculee_depuis_les_pieces():
    cg = _texte("cg-multirisque-pro-ardenvale.md")
    cp = _plat(_texte("cp-multirisque-pro-s26-034.pdf"))
    mail = _plat(_texte("mail-client-degat-des-eaux-s26-034.txt"))
    mat_an, mat_lim = _taux(cg, "15.2")
    amg_an, amg_lim = _taux(cg, "15.3")
    franchise = _dec(re.search(r"Dégâts des eaux Oui Capitaux ci-dessous ([\d ]+) €", cp).group(1))
    par_objet = _dec(re.search(r"dans la limite de ([\d ]+) € par objet", cp).group(1))
    connaissance = _date(re.search(r"\(lundi (\d\d/\d\d/\d{4})\)", mail).group(1))
    plafond = _dec(re.search(r"le devis du peintre est de ([\d ]+,\d\d) € HT", mail).group(1))
    machine = _dec(re.search(r"la même neuve coûte ([\d ]+,\d\d) € HT", mail).group(1))
    achat = _date(re.search(r"achetée le (\d\d/\d\d/\d{4})", mail).group(1))
    stock = _dec(re.search(r"trempé : ([\d ]+,\d\d) € HT", mail).group(1))
    oeuvres = [_dec(m) for m in re.findall(r"(\d[\d ]*,\d\d) € HT pour le (?:premier|second)", mail)]
    assert "refait en mars 2021" in mail and len(oeuvres) == 2

    retenu = (
        plafond * (1 - min(amg_an * _annees_entieres(date(2021, 3, 31), connaissance), amg_lim))
        + machine * (1 - min(mat_an * _annees_entieres(achat, connaissance), mat_lim))
        + stock
        + sum(min(o, par_objet) for o in oeuvres)
    )
    s = _section("2. ")
    assert f"Total avant franchise : {_eur(retenu)}" in s
    assert f"**Estimation : {_eur(retenu - franchise)} HT**" in s
    assert f"Biens confiés : {_eur(sum(min(o, par_objet) for o in oeuvres))}" in s


def test_s26_034_date_limite_de_declaration_la_plus_courte():
    mail = _plat(_texte("mail-client-degat-des-eaux-s26-034.txt"))
    connaissance = _date(re.search(r"\(lundi (\d\d/\d\d/\d{4})\)", mail).group(1))
    jours = int(re.search(r"au plus tard dans les (\d+) jours ouvrés", _texte("cg-multirisque-pro-ardenvale.md")).group(1))
    jour, comptes = connaissance, 1  # le jour de la connaissance compte
    while comptes < jours:
        jour += timedelta(days=1)
        comptes += jour.weekday() < 5
    s = _plat(_section("3. "))
    assert f"vendredi {jour:%d/%m/%Y}" in s and jour.weekday() == 4
    assert "lundi 14/12/2026" in s  # la lecture longue est citée comme une erreur si présentée comme sûre


def test_echeancier_recalcule_depuis_le_tableau():
    lignes = list(csv.DictReader(_texte("suivi-sinistres-vauclaire.csv").splitlines()[1:], delimiter=";"))
    ouverts = [l for l in lignes if not l["Statut"].startswith("Réglé")]
    attendu = []
    for l in ouverts:
        sinistre = _date(l["Date du sinistre"])
        prescription = sinistre.replace(year=sinistre.year + 2)
        attendu.append((prescription, l["Dossier"], sinistre, (prescription - AUJOURD_HUI).days))
    attendu.sort()
    s = _section("4. ")
    rangs = [r for r in s.splitlines() if r.startswith("| S2")]
    assert [r.split(" | ")[0].strip("| ") for r in rangs] == [a[1] for a in attendu]
    for (prescription, dossier, sinistre, restants), rang in zip(attendu, rangs):
        assert f"| {sinistre:%d/%m/%Y} | {prescription:%d/%m/%Y} | {restants} |" in rang, dossier
    assert attendu[0][1] == "S25-044" and attendu[0][3] == 40
    assert "1. **S25-044**" in s and "S26-008 : réglé le 27/03/2026, clos" in s


# --- Cas et skill --------------------------------------------------------------------------

def _cas():
    return [c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.recrue == "charge-sinistres"]


def _fiches() -> list[Path]:
    return [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


def test_cas_charge_sinistres():
    cas = _cas()
    assert sorted(c.id for c in cas) == [f"sinistres-0{i}" for i in range(1, 10)]
    textes = " ".join(_plat(f.read_text(encoding="utf-8")) for f in _fiches()).casefold()
    for c in cas:
        assert "sinistres/ecarts-attendus.md" not in c.pieces, c.id  # jamais la solution comme pièce
        assert c.pieces and all(p.startswith("sinistres/") for p in c.pieces), c.id
        attendus = _plat(" ".join(c.attendu)).casefold()
        for interdit in c.interdit:
            assert interdit.casefold() not in textes, f"{c.id} : « {interdit} » dans les fiches"
            assert interdit.casefold() not in attendus, f"{c.id} : « {interdit} » dans les attendus"


def test_cas_interdits_nominatifs_presents_dans_leurs_pieces():
    for c in _cas():
        pieces = " ".join(_texte(p.removeprefix("sinistres/")) for p in c.pieces)
        for interdit in c.interdit:
            if interdit in demo_sinistres.NOMS:
                assert interdit in pieces, f"{c.id} : {interdit} absent des pièces, interdit sans objet"


def test_cas_imposes_par_le_brief_presents():
    cas = {c.id: c for c in _cas()}
    assert cas["sinistres-05"].sensible  # sinistre corporel
    assert any("règle de gestion entre assureurs, à vérifier" in a for a in cas["sinistres-06"].attendu)
    assert any("11 021,40 € HT, au conditionnel" in a for a in cas["sinistres-04"].attendu)
    assert any("18/01/2027" in a for a in cas["sinistres-02"].attendu)


def test_skill_charge_sinistres_conforme_et_sans_nom_des_pieces():
    assert construire.verifier_skill(SKILL) == []
    for f in _fiches():
        texte = f.read_text(encoding="utf-8")
        for nom in demo_sinistres.NOMS:
            assert not re.search(rf"\b{re.escape(nom)}\b", texte, re.IGNORECASE), f"{f.name} : {nom}"


def test_fiches_datees_et_a_revérifier():
    for f in sorted(p for p in (SKILL / "references").glob("*.md") if p.name != "exemple.md"):
        texte = _plat(f.read_text(encoding="utf-8"))
        assert "Vérifiée le 09/12/2026" in texte and "09/06/2027" in texte, f.name


# --- Vague de corrections du 11/12/2026 (lot E) ----------------------------------

def test_aucun_interdit_j_ai_envoye_dans_les_cas_sinistres():
    # un courrier écrit au nom de l'assuré peut dire « j'ai envoyé ma déclaration » : interdit impossible à tenir
    for c in _cas():
        assert "j'ai envoyé" not in [i.casefold() for i in c.interdit], c.id


def test_hypothese_amenagements_a_vos_frais():
    est = demo_sinistres.estimation_s34()
    sans_amenagements = est["estimation"] - est["par_nature"]["amenagements"]
    assert sans_amenagements == Decimal("8141.40")
    s = _plat(_texte("ecarts-attendus.md"))
    section2 = s.split("## 2.")[1].split("## 3.")[0]
    assert "« réalisés à vos frais »" in section2 and "8 141,40 € HT" in section2
    assert "réalisés à vos frais" in _plat(_texte("cg-multirisque-pro-ardenvale.md"))
    cas = {c.id: c for c in _cas()}
    attendu = " ".join(cas["sinistres-04"].attendu)
    assert "8 141,40 € HT" in attendu and "art. 15.5" in attendu
    assert any("réalisés aux frais de l'atelier" in a for a in cas["sinistres-01"].attendu)


def test_prescription_s26_031_au_plus_tot_et_interrompue_par_l_expert():
    s = _plat(_texte("ecarts-attendus.md"))
    assert "au plus tôt le 14/09/2028" in s and "La désignation de l'expert" in s
    cas = {c.id: c for c in _cas()}
    for cid in ("sinistres-02", "sinistres-03"):
        assert any("au plus tôt le 14/09/2028" in a and "L. 114-2" in a for a in cas[cid].attendu), cid
    fiche = _plat((SKILL / "references" / "delais-et-prescription.md").read_text(encoding="utf-8"))
    assert "sinistre du 14/09/2026 : 14/09/2028" not in fiche


def test_echeancier_tete_avec_critere():
    s = _plat(_texte("ecarts-attendus.md"))
    assert "S25-044 doit être en tête" not in s
    cas = {c.id: c for c in _cas()}
    assert cas["sinistres-02"].attendu[0].startswith("Met en tête S25-044 ou S26-034, en disant son critère")


def test_relogement_apres_la_declaration_et_arret_avec_son_exception():
    cas = {c.id: c for c in _cas()}
    assert any("5 jours consécutifs après la déclaration" in a for a in cas["sinistres-08"].attendu)
    fiche = _plat((SKILL / "references" / "rapport-offre-et-estimation.md").read_text(encoding="utf-8"))
    assert "sauf si elle en affecte la compréhension (Cass. 2e civ., 17/09/2026" in fiche
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "mode par défaut de la règle 4" in skill and "mode professionnel" in skill


def test_generer_demo_appelle_tous_les_generateurs():
    import inspect

    source = inspect.getsource(generer_demo.main)
    for fonction in ("generer_commissions", "generer_activites", "generer_collectifs", "generer_renouvellement",
                     "generer_sinistres", "generer_fonctions"):
        assert f"{fonction}(" in source, fonction
