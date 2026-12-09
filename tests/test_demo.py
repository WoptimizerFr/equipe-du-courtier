"""Tests du cabinet de démonstration (task 3b) : pièces, PDF, CSV, skill et cas communs."""

import csv
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import evaluer  # noqa: E402

DEMO = RACINE / "demo"
ENTETE = "reference_interne;age;situation_familiale;statut_professionnel;contrat;date_souscription;date_echeance"

DEVIS_EMPRUNTEUR = {
    "devis-emprunteur-solenvia.pdf": ["Solenvia Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "€"],
    "devis-emprunteur-ardenvale.pdf": ["Ardenvale Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "€"],
    "devis-emprunteur-talveris-surprime.pdf": [
        "Talvéris Assurances", "Quotité", "TAEA", "Exclusions", "Délai de franchise", "Surprime médicale", "€",
    ],
}
TABLEAUX_SANTE = {
    "garanties-sante-solenvia-confort.pdf": ["Hospitalisation", "Optique", "Dentaire", "Soins courants", "€"],
    "garanties-sante-ardenvale-equilibre.pdf": ["Hospitalisation", "Optique", "Dentaire", "Soins courants", "€"],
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
    assert (DEMO / "modele-fichier-clients.csv").is_file()
    assert not (RACINE / "skills" / "analyste-opportunites").exists()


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
    chemin = DEMO / "modele-fichier-clients.csv"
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


def test_fiche_demo_sans_donnee_de_client_et_marquee_fictive():
    texte = (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8")
    assert "00 000 000 (fictif)" in texte
    assert "COA" in texte and "COBSP" in texte


def test_references_citent_association_et_mediateur():
    ref = (RACINE / "skills/configurer-mon-cabinet/references/categories-et-obligations.md").read_text(encoding="utf-8")
    for article in ("L. 513-3", "L. 519-11", "L. 612-1"):
        assert article in ref
    assert "vérifié le 09/12/2026" in ref


def test_skill_ne_tranche_pas_les_sigles():
    skill = (RACINE / "skills/configurer-mon-cabinet/SKILL.md").read_text(encoding="utf-8")
    assert "sigles" in skill and "attestation" in skill
