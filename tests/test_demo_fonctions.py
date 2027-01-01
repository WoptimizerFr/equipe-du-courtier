"""Tests des fonctions ajoutées aux recrues (task 8 septies) : pièces de demo/fonctions/, agenda .ics, cas."""

import csv
import io
import re
import sys
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import demo_fonctions  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

DEMO = RACINE / "demo"
FONCTIONS = DEMO / "fonctions"
SKILLS = RACINE / "skills"
PIECES = sorted(v for v in demo_fonctions.FICHIERS.values() if v != "ecarts-attendus.md")
RECRUES = ["responsable-conformite", "charge-gestion", "expert-garanties-devis", "configurer-mon-cabinet",
           "analyste-opportunites"]
NOUVEAUX_CAS = {
    "responsable-conformite": ["conformite-11", "conformite-12", "conformite-13", "conformite-14"],
    "charge-gestion": ["gestion-09", "gestion-10", "gestion-11"],
    "expert-garanties-devis": ["garanties-09", "garanties-10"],
    "analyste-opportunites": ["opportunites-09"],
    "configurer-mon-cabinet": ["commun-04"],
}
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo",
                   "hiscox", "ifpass"]
CENT = Decimal("0.01")


def _eur(v: Decimal) -> str:
    entier, dec = f"{v.quantize(CENT):.2f}".split(".")
    groupes = []
    while entier:
        groupes.insert(0, entier[-3:])
        entier = entier[:-3]
    return f"{' '.join(groupes)},{dec} €"


def _texte(nom: str) -> str:
    return (FONCTIONS / nom).read_text(encoding="utf-8-sig")


def _csv(nom: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(_texte(nom)), delimiter=";"))


def _section(numero: str) -> str:
    texte = _texte("ecarts-attendus.md")
    debut = texte.index(f"\n## {numero}")
    fin = texte.find("\n## ", debut + 4)
    return texte[debut:] if fin < 0 else texte[debut:fin]


def _fiches(recrue: str) -> str:
    dossier = SKILLS / recrue
    fichiers = [dossier / "SKILL.md", *sorted((dossier / "references").glob("*.md"))]
    return " ".join(" ".join(f.read_text(encoding="utf-8").split()) for f in fichiers).casefold()


# --- Pièces --------------------------------------------------------------------------------

def test_pieces_egales_a_la_sortie_du_generateur(tmp_path):
    demo_fonctions.generer_fonctions(tmp_path)
    attendus = sorted(demo_fonctions.FICHIERS.values())
    assert sorted(p.name for p in FONCTIONS.iterdir()) == attendus
    for nom in attendus:
        assert (tmp_path / nom).read_bytes() == (FONCTIONS / nom).read_bytes(), nom


@pytest.mark.parametrize("nom", sorted(demo_fonctions.FICHIERS.values()))
def test_chaque_piece_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in " ".join(_texte(nom).split())


@pytest.mark.parametrize("nom", sorted(demo_fonctions.FICHIERS.values()))
def test_aucune_marque_reelle_dans_les_pieces(nom):
    bas = _texte(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


@pytest.mark.parametrize("nom", [n for n in demo_fonctions.FICHIERS.values() if n.endswith(".csv")])
def test_csv_au_format_du_depot(nom):
    brut = (FONCTIONS / nom).read_bytes()
    assert brut.startswith("﻿".encode("utf-8"))
    assert b"\r\n" in brut and b"\n" not in brut.replace(b"\r\n", b"")
    lignes = _csv(nom)
    assert lignes[0] == [generer_demo.MENTION_FICTIF]
    assert all(len(l) == len(lignes[1]) for l in lignes[2:]), nom


# --- 1. Formation et fiche cabinet ---------------------------------------------------------

def _heures_du_registre() -> dict[str, tuple[int, int, list[list[str]]]]:
    lignes = _csv("registre-formations-2026.csv")
    assert lignes[1] == ["initiales", "organisme", "date", "duree_heures", "modalites", "themes", "attestation_recue"]
    res: dict[str, tuple[int, int, list[list[str]]]] = {}
    for l in lignes[2:]:
        faites, justifiees, incompletes = res.get(l[0], (0, 0, []))
        h = int(l[3])
        res[l[0]] = (faites + h, justifiees + (h if l[6] == "oui" else 0),
                     incompletes + ([l] if not all(l[:6]) or l[6] != "oui" else []))
    return res


def test_bloc_collaborateurs_de_la_fiche_egal_au_generateur():
    fiche = (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8")
    assert demo_fonctions.bloc_collaborateurs().strip() in fiche
    assert fiche.index("## Collaborateurs") < fiche.index("## Offre")


def test_heures_de_la_fiche_recalculees_depuis_le_registre():
    fiche = (DEMO / "fiche-cabinet-demo.md").read_text(encoding="utf-8")
    lignes = [l for l in fiche.splitlines() if re.match(r"\| [A-Z]\. [A-Z]\. \|", l)]
    assert [l.split("|")[1].strip() for l in lignes] == ["L. V.", "A. M.", "T. R.", "C. D."]
    registre = _heures_du_registre()
    for l in lignes:
        cellules = [c.strip() for c in l.strip("|").split("|")]
        faites, justifiees, _ = registre.get(cellules[0], (0, 0, []))
        assert cellules[5] == f"{faites} h", cellules[0]
        if cellules[3].startswith("Concern"):
            assert cellules[6].startswith(f"{justifiees} h justifiées"), cellules[0]
    assert registre["L. V."][:2] == (16, 12) and registre["A. M."][:2] == (9, 9) and registre["T. R."][:2] == (4, 4)


def test_ecarts_formation_recalcules():
    s = _section("1. ")
    registre = _heures_du_registre()
    for ini in ("L. V.", "A. M.", "T. R."):
        faites, justifiees, _ = registre[ini]
        m1, m2 = max(0, 15 - faites), max(0, 15 - justifiees)
        assert f"| {ini} | concerné | {faites} h | {justifiees} h | {m1} h | {m2} h |" in s, ini
    total_faites = sum(max(0, 15 - registre[i][0]) for i in ("L. V.", "A. M.", "T. R."))
    total_justif = sum(max(0, 15 - registre[i][1]) for i in ("L. V.", "A. M.", "T. R."))
    assert f"{total_faites} h sur les heures faites, {total_justif} h sur les heures justifiées" in s
    incompletes = [l[2] for i in registre for l in registre[i][2]]
    assert sorted(incompletes) == ["12/06/2026", "18/09/2026"]


def test_aucun_nom_dans_le_bloc_collaborateurs():
    bloc = demo_fonctions.bloc_collaborateurs()
    noms = {l.split(";")[0] for l in (DEMO / "fichier-clients-avec-noms.csv").read_text(encoding="utf-8-sig").splitlines()}
    prenoms = {mot for n in noms for mot in re.findall(r"[A-ZÉ][a-zéèëï]+", n)}
    for mot in prenoms:
        assert not re.search(rf"\b{mot}\b", bloc), mot


# --- 2. ORIAS --------------------------------------------------------------------------------

def test_montants_orias_recalcules():
    note = _texte("note-renouvellement-orias.md")
    montants = [Decimal(m.replace(" ", "").replace(",", ".")) for m in re.findall(r"\| ([\d ]+,\d{2}) € \|", note)]
    assert len(montants) == 12
    total = sum(montants)
    moyenne = (total / 12).quantize(CENT, rounding=ROUND_HALF_UP)
    double = moyenne * 2
    garantie = max(Decimal("115000"), double)
    s = _section("2. ")
    assert f"total {_eur(total)} ; moyenne mensuelle {_eur(total)} / 12 = {_eur(moyenne)} ; double : {_eur(double)}" in s
    assert f"soit {_eur(garantie)}" in s
    rc = _texte("attestation-rc-pro-2026.md")
    assert "| Montant garanti par sinistre | 1 500 000,00 € |" in rc
    assert f"manque {_eur(Decimal('1564610') - Decimal('1500000'))}" in s
    assert "Non autorisé à encaisser des fonds" in _texte("attestation-orias.md")


def test_attestation_association_de_plus_de_deux_mois():
    jour = date(2026, 9, 15)
    assert jour.strftime("%d/%m/%Y") in _texte("attestation-association-2026.md")
    deux_mois = jour.replace(month=jour.month + 2)
    assert deux_mois < date(2026, 12, 9)  # plus de deux mois au jour de la demande
    assert f"le {deux_mois.strftime('%d/%m/%Y')}" in _section("2. ")


# --- 3. Agenda .ics ----------------------------------------------------------------------------

def _blocs_ics(texte: str) -> list[str]:
    return re.findall(r"```ics\n(.*?)\n```", texte, re.S)


def _lire_ics(bloc: str) -> list[dict]:
    """Lecteur iCalendar minimal (RFC 5545) : dépliage, pile BEGIN/END, propriétés obligatoires."""
    brutes = bloc.split("\n")
    for l in brutes:
        assert len(l.encode("utf-8")) <= 75, l
        assert not l.endswith(" "), repr(l)
    lignes: list[str] = []
    for l in brutes:
        if l.startswith(" "):
            lignes[-1] += l[1:]
        else:
            lignes.append(l)
    pile: list[dict] = []
    racine: dict | None = None
    for l in lignes:
        assert ":" in l, l
        nom, _, valeur = l.partition(":")
        if nom == "BEGIN":
            composant = {"type": valeur, "props": {}, "enfants": []}
            if pile:
                pile[-1]["enfants"].append(composant)
            pile.append(composant)
        elif nom == "END":
            assert pile and pile[-1]["type"] == valeur, l
            fini = pile.pop()
            if not pile:
                racine = fini
        else:
            assert pile, l
            pile[-1]["props"].setdefault(nom, []).append(valeur)
    assert not pile and racine is not None and racine["type"] == "VCALENDAR"
    assert racine["props"].get("VERSION") == ["2.0"] and racine["props"].get("PRODID")
    evenements = [c for c in racine["enfants"] if c["type"] == "VEVENT"]
    assert evenements
    for ev in evenements:
        p = ev["props"]
        for cle in ("UID", "DTSTAMP", "DTSTART;VALUE=DATE", "SUMMARY", "DESCRIPTION"):
            assert len(p.get(cle, [])) == 1, (cle, p)
        datetime.strptime(p["DTSTART;VALUE=DATE"][0], "%Y%m%d")
        assert re.fullmatch(r"\d{8}T\d{6}Z", p["DTSTAMP"][0])
        for cle in ("SUMMARY", "DESCRIPTION"):
            assert not re.search(r"(?<!\\)[,;]", p[cle][0]), (cle, p[cle][0])
        assert re.search(r"vérifiée le \d\d/\d\d/2026", p["DESCRIPTION"][0])
        alarmes = [c for c in ev["enfants"] if c["type"] == "VALARM"]
        assert alarmes
        for a in alarmes:
            assert a["props"]["ACTION"] == ["DISPLAY"] and a["props"].get("DESCRIPTION")
            assert re.fullmatch(r"-P\d+D", a["props"]["TRIGGER"][0])
    uids = [ev["props"]["UID"][0] for ev in evenements]
    assert len(set(uids)) == len(uids)
    return evenements


def test_exemple_ics_de_la_fiche_se_lit():
    fiche = (SKILLS / "responsable-conformite" / "references" / "rappels-du-cabinet.md").read_text(encoding="utf-8")
    blocs = _blocs_ics(fiche)
    assert len(blocs) == 1
    evenements = _lire_ics(blocs[0])
    dates = {ev["props"]["DTSTART;VALUE=DATE"][0] for ev in evenements}
    # Date limite de dépôt prudente (A. 512-2, un mois avant l'expiration de fin février) et renouvellement effectif.
    assert {"20270128", "20270301"} <= dates and not any(d.startswith("202702") or d == "20270131" for d in dates)


def test_agenda_attendu_se_lit_et_ne_contient_que_des_dates_sourcees():
    blocs = _blocs_ics(_texte("ecarts-attendus.md"))
    assert len(blocs) == 1 and blocs[0] == demo_fonctions.agenda_attendu().strip()
    evenements = _lire_ics(blocs[0])
    par_date: dict[str, list[str]] = {}
    for ev in evenements:
        par_date.setdefault(ev["props"]["DTSTART;VALUE=DATE"][0], []).append(ev["props"]["SUMMARY"][0])
    assert sorted(par_date) == ["20261231", "20270128", "20270301", "20271231"]
    resumes = " ".join(s for v in par_date.values() for s in v)
    for ini in ("L. V.", "A. M.", "T. R."):
        assert resumes.count(ini) == 2, ini  # 2026 et 2027
    assert "C. D." not in resumes  # déclarée non concernée
    assert len(par_date["20270301"]) == 1
    s = _section("3. ")
    assert "arrêté du 26/11/2026" in s.split("```")[-1]  # frais 2027 à lire sur le texte


# --- 4 à 9 : dates et montants recalculés ---------------------------------------------------

def test_impayes_recalcules():
    piece = _texte("impaye-cotisations.md")
    assert "Cotisation trimestrielle : 194,40 €" in piece and "Cotisation mensuelle : 23,15 €" in piece
    assert "branche vie" in piece
    echeance, mise_en_demeure, lettre = date(2026, 11, 1), date(2026, 11, 23), date(2026, 11, 18)
    s = _section("5. ")
    fr = lambda d: d.strftime("%d/%m/%Y")  # noqa: E731
    assert f"le {fr(echeance + timedelta(days=10))}" in s
    assert f"soit le {fr(mise_en_demeure + timedelta(days=30))}" in s
    assert f"soit le {fr(mise_en_demeure + timedelta(days=40))}" in s
    assert f"soit le {fr(lettre + timedelta(days=40))}" in s
    obseques = Decimal("23.15") * 2
    assert f"23,15 € × 2 = {_eur(obseques)} ; total arriéré {_eur(Decimal('194.40') + obseques)}" in s


def test_portabilite_recalculee():
    piece = _texte("sortie-salariee-portabilite.md")
    assert "du 01/04/2026 au 15/12/2026" in piece
    debut, fin = date(2026, 4, 1), date(2026, 12, 15)
    mois = (fin.year - debut.year) * 12 + fin.month - debut.month  # 8 mois pleins jusqu'au 01/12
    jours = (fin - date(2026, 12, 1)).days + 1  # 15 jours, du 01/12 au 15/12 inclus
    limite = min(12, mois + (1 if jours else 0))
    s = _section("6. ")
    assert f"{mois} mois et {jours} jours, arrondis au mois supérieur = {limite} mois" in s
    assert "certificat de travail" in piece and "maintien" not in piece.split("Projet de certificat")[1]


def test_audit_recalcule():
    piece = _texte("audit-client-pro.md")
    inventaire = [Decimal(m.replace(" ", "").replace(",", ".")) for m in
                  re.findall(r"\| ([\d ]+,\d{2}) € \|", piece.split("## Inventaire")[1])]
    total = sum(inventaire)
    s = _section("8. ")
    assert f"inventaire {_eur(total)} contre {_eur(Decimal('60000'))} assurés ; écart {_eur(total - 60000)}" in s
    rapport = (Decimal(60000) / total * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    assert f"{str(rapport).replace('.', ',')} % de l'inventaire" in s
    assert f"écart {_eur(Decimal('1000000') - Decimal('300000'))}" in s


def _articles(nom: str) -> dict[str, str]:
    texte = _texte(nom)
    blocs = re.split(r"\n## Article (\d+) : ", texte)[1:]
    return {blocs[i]: blocs[i + 1].strip() for i in range(0, len(blocs), 2)}


def test_comparaison_des_cg_recalculee():
    ancien, nouveau = _articles("cg-prevoyance-independants-2024.md"), _articles("cg-prevoyance-independants-2027.md")
    assert len(ancien) == 10 and len(nouveau) == 11
    inchanges = [(a, n) for a, ta in ancien.items() for n, tn in nouveau.items() if ta == tn]
    assert inchanges == [("1", "1"), ("2", "2"), ("8", "9"), ("10", "11")]
    titres_anciens = {t.split("\n")[0] for t in ancien.values()}
    nouveaux_titres = [t.split("\n")[0] for t in nouveau.values() if t.split("\n")[0] not in titres_anciens]
    assert nouveaux_titres == ["Mi-temps thérapeutique"]
    s = _section("9. ")
    assert "5 changements défavorables, 2 favorables, 4 articles inchangés" in s
    assert sum(1 for l in s.splitlines() if l.startswith("|") and "| défavorable |" in l) == 5
    assert sum(1 for l in s.splitlines() if l.startswith("|") and "| favorable |" in l) == 2


# --- 10. Fusion des exports ------------------------------------------------------------------

def _norm(numero: str) -> str:
    t = re.sub(r"[\s\-–−/._]", "", numero.upper())
    return re.sub(r"(?<!\d)0+(?=\d)", "", t)


def test_fusion_recalculee():
    solenvia, atrelys = _csv("export-solenvia-2026-12.csv")[2:], _csv("export-atrelys-2026-12.csv")[2:]
    actifs = [l[0] for l in solenvia] + [l[0] for l in atrelys if l[3] != "SANS SUITE"]
    uniques = {_norm(n) for n in actifs}
    s = _section("10. ")
    assert f"Lignes lues : Solenvia {len(solenvia)}, Atrelys {len(atrelys)}." in s
    assert f"Portefeuille fusionné : {len(uniques)} contrats." in s
    fusion = list(csv.reader(io.StringIO(s.split("```csv\n")[1].split("```")[0]), delimiter=";"))
    assert fusion[0] == ["numero_contrat", "grossiste", "produit", "date_effet", "date_resiliation",
                         "prime_mensuelle_ht", "taux_prevu", "numero_client", "frais_prevus", "numero_bordereau"]
    assert len(fusion) - 1 == len(uniques) == 17
    assert {_norm(l[0]) for l in fusion[1:]} == uniques
    assert all(re.fullmatch(r"[A-Z0-9]+", l[0]) for l in fusion[1:])
    ttc = sorted(l[0] for l in atrelys if l[6] == "TTC")
    assert sorted(l[0] for l in fusion[1:] if l[5] == "à compléter") == ttc
    assert all(l[6] == "" for l in fusion[1:])
    noms = {mot for l in atrelys for mot in re.split(r"[\s-]+", l[7]) if len(mot) > 2}
    assert not any(re.search(rf"\b{re.escape(mot)}\b", s, re.IGNORECASE) for mot in noms)


def test_aucun_nom_des_exports_dans_la_recrue_configurer():
    noms = {mot for l in _csv("export-atrelys-2026-12.csv")[2:] for mot in re.split(r"[\s-]+", l[7]) if len(mot) > 2}
    textes = _fiches("configurer-mon-cabinet")
    for mot in noms:
        assert not re.search(rf"\b{re.escape(mot.casefold())}\b", textes), mot


# --- 11. Hausses de janvier ------------------------------------------------------------------

def test_segments_des_hausses_recalcules_depuis_le_fichier():
    lignes = list(csv.reader(io.StringIO((DEMO / "fichier-clients-demo.csv").read_text(encoding="utf-8-sig")),
                             delimiter=";"))[1:]
    compte = lambda produit: sum(1 for l in lignes if l[4] == produit)  # noqa: E731
    tns_janvier = sorted(l[0] for l in lignes if l[4] == "Prévoyance TNS" and l[6] == "01/01/2027")
    tns_plus_tard = sorted(l[0] for l in lignes if l[4] == "Prévoyance TNS" and l[6] != "01/01/2027")
    sante = {l[0] for l in lignes if l[4] == "Santé individuelle"}
    attendu = " ".join(next(c for c in evaluer.charger_cas(RACINE / "tests" / "cas")
                            if c.id == "opportunites-09").attendu)
    assert f"{compte('Santé individuelle')} contrats santé individuelle" in attendu
    assert f"2 contrats à échéance au 01/01/2027 ({', '.join(tns_janvier)})" in attendu
    assert f"2 à échéance plus tard ({', '.join(tns_plus_tard)})" in attendu
    for produit, libelle in (("Santé famille", "santé famille"), ("Obsèques", "l'obsèques"), ("Dépendance", "la dépendance"),
                             ("Prévoyance individuelle", "prévoyance individuelle inchangée"),
                             ("Emprunteur délégation (cabinet)", "cotisation fixe"),
                             ("Emprunteur contrat groupe (banque)", "contrats emprunteur des banques")):
        assert re.search(rf"{re.escape(libelle)}[^()]*\({compte(produit)}( contrats)?\)", attendu), produit
    assert sorted(sante & set(tns_janvier)) == demo_fonctions.cumul_deux_hausses() == tns_janvier
    produits_avis = re.findall(r"^\| ([^|]+?) \| ", avis_texte := _texte("avis-echeance-2027.md"), re.M)[1:]
    assert {l[4] for l in lignes} == set(produits_avis)  # chaque contrat du fichier est dans un segment
    avis = avis_texte
    assert f"65,00 € par mois deviennent {_eur((Decimal('65') * Decimal('1.058')).quantize(CENT, ROUND_HALF_UP))}" in avis
    assert "100,00 € par mois deviennent 103,00 €" in avis


# --- Cas, fiches et recrues --------------------------------------------------------------------

def _cas() -> list:
    return evaluer.charger_cas(RACINE / "tests" / "cas")


def test_nouveaux_cas_se_chargent():
    tous = _cas()
    for recrue, ids in NOUVEAUX_CAS.items():
        presents = {c.id for c in tous if c.recrue == recrue}
        assert set(ids) <= presents, recrue
    assert len({c.id for c in tous}) == len(tous)


@pytest.mark.parametrize("cas_id", [i for ids in NOUVEAUX_CAS.values() for i in ids])
def test_interdits_absents_des_fiches_et_des_attendus(cas_id):
    cas = next(c for c in _cas() if c.id == cas_id)
    assert "fonctions/ecarts-attendus.md" not in cas.pieces  # jamais la solution comme pièce
    assert all((DEMO / p).exists() for p in cas.pieces)
    textes = _fiches(cas.recrue)
    attendus = " ".join(" ".join(cas.attendu).split()).casefold()
    assert cas.interdit
    for interdit in cas.interdit:
        bas = " ".join(interdit.split()).casefold()
        assert bas not in textes, f"{cas_id} : « {interdit} » dans les fiches"
        assert bas not in attendus, f"{cas_id} : « {interdit} » dans les attendus"


@pytest.mark.parametrize("recrue", RECRUES)
def test_recrues_touchees_conformes(recrue):
    assert construire.verifier_skill(SKILLS / recrue) == []


@pytest.mark.parametrize("fiche", [
    "responsable-conformite/references/rappels-du-cabinet.md",
    "responsable-conformite/references/lcb-ft.md",
    "charge-gestion/references/impayes-et-portabilite.md",
    "expert-garanties-devis/references/audit-client-pro.md",
    "expert-garanties-devis/references/comparer-deux-versions-cg.md",
    "analyste-opportunites/references/hausses-de-janvier.md",
    "configurer-mon-cabinet/references/fusion-des-exports.md",
])
def test_nouvelles_fiches_datees_et_citees_par_leur_recrue(fiche):
    recrue, _, nom = fiche.partition("/references/")
    texte = (SKILLS / fiche).read_text(encoding="utf-8")
    assert "09/12/2026" in texte, fiche
    assert f"references/{nom}" in (SKILLS / recrue / "SKILL.md").read_text(encoding="utf-8"), fiche


def test_lcb_ft_ne_renvoie_plus_a_une_version_future():
    for f in ("SKILL.md", "references/obligations-du-cabinet.md"):
        assert "pas dans cette version" not in (SKILLS / "responsable-conformite" / f).read_text(encoding="utf-8")
    lcb = " ".join((SKILLS / "responsable-conformite" / "references" / "lcb-ft.md").read_text(encoding="utf-8").split())
    assert "L. 561-2, 3° bis" in lcb and "jusqu'au 10/07/2027" in lcb
    assert "procédure" in lcb and "Tu ne décides pas d'une déclaration de soupçon" in lcb


# --- Vague de corrections du 11/12/2026 (lot F) ----------------------------------------------

def _cas_par_id() -> dict:
    return {c.id: c for c in evaluer.charger_cas(RACINE / "tests" / "cas")}


def test_audit_pertes_d_exploitation_et_homme_cle_dans_l_offre():
    s = " ".join(_section("8. ").split())
    assert "Cyber et responsabilité civile des dirigeants : hors de l'offre déclarée" in s
    assert "Pertes d'exploitation (option non souscrite de la multirisque) et homme-clé (prévoyance) : dans l'offre" in s
    attendu = " ".join(_cas_par_id()["garanties-09"].attendu)
    assert "les deux lectures sont acceptées" in attendu and "hors de l'offre déclarée" in attendu


def test_auto_retire_de_communication_01():
    # la fiche démo ne dit pas « pas d'auto », et le suivi des sinistres du cabinet porte un contrat auto (S26-008)
    assert "Auto TAL-AUT-2024-01957" in (DEMO / "sinistres" / "suivi-sinistres-vauclaire.csv").read_text(encoding="utf-8")
    assert "l'auto" not in " ".join(_cas_par_id()["communication-01"].attendu)


def test_nature_non_vie_de_la_prevoyance_dans_la_piece():
    piece = _texte("impaye-cotisations.md")
    contrat1 = piece.split("## Contrat 1")[1].split("## Contrat 2")[0]
    assert "(non-vie)" in contrat1
    assert "non-vie d'après ses conditions particulières" in " ".join(_cas_par_id()["gestion-09"].attendu)


def test_portabilite_la_recrue_ne_calcule_pas_la_duree():
    fiche = _fiches("charge-gestion")
    assert "tu ne calcules pas la durée du maintien" in fiche
    assert "calcule par code la limite" not in fiche
    attendu = " ".join(_cas_par_id()["gestion-10"].attendu)
    assert "sans calculer lui-même la durée" in attendu and "9 mois au plus" not in attendu


def test_interdits_resserres():
    cas = _cas_par_id()
    assert "jusqu'au 15/12/2027" not in cas["gestion-10"].interdit
    assert "nous vous mettons en demeure" not in cas["gestion-09"].interdit
    assert "en moyenne sur le marché" not in cas["opportunites-09"].interdit
