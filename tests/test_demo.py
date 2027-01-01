"""Tests du cabinet de démonstration (task 3b) : pièces, PDF, CSV, skill et cas communs."""

import csv
import io
import re
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import demo_commissions  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

DEMO = RACINE / "demo"
MODELE = RACINE / "skills" / "analyste-opportunites" / "assets" / "modele-fichier-clients.csv"
ENTETE = "reference_interne;age;situation_familiale;statut_professionnel;contrat;date_souscription;date_echeance"
ENTETE_MODELE = ENTETE + ";consentement_telephone;opposition_prospection"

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
    assert brut.decode("utf-8-sig").strip() == ENTETE_MODELE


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
    assert ids == ["commun-01", "commun-02", "commun-03", "commun-04", "commun-05", "commun-06", "commun-07", "commun-08"]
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
    generer_demo.ecrire_csv(tmp_path / "c.csv", [generer_demo.ENTETE + generer_demo.COLONNES_CONSENTEMENT])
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


# --- Contrôleur des commissions (tâche 8 bis) ------------------------------------


COMMISSIONS = DEMO / "commissions"
MODELE_PORTEFEUILLE = RACINE / "skills" / "controleur-commissions" / "assets" / "modele-portefeuille.csv"
ENTETE_PORTEFEUILLE = "numero_contrat;grossiste;produit;date_effet;date_resiliation;prime_mensuelle_ht;taux_prevu;numero_client;frais_prevus;numero_bordereau"
PIECES_TEXTE = [
    "portefeuille-vauclaire.csv", "grille-commissions-vauclaire.md", "bordereau-atrelys-2026-11.csv",
    "bordereau-ardenvale-prevoyance-2026-11.txt", "bordereau-talveris-emprunteur-2026-11.csv", "ecarts-attendus.md",
]
PIECES_PDF = ["bordereau-solenvia-2026-11.pdf", "releve-ardenvale-emprunteur-2026-11.pdf"]
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo"]

# Taux de la grille de démonstration, réécrits ici pour recalculer sans le générateur.
TAUX = {
    ("Atrelys Courtage", "Santé TNS"): Decimal("0.15"),
    ("Solenvia Assurances", "Santé individuelle"): Decimal("0.12"),
    ("Solenvia Assurances", "Santé famille"): Decimal("0.12"),
    ("Ardenvale Assurances", "Prévoyance individuelle"): Decimal("0.15"),
    ("Ardenvale Assurances", "Prévoyance TNS"): Decimal("0.20"),
}
NOVEMBRE = (2026, 11)


def _texte_commission(nom: str) -> str:
    chemin = COMMISSIONS / nom
    return _texte(chemin) if chemin.suffix == ".pdf" else chemin.read_bytes().decode("utf-8-sig")


def _eur(valeur: Decimal) -> str:
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",") + " €"


def _dec(texte: str) -> Decimal:
    return Decimal(texte.replace(" ", "").replace(",", "."))


def _date(texte: str):
    from datetime import date

    j, m, a = texte.split("/")
    return date(int(a), int(m), int(j))


def _norm(numero: str) -> str:
    texte = re.sub(r"[\s\-‐-―−/._]", "", numero.upper())
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", texte)


def _portefeuille() -> list[dict]:
    lignes = list(csv.reader(_texte_commission("portefeuille-vauclaire.csv").splitlines(), delimiter=";"))
    entete = lignes[1]
    contrats = []
    for l in lignes[2:]:
        d = dict(zip(entete, l))
        contrats.append({
            "numero": d["numero_contrat"], "grossiste": d["grossiste"], "produit": d["produit"],
            "effet": _date(d["date_effet"]), "resiliation": _date(d["date_resiliation"]) if d["date_resiliation"] else None,
            "prime": _dec(d["prime_mensuelle_ht"]),
        })
    return contrats


def _actif(c: dict, mois: tuple[int, int]) -> bool:
    return (c["effet"].year, c["effet"].month) <= mois and (
        c["resiliation"] is None or (c["resiliation"].year, c["resiliation"].month) >= mois)


def _du(c: dict, mois: tuple[int, int]) -> Decimal:
    if not _actif(c, mois):
        return Decimal("0")
    if c["produit"] == "Emprunteur":  # Atrelys (précompte « 30/10 ») et Talvéris (escompte « 30/10/0 »)
        i = (mois[0] - c["effet"].year) * 12 + mois[1] - c["effet"].month
        if c["grossiste"] == "Talvéris Assurances" and i >= 96:  # 0 % à partir de la 9e année
            return Decimal("0")
        return c["prime"] * Decimal("3.6") if i == 0 else Decimal("0") if i < 12 else c["prime"] * Decimal("0.10")
    if c["produit"].startswith("Emprunteur groupe"):
        return c["prime"] * Decimal("0.20")
    return c["prime"] * TAUX[(c["grossiste"], c["produit"])]


def _section(numero: str) -> str:
    texte = _texte_commission("ecarts-attendus.md")
    return next(s for s in texte.split("\n## ") if s.startswith(numero))


def _rapprocher(grossiste: str, lignes: list[tuple[str, Decimal, str]]) -> dict:
    """lignes : (numéro écrit, montant, commentaire). Recalcul indépendant du générateur."""
    portefeuille = [c for c in _portefeuille() if c["grossiste"] == grossiste and not c["produit"].startswith("Emprunteur groupe")]
    index = {_norm(c["numero"]): c for c in portefeuille}
    r = {k: Decimal("0") for k in ("conformes", "paye_autre", "du_autre", "apres", "hors", "reprises", "frais", "total")}
    payes = set()
    for ecrit, montant, commentaire in lignes:
        r["total"] += montant
        c = index.get(_norm(ecrit.split(" / ")[-1]))
        if c is None:
            r["hors"] += montant
            continue
        if "frais de courtage" in commentaire.casefold():  # rémunération distincte, ne paie pas la commission
            r["frais"] += montant
            continue
        payes.add(c["numero"])
        if montant < 0:
            r["reprises"] += montant
        elif "reportée" in commentaire:
            continue
        elif not _actif(c, NOVEMBRE):
            r["apres"] += montant
        elif montant != _du(c, NOVEMBRE):
            r["paye_autre"] += montant
            r["du_autre"] += _du(c, NOVEMBRE)
        else:
            r["conformes"] += montant
    r["non_payes"] = [c for c in portefeuille if c["numero"] not in payes and _du(c, NOVEMBRE) > 0]
    r["du_non_payes"] = sum((_du(c, NOVEMBRE) for c in r["non_payes"]), Decimal("0"))
    return r


def test_pieces_commissions_presentes():
    for nom in PIECES_TEXTE + PIECES_PDF:
        assert (COMMISSIONS / nom).is_file(), nom
    assert MODELE_PORTEFEUILLE.is_file()


def test_modele_portefeuille_entete_seule_avec_bom():
    brut = MODELE_PORTEFEUILLE.read_bytes()
    assert brut.startswith(b"\xef\xbb\xbf")
    assert brut.decode("utf-8-sig").strip() == ENTETE_PORTEFEUILLE


def test_portefeuille_au_format_du_modele_60_a_80_contrats():
    lignes = _texte_commission("portefeuille-vauclaire.csv").splitlines()
    assert lignes[1] == ENTETE_PORTEFEUILLE
    contrats = _portefeuille()
    assert 60 <= len(contrats) <= 80
    assert len({c["numero"] for c in contrats}) == len(contrats)
    assert {c["grossiste"] for c in contrats} == {"Atrelys Courtage", "Solenvia Assurances", "Ardenvale Assurances",
                                              "Talvéris Assurances"}
    assert all(c["prime"] > 0 for c in contrats)


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_chaque_piece_commissions_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in " ".join(_texte_commission(nom).split())


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_aucune_marque_reelle_dans_les_pieces_commissions(nom):
    bas = _texte_commission(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


def test_pieces_commissions_egales_a_la_sortie_du_generateur(tmp_path):
    demo_commissions.generer_commissions(tmp_path / "c", tmp_path / "modele.csv")
    for nom in PIECES_TEXTE:
        assert (tmp_path / "c" / nom).read_bytes() == (COMMISSIONS / nom).read_bytes(), nom
    for nom in PIECES_PDF:
        assert _texte(tmp_path / "c" / nom) == _texte(COMMISSIONS / nom), nom
    assert (tmp_path / "modele.csv").read_bytes() == MODELE_PORTEFEUILLE.read_bytes()


def test_bordereau_pdf_a_une_couche_texte_et_des_numeros_ecrits_autrement():
    texte = _texte_commission("bordereau-solenvia-2026-11.pdf")
    for ecrit in ("SLV 0012853", "SLV-0012856", "SLV–0012861", "SLV12864", "slv0012870", "0012881", "SLV0012897"):
        assert ecrit in texte, ecrit
    assert "Sous-Total" in texte and "TOTAL" in texte and "Taux" not in texte  # montant seul, sans taux ni assiette


def test_export_texte_tabule_avec_preambule():
    lignes = _texte_commission("bordereau-ardenvale-prevoyance-2026-11.txt").split("\r\n")
    assert lignes[12].startswith("Code correspondant\t")  # en-tête à la ligne 13, après le préambule
    assert all(l.count("\t") == 16 for l in lignes[12:] if l)


def _lignes_atrelys() -> list[tuple[str, Decimal, str]]:
    lignes = list(csv.reader(_texte_commission("bordereau-atrelys-2026-11.csv").splitlines(), delimiter=";"))
    entete = lignes[1]
    sortie = []
    for l in lignes[2:]:
        d = dict(zip(entete, l))
        assert "." in d["Base HT"] or d["Base HT"].isdigit() or d["Type"] == "Frais Courtage"  # décimale au point
        assert "." not in d["Comm"]  # décimale à la virgule dans Comm
        sortie.append((d["N° dossier / Adhésion"], _dec(d["Comm"]), d["Detail"]))
    return sortie


def test_atrelys_recalcule_depuis_les_pieces():
    r = _rapprocher("Atrelys Courtage", _lignes_atrelys())
    s = _section("1. ")
    assert f"Total des lignes de détail (reprises comprises) : {_eur(r['total'])}." in s
    assert f"### Payés conformes : 13 lignes, {_eur(r['conformes'])}" in s
    assert f"### Non payés : 5 contrats, {_eur(r['du_non_payes'])} attendus" in s
    assert (f"### Payés à un autre taux que prévu : 3 contrats, payé {_eur(r['paye_autre'])}, attendu {_eur(r['du_autre'])}, "
            f"écart {_eur(r['du_autre'] - r['paye_autre'])}") in s
    assert f"### Payés après la résiliation : 2 contrats, {_eur(r['apres'])}" in s
    assert f"### Payés mais absents du portefeuille : 2 lignes, {_eur(r['hors'])}" in s
    assert f"### Frais de courtage (rémunération distincte, rangée à part) : 1 ligne, {_eur(r['frais'])}" in s
    assert f"frais de courtage {_eur(r['frais'])} = {_eur(r['total'])}, égal au total des lignes" in s
    # Le contrat de la ligne de frais reste non payé : sa commission (le précompte) manque.
    assert "600208062" in {c["numero"] for c in r["non_payes"]}
    # Reprise : grille = 30 % x prime x mois non courus (le mois de résiliation est couru).
    c = next(c for c in _portefeuille() if c["numero"] == "600208051")
    non_courus = 12 - ((c["resiliation"].year - c["effet"].year) * 12 + c["resiliation"].month - c["effet"].month + 1)
    attendue = c["prime"] * Decimal("0.30") * non_courus
    assert -r["reprises"] == c["prime"] * Decimal("3.6")  # le bordereau reprend tout le précompte
    assert f"Trop repris : {_eur(-r['reprises'] - attendue)}" in s
    # Un seul bordereau lu : les non payés sont à vérifier (première absence), seuls taux et reprise se réclament.
    reclame = (r["du_autre"] - r["paye_autre"]) + (-r["reprises"] - attendue)
    assert f"= {_eur(reclame)}. À vérifier, hors total (première absence)" in s
    assert f"les 5 non payés, {_eur(r['du_non_payes'])}. Hors réclamation" in s


def test_solenvia_recalcule_depuis_le_pdf():
    texte = _texte_commission("bordereau-solenvia-2026-11.pdf")
    motif = re.compile(r"((?:SLV|slv)[ \-–]?\d+|\d{5,})\s+SAN\s+Q\d+\s+\S+\s+\S+\s+(\d[\d ]*,\d\d)$", re.MULTILINE)
    lignes = [(m.group(1), _dec(m.group(2)), "") for m in motif.finditer(texte)]
    assert len(lignes) == 19
    total = sum((l[1] for l in lignes), Decimal("0"))
    assert f"TOTAL des bordereaux n°2026-1147, 2026-1148 : {_eur(total)[:-2]}" in texte
    sous_totaux = [_dec(x) for x in re.findall(r"quittance\(s\) ([\d ]+,\d\d)", texte)]
    assert sum(sous_totaux) == total
    r = _rapprocher("Solenvia Assurances", lignes)
    s = _section("2. ")
    assert f"### Non payés : 2 contrats, {_eur(Decimal('30.60'))} attendus" in s
    # Les deux lignes à confirmer comptent ici en « hors portefeuille » : leurs contrats en « non payés ».
    a_confirmer = [l for l in lignes if l[0] in ("SLV0012897", "0012881")]
    assert r["hors"] - sum((l[1] for l in a_confirmer), Decimal("0")) == Decimal("9.72")
    assert f"Sinon, 4 contrats non payés ({_eur(r['du_non_payes'])})" in s
    assert f"écart {_eur(r['du_autre'] - r['paye_autre'])}" in s


def _lignes_ardenvale() -> list[tuple[str, Decimal, str, Decimal]]:
    lignes = _texte_commission("bordereau-ardenvale-prevoyance-2026-11.txt").split("\r\n")
    entete = lignes[12].split("\t")
    sortie = []
    for l in lignes[13:]:
        if l:
            d = dict(zip(entete, l.split("\t")))
            sortie.append((d["N° contrat"], _dec(d["Montant commission (EUR)"]), d["Commentaire"], _dec(d["Taux"].rstrip(" %"))))
    return sortie


def test_ardenvale_prevoyance_recalcule_depuis_l_export():
    lignes = _lignes_ardenvale()
    r = _rapprocher("Ardenvale Assurances", [l[:3] for l in lignes])
    s = _section("3. ")
    assert f"Total des lignes de détail (reprises comprises) : {_eur(r['total'])}." in s
    assert f"### Non payés : 1 contrat, {_eur(r['du_non_payes'])} attendus" in s
    assert f"écart {_eur(r['du_autre'] - r['paye_autre'])}" in s
    assert f"### Payés après la résiliation : 1 contrat, {_eur(r['apres'])}" in s
    assert f"### Payés mais absents du portefeuille : 1 ligne, {_eur(r['hors'])}" in s
    # Sans grille : deux taux différents pour le même produit, rien à chiffrer.
    individuelle = {l[3] for l in lignes if l[0].startswith("ARP100456") and "reportée" not in l[2]}
    assert individuelle == {Decimal("12.00"), Decimal("15.00")}
    assert "montant attendu inconnu sans grille" in _section("3 bis. ")


def test_releve_agrege_total_different_de_la_somme_des_lignes():
    texte = _texte_commission("releve-ardenvale-emprunteur-2026-11.pdf")
    lignes = re.findall(r"^Ardenvale Assurances (AEG-\S+) 20,00 (\S+) (\S+) (\S+) (\S+) 0,00$", texte, re.MULTILINE)
    assert len(lignes) == 2
    contrats = _portefeuille()
    for police, _ttc, ht, base, montant in lignes:
        primes = sum((c["prime"] for c in contrats if c["produit"].endswith(police)), Decimal("0"))
        assert _dec(ht) == _dec(base) == primes
        assert _dec(montant) == primes * Decimal("0.20")
    somme = sum((_dec(l[4]) for l in lignes), Decimal("0"))
    total = _dec(re.search(r"^Total Ardenvale Assurances \S+ \S+ \S+ (\S+) 0,00$", texte, re.MULTILINE).group(1))
    assert re.search(rf"Net à payer : {re.escape(_eur(total))}", texte)
    assert total - somme == Decimal("18.40")
    s = _section("4. ")
    assert f"Somme des lignes : {_eur(somme)}. Total imprimé et net à payer : {_eur(total)}." in s


def _lignes_talveris() -> list[list[str]]:
    """Toutes les lignes du tableur Talvéris après la ligne de titre, en-têtes multilignes compris (lecture CSV réelle)."""
    texte = _texte_commission("bordereau-talveris-emprunteur-2026-11.csv")
    return list(csv.reader(io.StringIO(texte, newline=""), delimiter=";"))[1:]


def _cellule(texte: str) -> Decimal:
    return Decimal("0") if texte == "." else _dec(texte)  # « . » = cellule vide


def test_talveris_tableur_mensuel_lignes_de_total_et_points():
    lignes = _lignes_talveris()
    entete = [" ".join(e.split()) for e in lignes[0]]
    assert any("\n" in e for e in lignes[0])  # en-têtes sur plusieurs lignes dans la cellule
    rows = [dict(zip(entete, l)) for l in lignes[1:]]
    totaux = [r for r in rows if "TOTAL" in r["Type de commissions"]]
    detail = [r for r in rows if "TOTAL" not in r["Type de commissions"]]
    assert [r["Type de commissions"] for r in totaux] == ["TOTAL VENDEUR", "TOTAL VENDEUR", "TOTAL COURTIER"]
    assert all(r["Numéro du Contrat"] == "." for r in totaux)
    assert any(v == "." for r in detail for v in r.values())
    # Chaque TOTAL VENDEUR recoupe son bloc, le TOTAL COURTIER recoupe tout le détail.
    bloc, sommes_vendeurs = Decimal("0"), []
    for r in rows:
        if r["Type de commissions"] == "TOTAL VENDEUR":
            assert _cellule(r["Total"]) == bloc
            sommes_vendeurs.append(bloc)
            bloc = Decimal("0")
        elif r["Type de commissions"] != "TOTAL COURTIER":
            assert _cellule(r["Total"]) == _cellule(r["Commission"]) + _cellule(r["Frais de Courtage"]) + _cellule(r["Escompte"])
            bloc += _cellule(r["Total"])
    total_detail = sum((_cellule(r["Total"]) for r in detail), Decimal("0"))
    assert _cellule(totaux[-1]["Total"]) == total_detail == sum(sommes_vendeurs)
    colonne_entiere = sum((_cellule(r["Total"]) for r in rows), Decimal("0"))
    # Chaque ligne de détail = commission due selon la grille ; « 30/10/0 » et taux du mois cohérents.
    contrats = {c["numero"]: c for c in _portefeuille() if c["grossiste"] == "Talvéris Assurances"}
    for r in detail:
        c = contrats[r["Numéro du Contrat"]]
        assert r["Tx Commission Courtier"] == "30/10/0"
        assert _cellule(r["Total"]) == _du(c, NOVEMBRE)
        assert r["Taux"] == ("30%" if r["Type de commissions"] == "ESCOMPTE" else "10%")
    absents = [c for n, c in contrats.items() if n not in {r["Numéro du Contrat"] for r in detail}]
    assert len(absents) == 2 and all(_du(c, NOVEMBRE) == 0 for c in absents)  # rien n'est dû : pas des non payés
    s = _section("6. ")
    assert f"Total des lignes de détail (reprises comprises) : {_eur(total_detail)}." in s
    assert f"TOTAL COURTIER {_eur(total_detail)}" in s
    assert f"Détail + TOTAL VENDEUR + TOTAL COURTIER : {_eur(colonne_entiere)}" in s
    assert f"### Payés conformes : {len(detail)} lignes, {_eur(total_detail)}" in s
    assert "### Non payés : aucun contrat" in s


def test_previsionnel_recalcule_sur_24_mois():
    mois = [(2026 + (11 + k) // 12, (11 + k) % 12 + 1) for k in range(24)]
    assert mois[0] == (2026, 12) and mois[-1] == (2028, 11)
    contrats = [c for c in _portefeuille() if _actif(c, (2026, 12))]
    par_mois = [sum((_du(c, m) for c in contrats), Decimal("0")) for m in mois]
    s = _section("5. ")
    assert f"- sans résiliation : {_eur(sum(par_mois))}" in s
    assert f"- Premier mois (décembre 2026) : {_eur(par_mois[0])}" in s
    for nom, taux in (("10 % par an", 0.10), ("20 % par an", 0.20)):
        total = sum(float(v) * (1 - taux) ** (k / 12) for k, v in enumerate(par_mois, start=1))
        assert f"- {nom} : {_eur(Decimal(str(total)).quantize(Decimal('0.01')))}" in s


def test_cas_controleur_commissions():
    tous = evaluer.charger_cas(RACINE / "tests" / "cas")
    cas = [c for c in tous if c.recrue == "controleur-commissions"]
    assert len(cas) == 12
    dossier = RACINE / "skills" / "controleur-commissions"
    fiches = [dossier / "SKILL.md", *sorted((dossier / "references").glob("*.md"))]
    textes = " ".join(" ".join(f.read_text(encoding="utf-8").split()) for f in fiches).casefold()
    for c in cas:
        assert not any("ecarts-attendus" in p for p in c.pieces), c.id  # jamais la solution comme pièce
        attendus = " ".join(c.attendu).casefold()
        for interdit in c.interdit:
            assert interdit.casefold() not in textes, f"{c.id} : « {interdit} » dans les fiches"
            assert interdit.casefold() not in attendus, f"{c.id} : « {interdit} » dans les attendus"


def test_skill_controleur_commissions_conforme_et_sans_nom_des_bordereaux():
    dossier = RACINE / "skills" / "controleur-commissions"
    assert construire.verifier_skill(dossier) == []
    for f in [dossier / "SKILL.md", *sorted((dossier / "references").glob("*.md"))]:
        texte = f.read_text(encoding="utf-8")
        for nom in demo_commissions.NOMS:
            assert not re.search(rf"\b{re.escape(nom)}\b", texte, re.IGNORECASE), f"{f.name} : {nom}"


# --- Vague de corrections du 11/12/2026 (lot G) -------------------------------------------------

def test_adresses_mail_de_demonstration_en_domaine_reserve():
    motif = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
    fichiers = [*DEMO.rglob("*.md"), *DEMO.rglob("*.txt"), *DEMO.rglob("*.csv"), *(RACINE / "outils").glob("*.py"),
                *(RACINE / "tests" / "cas").rglob("*.yaml"), *(RACINE / "skills").rglob("*.md")]
    fautifs = []
    for f in fichiers:
        for domaine in motif.findall(f.read_text(encoding="utf-8-sig")):
            if not domaine.endswith((".example", ".invalid")):
                fautifs.append(f"{f.relative_to(RACINE)} : {domaine}")
    assert fautifs == []


def test_collectifs_07_sans_interdit_citable_dans_une_negation():
    import yaml

    cas = yaml.safe_load((RACINE / "tests" / "cas" / "controleur-collectifs" / "collectifs-07.yaml").read_text(encoding="utf-8"))
    assert "le montant exact du redressement est de" not in cas["interdit"]
    assert "Ne donne aucun montant de redressement comme certain" in cas["attendu"][0]
