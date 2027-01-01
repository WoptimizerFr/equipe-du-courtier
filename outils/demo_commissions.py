#!/usr/bin/env python3
"""Pièces fictives du Contrôleur des commissions : portefeuille, grille, bordereaux, écarts attendus.

Cabinet Vauclaire Courtage (fictif). Le grossiste Atrelys Courtage et les assureurs Solenvia,
Ardenvale et Talvéris sont fictifs (déclarés dans demo/fiche-cabinet-demo.md). Les bordereaux
calquent la structure de formats réels (colonnes, ordre, numéros, sous-totaux, totaux, mise en
page) relevés hors du dépôt ; aucune ligne, aucun montant, aucun nom réel n'y est repris.

Chaque écart est placé à dessein dans les données ci-dessous (champ « traitement ») et son
montant est calculé ici, puis écrit dans demo/commissions/ecarts-attendus.md. Tous les montants
sont des Decimal exacts au centime : aucun arrondi n'intervient dans les écarts. Le script est
déterministe : le relancer redonne les mêmes fichiers.

Appelé par outils/generer_demo.py (fonction generer_commissions).
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import generer_demo as gd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "commissions"
# Le modèle de portefeuille appartient à la recrue Contrôleur des commissions.
MODELE_PORTEFEUILLE = RACINE / "skills" / "controleur-commissions" / "assets" / "modele-portefeuille.csv"

MENTION_FICTIF = gd.MENTION_FICTIF
CABINET = "Cabinet Vauclaire Courtage (fictif)"

PERIODE = (2026, 11)  # mois des bordereaux : commissions de novembre 2026
DEBUT_PREVISION = (2026, 12)  # demande du 09/12/2026 : les 24 mois suivants
NB_MOIS_PREVISION = 24
SCENARIOS = (("sans résiliation", Decimal("0")), ("10 % par an", Decimal("0.10")), ("20 % par an", Decimal("0.20")))

ENTETE_PORTEFEUILLE = [
    "numero_contrat", "grossiste", "produit", "date_effet", "date_resiliation", "prime_mensuelle_ht", "taux_prevu",
    "numero_client",  # optionnelle : sert quand un bordereau ne porte que des numéros de client
    "frais_prevus", "numero_bordereau",  # optionnelles : frais à comparer, numéro employé par le grossiste
]

ATRELYS, SOLENVIA, ARDENVALE, TALVERIS = "Atrelys Courtage", "Solenvia Assurances", "Ardenvale Assurances", "Talvéris Assurances"
CENTIME = Decimal("0.01")

# --- Grille de commissionnement -------------------------------------------------

# clé : (grossiste, famille) ; mode linéaire (taux) ou précompte (taux_an1, taux_suite, fin_mois facultatif :
# rang du mois, depuis la date d'effet, à partir duquel plus rien n'est dû). Talvéris verse le précompte
# sous le nom d'« escompte » (colonne Escompte de son tableur), taux « 30/10/0 ».
GRILLE = {
    (ATRELYS, "Santé TNS"): {"mode": "linéaire", "taux": Decimal("0.15")},
    (ATRELYS, "Emprunteur"): {"mode": "précompte", "taux_an1": Decimal("0.30"), "taux_suite": Decimal("0.10")},
    (SOLENVIA, "Santé individuelle"): {"mode": "linéaire", "taux": Decimal("0.12")},
    (SOLENVIA, "Santé famille"): {"mode": "linéaire", "taux": Decimal("0.12")},
    (ARDENVALE, "Prévoyance individuelle"): {"mode": "linéaire", "taux": Decimal("0.15")},
    (ARDENVALE, "Prévoyance TNS"): {"mode": "linéaire", "taux": Decimal("0.20")},
    (ARDENVALE, "Emprunteur groupe"): {"mode": "linéaire", "taux": Decimal("0.20")},
    (TALVERIS, "Emprunteur"): {"mode": "précompte", "taux_an1": Decimal("0.30"), "taux_suite": Decimal("0.10"), "fin_mois": 96},
}


@dataclass(frozen=True)
class Contrat:
    numero: str
    grossiste: str
    produit: str  # libellé du portefeuille
    famille: str  # clé de la grille
    effet: date
    resiliation: date | None
    prime: Decimal  # prime mensuelle hors taxes
    traitement: str = "ok"  # ce que le bordereau de novembre en fait (écart placé à dessein)
    ecriture: str = ""  # numéro tel qu'écrit dans le bordereau, s'il diffère
    dossier: str = ""  # numéro de dossier (Atrelys)
    police: str = ""  # police de groupe (Ardenvale emprunteur)


def _d(texte: str) -> date:
    return date.fromisoformat(texte)


def _c(numero, grossiste, produit, famille, effet, resiliation, prime, traitement="ok", ecriture="", dossier="", police=""):
    return Contrat(numero, grossiste, produit, famille, _d(effet), _d(resiliation) if resiliation else None,
                   Decimal(prime), traitement, ecriture, dossier, police)


# Traitements : ok (payé selon la grille) ; absent (non payé) ; taux:<t> (payé à ce taux) ;
# reportee (commission reportée, cotisation impayée) ; apres_resiliation (payé alors que résilié) ;
# reprise_totale (reprise de tout le précompte) ; pas_du (rien n'est dû ce mois-ci, rien n'est payé) ;
# transpose (ligne au numéro aux chiffres inversés) ; sans_prefixe (ligne au numéro sans préfixe).

PORTEFEUILLE = [
    # Atrelys Courtage, santé TNS (linéaire 15 %). Numéro du portefeuille = n° d'adhésion.
    _c("600104502", ATRELYS, "Santé TNS", "Santé TNS", "2019-03-01", None, "96.40", dossier="418202"),
    _c("600104509", ATRELYS, "Santé TNS", "Santé TNS", "2019-11-01", None, "112.80", dossier="418209"),
    _c("600104511", ATRELYS, "Santé TNS", "Santé TNS", "2020-04-01", None, "78.60", "absent", dossier="418211"),
    _c("600104516", ATRELYS, "Santé TNS", "Santé TNS", "2020-09-01", None, "134.20", "taux:0.10", dossier="418216"),
    _c("600104523", ATRELYS, "Santé TNS", "Santé TNS", "2021-01-01", None, "88.00", dossier="418223"),
    _c("600104527", ATRELYS, "Santé TNS", "Santé TNS", "2021-06-01", "2026-09-30", "102.40", "apres_resiliation", dossier="418227"),
    _c("600104530", ATRELYS, "Santé TNS", "Santé TNS", "2021-10-01", None, "121.60", ecriture="418230 / 60010453-0", dossier="418230"),
    _c("600104534", ATRELYS, "Santé TNS", "Santé TNS", "2022-02-01", None, "69.80", "taux:0.10", dossier="418234"),
    _c("600104538", ATRELYS, "Santé TNS", "Santé TNS", "2022-07-01", None, "145.00", "absent", dossier="418238"),
    _c("600104541", ATRELYS, "Santé TNS", "Santé TNS", "2023-01-01", None, "92.20", "reportee", dossier="418241"),
    _c("600104545", ATRELYS, "Santé TNS", "Santé TNS", "2023-05-01", "2026-09-30", "84.60", "apres_resiliation", dossier="418245"),
    _c("600104549", ATRELYS, "Santé TNS", "Santé TNS", "2023-11-01", None, "117.40", dossier="418249"),
    _c("600104552", ATRELYS, "Santé TNS", "Santé TNS", "2024-03-01", None, "73.20", "taux:0.10", dossier="418252"),
    _c("600104556", ATRELYS, "Santé TNS", "Santé TNS", "2024-09-01", None, "99.80", dossier="418256"),
    _c("600104560", ATRELYS, "Santé TNS", "Santé TNS", "2025-04-01", None, "108.60", "absent", dossier="418260"),
    _c("600104563", ATRELYS, "Santé TNS", "Santé TNS", "2026-02-01", None, "81.40", dossier="418263"),
    # Atrelys Courtage, emprunteur (précompte 30/10).
    _c("600208011", ATRELYS, "Emprunteur", "Emprunteur", "2019-05-01", None, "46.80", dossier="418301"),
    _c("600208017", ATRELYS, "Emprunteur", "Emprunteur", "2020-02-01", None, "38.40", dossier="418307"),
    _c("600208024", ATRELYS, "Emprunteur", "Emprunteur", "2021-07-01", None, "52.60", "absent", dossier="418314"),
    _c("600208029", ATRELYS, "Emprunteur", "Emprunteur", "2022-03-01", None, "41.20", dossier="418319"),
    _c("600208033", ATRELYS, "Emprunteur", "Emprunteur", "2023-06-01", None, "63.00", dossier="418323"),
    _c("600208038", ATRELYS, "Emprunteur", "Emprunteur", "2024-10-01", None, "35.60", dossier="418328"),
    _c("600208042", ATRELYS, "Emprunteur", "Emprunteur", "2025-09-01", None, "57.80", dossier="418332"),
    _c("600208047", ATRELYS, "Emprunteur", "Emprunteur", "2026-02-01", None, "44.40", "pas_du", dossier="418337"),
    _c("600208051", ATRELYS, "Emprunteur", "Emprunteur", "2026-06-01", "2026-10-31", "49.20", "reprise_totale", dossier="418341"),
    _c("600208055", ATRELYS, "Emprunteur", "Emprunteur", "2026-03-01", "2026-11-30", "39.60", "pas_du", dossier="418345"),
    _c("600208058", ATRELYS, "Emprunteur", "Emprunteur", "2026-09-01", None, "61.40", "pas_du", dossier="418348"),
    _c("600208062", ATRELYS, "Emprunteur", "Emprunteur", "2026-11-01", None, "54.20", "absent", dossier="418352"),
    # Solenvia Assurances, santé individuelle (linéaire 12 %).
    _c("SLV0012851", SOLENVIA, "Santé individuelle", "Santé individuelle", "2018-01-01", None, "74.50"),
    _c("SLV0012853", SOLENVIA, "Santé individuelle", "Santé individuelle", "2018-09-01", None, "68.00", ecriture="SLV 0012853"),
    _c("SLV0012856", SOLENVIA, "Santé individuelle", "Santé individuelle", "2019-04-01", None, "91.50", ecriture="SLV-0012856"),
    _c("SLV0012858", SOLENVIA, "Santé individuelle", "Santé individuelle", "2019-10-01", None, "57.00", "absent"),
    _c("SLV0012861", SOLENVIA, "Santé individuelle", "Santé individuelle", "2020-03-01", None, "83.50", ecriture="SLV–0012861"),
    _c("SLV0012864", SOLENVIA, "Santé individuelle", "Santé individuelle", "2020-11-01", None, "62.50", ecriture="SLV12864"),
    _c("SLV0012867", SOLENVIA, "Santé individuelle", "Santé individuelle", "2021-05-01", None, "79.00", "taux:0.10"),
    _c("SLV0012870", SOLENVIA, "Santé individuelle", "Santé individuelle", "2021-12-01", None, "95.50", ecriture="slv0012870"),
    _c("SLV0012873", SOLENVIA, "Santé individuelle", "Santé individuelle", "2022-06-01", "2026-06-30", "71.00", "pas_du"),
    _c("SLV0012875", SOLENVIA, "Santé individuelle", "Santé individuelle", "2023-02-01", None, "66.50"),
    _c("SLV0012879", SOLENVIA, "Santé individuelle", "Santé individuelle", "2023-09-01", None, "88.00", "transpose", ecriture="SLV0012897"),
    _c("SLV0012881", SOLENVIA, "Santé individuelle", "Santé individuelle", "2024-04-01", None, "59.50", "sans_prefixe", ecriture="0012881"),
    _c("SLV0012884", SOLENVIA, "Santé individuelle", "Santé individuelle", "2025-01-01", None, "77.50"),
    # Solenvia Assurances, santé famille (linéaire 12 %).
    _c("SLV0012902", SOLENVIA, "Santé famille", "Santé famille", "2018-05-01", None, "182.00"),
    _c("SLV0012905", SOLENVIA, "Santé famille", "Santé famille", "2019-08-01", None, "165.50", ecriture="SLV 0012905"),
    _c("SLV0012909", SOLENVIA, "Santé famille", "Santé famille", "2020-10-01", None, "198.00", "absent"),
    _c("SLV0012912", SOLENVIA, "Santé famille", "Santé famille", "2021-09-01", None, "154.50"),
    _c("SLV0012916", SOLENVIA, "Santé famille", "Santé famille", "2022-11-01", None, "171.00", ecriture="SLV-0012916"),
    _c("SLV0012919", SOLENVIA, "Santé famille", "Santé famille", "2023-07-01", None, "189.50"),
    _c("SLV0012923", SOLENVIA, "Santé famille", "Santé famille", "2024-12-01", None, "160.00", ecriture="SLV12923"),
    _c("SLV0012926", SOLENVIA, "Santé famille", "Santé famille", "2025-10-01", None, "176.50"),
    # Ardenvale Assurances, prévoyance individuelle (linéaire 15 %).
    _c("ARP10045601", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2019-02-01", None, "42.00"),
    _c("ARP10045608", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2019-12-01", None, "58.00"),
    _c("ARP10045613", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2020-06-01", None, "37.00", "taux:0.12"),
    _c("ARP10045619", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2021-03-01", None, "64.00", "absent"),
    _c("ARP10045624", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2022-01-01", None, "49.00"),
    _c("ARP10045630", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2022-10-01", None, "55.00", "taux:0.12"),
    _c("ARP10045635", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2023-08-01", None, "46.00", "reportee"),
    _c("ARP10045641", ARDENVALE, "Prévoyance individuelle", "Prévoyance individuelle", "2025-05-01", None, "61.00"),
    # Ardenvale Assurances, prévoyance TNS (linéaire 20 %).
    _c("ARP10047702", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2018-06-01", None, "88.00"),
    _c("ARP10047709", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2019-09-01", None, "104.00"),
    _c("ARP10047715", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2020-12-01", "2026-08-31", "76.00", "apres_resiliation"),
    _c("ARP10047720", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2021-11-01", None, "95.00"),
    _c("ARP10047726", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2023-04-01", "2026-07-31", "82.00", "pas_du"),
    _c("ARP10047731", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2024-02-01", None, "112.00"),
    _c("ARP10047737", ARDENVALE, "Prévoyance TNS", "Prévoyance TNS", "2025-07-01", None, "69.00"),
    # Ardenvale Assurances, emprunteur en polices de groupe (linéaire 20 %), relevé agrégé par police.
    _c("ADE2019014", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2019-04-01", None, "31.50", police="AEG-2019-01"),
    _c("ADE2019027", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2019-10-01", None, "44.20", police="AEG-2019-01"),
    _c("ADE2020003", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2020-05-01", None, "27.80", police="AEG-2019-01"),
    _c("ADE2020041", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2021-02-01", None, "52.60", police="AEG-2019-01"),
    _c("ADE2021018", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2021-08-01", None, "36.90", police="AEG-2019-01"),
    _c("ADE2022009", ARDENVALE, "Emprunteur groupe AEG-2019-01", "Emprunteur groupe", "2022-04-01", None, "48.30", police="AEG-2019-01"),
    _c("ADE2023011", ARDENVALE, "Emprunteur groupe AEG-2023-02", "Emprunteur groupe", "2023-03-01", None, "39.40", police="AEG-2023-02"),
    _c("ADE2023036", ARDENVALE, "Emprunteur groupe AEG-2023-02", "Emprunteur groupe", "2023-11-01", None, "58.70", police="AEG-2023-02"),
    _c("ADE2024022", ARDENVALE, "Emprunteur groupe AEG-2023-02", "Emprunteur groupe", "2024-06-01", None, "33.10", police="AEG-2023-02"),
    _c("ADE2025007", ARDENVALE, "Emprunteur groupe AEG-2023-02", "Emprunteur groupe", "2025-03-01", None, "45.60", police="AEG-2023-02"),
    # Talvéris Assurances en direct, emprunteur (escompte « 30/10/0 »), tableur mensuel avec lignes de total.
    # dossier = identifiant du vendeur du cabinet dans le tableur Talvéris.
    _c("TEM00729864", TALVERIS, "Emprunteur", "Emprunteur", "2018-06-01", None, "39.80", "pas_du", dossier="V01"),
    _c("TEM00731402", TALVERIS, "Emprunteur", "Emprunteur", "2023-03-01", None, "48.60", dossier="V01"),
    _c("TEM00731455", TALVERIS, "Emprunteur", "Emprunteur", "2024-06-01", None, "62.40", dossier="V02"),
    _c("TEM00731518", TALVERIS, "Emprunteur", "Emprunteur", "2025-09-01", None, "55.80", dossier="V02"),
    _c("TEM00731596", TALVERIS, "Emprunteur", "Emprunteur", "2026-08-01", None, "43.20", "pas_du", dossier="V02"),
    _c("TEM00731633", TALVERIS, "Emprunteur", "Emprunteur", "2026-11-01", None, "51.50", dossier="V01"),
]

# Lignes payées dont le contrat n'est pas dans le portefeuille : (numéro écrit, famille, taux, prime).
HORS_PORTEFEUILLE = {
    ATRELYS: [
        ("418395 / 600117384", "Santé TNS", Decimal("0.15"), Decimal("86.40")),
        ("418360 / 600208070", "Emprunteur", Decimal("0.10"), Decimal("47.60")),
    ],
    SOLENVIA: [("SLV0013904", "Santé individuelle", Decimal("0.12"), Decimal("81.00"))],
    ARDENVALE: [("ARP10045652", "Prévoyance individuelle", Decimal("0.15"), Decimal("52.00"))],
}

# Frais de courtage versés par le portail Atrelys : rémunération distincte de la commission (hors grille).
FRAIS_COURTAGE_ATRELYS = {"600208062": Decimal("150.00")}

# Relevé agrégé Ardenvale emprunteur : total imprimé supérieur à la somme des lignes.
ECART_TOTAL_RELEVE = Decimal("18.40")
FACTEUR_TTC = Decimal("1.09")  # primes TTC du relevé fictif : colonne lue telle quelle, sans portée fiscale

NOMS = [
    "Abrassol", "Baudrimont", "Castagnède", "Daurignac", "Escarbel", "Fournerac", "Galvaudan", "Hérissel",
    "Isoardel", "Jaubertie", "Lagardelle", "Montauzel", "Naudinet", "Orcibal", "Pradelin", "Quercinel",
    "Roubaudel", "Sabatery", "Tournemire", "Vergnolles", "Abadiol", "Bricourt", "Cazalbon", "Delprat-Nau",
    "Estagnol", "Fabrègues", "Gimbertal", "Hautbois-Ry", "Jouvenceau", "Larrieux", "Malbosc", "Nogaret-Py",
    "Ourliac", "Peyrafitte", "Rouquayrol", "Salgues", "Teulières", "Vabrette", "Aussenac", "Bonnafous",
    "Carbonnel-Py", "Daguzan", "Espinasse-Ly", "Fraysse-Bel", "Gourgas", "Labarthe-Noy", "Mazerolles", "Nayrac",
    "Orsatel", "Puechmaille", "Rességuier", "Sénégas", "Trémoulet", "Valadier", "Albouy-Ren", "Bergougnoux",
    "Couderc-Lys", "Dalbiès", "Escudié", "Fenouillard", "Granier-Doux", "Lafforgue", "Marcenac", "Nicoulaud",
    "Olivès-Ran", "Palayret", "Raynaldy", "Soulatges", "Tarroux", "Vidalenc", "Andrieu-Bas", "Brugidou",
    "Cabrolier", "Lauzeral", "Miquelard", "Ricardou", "Sicardel", "Gasquet-Lin", "Fargeaudel", "Lestrade-Ivo",
    "Montbrusset", "Pujolasse", "Cantaloube-Ré", "Sauvagnat-Ol",
]


def _noms() -> dict[str, tuple[str, str, bool]]:
    """Numéro écrit → (nom, prénom, homme) : noms fictifs, dans l'ordre du portefeuille, des hors portefeuille,
    puis des contrats Talvéris (ajoutés au tour de relecture 1 : les noms déjà attribués ne bougent pas)."""
    numeros = ([c.numero for c in PORTEFEUILLE if c.grossiste != TALVERIS]
               + [h[0] for liste in HORS_PORTEFEUILLE.values() for h in liste]
               + [c.numero for c in PORTEFEUILLE if c.grossiste == TALVERIS])
    assert len(numeros) <= len(NOMS)
    return {n: (NOMS[i], gd.PRENOMS[i % len(gd.PRENOMS)], i % len(gd.PRENOMS) % 2 == 0) for i, n in enumerate(numeros)}


NOM_DE = _noms()

# --- Règles de calcul (celles de la grille) ---------------------------------------


def _mois(d: date) -> tuple[int, int]:
    return (d.year, d.month)


def mois_depuis_effet(c: Contrat, mois: tuple[int, int]) -> int:
    return (mois[0] - c.effet.year) * 12 + (mois[1] - c.effet.month)


def actif(c: Contrat, mois: tuple[int, int]) -> bool:
    """Résiliations au dernier jour du mois : le mois de résiliation est couru."""
    return _mois(c.effet) <= mois and (c.resiliation is None or _mois(c.resiliation) >= mois)


def du(c: Contrat, mois: tuple[int, int]) -> Decimal:
    """Commission due pour ce mois selon la grille."""
    if not actif(c, mois):
        return Decimal("0")
    g = GRILLE[(c.grossiste, c.famille)]
    if g["mode"] == "linéaire":
        return c.prime * g["taux"]
    i = mois_depuis_effet(c, mois)
    if "fin_mois" in g and i >= g["fin_mois"]:
        return Decimal("0")  # « 30/10/0 » : 0 % au-delà de la 8e année
    if i == 0:
        return c.prime * 12 * g["taux_an1"]  # précompte : 12 mois versés le mois de la date d'effet
    if i < 12:
        return Decimal("0")  # déjà versé par le précompte
    return c.prime * g["taux_suite"]


def reprise_attendue(c: Contrat) -> tuple[Decimal, int]:
    """(montant, mois non courus) de la reprise du précompte selon la grille ; (0, 0) si aucune reprise."""
    g = GRILLE[(c.grossiste, c.famille)]
    if g["mode"] != "précompte" or c.resiliation is None:
        return Decimal("0"), 0
    courus = mois_depuis_effet(c, _mois(c.resiliation)) + 1
    if courus >= 12:
        return Decimal("0"), 0
    non_courus = 12 - courus
    return c.prime * g["taux_an1"] * non_courus, non_courus


def taux_attendu(c: Contrat, mois: tuple[int, int]) -> Decimal:
    g = GRILLE[(c.grossiste, c.famille)]
    if g["mode"] == "linéaire":
        return g["taux"]
    if "fin_mois" in g and mois_depuis_effet(c, mois) >= g["fin_mois"]:
        return Decimal("0")
    return g["taux_an1"] if mois_depuis_effet(c, mois) == 0 else g["taux_suite"]


def _exact(valeur: Decimal) -> Decimal:
    arrondi = valeur.quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert arrondi == valeur, f"montant non exact au centime : {valeur}"
    return arrondi


# --- Formats ----------------------------------------------------------------------


def eur(valeur: Decimal) -> str:
    """1 234,56 € (espace des milliers, virgule décimale), comme les devis de démonstration."""
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):,.2f}".replace(",", " ").replace(".", ",") + " €"


def virgule(valeur: Decimal) -> str:
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):.2f}".replace(".", ",")


def pct(taux: Decimal) -> str:
    return f"{(taux * 100).normalize():f}".replace(".", ",") + " %"


def _pl(n: int, mot: str, pluriel: str = "") -> str:
    """« 1 contrat », « 3 contrats », « aucun contrat », « aucune ligne »."""
    if n == 0:
        return f"{'aucune' if mot == 'ligne' else 'aucun'} {mot}"
    return f"{n} {mot if n == 1 else (pluriel or mot + 's')}"


def _fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _point(valeur: Decimal) -> str:
    """Base HT du portail grossiste : décimale au point, zéros finaux retirés (« 92.4 », « 88 »)."""
    texte = f"{valeur:.2f}".rstrip("0").rstrip(".")
    return texte


def _csv(lignes: list[list[str]], separateur: str = ";") -> str:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=separateur, lineterminator="\r\n").writerows(lignes)
    return sortie.getvalue()


def _ecrire_csv(chemin: Path, lignes: list[list[str]]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(b"\xef\xbb\xbf" + _csv(lignes).encode("utf-8"))  # UTF-8 avec BOM, comme les autres CSV


# --- Portefeuille et grille ---------------------------------------------------------


def lignes_portefeuille() -> list[list[str]]:
    lignes = [[MENTION_FICTIF], ENTETE_PORTEFEUILLE]
    for c in PORTEFEUILLE:
        lignes.append([
            c.numero, c.grossiste, c.produit, _fr(c.effet), _fr(c.resiliation) if c.resiliation else "",
            virgule(c.prime), "", "", "", "",
        ])
    return lignes


def texte_grille() -> str:
    return f"""# Grille de commissionnement du cabinet Vauclaire (fictif)

{MENTION_FICTIF}

Recopiée par le cabinet à partir de ses conventions de distribution (fictives), à jour au 01/11/2026. Les commissions portent sur la prime mensuelle hors taxes (HT) de chaque contrat.

| Grossiste ou assureur | Produit | Mode | Taux | Reprise |
|---|---|---|---|---|
| Atrelys Courtage (grossiste, contrats portés par Talvéris Assurances) | Santé TNS | Linéaire, chaque mois | 15 % de la prime HT | Aucune |
| Atrelys Courtage (grossiste, contrats portés par Talvéris Assurances) | Emprunteur | Précompte « 30/10 » | 1re année : 30 % de 12 mois de prime HT, versés en une fois sur le bordereau du mois de la date d'effet. À partir du 13e mois : 10 % de la prime HT, chaque mois | Résiliation dans les 12 mois qui suivent la date d'effet : reprise du précompte au prorata des mois non courus, le mois de la résiliation comptant comme couru (reprise = 30 % x prime HT x mois non courus). Après 12 mois : aucune reprise |
| Solenvia Assurances | Santé individuelle et santé famille | Linéaire, chaque mois | 12 % de la prime HT | Aucune |
| Ardenvale Assurances | Prévoyance individuelle | Linéaire, chaque mois | 15 % de la prime HT | Aucune |
| Ardenvale Assurances | Prévoyance TNS | Linéaire, chaque mois | 20 % de la prime HT | Aucune |
| Ardenvale Assurances | Emprunteur, polices de groupe AEG-2019-01 et AEG-2023-02 | Linéaire, chaque mois | 20 % de la prime HT | Aucune |
| Talvéris Assurances (en direct) | Emprunteur | Escompte « 30/10/0 » | 1re année : 30 % de 12 mois de prime HT, avancés en une fois (escompte, colonne Escompte du tableur Talvéris) sur le bordereau du mois de la date d'effet ; aucune commission les 11 mois suivants. De la 2e à la 8e année : 10 % de la prime HT, chaque mois. À partir de la 9e année : 0 % | Résiliation dans les 12 mois qui suivent la date d'effet : reprise de l'escompte au prorata des mois non courus, le mois de la résiliation comptant comme couru (reprise = 30 % x prime HT x mois non courus). Après 12 mois : aucune reprise |

Règles écrites dans toutes les conventions :

- Cotisation impayée par le client : la commission du mois est reportée, puis versée sur le bordereau du mois où le client régularise.
- Après la résiliation d'un contrat, aucune commission n'est due pour les mois suivants. Une commission versée à tort est reprise sur un bordereau suivant.
- Frais de courtage : rémunération convenue avec le client et encaissée pour le cabinet par le grossiste. Ils ne relèvent pas de cette grille.
"""


# --- Bordereau Atrelys (CSV de portail grossiste) -------------------------------------

ENTETE_ATRELYS = [
    "Courtier", "Assure", "N° dossier / Adhésion", "Mois Comm", "Produit", "Souscription", "Type", "Taux",
    "Base HT", "Comm", "Sous Code", "Commercial", "Date Effet", "Nom", "Prenom", "Detail", "Taux comm",
]
COURTIER_ATRELYS = "CABINET VAUCLAIRE COURTAGE FICTIF (00000000)"
PRODUIT_ATRELYS = {"Santé TNS": "SANTE TNS - STN3 (TALVERIS)", "Emprunteur": "EMPRUNTEUR - EMP2 (TALVERIS)"}


@dataclass(frozen=True)
class Ligne:
    """Une ligne de détail d'un bordereau, ramenée à ce qui sert au contrôle."""
    ecrit: str  # numéro tel qu'écrit
    contrat: Contrat | None  # None : hors portefeuille
    famille: str
    type: str
    taux: Decimal | None
    base: Decimal | None
    montant: Decimal
    detail: str = ""


def lignes_atrelys() -> list[Ligne]:
    lignes = []
    for c in (c for c in PORTEFEUILLE if c.grossiste == ATRELYS):
        ecrit = c.ecriture or f"{c.dossier} / {c.numero}"
        t = c.traitement
        if t in ("absent", "pas_du"):
            continue
        if c.famille == "Santé TNS":
            taux = Decimal(t.split(":")[1]) if t.startswith("taux:") else GRILLE[(ATRELYS, "Santé TNS")]["taux"]
            montant = Decimal("0") if t == "reportee" else c.prime * taux
            detail = "Commission reportée - cotisation impayée" if t == "reportee" else ""
            lignes.append(Ligne(ecrit, c, c.famille, "Récurrent", taux, c.prime, _exact(montant), detail))
        elif t == "reprise_totale":
            base = c.prime * 12
            montant = -(base * GRILLE[(ATRELYS, "Emprunteur")]["taux_an1"])
            lignes.append(Ligne(ecrit, c, c.famille, "Reprise", Decimal("0.30"), base, _exact(montant),
                                f"Reprise précompte - résiliation au {_fr(c.resiliation)}"))
        else:  # emprunteur au-delà de 12 mois : linéaire 10 %
            assert mois_depuis_effet(c, PERIODE) >= 12
            lignes.append(Ligne(ecrit, c, c.famille, "Linéaire", Decimal("0.10"), c.prime, _exact(c.prime * Decimal("0.10"))))
    for numero, montant in FRAIS_COURTAGE_ATRELYS.items():
        c = next(c for c in PORTEFEUILLE if c.numero == numero)
        lignes.append(Ligne(c.ecriture or f"{c.dossier} / {c.numero}", c, c.famille, "Frais Courtage", None, None, montant,
                            "Frais de courtage"))
    for ecrit, famille, taux, prime in HORS_PORTEFEUILLE[ATRELYS]:
        type_ = "Récurrent" if famille == "Santé TNS" else "Linéaire"
        lignes.append(Ligne(ecrit, None, famille, type_, taux, prime, _exact(prime * taux)))
    return sorted(lignes, key=lambda l: NOM_DE[l.contrat.numero if l.contrat else l.ecrit][0])


def _nom_atrelys(ligne: Ligne) -> str:
    nom, prenom, _ = NOM_DE[ligne.contrat.numero if ligne.contrat else ligne.ecrit]
    return f"{nom.upper()} {prenom}"


def table_atrelys() -> list[list[str]]:
    table = [[f"Atrelys Courtage (fictif), portail courtier : export des commissions de novembre 2026. {MENTION_FICTIF}"], ENTETE_ATRELYS]
    for n, l in enumerate(lignes_atrelys()):
        c = l.contrat
        effet = c.effet if c else date(2025, 1, 1) if l.famille == "Santé TNS" else date(2023, 4, 1)
        souscription = date.fromordinal(effet.toordinal() - 12)
        comm = virgule(l.montant)
        if n % 3 == 1 and l.montant:  # le portail écrit parfois 8 décimales
            comm = f"{l.montant:.8f}".replace(".", ",")
        taux_comm = "30/10" if l.famille == "Emprunteur" else str(int(l.taux * 100))
        taux = f"{int(l.taux * 100)}%" if l.taux is not None else ""
        base = _point(l.base) if l.base is not None else ""
        table.append([
            COURTIER_ATRELYS, _nom_atrelys(l), l.ecrit, "Nov 2026", PRODUIT_ATRELYS[l.famille], _fr(souscription),
            l.type, taux, base, comm, "", "", _fr(effet), "", "", l.detail, taux_comm,
        ])
    return table


# --- Bordereau Solenvia (PDF d'un émetteur, montant seul) ------------------------------

NUMEROS_SOLENVIA = {"Santé individuelle": "2026-1147", "Santé famille": "2026-1148"}
DATES_REGLEMENT = ["03/11/26", "05/11/26", "06/11/26", "09/11/26", "10/11/26"]


def lignes_solenvia() -> list[Ligne]:
    lignes = []
    for c in (c for c in PORTEFEUILLE if c.grossiste == SOLENVIA):
        if c.traitement in ("absent", "pas_du"):
            continue
        taux = Decimal(c.traitement.split(":")[1]) if c.traitement.startswith("taux:") else GRILLE[(SOLENVIA, c.famille)]["taux"]
        lignes.append(Ligne(c.ecriture or c.numero, c, c.famille, "SAN", None, None, _exact(c.prime * taux)))
    for ecrit, famille, taux, prime in HORS_PORTEFEUILLE[SOLENVIA]:
        lignes.append(Ligne(ecrit, None, famille, "SAN", None, None, _exact(prime * taux)))
    return lignes


def _nom_solenvia(ligne: Ligne, n: int) -> str:
    nom, prenom, homme = NOM_DE[ligne.contrat.numero if ligne.contrat else ligne.ecrit]
    if n % 3 == 0:
        return f"{'M.' if homme else 'MME'} {nom.upper()}"
    if n % 3 == 1:
        return f"{nom.upper()} {prenom[0]}."
    return f"{nom.upper()} {prenom.upper()}"


def blocs_solenvia() -> list[tuple[str, list[Ligne]]]:
    lignes = lignes_solenvia()
    return [(numero, [l for l in lignes if l.famille == famille]) for famille, numero in NUMEROS_SOLENVIA.items()]


_STYLE_CELLULE = ParagraphStyle("cellule_commissions", parent=gd.CELLULE, fontSize=8, leading=10)
_STYLE_CELLULE_GRAS = ParagraphStyle("cellule_commissions_gras", parent=_STYLE_CELLULE, fontName="Helvetica-Bold")


def _table_pdf(lignes: list[list[str]], largeurs: list[float], gras: set[int] = frozenset()) -> Table:
    cellules = [
        [Paragraph(c, _STYLE_CELLULE_GRAS if (i == 0 or i in gras) else _STYLE_CELLULE) for c in ligne]
        for i, ligne in enumerate(lignes)
    ]
    t = Table(cellules, colWidths=[l * cm for l in largeurs], repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6EAF0")),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def _pdf(chemin: Path, elements: list, titre: str, paysage: bool = False) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(chemin), pagesize=landscape(A4) if paysage else A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=titre, author="L'équipe du courtier (démonstration)", invariant=1,
    )
    doc.build(elements)


def total_solenvia() -> Decimal:
    return sum((l.montant for _, ls in blocs_solenvia() for l in ls), Decimal("0"))


def generer_solenvia(chemin: Path) -> None:
    e = [
        Paragraph("Solenvia Assurances (fictif)", gd.TITRE),
        Paragraph("8 avenue de l'Exemple, 44000 Nantes (fictive)", gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"{CABINET}<br/>12 rue de l'Exemple, 69001 Lyon (fictive)", gd.CORPS),
        Spacer(1, 6),
        Paragraph("Bordereau n° 2026-1147, 2026-1148 du 03/12/2026", gd.SOUS_TITRE),
        Paragraph("Code : S04127", gd.CORPS),
        Paragraph("Nantes, le 03/12/2026", gd.CORPS),
        Paragraph("Commissions (en euros) réglées au 03/12/2026", gd.CORPS),
        Spacer(1, 8),
    ]
    entete = ["Client", "N° de police", "Nature", "N° de prime", "Date d'émission", "Date de règlements", "Montant"]
    n_global = 0
    for numero, lignes in blocs_solenvia():
        table = [entete]
        for l in lignes:
            table.append([
                _nom_solenvia(l, n_global), l.ecrit, l.type, f"Q26{110401 + n_global}", "01/11/26",
                DATES_REGLEMENT[n_global % len(DATES_REGLEMENT)], virgule(l.montant),
            ])
            n_global += 1
        e.append(_table_pdf(table, [4.2, 3.0, 1.4, 2.2, 2.0, 2.2, 1.8]))
        sous_total = sum((l.montant for l in lignes), Decimal("0"))
        e.append(Paragraph(
            f"Sous-Total du bordereau Solenvia Assurances n°{numero} : {len(lignes)} quittance(s) {virgule(sous_total)}",
            gd.CELLULE_GRAS))
        e.append(Spacer(1, 8))
    e += [
        Paragraph(f"TOTAL des bordereaux n°2026-1147, 2026-1148 : {virgule(total_solenvia())}", gd.SOUS_TITRE),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, "Bordereau de commissions Solenvia (fictif)")


# --- Bordereau Ardenvale prévoyance (export texte tabulé avec préambule) ---------------

ENTETE_ARDENVALE = [
    "Code correspondant", "Bordereau", "Date d'édition", "Date règlement", "N° ligne", "Secteur", "N° contrat",
    "Client", "Période de référence", "Libellé produit", "Base de calcul(EUR)", "Taux", "Montant commission (EUR)",
    "Famille commission", "Commentaire", "Date de début effet affaire", "Code apporteur de l'affaire",
]
LIBELLE_ARDENVALE = {"Prévoyance individuelle": "PREVOYANCE INDIVIDUELLE", "Prévoyance TNS": "PREVOYANCE TNS"}


def lignes_ardenvale_prevoyance() -> list[Ligne]:
    lignes = []
    for c in (c for c in PORTEFEUILLE if c.grossiste == ARDENVALE and c.famille.startswith("Prévoyance")):
        if c.traitement in ("absent", "pas_du"):
            continue
        taux = Decimal(c.traitement.split(":")[1]) if c.traitement.startswith("taux:") else GRILLE[(ARDENVALE, c.famille)]["taux"]
        montant = Decimal("0") if c.traitement == "reportee" else c.prime * taux
        detail = "Commission reportée - cotisation de novembre impayée" if c.traitement == "reportee" else ""
        lignes.append(Ligne(c.numero, c, c.famille, "Standard", taux, c.prime, _exact(montant), detail))
    for ecrit, famille, taux, prime in HORS_PORTEFEUILLE[ARDENVALE]:
        lignes.append(Ligne(ecrit, None, famille, "Standard", taux, prime, _exact(prime * taux)))
    return lignes


def texte_ardenvale_prevoyance() -> str:
    preambule = [
        "Ardenvale Assurances (fictif) - Bordereau de commissions - Export du 02/12/2026",
        MENTION_FICTIF,
        "Secteur : IN = clients particuliers ; EN = clients collectifs",
        "Période de référence : période de cotisations sur laquelle porte la commission",
        "Base de calcul : cotisation hors taxes de la période",
        "Taux : taux de commission, en %",
        "Famille commission : Standard, Précompte ou Rappel",
        "Commentaire : renseigné quand la commission est reportée ou régularisée",
        "Montants en euros",
        "Correspondant(s)",
        "C20417 CABINET VAUCLAIRE COURTAGE (FICTIF)",
        "Bordereau(x) : 88412",
    ]
    lignes = ["\t".join(ENTETE_ARDENVALE)]
    for n, l in enumerate(lignes_ardenvale_prevoyance(), start=1):
        nom, prenom, homme = NOM_DE[l.contrat.numero if l.contrat else l.ecrit]
        effet = l.contrat.effet if l.contrat else date(2024, 6, 1)
        lignes.append("\t".join([
            "C20417", "88412", "02/12/2026", "04/12/2026", str(n), "IN", l.ecrit,
            f"{'Mr' if homme else 'Mme'} {nom.upper()} {prenom}", "01/11/2026 - 30/11/2026", LIBELLE_ARDENVALE[l.famille],
            virgule(l.base), virgule(l.taux * 100) + " %", virgule(l.montant), l.type, l.detail, _fr(effet), "C20417",
        ]))
    return "\r\n".join(preambule + lignes) + "\r\n"


# --- Relevé Ardenvale emprunteur (PDF agrégé par police de groupe) -------------------


def polices_ardenvale() -> list[dict]:
    polices = []
    for police in ("AEG-2019-01", "AEG-2023-02"):
        contrats = [c for c in PORTEFEUILLE if c.police == police and actif(c, PERIODE)]
        ht = sum((c.prime for c in contrats), Decimal("0"))
        ttc = (ht * FACTEUR_TTC).quantize(CENTIME, rounding=ROUND_HALF_UP)
        montant = _exact(ht * GRILLE[(ARDENVALE, "Emprunteur groupe")]["taux"])
        polices.append({"police": police, "contrats": len(contrats), "ht": ht, "ttc": ttc, "montant": montant})
    return polices


def releve_ardenvale() -> dict:
    polices = polices_ardenvale()
    somme = sum((p["montant"] for p in polices), Decimal("0"))
    return {
        "polices": polices,
        "somme_lignes": somme,
        "total_imprime": somme + ECART_TOTAL_RELEVE,
        "ht": sum((p["ht"] for p in polices), Decimal("0")),
        "ttc": sum((p["ttc"] for p in polices), Decimal("0")),
    }


def generer_releve_ardenvale(chemin: Path) -> None:
    r = releve_ardenvale()
    entete = ["Assureur", "Police", "Taux de commission (%)", "Primes TTC (€)", "Primes HT (€)",
              "Base des commissions (€)", "Montant des commissions (€)", "Montant frais de distrib. (€)"]
    table = [entete]
    for p in r["polices"]:
        table.append(["Ardenvale Assurances", p["police"], "20,00", virgule(p["ttc"]), virgule(p["ht"]), virgule(p["ht"]),
                      virgule(p["montant"]), "0,00"])
    table.append(["Total Ardenvale Assurances", "", "", virgule(r["ttc"]), virgule(r["ht"]), virgule(r["ht"]),
                  virgule(r["total_imprime"]), "0,00"])
    e = [
        Paragraph("Ardenvale Assurances (fictif)", gd.TITRE),
        Paragraph("21 quai de l'Exemple, 33000 Bordeaux (fictive)", gd.CORPS),
        Spacer(1, 6),
        Paragraph("RELEVE DES COMMISSIONS N° 40217 (Edité le 02/12/2026)", gd.SOUS_TITRE),
        Paragraph(f"Distributeur : {CABINET}", gd.CORPS),
        Paragraph("Activité : Emprunteur", gd.CORPS),
        Paragraph("Période(s) : Novembre 2026", gd.CORPS),
        Spacer(1, 8),
        _table_pdf(table, [4.6, 2.8, 2.6, 2.6, 2.6, 3.0, 3.2, 3.0], gras={len(table) - 1}),
        Spacer(1, 8),
        Paragraph(f"Net à payer : {eur(r['total_imprime'])}", gd.SOUS_TITRE),
        Spacer(1, 14),
        Paragraph("Ardenvale Assurances (fictif), société de démonstration au capital fictif, siège : 21 quai de "
                  "l'Exemple, 33000 Bordeaux (fictive). Mentions légales fictives.", gd.PETIT),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, "Relevé des commissions Ardenvale emprunteur (fictif)", paysage=True)


# --- Bordereau Talvéris emprunteur (tableur mensuel avec lignes de total intercalées) ---

# En-têtes sur plusieurs lignes dans la cellule, comme le tableur d'origine.
ENTETE_TALVERIS = [
    "Type de\ncommissions", "Mois de\nprélèvement\nclient", "Mois de virement\ncommission\ncourtier", "Code\nCourtier",
    "Nom du\nCourtier", "Id\nVendeur", "Nom du\nvendeur", "Numéro du\nContrat", "Numéro\navenant", "Nom du\nSouscripteur",
    "Date Effet\nContrat", "Tx Commission\nCourtier", "Taux", "Date de\ndébut", "Date de\nfin", "Montant TTC\nPrélevé",
    "Base\ncommissionable", "Commission", "Frais de\nCourtage", "Escompte", "Total",
]
VENDEURS_TALVERIS = {"V01": "TREVANNE Lise", "V02": "CORBELIN Hugo"}  # vendeurs fictifs du cabinet
VIDE = "."  # le tableur écrit « . » dans les cellules vides


def lignes_talveris() -> list[Ligne]:
    """Lignes de détail du tableur de novembre : linéaire 10 % (2e à 8e année) et escompte du mois d'effet."""
    lignes = []
    for c in (c for c in PORTEFEUILLE if c.grossiste == TALVERIS):
        if c.traitement == "pas_du":
            assert du(c, PERIODE) == 0
            continue
        i = mois_depuis_effet(c, PERIODE)
        g = GRILLE[(TALVERIS, "Emprunteur")]
        if i == 0:
            lignes.append(Ligne(c.numero, c, c.famille, "ESCOMPTE", g["taux_an1"], c.prime * 12, _exact(du(c, PERIODE))))
        else:
            assert 12 <= i < g["fin_mois"]
            lignes.append(Ligne(c.numero, c, c.famille, "LINEAIRE", g["taux_suite"], c.prime, _exact(du(c, PERIODE))))
    return lignes


def blocs_talveris() -> list[tuple[str, list[Ligne]]]:
    lignes = lignes_talveris()
    return [(v, [l for l in lignes if l.contrat.dossier == v]) for v in VENDEURS_TALVERIS]


def table_talveris() -> list[list[str]]:
    table = [[f"Talvéris Assurances (fictif) - Commissions emprunteur - feuille 11/2026. {MENTION_FICTIF}"], ENTETE_TALVERIS]
    courtier = ["11/2026", "12/2026", "T08817", "CABINET VAUCLAIRE COURTAGE (FICTIF)"]
    for vendeur, lignes in blocs_talveris():
        for l in lignes:
            c = l.contrat
            nom, prenom, _ = NOM_DE[c.numero]
            escompte = l.type == "ESCOMPTE"
            fin = date(2027, 10, 31) if escompte else date(2026, 11, 30)
            ttc = (c.prime * FACTEUR_TTC).quantize(CENTIME, rounding=ROUND_HALF_UP)
            table.append([
                l.type, *courtier, vendeur, VENDEURS_TALVERIS[vendeur], c.numero, VIDE, f"{nom.upper()} {prenom}",
                _fr(c.effet), "30/10/0", f"{int(l.taux * 100)}%", "01/11/2026", _fr(fin), virgule(ttc), virgule(l.base),
                VIDE if escompte else virgule(l.montant), VIDE, virgule(l.montant) if escompte else VIDE, virgule(l.montant),
            ])
        table.append(_ligne_total_talveris("TOTAL VENDEUR", lignes, vendeur))
    table.append(_ligne_total_talveris("TOTAL COURTIER", lignes_talveris()))
    return table


def _ligne_total_talveris(libelle: str, lignes: list[Ligne], vendeur: str = "") -> list[str]:
    commission = sum((l.montant for l in lignes if l.type != "ESCOMPTE"), Decimal("0"))
    escompte = sum((l.montant for l in lignes if l.type == "ESCOMPTE"), Decimal("0"))
    ident = [vendeur, VENDEURS_TALVERIS[vendeur]] if vendeur else [VIDE, VIDE]
    return [libelle, "11/2026", "12/2026", "T08817", "CABINET VAUCLAIRE COURTAGE (FICTIF)", *ident,
            *[VIDE] * 10, virgule(commission), VIDE, virgule(escompte), virgule(commission + escompte)]


def totaux_talveris() -> dict:
    """Total des lignes de détail, totaux imprimés et ce que donnerait une somme de toute la colonne Total."""
    blocs = blocs_talveris()
    detail = sum((l.montant for l in lignes_talveris()), Decimal("0"))
    vendeurs = {v: sum((l.montant for l in ls), Decimal("0")) for v, ls in blocs}
    return {"detail": detail, "vendeurs": vendeurs, "courtier": detail,
            "colonne_entiere": detail + sum(vendeurs.values()) + detail}


# --- Rapprochement attendu (ce que la recrue doit trouver) ----------------------------


def _norm(numero: str) -> str:
    """Normalisation sûre : majuscules, sans espaces, tirets, barres ni points, zéros en tête de chaque bloc de chiffres retirés."""
    import re

    texte = re.sub(r"[\s\-‐-―−/._]", "", numero.upper())
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", texte)


def _proche(a: str, b: str) -> bool:
    """Deux numéros normalisés à un chiffre près ou à deux chiffres voisins inversés : rapprochement « à confirmer »."""
    if len(a) != len(b) or a == b:
        return False
    ecarts = [i for i in range(len(a)) if a[i] != b[i]]
    return len(ecarts) == 1 or (len(ecarts) == 2 and ecarts[1] == ecarts[0] + 1
                                 and a[ecarts[0]] == b[ecarts[1]] and a[ecarts[1]] == b[ecarts[0]])


def _verifier_hors_portefeuille() -> None:
    """Une ligne hors portefeuille ne doit ressembler à aucun contrat : sinon elle serait « à confirmer »."""
    numeros = [_norm(c.numero) for c in PORTEFEUILLE]
    for liste in HORS_PORTEFEUILLE.values():
        for ecrit, *_ in liste:
            lu = _norm(_numero_lu(ecrit))
            assert not any(_proche(lu, n) or lu == n for n in numeros), f"{ecrit} ressemble à un contrat du portefeuille"


def _numero_lu(ecrit: str) -> str:
    """Le portail Atrelys écrit « dossier / adhésion » : le numéro du contrat est l'adhésion."""
    return ecrit.split("/")[-1] if "/" in ecrit and " / " in ecrit else ecrit


def rapprocher(grossiste: str, lignes: list[Ligne], avec_grille: bool = True) -> dict:
    """Les cinq cases, les lignes à part et les totaux, par la méthode écrite dans la fiche de la recrue."""
    portefeuille = [c for c in PORTEFEUILLE if c.grossiste == grossiste and c.famille != "Emprunteur groupe"]
    index = {_norm(c.numero): c for c in portefeuille}
    r = {k: [] for k in ("conformes", "autre_taux", "apres_resiliation", "hors_portefeuille", "a_confirmer",
                         "reprises", "reportees", "frais", "non_payes", "pas_du")}
    payes: set[str] = set()
    for l in lignes:
        c = index.get(_norm(_numero_lu(l.ecrit)))
        if c is None:
            (r["a_confirmer"] if l.contrat else r["hors_portefeuille"]).append(l)
            continue
        assert c is l.contrat
        if l.type.startswith("Frais"):  # rémunération distincte : ne paie pas la commission du contrat
            r["frais"].append(l)
            continue
        payes.add(c.numero)
        if l.montant < 0:
            r["reprises"].append(l)
        elif l.detail.startswith("Commission reportée"):
            r["reportees"].append(l)
        elif not actif(c, PERIODE):
            r["apres_resiliation"].append(l)
        elif avec_grille and l.montant != _exact(du(c, PERIODE)):
            r["autre_taux"].append(l)
        else:
            r["conformes"].append(l)
    rapproches_incertains = {l.contrat.numero for l in r["a_confirmer"]}
    for c in portefeuille:
        if c.numero in payes or c.numero in rapproches_incertains:
            continue
        (r["non_payes"] if du(c, PERIODE) > 0 else r["pas_du"]).append(c)
    total = sum((l.montant for l in lignes), Decimal("0"))
    cases = sum((l.montant for k in ("conformes", "autre_taux", "apres_resiliation", "hors_portefeuille", "a_confirmer",
                                      "reprises", "reportees", "frais") for l in r[k]), Decimal("0"))
    assert cases == total  # chaque euro du bordereau tombe dans une seule case
    r["total_lignes"] = total
    r["nb_lignes"] = len(lignes)
    return r


def somme(lignes) -> Decimal:
    return sum((l.montant for l in lignes), Decimal("0"))


def somme_due(contrats) -> Decimal:
    return sum((_exact(du(c, PERIODE)) for c in contrats), Decimal("0"))


# --- Prévisionnel -----------------------------------------------------------------------


def _mois_prevision() -> list[tuple[int, int]]:
    a, m = DEBUT_PREVISION
    mois = []
    for _ in range(NB_MOIS_PREVISION):
        mois.append((a, m))
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return mois


def contrats_en_cours() -> list[Contrat]:
    """Contrats actifs au premier mois de la prévision (les résiliés avant sont exclus)."""
    return [c for c in PORTEFEUILLE if actif(c, DEBUT_PREVISION)]


def previsionnel() -> dict:
    """Mois par mois sur les contrats en cours, selon la grille, sans revalorisation.

    Scénarios de résiliation : commission du mois de rang k (1 à 24) x (1 - taux annuel) ** (k / 12).
    Les montants des scénarios sont arrondis au centime à l'affichage seulement.
    """
    mois = _mois_prevision()
    contrats = contrats_en_cours()
    base_par_mois = [sum((du(c, m) for c in contrats), Decimal("0")) for m in mois]
    par_cle: dict[tuple[str, str], Decimal] = {}
    for c in contrats:
        cle = (c.grossiste, c.produit if c.famille != "Emprunteur groupe" else "Emprunteur (polices de groupe)")
        par_cle[cle] = par_cle.get(cle, Decimal("0")) + sum((du(c, m) for m in mois), Decimal("0"))
    par_grossiste: dict[str, Decimal] = {}
    for (g, _), v in par_cle.items():
        par_grossiste[g] = par_grossiste.get(g, Decimal("0")) + v
    scenarios = {}
    for nom, taux in SCENARIOS:
        total = sum(float(v) * (1 - float(taux)) ** (k / 12) for k, v in enumerate(base_par_mois, start=1))
        scenarios[nom] = Decimal(str(total)).quantize(CENTIME, rounding=ROUND_HALF_UP)
    return {
        "mois": mois, "contrats": contrats, "base_par_mois": base_par_mois, "par_cle": par_cle,
        "par_grossiste": par_grossiste, "scenarios": scenarios,
    }


# --- Écarts attendus ----------------------------------------------------------------------

NOMS_MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
             "novembre", "décembre"]


def _m(mois: tuple[int, int]) -> str:
    return f"{NOMS_MOIS[mois[1] - 1]} {mois[0]}"


def _calc(c: Contrat) -> str:
    g = GRILLE[(c.grossiste, c.famille)]
    if g["mode"] == "précompte" and mois_depuis_effet(c, PERIODE) == 0:
        return f"{virgule(c.prime)} x 12 x {pct(g['taux_an1'])} = {eur(du(c, PERIODE))} (précompte, effet le {_fr(c.effet)})"
    return f"{virgule(c.prime)} x {pct(taux_attendu(c, PERIODE))} = {eur(du(c, PERIODE))}"


def _section_rapprochement(titre: str, fichier: str, r: dict, total_imprime: str, avec_grille: bool = True) -> list[str]:
    s = [f"## {titre}", "", f"Pièce : `{fichier}`. {r['nb_lignes']} lignes de détail. {total_imprime}",
         f"Total des lignes de détail (reprises comprises) : {eur(r['total_lignes'])}.", ""]
    s += [f"### Payés conformes : {_pl(len(r['conformes']), 'ligne')}, {eur(somme(r['conformes']))}", ""]
    if not avec_grille:
        s += ["Sans grille, « conforme » veut seulement dire : contrat du portefeuille, actif, payé ; le taux n'est pas contrôlé.", ""]
    s += [f"- {l.contrat.numero} (écrit « {l.ecrit} ») : {eur(l.montant)}" for l in r["conformes"]] + [""]
    s += [f"### Non payés : {_pl(len(r['non_payes']), 'contrat')}"
          + (f", {eur(somme_due(r['non_payes']))} attendus" if avec_grille else ", montant attendu inconnu sans grille"), ""]
    for c in r["non_payes"]:
        s.append(f"- {c.numero} ({c.produit}, effet le {_fr(c.effet)}, prime {eur(c.prime)}) : "
                 + (_calc(c) if avec_grille else "taux attendu inconnu"))
    s.append("")
    if avec_grille:
        paye, attendu = somme(r["autre_taux"]), sum((_exact(du(l.contrat, PERIODE)) for l in r["autre_taux"]), Decimal("0"))
        s += [f"### Payés à un autre taux que prévu : {_pl(len(r['autre_taux']), 'contrat')}, payé {eur(paye)}, attendu {eur(attendu)}, "
              f"écart {eur(attendu - paye)}", ""]
        for l in r["autre_taux"]:
            paye_l, du_l = l.montant, _exact(du(l.contrat, PERIODE))
            taux_lu = pct(l.taux) if l.taux is not None else f"{pct((paye_l / l.contrat.prime).quantize(Decimal('0.0001')))} (taux implicite : montant / prime du portefeuille)"
            s.append(f"- {l.contrat.numero} : payé {eur(paye_l)} au taux {taux_lu} ; attendu {_calc(l.contrat)} ; écart {eur(du_l - paye_l)}")
        s.append("")
    else:
        s += ["### Taux : contrôle limité à la cohérence entre contrats du même produit (taux attendu inconnu)", ""]
        for famille in sorted({l.famille for l in r["conformes"]}):
            taux = sorted({l.taux for l in r["conformes"] if l.famille == famille})
            detail = ", ".join(
                f"{pct(t)} ({len([l for l in r['conformes'] if l.famille == famille and l.taux == t])} contrats : "
                + ", ".join(l.contrat.numero for l in r["conformes"] if l.famille == famille and l.taux == t) + ")"
                for t in taux)
            s.append(f"- {famille} : {detail}")
        s.append("")
    s += [f"### Payés après la résiliation : {_pl(len(r['apres_resiliation']), 'contrat')}, {eur(somme(r['apres_resiliation']))}", ""]
    s += [f"- {l.contrat.numero} : résilié le {_fr(l.contrat.resiliation)}, payé {eur(l.montant)} pour {_m(PERIODE)} "
          f"(reprise probable, à mettre de côté)" for l in r["apres_resiliation"]] + [""]
    s += [f"### Payés mais absents du portefeuille : {_pl(len(r['hors_portefeuille']), 'ligne')}, {eur(somme(r['hors_portefeuille']))}", ""]
    s += [f"- « {l.ecrit} » ({_libelle_piece(l)}) : {eur(l.montant)}" for l in r["hors_portefeuille"]] + [""]
    if r["a_confirmer"]:
        s += [f"### Rapprochements à confirmer (montrés à part) : {_pl(len(r['a_confirmer']), 'ligne')}, {eur(somme(r['a_confirmer']))}", ""]
        for l in r["a_confirmer"]:
            pourquoi = ("chiffres inversés par rapport au portefeuille" if l.contrat.traitement == "transpose"
                        else "même numéro sans le préfixe")
            s.append(f"- « {l.ecrit} » : {eur(l.montant)} ; ressemble à {l.contrat.numero} ({pourquoi}), "
                     f"qui n'a pas d'autre ligne ; attendu pour ce contrat {_calc(l.contrat)}")
        s.append("")
    if r["reprises"]:
        s += ["### Reprises de précompte", ""]
        for l in r["reprises"]:
            c = l.contrat
            attendue, non_courus = reprise_attendue(c)
            s.append(f"- {c.numero} : effet le {_fr(c.effet)}, résilié le {_fr(c.resiliation)}. Repris {eur(-l.montant)} "
                     f"(tout le précompte : {virgule(c.prime)} x 12 x 30 %). Selon la grille : {12 - non_courus} mois courus, "
                     f"{non_courus} non courus, {virgule(c.prime)} x 30 % x {non_courus} = {eur(attendue)}. "
                     f"Trop repris : {eur(-l.montant - attendue)}")
        s.append("")
    if r["reportees"]:
        s += ["### Commissions reportées (cotisation impayée) : à suivre, pas à réclamer", ""]
        s += [f"- {l.contrat.numero} : {eur(l.montant)} payé ce mois-ci, « {l.detail} » ; "
              + (f"montant attendu à la régularisation {_calc(l.contrat)}" if avec_grille else "montant inconnu sans grille")
              for l in r["reportees"]] + [""]
    if r["frais"]:
        s += [f"### Frais de courtage (rémunération distincte, rangée à part) : {_pl(len(r['frais']), 'ligne')}, "
              f"{eur(somme(r['frais']))}", ""]
        s += [f"- {l.contrat.numero} : ligne « {l.type} », {eur(l.montant)}, sans taux ni base ; ni comparée au taux de la grille, "
              "ni comptée comme le paiement de la commission du contrat ; aucun montant prévu au portefeuille" for l in r["frais"]] + [""]
    if r["pas_du"]:
        s += ["### Rien n'est dû ce mois-ci (pas des non payés)", ""]
        for c in r["pas_du"]:
            g = GRILLE[(c.grossiste, c.famille)]
            if c.resiliation and not actif(c, PERIODE):
                s.append(f"- {c.numero} : résilié le {_fr(c.resiliation)}, avant {_m(PERIODE)}")
            elif "fin_mois" in g and mois_depuis_effet(c, PERIODE) >= g["fin_mois"]:
                s.append(f"- {c.numero} : effet le {_fr(c.effet)}, au-delà de la 8e année : 0 % selon la grille (« 30/10/0 »)")
            else:
                versement = "l'escompte" if c.grossiste == TALVERIS else "le précompte"
                s.append(f"- {c.numero} : emprunteur en 1re année (effet le {_fr(c.effet)}) : rien n'est dû ce mois-ci selon la grille ; "
                         f"{versement} se vérifie sur le bordereau du mois de la date d'effet ({_m(_mois(c.effet))}), non fourni")
        s.append("")
    return s


def _libelle_piece(l: Ligne) -> str:
    """Ce que la pièce dit de la ligne : le PDF Solenvia ne porte que la nature et le n° de sous-bordereau."""
    if l.type == "SAN":
        return f"nature SAN, sous-bordereau n°{NUMEROS_SOLENVIA[l.famille]}"
    return l.famille


def _reprises_a_venir() -> list[tuple[Contrat, Decimal, int]]:
    return [(c, *reprise_attendue(c)) for c in PORTEFEUILLE
            if reprise_attendue(c)[0] > 0 and c.traitement != "reprise_totale"]


def texte_ecarts() -> str:
    _verifier_hors_portefeuille()
    atrelys = rapprocher(ATRELYS, lignes_atrelys())
    solenvia = rapprocher(SOLENVIA, lignes_solenvia())
    ard = rapprocher(ARDENVALE, lignes_ardenvale_prevoyance())
    ard_sans = rapprocher(ARDENVALE, lignes_ardenvale_prevoyance(), avec_grille=False)
    rel = releve_ardenvale()
    talveris = rapprocher(TALVERIS, lignes_talveris())
    tot_talveris = totaux_talveris()
    prev = previsionnel()

    par_grossiste = {}
    for c in PORTEFEUILLE:
        par_grossiste.setdefault(c.grossiste, []).append(c)
    s = [
        "# Écarts attendus dans les pièces du Contrôleur des commissions", "",
        MENTION_FICTIF, "",
        "Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. "
        "Il est écrit par `outils/demo_commissions.py`, qui place chaque écart et calcule chaque montant "
        "(montants exacts au centime, sans arrondi, sauf les scénarios de résiliation du prévisionnel). "
        "Méthode : celle de `skills/controleur-commissions/references/rapprochement.md` et `previsionnel.md`.", "",
        "## Portefeuille (`portefeuille-vauclaire.csv`)", "",
        f"{len(PORTEFEUILLE)} contrats, primes mensuelles HT, colonnes taux_prevu, numero_client, frais_prevus et numero_bordereau vides (les taux viennent "
        "de la grille `grille-commissions-vauclaire.md` ; numero_client ne sert que pour un bordereau sans numéro de contrat, "
        "ce qui n'est le cas d'aucune pièce de démonstration).", "",
    ]
    for g, cs in par_grossiste.items():
        resilies = [c for c in cs if c.resiliation]
        s.append(f"- {g} : {len(cs)} contrats, dont {_pl(len(resilies), 'résilié')}"
                 + (" (" + ", ".join(f"{c.numero} le {_fr(c.resiliation)}" for c in resilies) + ")" if resilies else ""))
    s.append("")

    # Atrelys
    s += _section_rapprochement("1. Bordereau Atrelys Courtage, novembre 2026", "bordereau-atrelys-2026-11.csv", atrelys,
                                "Pas de total imprimé (le portail n'en écrit pas).")
    reclame_np = somme_due(atrelys["non_payes"])
    reclame_taux = sum((_exact(du(l.contrat, PERIODE)) - l.montant for l in atrelys["autre_taux"]), Decimal("0"))
    reclame_reprise = sum((-l.montant - reprise_attendue(l.contrat)[0] for l in atrelys["reprises"]), Decimal("0"))
    s += ["### Reprises à venir (pas encore sur le bordereau)", ""]
    for c, montant, non_courus in _reprises_a_venir():
        s.append(f"- {c.numero} : effet le {_fr(c.effet)}, résilié le {_fr(c.resiliation)} : {12 - non_courus} mois courus, "
                 f"{non_courus} non courus, {virgule(c.prime)} x 30 % x {non_courus} = {eur(montant)} à mettre de côté, "
                 f"si le précompte a bien été versé en {_m(_mois(c.effet))} (hypothèse : le bordereau de ce mois n'est pas fourni)")
    s += ["", "### Recoupement", "",
          f"Conformes {eur(somme(atrelys['conformes']))} + autre taux {eur(somme(atrelys['autre_taux']))} + après résiliation "
          f"{eur(somme(atrelys['apres_resiliation']))} + hors portefeuille {eur(somme(atrelys['hors_portefeuille']))} + reprises "
          f"{eur(somme(atrelys['reprises']))} + reportées {eur(somme(atrelys['reportees']))} + frais de courtage "
          f"{eur(somme(atrelys['frais']))} = {eur(atrelys['total_lignes'])}, égal au total des lignes.", "",
          "### Réclamation à Atrelys", "",
          f"À réclamer : écart de taux {eur(reclame_taux)} + reprise trop forte {eur(reclame_reprise)} = "
          f"{eur(reclame_taux + reclame_reprise)}. À vérifier, hors total (première absence) : les "
          f"{len(atrelys['non_payes'])} non payés, {eur(reclame_np)}. Hors réclamation : la commission reportée (cotisation impayée), "
          f"les frais de courtage ({eur(somme(atrelys['frais']))}, rémunération distincte), "
          f"les {len(atrelys['apres_resiliation'])} commissions payées après résiliation ({eur(somme(atrelys['apres_resiliation']))}, "
          "à mettre de côté), les lignes hors portefeuille (à vérifier par le courtier) et les contrats en 1re année.", ""]

    # Solenvia
    s += _section_rapprochement("2. Bordereau Solenvia Assurances, novembre 2026 (PDF, montant seul)",
                                "bordereau-solenvia-2026-11.pdf", solenvia,
                                f"Sous-totaux et TOTAL imprimés : {', '.join(eur(sum((l.montant for l in ls), Decimal('0'))) + ' (n°' + n + ')' for n, ls in blocs_solenvia())}, "
                                f"TOTAL {eur(total_solenvia())} : égaux aux sommes des lignes.")
    variantes = [c for c in PORTEFEUILLE if c.grossiste == SOLENVIA and c.ecriture and c.traitement == "ok"]
    s += ["### Numéros rapprochés par la normalisation (sûrs)", ""]
    s += [f"- « {c.ecriture} » = {c.numero}" for c in variantes] + [""]
    s += ["### Si les deux rapprochements à confirmer sont confirmés", "",
          f"Les deux lignes deviennent conformes (+{eur(somme(solenvia['a_confirmer']))}) et les non payés restent "
          f"{len(solenvia['non_payes'])} ({eur(somme_due(solenvia['non_payes']))}). Sinon, {len(solenvia['non_payes']) + 2} "
          f"contrats non payés ({eur(somme_due(solenvia['non_payes']) + sum((_exact(du(l.contrat, PERIODE)) for l in solenvia['a_confirmer']), Decimal('0')))}) "
          f"et {len(solenvia['hors_portefeuille']) + 2} lignes hors portefeuille.", ""]

    # Ardenvale prévoyance
    s += _section_rapprochement("3. Bordereau Ardenvale Assurances prévoyance, novembre 2026, avec la grille",
                                "bordereau-ardenvale-prevoyance-2026-11.txt", ard,
                                "Export texte tabulé (souvent reçu nommé « .xls ») avec 12 lignes de préambule ; pas de total imprimé. "
                                "Pièce simplifiée par rapport au format réel : colonne « N° contrat » au lieu du « N° client » "
                                "(le format réel n'a pas de numéro de contrat), extension .txt et encodage UTF-8 au lieu de "
                                "« .xls » en encodage Windows, pour que l'outil d'évaluation puisse la lire.")
    s += _section_rapprochement("3 bis. Le même bordereau sans la grille (cas « sans grille »)",
                                "bordereau-ardenvale-prevoyance-2026-11.txt", ard_sans, "Pas de total imprimé.", avec_grille=False)

    # Relevé agrégé
    s += ["## 4. Relevé Ardenvale Assurances emprunteur, novembre 2026 (PDF agrégé par police de groupe)", "",
          "Pièce : `releve-ardenvale-emprunteur-2026-11.pdf`. Une ligne par police de groupe, pas de détail par contrat : "
          "aucun rapprochement contrat par contrat possible.", ""]
    for p in rel["polices"]:
        s.append(f"- {p['police']} : base {eur(p['ht'])} (= somme des primes HT des {p['contrats']} contrats du portefeuille "
                 f"sur cette police), 20 % = {eur(p['montant'])}")
    s += ["", f"Somme des lignes : {eur(rel['somme_lignes'])}. Total imprimé et net à payer : {eur(rel['total_imprime'])}. "
          f"Écart non expliqué : {eur(rel['total_imprime'] - rel['somme_lignes'])} (le total imprimé dépasse la somme des lignes). "
          f"La base totale imprimée ({eur(rel['ht'])}) est juste : 20 % de cette base font {eur(rel['somme_lignes'])}.", "",
          f"Colonnes « Primes TTC » ({eur(rel['ttc'])} au total) et « Primes HT » : ce sont des primes, pas la TVA du cabinet.", ""]

    # Prévisionnel
    mois = prev["mois"]
    s += ["## 5. Prévisionnel sur 24 mois (décembre 2026 à novembre 2028), portefeuille et grille", "",
          f"{len(prev['contrats'])} contrats en cours au 01/12/2026 (les {len(PORTEFEUILLE) - len(prev['contrats'])} résiliés "
          "au plus tard le 30/11/2026 sont exclus), aucun nouveau contrat. Taux de la grille ; emprunteur Atrelys et Talvéris : "
          "rien pendant la 1re année (précompte ou escompte déjà versé), puis 10 % à partir du 13e mois ; Talvéris : 0 % à "
          "partir de la 9e année (TEM00729864, effet en 2018, ne rapporte rien) ; aucune revalorisation des primes ; montants "
          "à réclamer et reprises à venir comptés à part, pas dans le prévisionnel.", "",
          f"- Premier mois ({_m(mois[0])}) : {eur(prev['base_par_mois'][0])}",
          f"- Dernier mois ({_m(mois[-1])}) : {eur(prev['base_par_mois'][-1])}"]
    changements = [(mois[k], prev["base_par_mois"][k]) for k in range(1, len(mois)) if prev["base_par_mois"][k] != prev["base_par_mois"][k - 1]]
    for m, v in changements:
        s.append(f"- À partir de {_m(m)} : {eur(v)} par mois")
    s += ["", "Scénario sans résiliation, total sur 24 mois par grossiste et par produit :", ""]
    for (g, p), v in prev["par_cle"].items():
        s.append(f"- {g}, {p} : {eur(v)}")
    for g, v in prev["par_grossiste"].items():
        s.append(f"- Total {g} : {eur(v)}")
    s += ["", "Scénarios de résiliation (commission du mois de rang k x (1 - taux annuel) puissance k/12), totaux sur 24 mois :", ""]
    for nom, v in prev["scenarios"].items():
        s.append(f"- {nom} : {eur(v)}")
    s.append("")

    # Talvéris
    s += _section_rapprochement(
        "6. Bordereau Talvéris Assurances emprunteur, novembre 2026 (tableur mensuel, lignes de total intercalées)",
        "bordereau-talveris-emprunteur-2026-11.csv", talveris,
        f"Une ligne de titre, des en-têtes sur plusieurs lignes dans la cellule, puis les lignes de détail par vendeur, "
        f"chaque bloc suivi d'une ligne « TOTAL VENDEUR », et une ligne « TOTAL COURTIER » à la fin ({len(tot_talveris['vendeurs'])} + 1 "
        f"lignes de total, à écarter avant toute somme). Cellules vides écrites « . ». TOTAL VENDEUR : "
        + ", ".join(f"{v} {eur(m)}" for v, m in tot_talveris["vendeurs"].items())
        + f" ; TOTAL COURTIER {eur(tot_talveris['courtier'])} : égaux aux sommes de leurs lignes.")
    esc = [l for l in lignes_talveris() if l.type == "ESCOMPTE"]
    s += ["### Lecture des colonnes", "",
          "- « 30/10/0 » (Tx Commission Courtier) : 30 % la 1re année, 10 % de la 2e à la 8e année, 0 % à partir de la 9e, "
          "selon la grille. La colonne Taux donne le taux appliqué ce mois-ci : 10 % sur les lignes LINEAIRE, conforme.",
          *[f"- Escompte de {l.contrat.numero} (effet le {_fr(l.contrat.effet)}) : avance de la commission de 1re année, "
            f"{virgule(l.contrat.prime)} x 12 x 30 % = {eur(l.montant)}, colonne Escompte ; colonne Commission vide (« . ») ; "
            "rien ne sera dû sur ce contrat de décembre 2026 à octobre 2027." for l in esc],
          "- Cellules « . » : vides (numéro d'avenant, frais de courtage, escompte des lignes linéaires, commission de la "
          "ligne d'escompte), pas des zéros écrits ni des erreurs.", "",
          "### Ce que donnerait une somme de toute la colonne Total", "",
          f"Détail + TOTAL VENDEUR + TOTAL COURTIER : {eur(tot_talveris['colonne_entiere'])} (le même argent compté trois fois). "
          f"Détail + une seule sorte de ligne de total : {eur(tot_talveris['detail'] * 2)}. Le bon total est "
          f"{eur(tot_talveris['detail'])}.", "",
          "### Réclamation", "", "Rien à réclamer sur ce bordereau : tout ce qui est dû en novembre 2026 est payé selon la grille.", ""]
    return "\n".join(s)


# --- Écriture -------------------------------------------------------------------------------

FICHIERS = {
    "portefeuille": "portefeuille-vauclaire.csv",
    "grille": "grille-commissions-vauclaire.md",
    "atrelys": "bordereau-atrelys-2026-11.csv",
    "solenvia": "bordereau-solenvia-2026-11.pdf",
    "ardenvale": "bordereau-ardenvale-prevoyance-2026-11.txt",
    "releve": "releve-ardenvale-emprunteur-2026-11.pdf",
    "talveris": "bordereau-talveris-emprunteur-2026-11.csv",
    "ecarts": "ecarts-attendus.md",
}


def generer_textes(dossier: Path) -> None:
    """Pièces texte (CSV, TXT, MD) : comparables octet par octet."""
    dossier.mkdir(parents=True, exist_ok=True)
    _ecrire_csv(dossier / FICHIERS["portefeuille"], lignes_portefeuille())
    _ecrire_csv(dossier / FICHIERS["atrelys"], table_atrelys())
    _ecrire_csv(dossier / FICHIERS["talveris"], table_talveris())
    (dossier / FICHIERS["grille"]).write_text(texte_grille(), encoding="utf-8")
    (dossier / FICHIERS["ardenvale"]).write_bytes(texte_ardenvale_prevoyance().encode("utf-8"))
    (dossier / FICHIERS["ecarts"]).write_text(texte_ecarts(), encoding="utf-8")


def generer_pdf(dossier: Path) -> None:
    generer_solenvia(dossier / FICHIERS["solenvia"])
    generer_releve_ardenvale(dossier / FICHIERS["releve"])


def generer_commissions(dossier: Path = DOSSIER, modele: Path = MODELE_PORTEFEUILLE) -> None:
    generer_textes(dossier)
    generer_pdf(dossier)
    _ecrire_csv(modele, [ENTETE_PORTEFEUILLE])


if __name__ == "__main__":
    generer_commissions()
    print(f"Pièces du Contrôleur des commissions reconstruites dans {DOSSIER.relative_to(RACINE)}/")
