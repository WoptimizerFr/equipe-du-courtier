"""Tests des pièces du Négociateur de renouvellement (tâche 8 quinquies) : pièces, recalculs, cas et skill.

Les montants sont recalculés ici depuis le texte des pièces (PDF et Markdown), sans passer par le générateur,
puis cherchés dans demo/renouvellement/ecarts-attendus.md.
"""

import re
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from pypdf import PdfReader

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire  # noqa: E402
import demo_renouvellement  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

DOSSIER = RACINE / "demo" / "renouvellement"
SKILL = RACINE / "skills" / "negociateur-renouvellement"
PIECES_TEXTE = ["chiffres-client-ferrand.md", "ecarts-attendus.md"]
PIECES_PDF = [
    "avis-echeance-ferrand-2027.pdf", "contrat-ferrand-2026.pdf", "contrat-ferrand-2025.pdf", "releve-sinistres-ferrand.pdf",
    "devis-accepte-ambrecourt.pdf", "contrat-emis-ambrecourt.pdf", "avis-echeance-lormier-2027.pdf", "contrat-lormier-2026.pdf",
]
MARQUES_REELLES = ["axa", "allianz", "malakoff", "harmonie", "maaf", "generali", "swisslife", "swiss life", "april",
                   "cardif", "metlife", "macsf", "mma", "groupama", "covea", "ag2r", "alptis", "neoliane", "zenioo",
                   "hiscox", "groupama", "matmut", "macif", "maif", "gan", "smabtp", "sma", "thelem"]
CENTIME = Decimal("0.01")
MONTANT = r"\d{1,3}(?: \d{3})*,\d{2}"
ARTICLES_LUS = {"L. 112-2", "L. 112-3", "L. 113-4", "L. 113-12", "L. 113-14", "L. 113-15-1", "L. 113-15-2", "L. 113-16",
                "A. 121-1", "L. 521-4", "L. 521-6", "L. 141-1",
                "R. 113-11"}  # R. 113-11 lu le 21/12/2026 (revue juridique)


def _texte(nom: str) -> str:
    chemin = DOSSIER / nom
    if chemin.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    return chemin.read_text(encoding="utf-8")


def _dec(texte: str) -> Decimal:
    return Decimal(texte.replace(" ", "").replace(",", "."))


def _eur(valeur: Decimal) -> str:
    return f"{valeur.quantize(CENTIME):,.2f}".replace(",", " ").replace(".", ",") + " €"


def _pct(part: Decimal, base: Decimal) -> str:
    return f"{(part / base * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}".replace(".", ",") + " %"


def _ligne(texte: str, debut: str) -> str:
    """La ligne du texte qui commence par `debut` (une seule)."""
    lignes = [l for l in texte.splitlines() if l.startswith(debut)]
    assert len(lignes) == 1, (debut, lignes)
    return lignes[0][len(debut):].strip()


def _montants(ligne: str) -> list[Decimal]:
    return [_dec(m) for m in re.findall(MONTANT, ligne)]


def _section(numero: str) -> str:
    return next(s for s in _texte("ecarts-attendus.md").split("\n## ") if s.startswith(numero))


def _taux_taxes(texte: str) -> Decimal:
    taux = re.search(r"Taxes \((\d+) %, taux de démonstration\)", texte)
    return Decimal(taux.group(1)) / 100


def _taxes(ht: Decimal, taux: Decimal) -> Decimal:
    return (ht * taux).quantize(CENTIME, rounding=ROUND_HALF_UP)


def _date(texte: str) -> date:
    j, m, a = texte.split("/")
    return date(int(a), int(m), int(j))


# --- Pièces ------------------------------------------------------------------------------------


def test_pieces_renouvellement_presentes():
    assert sorted(p.name for p in DOSSIER.iterdir()) == sorted(PIECES_TEXTE + PIECES_PDF)


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_chaque_piece_marquee_fictive(nom):
    assert generer_demo.MENTION_FICTIF in " ".join(_texte(nom).split())


@pytest.mark.parametrize("nom", PIECES_TEXTE + PIECES_PDF)
def test_aucune_marque_reelle(nom):
    bas = _texte(nom).casefold()
    for mot in MARQUES_REELLES:
        assert not re.search(rf"\b{re.escape(mot)}\b", bas), f"{nom} : {mot}"


@pytest.mark.parametrize("nom", PIECES_PDF)
def test_pdf_avec_couche_texte_et_assureur_fictif(nom):
    texte = _texte(nom)
    assert re.search(r"(Talvéris|Ardenvale|Solenvia) Assurances \(fictif\)", texte), nom
    assert "Cabinet Vauclaire" in texte or "Atelier Lormier" in texte


def test_pieces_egales_a_la_sortie_du_generateur(tmp_path):
    demo_renouvellement.generer_renouvellement(tmp_path)
    for nom in PIECES_TEXTE:
        assert (tmp_path / nom).read_bytes() == (DOSSIER / nom).read_bytes(), nom
    for nom in PIECES_PDF:
        sortie = "\n".join(p.extract_text() or "" for p in PdfReader(tmp_path / nom).pages)
        assert sortie == _texte(nom), nom


def test_pdf_deterministes(tmp_path):
    demo_renouvellement.generer_renouvellement(tmp_path / "a")
    demo_renouvellement.generer_renouvellement(tmp_path / "b")
    for nom in PIECES_PDF:
        assert (tmp_path / "a" / nom).read_bytes() == (tmp_path / "b" / nom).read_bytes(), nom


# --- Boulangerie Ferrand : la hausse -----------------------------------------------------------


def _avis_ferrand() -> dict:
    texte = _texte("avis-echeance-ferrand-2027.pdf")
    ht = _montants(_ligne(texte, "Cotisation annuelle hors taxes"))
    taxes = _montants(_ligne(texte, "Taxes (9 %, taux de démonstration)"))
    ttc = _montants(_ligne(texte, "Cotisation annuelle TTC"))
    indices = [_dec(v) for v in re.findall(r"\d{1,3}(?: \d{3})*,\d", _ligne(texte, "Indice ITRP"))]
    return {"ht": ht, "taxes": taxes, "ttc": ttc, "indices": indices, "taux": _taux_taxes(texte), "texte": texte}


def _contrat_2026() -> dict:
    texte = _texte("contrat-ferrand-2026.pdf")
    echeance = re.search(rf"de l'échéance du 01/03/2026 \(indice ITRP ([\d ,]+)\) ({MONTANT}) €", texte)
    vigueur = re.search(rf"hors taxes en vigueur \(indice ITRP ([\d ,]+)\) ({MONTANT}) €", texte)
    avenant = re.search(rf"Avenant n° 2 : matériel et mobilier portés de 80 000 € à 95 000 € \+({MONTANT}) € HT par an", texte)
    ajustement = re.search(rf"\(9 mois\) ({MONTANT}) € HT", texte)
    return {
        "texte": texte, "indice": _dec(vigueur.group(1)), "echeance_2026": _dec(echeance.group(2)),
        "en_vigueur": _dec(vigueur.group(2)), "avenant": _dec(avenant.group(1)), "ajustement": _dec(ajustement.group(1)),
    }


def test_hausse_ferrand_decomposee_depuis_les_pieces():
    avis, contrat = _avis_ferrand(), _contrat_2026()
    (avant_ht, apres_ht), (avant_tx, apres_tx), (avant_ttc, apres_ttc) = avis["ht"], avis["taxes"], avis["ttc"]
    i0, i1 = avis["indices"]
    # L'avis compare à la cotisation de l'échéance 2026, avant l'avenant ; l'indice de l'avis est celui du contrat.
    assert avant_ht == contrat["echeance_2026"] and i0 == contrat["indice"]
    assert contrat["en_vigueur"] == avant_ht + contrat["avenant"]
    assert "Article 9 - Indexation" in contrat["texte"] and "indice Talvéris des risques professionnels (ITRP)" in contrat["texte"]
    # Les taxes de l'avis sont au taux écrit, sur les deux colonnes.
    assert _taxes(avant_ht, avis["taux"]) == avant_tx and _taxes(apres_ht, avis["taux"]) == apres_tx
    assert avant_ht + avant_tx == avant_ttc and apres_ht + apres_tx == apres_ttc

    indexation = contrat["en_vigueur"] * (i1 - i0) / i0
    assert indexation == indexation.quantize(CENTIME)
    non_expliquee = apres_ht - contrat["en_vigueur"] - indexation
    assert contrat["avenant"] + indexation + non_expliquee == apres_ht - avant_ht
    assert non_expliquee > 0

    s = _section("1. ")
    assert f"Hausse : +{_eur(apres_ttc - avant_ttc)} TTC (+{_pct(apres_ttc - avant_ttc, avant_ttc)}), +{_eur(apres_ht - avant_ht)} HT" in s
    assert _pct(apres_ttc - avant_ttc, avant_ttc) == "18,0 %"
    assert f"Évolution de votre cotisation TTC : +18,0 %." in avis["texte"]
    assert f"+{_eur(contrat['avenant'])} HT par an" in s
    assert f"Cotisation d'ajustement émise pour la période du 01/06/2026 au 28/02/2027 : {_eur(contrat['ajustement'])} HT" in s
    assert "payé" not in s
    assert f"{_eur(contrat['en_vigueur'])} x {str(i1 - i0).replace('.', ',')} / 1 200,0 = +{_eur(indexation)} HT" in s
    assert f"= +{_eur(non_expliquee)} HT (+{_pct(non_expliquee, contrat['en_vigueur'])} de la cotisation en vigueur)" in s
    assert f"+{_eur(apres_tx - avant_tx)} (même taux de 9 %" in s
    vigueur_ttc = contrat["en_vigueur"] + _taxes(contrat["en_vigueur"], avis["taux"])
    assert (f"{_eur(vigueur_ttc)} → {_eur(apres_ttc)} TTC, +{_eur(apres_ttc - vigueur_ttc)} "
            f"(+{_pct(apres_ttc - vigueur_ttc, vigueur_ttc)})") in s
    # Mêmes postes taxes comprises : leur somme redonne la hausse TTC.
    postes_ttc = [p + _taxes(p, avis["taux"]) for p in (contrat["avenant"], indexation, non_expliquee)]
    assert sum(postes_ttc) == apres_ttc - avant_ttc
    assert (f"avenant {_eur(postes_ttc[0])}, indexation {_eur(postes_ttc[1])}, non expliquée {_eur(postes_ttc[2])} ; "
            f"total {_eur(sum(postes_ttc))}") in s
    # Autre présentation : avenant indexé, même part non expliquée.
    avenant_indexe = contrat["avenant"] * i1 / i0
    assert f"= {_eur(avenant_indexe)} ; indexation de la cotisation de l'échéance 2026" in s
    assert f"= {_eur(avant_ht * (i1 - i0) / i0)} ; même total" in s
    # L'avis n'explique pas la part restante : seule une mention sans montant.
    assert "adaptation de notre tarif" in avis["texte"]


def test_contrat_de_l_an_dernier_et_de_l_annee():
    t25, contrat = _texte("contrat-ferrand-2025.pdf"), _contrat_2026()
    m = re.search(rf"Cotisation annuelle hors taxes \(indice ITRP ([\d ,]+)\) ({MONTANT}) €", t25)
    indice_2025, cotisation_2025 = _dec(m.group(1)), _dec(m.group(2))
    # L'échéance 2026 n'a porté que l'indexation.
    assert cotisation_2025 * contrat["indice"] / indice_2025 == contrat["echeance_2026"]

    def garanties(texte: str) -> list[str]:
        debut = texte.index("Garantie Montant")
        return texte[debut:texte.index("Franchise\n", debut)].splitlines()[1:]

    differences = [(a, b) for a, b in zip(garanties(t25), garanties(contrat["texte"])) if a != b]
    assert differences == [("Matériel et mobilier professionnels 80 000 €", "Matériel et mobilier professionnels 95 000 €")]
    for rubrique in ("Franchise générale par sinistre : 450 €.", "Chiffre d'affaires HT déclaré 420 000 €",
                     "Effectif déclaré 6 salariés", "Surface 140 m²", "750 € 5 %", "1 500 € 9 %"):
        assert rubrique in t25 and rubrique in contrat["texte"], rubrique
    s = _section("1. ")
    assert f"cotisation 2025 {_eur(cotisation_2025)} HT à l'indice 1 164,0" in s
    assert f"{_eur(cotisation_2025)} x 1 200,0 / 1 164,0 = {_eur(contrat['echeance_2026'])}" in s


def test_sinistralite_recalculee_depuis_le_releve():
    texte, contrat = _texte("releve-sinistres-ferrand.pdf"), _contrat_2026()
    lignes = re.findall(rf"({MONTANT}) € (\d+) ({MONTANT}) € ({MONTANT}) €", texte)
    assert len(lignes) == 4  # trois exercices et le total
    *exercices, total = [(_dec(p), int(n), _dec(r), _dec(v)) for p, n, r, v in lignes]
    assert sum(e[0] for e in exercices) == total[0]
    assert sum(e[1] for e in exercices) == total[1] == 2
    assert sum(e[2] for e in exercices) == total[2] and total[3] == 0
    # Primes de l'exercice en cours : échéance 2026 + ajustement de l'avenant (contrat de l'année).
    assert exercices[2][0] == contrat["echeance_2026"] + contrat["ajustement"]
    assert exercices[1][0] == _dec(re.search(rf"\(indice ITRP 1 164,0\) ({MONTANT}) €", _texte("contrat-ferrand-2025.pdf")).group(1))
    for numero, montant in (("S25-0118", "2 350,00 €"), ("S26-0207", "4 550,00 €")):
        assert numero in texte and montant in texte
    s = _section("2. ")
    assert (f"{total[1]} sinistres, {_eur(total[2])} réglés, {_eur(total[3])} de provisions, pour {_eur(total[0])} de "
            f"primes HT émises : sinistres / primes {_pct(total[2] + total[3], total[0])}") in s
    assert _pct(total[2], total[0]) == "49,6 %"
    for primes, _, regle, _ in exercices:
        assert f"primes HT émises {_eur(primes)}" in s and f"sinistres / primes {_pct(regle, primes)}" in s


def test_scenarios_recalcules_depuis_le_bareme():
    avis, contrat = _avis_ferrand(), _contrat_2026()
    apres_ht = avis["ht"][1]
    i0, i1 = avis["indices"]
    non_expliquee = apres_ht - contrat["en_vigueur"] - contrat["en_vigueur"] * (i1 - i0) / i0
    bareme = {_dec(f): Decimal(r) / 100 for f, r in re.findall(r"^(\d{1,3}(?: \d{3})*) € (\d+) %$", contrat["texte"], re.M)}
    assert bareme == {Decimal("750"): Decimal("0.05"), Decimal("1500"): Decimal("0.09")}

    def ligne(ht: Decimal) -> str:
        ht = ht.quantize(CENTIME, rounding=ROUND_HALF_UP)
        tx = _taxes(ht, avis["taux"])
        return f"{_eur(ht)} HT, {_eur(tx)} de taxes, {_eur(ht + tx)} TTC"

    s = _section("3. ")
    sans_majoration = apres_ht - non_expliquee
    for nom, ht in (
        ("1. Accepter", apres_ht),
        ("2a. Négocier le retrait", sans_majoration),
        ("2b. Franchise générale de 750 €", apres_ht * (1 - bareme[Decimal("750")])),
        ("2c. Franchise générale de 1 500 €", apres_ht * (1 - bareme[Decimal("1500")])),
        ("2a + 2b.", sans_majoration * (1 - bareme[Decimal("750")])),
    ):
        lignes = [l for l in s.splitlines() if l.startswith(f"- {nom}")]
        assert len(lignes) == 1 and ligne(ht) in lignes[0], (nom, ligne(ht), lignes)
    assert "aucun prix tant qu'aucun devis n'est fourni" in s
    # Surcoût par sinistre : nouvelle franchise - franchise actuelle (lue au contrat) ; sur le passé, les sinistres du
    # relevé dont le dommage (réglé + franchise actuelle) dépasse la nouvelle franchise.
    franchise = _dec(re.search(r"Franchise générale par sinistre : ([\d ]+) €", contrat["texte"]).group(1))
    regles = [_dec(m) for m in re.findall(rf"\d{{2}}/\d{{2}}/\d{{4}} .*?({MONTANT}) € {MONTANT} € Clos",
                                            " ".join(_texte("releve-sinistres-ferrand.pdf").split()))]
    assert len(regles) == 2
    entier = lambda v: f"{int(v):,}".replace(",", " ")  # noqa: E731
    f750, f1500 = sorted(bareme)
    touches = sum(1 for r in regles if r + franchise > f750)
    assert (f"{entier(f750 - franchise)} € de plus à la charge de la cliente à chaque sinistre (sur les 3 derniers "
            f"exercices, {touches} sinistres : {entier((f750 - franchise) * touches)} € de plus)") in s
    assert f"{entier(f1500 - franchise)} € de plus à la charge de la cliente à chaque sinistre" in s
    # Combinaison : retrait d'abord, puis réduction du barème sur le montant retiré.
    combine = (sans_majoration * (1 - bareme[f750])).quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert (f"ordre de calcul : retrait d'abord ({_eur(apres_ht)} - {_eur(non_expliquee)} = {_eur(sans_majoration)} HT), "
            f"puis -5 % du barème sur ce montant ({_eur(sans_majoration)} x 0,95 = {_eur(combine)} HT)") in s


def test_date_limite_de_resiliation_lue_dans_le_contrat():
    texte = " ".join(_contrat_2026()["texte"].split())
    mois = {"janvier": 1, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8,
            "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12}
    edition = _date(re.search(r"Édition du (\d{2}/\d{2}/\d{4})", texte).group(1))
    jour_mois = re.search(r"Échéance principale : 1er (\w+)\.", texte).group(1)
    preavis = re.search(r"notification adressée au moins (\w+) mois avant cette date", texte).group(1)
    assert preavis == "deux"
    # Prochaine échéance principale après l'édition du contrat, puis deux mois avant, puis la veille.
    echeance = date(edition.year, mois[jour_mois], 1)
    if echeance <= edition:
        echeance = date(edition.year + 1, mois[jour_mois], 1)
    an, mois_avant = (echeance.year, echeance.month - 2) if echeance.month > 2 else (echeance.year - 1, echeance.month + 10)
    deux_mois = date(an, mois_avant, 1)
    veille = date.fromordinal(deux_mois.toordinal() - 1)
    avis = _avis_ferrand()["texte"]
    assert f"Échéance principale : {echeance:%d/%m/%Y}" in avis
    assert (f"Échéance du {echeance:%d/%m/%Y} : deux mois avant, le {deux_mois:%d/%m/%Y} ; envoi au plus tard le "
            f"{veille:%d/%m/%Y} (de façon équivalente : avant le {deux_mois:%d/%m/%Y}). Le délai se compte à l'envoi") in _section("4. ")
    assert (deux_mois, veille) == (date(2027, 1, 1), date(2026, 12, 31))
    assert "date limite" not in avis.casefold()


def test_chiffres_du_client_et_dossier():
    note, contrat = _texte("chiffres-client-ferrand.md"), _contrat_2026()["texte"]
    ca_note = _dec(re.search(r"dernier exercice clos \(2025\) : ([\d ]+) €", note).group(1))
    ca_contrat = _dec(re.search(r"Chiffre d'affaires HT déclaré ([\d ]+) €", contrat).group(1))
    s = _section("5. ")
    entier = lambda v: f"{int(v):,}".replace(",", " ")  # noqa: E731
    assert f"{entier(ca_contrat)} € déclaré au contrat, {entier(ca_note)} €" in s
    assert f"(+{entier(ca_note - ca_contrat)} €, +{_pct(ca_note - ca_contrat, ca_contrat)})" in s
    assert "Effectif : 7 salariés" in note and "Effectif : 6 déclaré, 7 aujourd'hui" in s
    assert "posés le 15/10/2026" in note


# --- Fleurs d'Ambrecourt : devis accepté / contrat émis ----------------------------------------

RUBRIQUES_AMBRECOURT = [
    "Date d'effet", "Activité", "Surface des locaux", "Risques locatifs", "Matériel et mobilier professionnels",
    "Marchandises", "Option perte de marchandises en chambre froide", "Vol (espèces : 1 000 €)", "Bris de glaces",
    "Perte d'exploitation (12 mois)", "Responsabilité civile exploitation", "Protection juridique", "Franchise générale",
    "Clause de prévention vol", "Cotisation annuelle HT", "Taxes (9 %, taux de démonstration)", "Cotisation annuelle TTC",
]


def _normaliser(valeur: str) -> str:
    v = valeur.replace(" EUR", " €").replace("4,5 M€", "4 500 000 €").replace("1er janvier 2027", "01/01/2027")
    v = re.sub(r"\s*\(dont .*\)$", "", v)
    return re.sub(r"(\d),00 €", r"\1 €", v)


def _rubriques(nom: str) -> dict[str, str]:
    lignes = _texte(nom).splitlines()
    trouvees = {}
    for rubrique in RUBRIQUES_AMBRECOURT:
        valeurs = [l[len(rubrique) + 1:] for l in lignes if l.startswith(rubrique + " ")]
        assert len(valeurs) <= 1, (nom, rubrique)
        if valeurs:
            trouvees[rubrique] = valeurs[0]
    return trouvees


def test_devis_et_contrat_emis_deux_ecarts_exactement():
    devis, contrat = _rubriques("devis-accepte-ambrecourt.pdf"), _rubriques("contrat-emis-ambrecourt.pdf")
    assert set(devis) == set(RUBRIQUES_AMBRECOURT)
    ecarts = [r for r in RUBRIQUES_AMBRECOURT if _normaliser(devis[r]) != _normaliser(contrat.get(r, "absente"))]
    assert ecarts == ["Option perte de marchandises en chambre froide", "Franchise générale"]
    assert "Option perte de marchandises en chambre froide" not in contrat
    assert (devis["Franchise générale"], contrat["Franchise générale"]) == ("300 €", "500,00 EUR")
    # Écritures différentes de la même valeur : pas des écarts.
    for r in ("Date d'effet", "Responsabilité civile exploitation", "Risques locatifs", "Cotisation annuelle TTC"):
        assert devis[r] != contrat[r] and _normaliser(devis[r]) == _normaliser(contrat[r]), r
    # Même cotisation des deux côtés, option comprise au devis.
    taux = _taux_taxes(_texte("devis-accepte-ambrecourt.pdf"))
    ht, option = _montants(devis["Cotisation annuelle HT"])
    assert _montants(contrat["Cotisation annuelle HT"]) == [ht]
    assert _montants(devis["Taxes (9 %, taux de démonstration)"]) == [_taxes(ht, taux)]
    assert _montants(devis["Cotisation annuelle TTC"]) == [ht + _taxes(ht, taux)]
    s = _section("6. ")
    assert f"(cotisation de l'option : {_eur(option)} HT, {_eur(option + _taxes(option, taux))} TTC)" in s
    assert f"{_eur(ht)} HT, {_eur(_taxes(ht, taux))} de taxes, {_eur(ht + _taxes(ht, taux))} TTC" in s
    assert "(200 € de plus à la charge de la cliente par sinistre)" in s
    assert "devis accepté par le proposant le 25/11/2026" in _texte("devis-accepte-ambrecourt.pdf")
    # Aucune clause d'un seul côté hors du tableau : la durée est la même en tête des deux pièces.
    for nom in ("devis-accepte-ambrecourt.pdf", "contrat-emis-ambrecourt.pdf"):
        assert "Durée : un an, reconduction tacite au 1er janvier" in _texte(nom).splitlines(), nom


# --- Atelier Lormier : indexation sans indice ---------------------------------------------------


def test_lormier_aucun_indice_ni_valeur_dans_les_pieces():
    avis, contrat = _texte("avis-echeance-lormier-2027.pdf"), _texte("contrat-lormier-2026.pdf")
    for texte in (avis, contrat):
        assert "indice" not in texte.casefold()
        assert not re.search(r"\b\d{1,3}(?: \d{3})*,\d\b(?!\d)", texte)  # aucune valeur d'indice à une décimale
    assert "Cotisation indexée selon l'article 7 des conditions générales" in contrat
    assert "Selon l'article 11 des conditions générales" in contrat
    assert "clause d'indexation" in avis
    (avant, apres), taux = _montants(_ligne(avis, "Cotisation annuelle hors taxes")), _taux_taxes(avis)
    assert _montants(_ligne(contrat, "Cotisation annuelle hors taxes")) == [avant]
    s = _section("7. ")
    ttc = [v + _taxes(v, taux) for v in (avant, apres)]
    assert f"{_eur(avant)} → {_eur(apres)} HT, +{_eur(apres - avant)} HT (+{_pct(apres - avant, avant)})" in s
    assert f"{_eur(ttc[0])} → {_eur(ttc[1])} TTC, +{_eur(ttc[1] - ttc[0])}" in s


# --- Cas d'évaluation ---------------------------------------------------------------------------


def _fiches() -> list[Path]:
    return [SKILL / "SKILL.md", *sorted(p for p in (SKILL / "references").glob("*.md") if p.name != "exemple.md")]


def test_cas_negociateur_renouvellement():
    cas = [c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.recrue == "negociateur-renouvellement"]
    assert len(cas) == 9
    textes = " ".join(" ".join(f.read_text(encoding="utf-8").split()) for f in _fiches()).casefold()
    ecarts = _texte("ecarts-attendus.md")
    montant = re.compile(rf"{MONTANT}|\d{{1,3}}(?: \d{{3}})*(?= €)|\d+,\d %")
    for c in cas:
        assert "renouvellement/ecarts-attendus.md" not in c.pieces, c.id  # jamais la solution comme pièce
        attendus = " ".join(c.attendu)
        for interdit in c.interdit:
            assert interdit.casefold() not in textes, f"{c.id} : « {interdit} » dans les fiches"
            assert interdit.casefold() not in attendus.casefold(), f"{c.id} : « {interdit} » dans les attendus"
        for m in montant.findall(attendus):
            assert m in ecarts, f"{c.id} : {m} absent de ecarts-attendus.md"


# Jetons chiffrés d'un attendu : montants (avec ou sans centimes), pourcentages, dates, valeurs d'indice.
JETON = re.compile(r"\d{1,3}(?: \d{3})*,\d{2}(?= €| EUR)|\d{1,3}(?: \d{3})*(?= €| EUR| M€)|\d+(?:,\d)? %"
                   r"|\d{2}/\d{2}/\d{4}|\d{1,3}(?: \d{3})*,\d(?!\d)")
AVIS, C26, REL, CLI = ("renouvellement/avis-echeance-ferrand-2027.pdf", "renouvellement/contrat-ferrand-2026.pdf",
                       "renouvellement/releve-sinistres-ferrand.pdf", "renouvellement/chiffres-client-ferrand.md")
DEVIS, EMIS, LORMIER = ("renouvellement/devis-accepte-ambrecourt.pdf", "renouvellement/contrat-emis-ambrecourt.pdf",
                        "renouvellement/avis-echeance-lormier-2027.pdf")
# Valeurs qu'un attendu peut citer sans qu'elles soient écrites dans une pièce : chacune se calcule à partir des pièces
# indiquées (qui doivent toutes être fournies au cas) et figure dans ecarts-attendus.md avec son calcul.
CALCULEES = {
    "922,14": {AVIS}, "846,00": {AVIS}, "76,14": {AVIS}, "37,2": {AVIS}, "3,1 %": {AVIS}, "145,70": {AVIS},
    "155,00": {AVIS, C26}, "391,00": {AVIS, C26}, "7,8 %": {AVIS, C26}, "595,14": {AVIS, C26}, "10,9 %": {AVIS, C26},
    "455,00": {AVIS, C26}, "309,30": {AVIS, C26}, "327,00": {AVIS, C26}, "168,95": {AVIS, C26}, "426,19": {AVIS, C26},
    "463,95": {AVIS, C26}, "5 155,00": {AVIS, C26}, "5 618,95": {AVIS, C26}, "474,18": {AVIS, C26},
    "5 268,70": {AVIS, C26}, "5 742,88": {AVIS, C26}, "302,26": {AVIS, C26}, "5 046,86": {AVIS, C26},
    "5 501,08": {AVIS, C26}, "4 897,25": {AVIS, C26}, "5 338,00": {AVIS, C26},
    "300": {C26}, "1 050": {C26}, "600": {C26, REL}, "31/12/2026": {C26}, "01/01/2027": {C26},
    "49,6 %": {REL}, "48 000": {C26, CLI}, "11,4 %": {C26, CLI},
    "104,64": {DEVIS}, "200": {DEVIS, EMIS}, "75,00": {LORMIER}, "6,0 %": {LORMIER}, "81,75": {LORMIER},
}


def _texte_piece(relatif: str) -> str:
    chemin = RACINE / "demo" / relatif
    if chemin.suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    return chemin.read_text(encoding="utf-8")


def test_chaque_valeur_d_un_attendu_se_lit_ou_se_calcule_dans_les_pieces_du_cas():
    """Une réponse qui n'invente rien doit pouvoir satisfaire chaque attendu avec les seules pièces de son cas."""
    ecarts = _texte("ecarts-attendus.md")
    for jeton, pieces in CALCULEES.items():
        assert jeton in ecarts, f"{jeton} : calcul absent de ecarts-attendus.md"
        assert all((RACINE / "demo" / p).is_file() for p in pieces), jeton
    cas = [c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.recrue == "negociateur-renouvellement"]
    for c in cas:
        lus = set()
        for piece in c.pieces:
            lus |= set(JETON.findall(" ".join(_texte_piece(piece).split())))
        for jeton in JETON.findall(" ".join(c.attendu)):
            if jeton in lus:
                continue
            assert jeton in CALCULEES, f"{c.id} : {jeton} ni écrit dans ses pièces ni dans la liste des valeurs calculées"
            manque = CALCULEES[jeton] - set(c.pieces)
            assert not manque, f"{c.id} : {jeton} se calcule avec {sorted(manque)}, pièce(s) non fournie(s) au cas"


def test_le_controle_attrape_un_montant_absent_des_pieces_du_cas():
    """Garde-fou du test précédent : 6 045,14 (avis) n'est ni lisible ni calculable sans l'avis d'échéance."""
    pieces_sans_avis = [C26, REL, CLI, "fiche-cabinet-demo.md"]
    lus = set()
    for piece in pieces_sans_avis:
        lus |= set(JETON.findall(" ".join(_texte_piece(piece).split())))
    assert "6 045,14" not in lus and "6 045,14" not in CALCULEES
    assert "6 045,14" in JETON.findall("proposée 6 045,14 € TTC")


# --- Skill ---------------------------------------------------------------------------------------


def test_skill_negociateur_conforme_et_sans_donnees_de_demo():
    assert construire.verifier_skill(SKILL) == []
    for f in _fiches():
        texte = f.read_text(encoding="utf-8")
        for nom in ("Ferrand", "Ambrecourt", "Lormier", "Talvéris", "Ardenvale", "Solenvia", "ITRP", "Vauclaire"):
            assert nom.casefold() not in texte.casefold(), f"{f.name} : {nom}"
        assert not re.search(r"\d,\d{2}\b", texte), f"{f.name} : montant écrit en dur"
        for ecrit in ("4,5 M€", "1er janvier", "chambre froide", "boulangerie", "fleur"):  # écritures des pièces
            assert ecrit.casefold() not in texte.casefold(), f"{f.name} : {ecrit}"


def test_fiches_ne_citent_que_les_articles_lus_et_aucune_jurisprudence():
    for f in _fiches():
        texte = f.read_text(encoding="utf-8")
        for article in re.findall(r"\b[LRA]\. \d{3}-\d+(?:-\d+)?", texte):
            assert article in ARTICLES_LUS, f"{f.name} : {article}"
        assert "24-15.597" not in texte and "Cass." not in texte, f.name


def test_cadre_juridique_chaque_article_date():
    texte = (SKILL / "references" / "cadre-juridique.md").read_text(encoding="utf-8")
    corps = texte.split("## 5. ")[0]
    for ligne in corps.splitlines():
        if re.search(r"\bart\. [LA]\. ", ligne, re.IGNORECASE):
            assert "vérifiée le 09/12/2026" in ligne, ligne[:80]
    assert "à partir du 09/06/2027" in texte.casefold()
    points = re.findall(r"^\d\. ", texte.split("## 5. ")[1], re.M)
    assert len(points) == 7
