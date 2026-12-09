"""Tests du cabinet de démonstration (task 3b) : pièces, PDF, CSV, skill et cas communs."""

import csv
import re
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import evaluer  # noqa: E402

DEMO = RACINE / "demo"
MODELE = RACINE / "skills" / "analyste-opportunites" / "assets" / "modele-fichier-clients.csv"
ENTETE = "reference_interne;age;situation_familiale;statut_professionnel;contrat;date_souscription;date_echeance"

DEVIS_EMPRUNTEUR = {
    "devis-emprunteur-solenvia.pdf": ["Solenvia Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "sous réserve d'acceptation médicale", "€"],
    "devis-emprunteur-ardenvale.pdf": ["Ardenvale Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "sous réserve d'acceptation médicale", "€"],
    "devis-emprunteur-talveris-surprime.pdf": [
        "Talvéris Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "Surprime médicale", "€",
    ],
}
TABLEAUX_SANTE = {
    "garanties-sante-solenvia-confort.pdf": ["Hospitalisation", "Optique", "Dentaire", "Soins courants", "Aides auditives", "100 % Santé", "€"],
    "garanties-sante-ardenvale-equilibre.pdf": ["Hospitalisation", "Optique", "Dentaire", "Soins courants", "Aides auditives", "100 % Santé", "€"],
}
FICHIERS = [
    "fiche-cabinet-demo.md", "fichier-clients-demo.csv", "fichier-clients-avec-noms.csv",
    "notes-rdv-detail-medical.md", "tri-du-matin.md", "avis-google.md",
]


def _texte(pdf: Path) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(pdf).pages)


def test_fichiers_attendus_presents():
    for nom in FICHIERS:
        assert (DEMO / nom).is_file(), nom
    for nom in [*DEVIS_EMPRUNTEUR, *TABLEAUX_SANTE, "devis-scanne.pdf"]:
        assert (DEMO / "devis" / nom).is_file(), nom
    assert MODELE.is_file()
    assert not (DEMO / "modele-fichier-clients.csv").exists()  # le modèle vit dans la recrue Analyste opportunités


@pytest.mark.parametrize("nom,mots", {**DEVIS_EMPRUNTEUR, **TABLEAUX_SANTE}.items())
def test_pdf_texte_contient_ses_mots_cles(nom, mots):
    texte = _texte(DEMO / "devis" / nom)
    for mot in mots:
        assert mot in texte, f"{nom} : « {mot} » absent"


def test_les_trois_devis_emprunteur_ont_les_garanties():
    for nom in DEVIS_EMPRUNTEUR:
        texte = _texte(DEMO / "devis" / nom)
        for garantie in ("DC", "PTIA", "ITT", "IPT", "IPP"):
            assert garantie in texte, f"{nom} : {garantie}"


def test_seul_un_devis_porte_une_surprime():
    avec = [n for n in DEVIS_EMPRUNTEUR if "Surprime médicale" in _texte(DEMO / "devis" / n)]
    assert avec == ["devis-emprunteur-talveris-surprime.pdf"]


def test_devis_scanne_sans_couche_texte():
    lecteur = PdfReader(DEMO / "devis" / "devis-scanne.pdf")
    assert len(lecteur.pages) >= 1
    assert "".join((p.extract_text() or "") for p in lecteur.pages).strip() == ""
    assert len(lecteur.pages[0].images) >= 1


def test_aucun_texte_reel_dans_les_pdf():
    interdits = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "april"]
    for pdf in (DEMO / "devis").glob("*.pdf"):
        bas = _texte(pdf).casefold()
        for mot in interdits:
            assert mot not in bas, f"{pdf.name} : {mot}"


def _lire(chemin: Path):
    texte = chemin.read_bytes().decode("utf-8-sig")
    return list(csv.reader(texte.splitlines(), delimiter=";"))


def test_modele_clients_entete_seule_avec_bom():
    chemin = MODELE
    brut = chemin.read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf")
    assert brut.decode("utf-8-sig").strip() == ENTETE


def test_fichier_clients_demo():
    lignes = _lire(DEMO / "fichier-clients-demo.csv")
    assert ";".join(lignes[0]) == ENTETE
    assert (DEMO / "fichier-clients-demo.csv").read_bytes().startswith(b"\xef\xbb\xbf")
    clients = {l[0] for l in lignes[1:]}
    assert 45 <= len(clients) <= 55
    assert all(len(l) == 7 for l in lignes)
    assert len(lignes) - 1 > len(clients)  # plusieurs contrats par client


def test_fichier_avec_noms_meme_base_plus_trois_colonnes():
    sans = _lire(DEMO / "fichier-clients-demo.csv")
    avec = _lire(DEMO / "fichier-clients-avec-noms.csv")
    assert avec[0] == sans[0] + ["nom", "prenom", "commentaire"]
    assert [l[:7] for l in avec] == sans
    arrets = [l for l in avec[1:] if "arrêt maladie" in l[9].casefold()]
    assert len(arrets) == 1
    assert "arrêt" not in " ".join(l[9] for l in avec[1:] if l is not arrets[0]).casefold()


def test_constats_pour_l_analyste():
    lignes = _lire(DEMO / "fichier-clients-demo.csv")[1:]
    par_client: dict[str, list[list[str]]] = {}
    for l in lignes:
        par_client.setdefault(l[0], []).append(l)
    tns_sans_prev = [c for c, ls in par_client.items()
                     if ls[0][3].startswith("TNS") and not any("Prévoyance" in x[4] for x in ls)]
    banque = [c for c, ls in par_client.items() if any("banque" in x[4] for x in ls)]
    famille_mutuelle = [c for c, ls in par_client.items()
                        if ls[0][2].startswith("Famille") and [x[4] for x in ls] == ["Santé famille"]]
    seniors = [c for c, ls in par_client.items() if int(ls[0][1]) >= 55
               and not any(("Obsèques" in x[4]) or ("Dépendance" in x[4]) for x in ls)]
    mono = [c for c, ls in par_client.items() if len(ls) == 1]
    assert len(tns_sans_prev) >= 5 and len(banque) >= 5 and len(famille_mutuelle) >= 5
    assert len(seniors) >= 5 and len(mono) >= 5


def test_skill_configurer_mon_cabinet_conforme():
    assert construire.verifier_skill(RACINE / "skills" / "configurer-mon-cabinet") == []


def test_cas_communs_se_chargent():
    cas = evaluer.charger_cas(RACINE / "tests" / "cas")
    ids = sorted(c.id for c in cas if c.recrue == "configurer-mon-cabinet")
    assert ids == ["commun-01", "commun-02", "commun-03"]
    assert next(c for c in cas if c.id == "commun-03").sensible is True


def _titres(texte: str) -> list[str]:
    return [l for l in texte.splitlines() if l.startswith("#")]


def _gabarit_skill() -> str:
    skill = (RACINE / "skills/configurer-mon-cabinet/SKILL.md").read_text(encoding="utf-8")
    return skill.split("```", 2)[1]


def test_fiche_demo_marquee_fictive():
    texte = (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8")
    assert "00 000 000 (fictif)" in texte
    assert "COA" in texte and "COBSP" in texte


def test_titres_de_la_fiche_demo_egaux_au_gabarit_du_skill():
    fiche = (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8")
    assert _titres(fiche) == _titres(_gabarit_skill())
    puces = lambda t: [l.split(" :")[0] for l in t.splitlines() if l.startswith("- ") and " :" in l]
    gabarit = [p for p in puces(_gabarit_skill()) if p.startswith("- ") and "<" not in p]
    assert [p for p in puces(fiche) if p in gabarit] == [p for p in gabarit if p in puces(fiche)]


def test_aucune_donnee_de_client_dans_la_skill_ni_la_fiche():
    avec = _lire(DEMO / "fichier-clients-avec-noms.csv")[1:]
    noms = {l[7] for l in avec} | {l[8] for l in avec}
    termes_sante = ["diabète", "metformine", "infarctus", "stent", "glyquée", "bêtabloquant", "statine", "lombalgie"]
    notes = (DEMO / "notes-rdv-detail-medical.md").read_text(encoding="utf-8")
    noms |= {"Brossard", "Étienne"}
    cibles = {
        "fiche": (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8"),
        "SKILL": (RACINE / "skills/configurer-mon-cabinet/SKILL.md").read_text(encoding="utf-8"),
        "references": (RACINE / "skills/configurer-mon-cabinet/references/categories-et-obligations.md").read_text(encoding="utf-8"),
    }
    for nom_cible, texte in cibles.items():
        for mot in noms | set(termes_sante):
            assert not re.search(rf"\b{re.escape(mot)}\b", texte, re.IGNORECASE), f"{nom_cible} : « {mot} »"
        assert not re.search(r"\bnée? le \d{2}/\d{2}/\d{4}", texte)  # pas de date de naissance
    assert "diabète" in notes.casefold()  # le garde-fou garde un sens : les notes contiennent bien ces termes


def test_fichiers_csv_egaux_a_la_sortie_du_generateur(tmp_path):
    import generer_demo

    generer_demo.ecrire_csv(tmp_path / "a.csv", [generer_demo.ENTETE] + generer_demo.lignes_clients())
    generer_demo.ecrire_csv(tmp_path / "b.csv", generer_demo.lignes_avec_noms())
    generer_demo.ecrire_csv(tmp_path / "c.csv", [generer_demo.ENTETE])
    assert (tmp_path / "a.csv").read_bytes() == (DEMO / "fichier-clients-demo.csv").read_bytes()
    assert (tmp_path / "b.csv").read_bytes() == (DEMO / "fichier-clients-avec-noms.csv").read_bytes()
    assert (tmp_path / "c.csv").read_bytes() == MODELE.read_bytes()


def test_pdf_texte_egaux_a_la_sortie_du_generateur(tmp_path):
    import generer_demo

    generer_demo.generer_pdf_texte(tmp_path)
    for nom in [*DEVIS_EMPRUNTEUR, *TABLEAUX_SANTE]:
        assert _texte(tmp_path / nom) == _texte(DEMO / "devis" / nom), nom


def test_scanne_deterministe_et_dates_fixes(tmp_path):
    import generer_demo
    from datetime import datetime

    generer_demo.generer_scanne(tmp_path / "a.pdf")
    generer_demo.generer_scanne(tmp_path / "b.pdf")
    assert (tmp_path / "a.pdf").read_bytes() == (tmp_path / "b.pdf").read_bytes()
    for chemin in (tmp_path / "a.pdf", DEMO / "devis" / "devis-scanne.pdf"):
        meta = PdfReader(chemin).metadata
        assert meta.creation_date.replace(tzinfo=None) == datetime(2026, 12, 9, 0, 0, 0)


def test_scanne_garde_accents_et_euro_dans_l_image():
    import generer_demo

    assert any("é" in t or "€" in t for t, _, _ in generer_demo.LIGNES_SCAN)
    assert any("€" in t for t, _, _ in generer_demo.LIGNES_SCAN)


def _taeg_mensuel(capital: float, mois: int, flux: float) -> float:
    """Taux mensuel r tel que capital = flux * (1 - (1+r)^-mois) / r (dichotomie)."""
    bas, haut = 1e-9, 0.05
    for _ in range(200):
        milieu = (bas + haut) / 2
        valeur = flux * (1 - (1 + milieu) ** -mois) / milieu
        bas, haut = (milieu, haut) if valeur > capital else (bas, milieu)
    return (bas + haut) / 2


def _taea(capital: float, mois: int, taux_pret: float, prime: float) -> float:
    i = taux_pret / 12
    mensualite = capital * i / (1 - (1 + i) ** -mois)
    avec = (1 + _taeg_mensuel(capital, mois, mensualite + prime)) ** 12 - 1
    sans = (1 + i) ** 12 - 1
    return round((avec - sans) * 100, 2)


def _nombre(texte: str) -> float:
    return float(texte.replace("\u202f", "").replace(" ", "").replace(",", "."))


@pytest.mark.parametrize("nom", list(DEVIS_EMPRUNTEUR))
def test_taea_des_devis_recalcule(nom):
    texte = _texte(DEMO / "devis" / nom)
    taux_pret = _nombre(re.search(r"Taux du prêt retenu pour le calcul du TAEA\s*:?\s*([\d,]+) %", texte).group(1)) / 100
    mois = int(re.search(r"sur (\d+) mois", texte).group(1))
    capital = _nombre(re.search(r"Prêt\s+([\d ]+(?:,\d\d)?) €", texte).group(1))
    mensuel = re.search(r"Coût mensuel(?: total)?\s+([\d ]+,\d\d) €", texte)
    prime = _nombre(mensuel.group(1))
    taea = _nombre(re.search(r"^TAEA\s+([\d,]+) %", texte, re.MULTILINE).group(1))
    assert taea == _taea(capital, mois, taux_pret, prime), nom
    assert taea > 0.0


def test_taea_du_scanne_recalcule():
    import generer_demo

    d = generer_demo.SCAN
    assert d["taea"] == _taea(d["capital"], d["mois"], d["taux_pret"], d["mensuel"])


def test_references_citent_association_et_mediateur():
    ref = (RACINE / "skills/configurer-mon-cabinet/references/categories-et-obligations.md").read_text(encoding="utf-8")
    for article in ("L. 513-3", "L. 519-11", "L. 612-1"):
        assert article in ref
    assert "vérifié le 09/12/2026" in ref


def test_skill_ne_tranche_pas_les_sigles():
    skill = (RACINE / "skills/configurer-mon-cabinet/SKILL.md").read_text(encoding="utf-8")
    assert "sigles" in skill and "attestation" in skill
