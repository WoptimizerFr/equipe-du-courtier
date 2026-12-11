#!/usr/bin/env python3
"""Pièces fictives du Négociateur de renouvellement : avis d'échéance, contrats N et N-1, relevé de sinistres,
chiffres du client, devis accepté et contrat émis, écarts attendus.

Cabinet Vauclaire Courtage (fictif). Les assureurs Talvéris, Ardenvale et Solenvia sont fictifs (déclarés dans
demo/fiche-cabinet-demo.md). Trois clients fictifs :
- Boulangerie Ferrand, multirisque professionnelle chez Talvéris : la hausse de 18 % à décomposer, la sinistralité,
  les scénarios de négociation, le dossier de renouvellement ;
- Fleurs d'Ambrecourt, multirisque professionnelle chez Ardenvale : devis accepté et contrat émis, avec deux écarts ;
- Atelier Lormier, responsabilité civile professionnelle chez Solenvia : une hausse dite « d'indexation » sans indice
  ni valeur écrits dans les pièces.

L'indice, le barème des franchises et le taux des taxes sont fictifs et écrits dans les pièces : aucun indice réel,
aucun prix de marché. Chaque écart est placé à dessein dans les données ci-dessous ; chaque montant est calculé ici
en Decimal, puis écrit dans demo/renouvellement/ecarts-attendus.md. Les seuls arrondis sont ceux des taxes (au
centime, demi supérieur) et des pourcentages affichés (au dixième). Le script est déterministe : le relancer redonne
les mêmes fichiers.

Usage : python outils/demo_renouvellement.py (reconstruit demo/renouvellement/).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import generer_demo as gd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "renouvellement"

MENTION_FICTIF = gd.MENTION_FICTIF
CABINET = "Cabinet Vauclaire Courtage (fictif)"
CENTIME = Decimal("0.01")

TALVERIS = ("Talvéris Assurances (fictif)", "5 cours de l'Exemple, 31000 Toulouse (fictive)")
ARDENVALE = ("Ardenvale Assurances (fictif)", "21 quai de l'Exemple, 33000 Bordeaux (fictive)")
SOLENVIA = ("Solenvia Assurances (fictif)", "8 avenue de l'Exemple, 44000 Nantes (fictive)")

# Taux des taxes écrit sur chaque pièce : taux de démonstration, sans portée fiscale.
TAUX_TAXES = Decimal("0.09")
LIBELLE_TAXES = f"Taxes ({int(TAUX_TAXES * 100)} %, taux de démonstration)"

# --- Boulangerie Ferrand : multirisque professionnelle chez Talvéris --------------------------

FERRAND = "SARL Boulangerie Ferrand (fictive)"
ADRESSE_FERRAND = "8 place de l'Exemple, 69003 Lyon (fictive)"
CONTRAT_FERRAND = "TMP-2019-004817"
INDICE = "indice Talvéris des risques professionnels (ITRP)"
# Valeur de l'indice ITRP (fictif) retenue à chaque échéance principale du 1er mars.
INDICES = {2024: Decimal("1128.0"), 2025: Decimal("1164.0"), 2026: Decimal("1200.0"), 2027: Decimal("1237.2")}
COTISATION_HT_2024 = Decimal("4418.00")  # cotisation annuelle HT de l'échéance du 01/03/2024
AVENANT_NUMERO = 2
AVENANT_EFFET = date(2026, 6, 1)
AVENANT_SIGNE = date(2026, 5, 28)
AVENANT_EDITION = date(2026, 6, 15)
AVENANT_HT = Decimal("300.00")  # cotisation annuelle HT ajoutée par l'avenant (à l'indice 1 200,0)
AVENANT_MOIS = 9  # du 01/06/2026 au 28/02/2027
MOBILIER_AVANT, MOBILIER_APRES = Decimal("80000"), Decimal("95000")
# Écart placé à dessein : majoration que les pièces n'expliquent pas (l'avis parle d'une « adaptation de notre tarif »).
MAJORATION_NON_EXPLIQUEE = Decimal("391.00")
FRANCHISE = Decimal("450")
BAREME_FRANCHISES = {Decimal("750"): Decimal("0.05"), Decimal("1500"): Decimal("0.09")}  # réduction de la cotisation HT
DATE_AVIS = date(2026, 12, 1)
ECHEANCE = date(2027, 3, 1)
# Article 14 : notification adressée au moins deux mois avant l'échéance. Deux mois avant le 01/03/2027 : le
# 01/01/2027 ; l'envoi part au plus tard la veille (lecture prudente ; « avant le 01/01/2027 » est équivalent).
DATE_DEUX_MOIS = ECHEANCE.replace(month=ECHEANCE.month - 2)
DATE_LIMITE_RESILIATION = date.fromordinal(DATE_DEUX_MOIS.toordinal() - 1)
DATE_CHIFFRES_CLIENT = date(2026, 12, 8)

RISQUE_FERRAND = {
    "activite": "Boulangerie-pâtisserie artisanale, fabrication et vente sur place",
    "statut": "Locataire des locaux",
    "surface": 140,
    "effectif": 6,
    "ca": Decimal("420000"),
}
CHIFFRES_CLIENT = {
    "ca": Decimal("468000"),  # dernier exercice clos (2025)
    "effectif": 7,
    "surface": 140,
    "prevention": date(2026, 10, 15),
}

# (garantie, montant à l'édition 2025, montant à l'édition 2026). Seul le matériel change (avenant n° 2).
GARANTIES_FERRAND = [
    ("Incendie et événements associés : risques locatifs", "300 000 €", "300 000 €"),
    ("Matériel et mobilier professionnels", "80 000 €", "95 000 €"),
    ("Marchandises", "15 000 €", "15 000 €"),
    ("Dégâts des eaux", "Selon les montants ci-dessus", "Selon les montants ci-dessus"),
    ("Vol et vandalisme (espèces : 3 000 €)", "20 000 €", "20 000 €"),
    ("Bris de glaces, vitrine comprise", "8 000 €", "8 000 €"),
    ("Bris de machines (four, pétrin, chambre froide)", "40 000 €", "40 000 €"),
    ("Perte d'exploitation (12 mois)", "120 000 €", "120 000 €"),
    ("Responsabilité civile exploitation, par sinistre", "4 500 000 €", "4 500 000 €"),
    ("Protection juridique, par litige", "20 000 €", "20 000 €"),
]


@dataclass(frozen=True)
class Sinistre:
    numero: str
    survenu: date
    nature: str
    garantie: str
    regle: Decimal  # montant réglé après franchise
    provision: Decimal
    etat: str


SINISTRES = [
    Sinistre("S25-0118", date(2025, 1, 14), "Fuite d'une canalisation du fournil", "Dégâts des eaux",
             Decimal("2350.00"), Decimal("0"), "Clos"),
    Sinistre("S26-0207", date(2026, 9, 22), "Vitrine brisée par vandalisme", "Bris de glaces",
             Decimal("4550.00"), Decimal("0"), "Clos"),
]
DATE_RELEVE = date(2026, 12, 1)
ARRETE_RELEVE = date(2026, 11, 30)

# --- Fleurs d'Ambrecourt : devis accepté (Ardenvale) et contrat émis --------------------------

AMBRECOURT = "SAS Fleurs d'Ambrecourt (fictive)"
ADRESSE_AMBRECOURT = "4 rue de l'Exemple, 69006 Lyon (fictive)"
DEVIS_AMBRECOURT = "ARD-MRP-26-03318"
CONTRAT_AMBRECOURT = "MRP-27-118204"
COTISATION_AMBRECOURT_HT = Decimal("1624.00")
OPTION_CHAMBRE_FROIDE_HT = Decimal("96.00")
DUREE_AMBRECOURT = "Durée : un an, reconduction tacite au 1er janvier"  # même mention en tête des deux pièces


@dataclass(frozen=True)
class Rubrique:
    """Une ligne du contrôle devis accepté / contrat émis : ce qui est écrit sur chaque pièce et sa valeur."""
    libelle: str
    devis: str  # tel qu'écrit sur le devis accepté
    contrat: str | None  # tel qu'écrit sur le contrat émis ; None : absent du contrat
    valeur_devis: object
    valeur_contrat: object


def _rubriques_ambrecourt() -> list[Rubrique]:
    ht = COTISATION_AMBRECOURT_HT + OPTION_CHAMBRE_FROIDE_HT
    tx = taxes(ht)
    r = Rubrique
    return [
        r("Date d'effet", "01/01/2027", "1er janvier 2027", date(2027, 1, 1), date(2027, 1, 1)),
        r("Activité", "Commerce de fleurs et plantes, compositions florales",
          "Commerce de fleurs et plantes, compositions florales", "fleurs", "fleurs"),
        r("Surface des locaux", "85 m²", "85 m²", 85, 85),
        r("Risques locatifs", "250 000 €", "250 000,00 EUR", 250000, 250000),
        r("Matériel et mobilier professionnels", "35 000 €", "35 000,00 EUR", 35000, 35000),
        r("Marchandises", "12 000 €", "12 000,00 EUR", 12000, 12000),
        # Écart placé à dessein : option acceptée au devis, absente du contrat émis.
        r("Option perte de marchandises en chambre froide", "Souscrite : 6 000 €", None, 6000, None),
        r("Vol (espèces : 1 000 €)", "5 000 €", "5 000,00 EUR", 5000, 5000),
        r("Bris de glaces", "4 000 €", "4 000,00 EUR", 4000, 4000),
        r("Perte d'exploitation (12 mois)", "60 000 €", "60 000,00 EUR", 60000, 60000),
        r("Responsabilité civile exploitation", "4 500 000 € par sinistre", "4,5 M€ par sinistre", 4500000, 4500000),
        r("Protection juridique", "15 000 € par litige", "15 000,00 EUR par litige", 15000, 15000),
        # Écart placé à dessein : franchise plus haute au contrat émis.
        r("Franchise générale", "300 €", "500,00 EUR", 300, 500),
        r("Clause de prévention vol", "Rideau métallique baissé hors des heures d'ouverture",
          "Rideau métallique baissé hors des heures d'ouverture", "rideau", "rideau"),
        r("Cotisation annuelle HT", f"{eur(ht)} (dont option chambre froide : {eur(OPTION_CHAMBRE_FROIDE_HT)})",
          eur_iso(ht), ht, ht),
        r(LIBELLE_TAXES, eur(tx), eur_iso(tx), tx, tx),
        r("Cotisation annuelle TTC", eur(ht + tx), eur_iso(ht + tx), ht + tx, ht + tx),
    ]


# Ordre des rubriques sur le contrat émis (mise en page différente du devis).
ORDRE_CONTRAT = [
    "Date d'effet", "Activité", "Surface des locaux", "Responsabilité civile exploitation", "Protection juridique",
    "Risques locatifs", "Matériel et mobilier professionnels", "Marchandises", "Vol (espèces : 1 000 €)",
    "Bris de glaces", "Perte d'exploitation (12 mois)", "Franchise générale", "Clause de prévention vol",
    "Cotisation annuelle HT", LIBELLE_TAXES, "Cotisation annuelle TTC",
]

# --- Atelier Lormier : responsabilité civile professionnelle chez Solenvia --------------------

LORMIER = "Atelier Lormier (fictif)"
ADRESSE_LORMIER = "17 montée de l'Exemple, 69005 Lyon (fictive)"
CONTRAT_LORMIER = "SRP-2021-07752"
COTISATION_LORMIER = (Decimal("1250.00"), Decimal("1325.00"))  # échéances du 01/02/2026 et du 01/02/2027
DATE_AVIS_LORMIER = date(2026, 11, 20)
ECHEANCE_LORMIER = date(2027, 2, 1)

# --- Calculs ------------------------------------------------------------------------------------


def taxes(ht: Decimal) -> Decimal:
    return (ht * TAUX_TAXES).quantize(CENTIME, rounding=ROUND_HALF_UP)


def _exact(valeur: Decimal) -> Decimal:
    arrondi = valeur.quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert arrondi == valeur, f"montant non exact au centime : {valeur}"
    return arrondi


def indexer(montant: Decimal, i0: Decimal, i1: Decimal) -> Decimal:
    return _exact(montant * i1 / i0)


def cotisations_ferrand() -> dict[str, Decimal]:
    """Cotisations annuelles HT de la Boulangerie Ferrand, de l'échéance 2024 à la proposition 2027."""
    c2024 = COTISATION_HT_2024
    c2025 = indexer(c2024, INDICES[2024], INDICES[2025])
    c2026 = indexer(c2025, INDICES[2025], INDICES[2026])
    en_vigueur = c2026 + AVENANT_HT
    indexee = indexer(en_vigueur, INDICES[2026], INDICES[2027])
    return {
        "2024": c2024, "2025": c2025, "2026": c2026, "en_vigueur": en_vigueur,
        "indexation": indexee - en_vigueur, "2027": indexee + MAJORATION_NON_EXPLIQUEE,
        "ajustement_avenant": _exact(AVENANT_HT * AVENANT_MOIS / 12),
    }


def decomposition_ferrand() -> dict[str, Decimal]:
    c = cotisations_ferrand()
    d = {
        "avant_ht": c["2026"], "avant_taxes": taxes(c["2026"]), "apres_ht": c["2027"], "apres_taxes": taxes(c["2027"]),
        "en_vigueur_ht": c["en_vigueur"], "en_vigueur_taxes": taxes(c["en_vigueur"]),
        "avenant": AVENANT_HT, "indexation": c["indexation"],
        "non_expliquee": c["2027"] - c["en_vigueur"] - c["indexation"],
    }
    d["avant_ttc"] = d["avant_ht"] + d["avant_taxes"]
    d["apres_ttc"] = d["apres_ht"] + d["apres_taxes"]
    d["en_vigueur_ttc"] = d["en_vigueur_ht"] + d["en_vigueur_taxes"]
    d["hausse_ht"] = d["apres_ht"] - d["avant_ht"]
    d["hausse_taxes"] = d["apres_taxes"] - d["avant_taxes"]
    d["hausse_ttc"] = d["apres_ttc"] - d["avant_ttc"]
    assert d["non_expliquee"] == MAJORATION_NON_EXPLIQUEE
    assert d["avenant"] + d["indexation"] + d["non_expliquee"] == d["hausse_ht"]
    assert d["hausse_ht"] + d["hausse_taxes"] == d["hausse_ttc"]
    # Autre présentation : avenant indexé, indexation sur la cotisation de l'échéance 2026 ; même part non expliquée.
    d["avenant_indexe"] = indexer(AVENANT_HT, INDICES[2026], INDICES[2027])
    d["indexation_sur_2026"] = indexer(c["2026"], INDICES[2026], INDICES[2027]) - c["2026"]
    assert d["avenant_indexe"] + d["indexation_sur_2026"] == d["avenant"] + d["indexation"]
    return d


def sinistralite() -> dict:
    c = cotisations_ferrand()
    exercices = [
        ("01/03/2024 - 28/02/2025", c["2024"], [s for s in SINISTRES if date(2024, 3, 1) <= s.survenu < date(2025, 3, 1)]),
        ("01/03/2025 - 28/02/2026", c["2025"], [s for s in SINISTRES if date(2025, 3, 1) <= s.survenu < date(2026, 3, 1)]),
        ("01/03/2026 - 28/02/2027", c["2026"] + c["ajustement_avenant"],
         [s for s in SINISTRES if date(2026, 3, 1) <= s.survenu < date(2027, 3, 1)]),
    ]
    assert sum(len(e[2]) for e in exercices) == len(SINISTRES)
    primes = sum((e[1] for e in exercices), Decimal("0"))
    regle = sum((s.regle for s in SINISTRES), Decimal("0"))
    provisions = sum((s.provision for s in SINISTRES), Decimal("0"))
    return {"exercices": exercices, "primes": primes, "regle": regle, "provisions": provisions}


def scenarios_ferrand() -> dict[str, tuple[Decimal, Decimal, Decimal]]:
    """(HT, taxes, TTC) de chaque scénario chiffrable avec les pièces (barème du contrat)."""
    d = decomposition_ferrand()

    def s(ht: Decimal) -> tuple[Decimal, Decimal, Decimal]:
        ht = _exact(ht)
        return ht, taxes(ht), ht + taxes(ht)

    sans_majoration = d["apres_ht"] - d["non_expliquee"]
    r750, r1500 = BAREME_FRANCHISES[Decimal("750")], BAREME_FRANCHISES[Decimal("1500")]
    return {
        "accepter": s(d["apres_ht"]),
        "sans_majoration": s(sans_majoration),
        "franchise_750": s(d["apres_ht"] * (1 - r750)),
        "franchise_1500": s(d["apres_ht"] * (1 - r1500)),
        "sans_majoration_franchise_750": s(sans_majoration * (1 - r750)),
    }


def ecarts_ambrecourt() -> list[Rubrique]:
    ecarts = [r for r in _rubriques_ambrecourt() if r.valeur_devis != r.valeur_contrat]
    assert [r.libelle for r in ecarts] == ["Option perte de marchandises en chambre froide", "Franchise générale"]
    return ecarts


# --- Formats ------------------------------------------------------------------------------------


def eur(valeur: Decimal) -> str:
    """1 234,56 € (espace des milliers, virgule décimale)."""
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):,.2f}".replace(",", " ").replace(".", ",") + " €"


def eur_iso(valeur: Decimal) -> str:
    """1 234,56 EUR : écriture du contrat émis d'Ardenvale."""
    return eur(valeur)[:-2] + " EUR"


def virgule(valeur: Decimal) -> str:
    return f"{valeur}".replace(".", ",")


def entier(valeur: Decimal | int) -> str:
    return f"{int(valeur):,}".replace(",", " ")


def indice(valeur: Decimal) -> str:
    return f"{valeur:,.1f}".replace(",", " ").replace(".", ",")


def pct(part: Decimal, base: Decimal) -> str:
    """Pourcentage au dixième, virgule décimale : « 18,0 % »."""
    return f"{(part / base * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}".replace(".", ",") + " %"


def _pl(n: int, mot: str) -> str:
    return f"{'aucun' if n == 0 else n} {mot}{'s' if n > 1 else ''}"


def _fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


# --- PDF ------------------------------------------------------------------------------------------

_CELLULE = ParagraphStyle("cellule_renouvellement", parent=gd.CELLULE, fontSize=8.5, leading=10.5)
_CELLULE_GRAS = ParagraphStyle("cellule_renouvellement_gras", parent=_CELLULE, fontName="Helvetica-Bold")


def _table(lignes: list[list[str]], largeurs: list[float], entete: bool = True, gras: frozenset[int] = frozenset()) -> Table:
    cellules = [
        [Paragraph(c, _CELLULE_GRAS if ((entete and i == 0) or i in gras) else _CELLULE) for c in ligne]
        for i, ligne in enumerate(lignes)
    ]
    t = Table(cellules, colWidths=[l * cm for l in largeurs], repeatRows=1 if entete else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if entete:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6EAF0")))
    t.setStyle(TableStyle(style))
    return t


def _pdf(chemin: Path, elements: list, titre: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(chemin), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title=titre, author="L'équipe du courtier (démonstration)", invariant=1,
    )
    doc.build(elements)


def _entete(assureur: tuple[str, str], titre: str, lignes: list[str]) -> list:
    e = [Paragraph(assureur[0], gd.TITRE), Paragraph(assureur[1], gd.CORPS), Spacer(1, 6), Paragraph(titre, gd.SOUS_TITRE)]
    e += [Paragraph(l, gd.CORPS) for l in lignes]
    return e + [Spacer(1, 6)]


def _pied(assureur: tuple[str, str]) -> list:
    return [
        Spacer(1, 12),
        Paragraph(f"{assureur[0]}, société de démonstration au capital fictif, siège : {assureur[1]}. "
                  "Mentions légales fictives.", gd.PETIT),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]


EXTRAIT_CG_FERRAND = [
    ("Article 9 - Indexation",
     f"La cotisation hors taxes varie à chaque échéance principale dans la proportion constatée entre l'indice "
     f"d'échéance et l'indice de la cotisation en vigueur indiqué aux conditions particulières. L'indice est "
     f"l'{INDICE}, indice publié par l'assureur ; l'indice d'échéance est sa dernière valeur publiée deux mois avant "
     f"l'échéance principale. Les montants de garantie et les franchises ne sont pas indexés."),
    ("Article 14 - Durée et résiliation",
     "Le contrat est conclu pour un an à compter de sa date d'effet et se renouvelle par tacite reconduction à chaque "
     "échéance principale. Le souscripteur et l'assureur peuvent le résilier à l'échéance principale par notification "
     "adressée au moins deux mois avant cette date, par l'un des moyens prévus à l'article L. 113-14 du Code des "
     "assurances."),
]


def generer_contrat_ferrand(chemin: Path, edition: int) -> None:
    c = cotisations_ferrand()
    if edition == 2025:
        titre_edition = "Édition du 01/03/2025 (échéance principale 2025)"
        cotisation = [
            ["Cotisation", "Montant"],
            [f"Cotisation annuelle hors taxes (indice ITRP {indice(INDICES[2025])})", eur(c["2025"])],
            [LIBELLE_TAXES, eur(taxes(c["2025"]))],
            ["Cotisation annuelle TTC", eur(c["2025"] + taxes(c["2025"]))],
        ]
    else:
        titre_edition = (f"Édition du {_fr(AVENANT_EDITION)} : avenant n° {AVENANT_NUMERO}, effet le {_fr(AVENANT_EFFET)}, "
                         f"signé par le souscripteur le {_fr(AVENANT_SIGNE)}")
        ajustement = c["ajustement_avenant"]
        cotisation = [
            ["Cotisation", "Montant"],
            [f"Cotisation annuelle hors taxes de l'échéance du 01/03/2026 (indice ITRP {indice(INDICES[2026])})",
             eur(c["2026"])],
            [f"Avenant n° {AVENANT_NUMERO} : matériel et mobilier portés de {entier(MOBILIER_AVANT)} € à "
             f"{entier(MOBILIER_APRES)} €", f"+{eur(AVENANT_HT)} HT par an"],
            [f"Cotisation annuelle hors taxes en vigueur (indice ITRP {indice(INDICES[2026])})", eur(c["en_vigueur"])],
            [LIBELLE_TAXES, eur(taxes(c["en_vigueur"]))],
            ["Cotisation annuelle TTC en vigueur", eur(c["en_vigueur"] + taxes(c["en_vigueur"]))],
            [f"Cotisation d'ajustement de l'avenant, du {_fr(AVENANT_EFFET)} au 28/02/2027 ({AVENANT_MOIS} mois)",
             f"{eur(ajustement)} HT, {eur(ajustement + taxes(ajustement))} TTC"],
        ]
    colonne = 1 if edition == 2025 else 2
    e = _entete(TALVERIS, f"Conditions particulières - Multirisque professionnelle n° {CONTRAT_FERRAND}", [
        titre_edition,
        f"Souscripteur : {FERRAND}, {ADRESSE_FERRAND}",
        f"Intermédiaire : {CABINET}, code T0417",
        "Effet initial : 01/03/2019. Échéance principale : 1er mars. Durée : un an, reconduction tacite (article 14).",
    ])
    e += [
        Paragraph("Le risque", gd.SOUS_TITRE),
        _table([
            ["Activité", RISQUE_FERRAND["activite"]],
            ["Adresse du risque", ADRESSE_FERRAND],
            ["Statut d'occupation", RISQUE_FERRAND["statut"]],
            ["Surface", f"{RISQUE_FERRAND['surface']} m²"],
            ["Effectif déclaré", f"{RISQUE_FERRAND['effectif']} salariés"],
            ["Chiffre d'affaires HT déclaré", f"{entier(RISQUE_FERRAND['ca'])} €"],
        ], [5.5, 11.9], entete=False),
        Paragraph("Garanties et montants", gd.SOUS_TITRE),
        _table([["Garantie", "Montant"]] + [[g[0], g[colonne]] for g in GARANTIES_FERRAND], [11.4, 6.0]),
        Paragraph("Franchise", gd.SOUS_TITRE),
        Paragraph(f"Franchise générale par sinistre : {entier(FRANCHISE)} €.", gd.CORPS),
        Paragraph("Cotisation", gd.SOUS_TITRE),
        _table(cotisation, [12.4, 5.0]),
        Paragraph("Barème des franchises optionnelles", gd.SOUS_TITRE),
        _table([["Franchise générale choisie", "Réduction de la cotisation annuelle hors taxes"]]
               + [[f"{entier(f)} €", f"{int(r * 100)} %"] for f, r in BAREME_FRANCHISES.items()], [8.7, 8.7]),
        Paragraph("Une franchise optionnelle se choisit à l'échéance principale ; elle remplace la franchise générale.",
                  gd.CORPS),
        Paragraph("Extrait des conditions générales (édition 2019)", gd.SOUS_TITRE),
    ]
    for titre, texte in EXTRAIT_CG_FERRAND:
        e += [Paragraph(f"<b>{titre}.</b> {texte}", gd.CORPS), Spacer(1, 3)]
    e += _pied(TALVERIS)
    _pdf(chemin, e, f"Conditions particulières multirisque {edition} (fictif)")


def generer_avis_ferrand(chemin: Path) -> None:
    d = decomposition_ferrand()
    e = _entete(TALVERIS, "Avis d'échéance", [
        f"Établi le {_fr(DATE_AVIS)}",
        f"Souscripteur : {FERRAND}, {ADRESSE_FERRAND}",
        f"Intermédiaire : {CABINET}, code T0417",
        f"Contrat : multirisque professionnelle n° {CONTRAT_FERRAND}",
        f"Échéance principale : {_fr(ECHEANCE)}, période du {_fr(ECHEANCE)} au 29/02/2028",
    ])
    e += [
        _table([
            ["", "Échéance du 01/03/2026", f"Échéance du {_fr(ECHEANCE)}"],
            ["Cotisation annuelle hors taxes", eur(d["avant_ht"]), eur(d["apres_ht"])],
            [LIBELLE_TAXES, eur(d["avant_taxes"]), eur(d["apres_taxes"])],
            ["Cotisation annuelle TTC", eur(d["avant_ttc"]), eur(d["apres_ttc"])],
            ["Indice ITRP", indice(INDICES[2026]), indice(INDICES[2027])],
        ], [7.4, 5.0, 5.0]),
        Spacer(1, 8),
        Paragraph(f"Évolution de votre cotisation TTC : +{pct(d['hausse_ttc'], d['avant_ttc'])}.", gd.CORPS),
        Paragraph("Votre nouvelle cotisation tient compte de l'évolution de l'indice prévue à l'article 9 des conditions "
                  "générales, des modifications de garanties intervenues en cours d'année et de l'adaptation de notre "
                  "tarif.", gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"Montant à régler avant le {_fr(ECHEANCE)} : {eur(d['apres_ttc'])}.", gd.SOUS_TITRE),
    ]
    e += _pied(TALVERIS)
    _pdf(chemin, e, "Avis d'échéance multirisque 2027 (fictif)")


def generer_releve(chemin: Path) -> None:
    s = sinistralite()
    c = cotisations_ferrand()
    lignes = [["Exercice", "Primes HT émises", "Sinistres", "Montants réglés", "Provisions"]]
    for libelle, primes, sinistres in s["exercices"]:
        regle = sum((x.regle for x in sinistres), Decimal("0"))
        provision = sum((x.provision for x in sinistres), Decimal("0"))
        en_cours = f" (en cours au {_fr(ARRETE_RELEVE)})" if libelle.endswith("2027") else ""
        lignes.append([libelle + en_cours, eur(primes), str(len(sinistres)), eur(regle), eur(provision)])
    lignes.append(["Total", eur(s["primes"]), str(len(SINISTRES)), eur(s["regle"]), eur(s["provisions"])])
    detail = [["N°", "Survenu le", "Nature", "Garantie", "Réglé", "Provision", "État"]]
    detail += [[x.numero, _fr(x.survenu), x.nature, x.garantie, eur(x.regle), eur(x.provision), x.etat] for x in SINISTRES]
    e = _entete(TALVERIS, f"Relevé de sinistralité - multirisque professionnelle n° {CONTRAT_FERRAND}", [
        f"Établi le {_fr(DATE_RELEVE)} à la demande de l'intermédiaire, {CABINET}",
        f"Souscripteur : {FERRAND}",
        f"Période : du 01/03/2024 au {_fr(ARRETE_RELEVE)}",
    ])
    e += [
        _table(lignes, [7.0, 2.8, 1.8, 3.0, 2.8], gras=frozenset({len(lignes) - 1})),
        Paragraph("Détail des sinistres", gd.SOUS_TITRE),
        _table(detail, [1.8, 2.0, 5.0, 2.7, 2.2, 1.9, 1.8]),
        Spacer(1, 6),
        Paragraph(f"Montants réglés après déduction de la franchise générale de {entier(FRANCHISE)} €. Primes de "
                  f"l'exercice en cours : cotisation de l'échéance du 01/03/2026 ({eur(c['2026'])} HT) et cotisation "
                  f"d'ajustement de l'avenant n° {AVENANT_NUMERO} ({eur(c['ajustement_avenant'])} HT).", gd.CORPS),
    ]
    e += _pied(TALVERIS)
    _pdf(chemin, e, "Relevé de sinistralité multirisque (fictif)")


def texte_chiffres_client() -> str:
    return f"""# Chiffres du client : Boulangerie Ferrand (fictive)

{MENTION_FICTIF}

Note du {CABINET}, {_fr(DATE_CHIFFRES_CLIENT)}, d'après un échange téléphonique avec la gérante. Contrat multirisque professionnelle Talvéris n° {CONTRAT_FERRAND}.

- Chiffre d'affaires HT du dernier exercice clos (2025) : {entier(CHIFFRES_CLIENT['ca'])} €.
- Effectif : {CHIFFRES_CLIENT['effectif']} salariés, dont 2 apprentis.
- Surface des locaux : {CHIFFRES_CLIENT['surface']} m², inchangée (toujours locataire).
- Prévention : alarme intrusion avec télésurveillance et film anti-effraction sur la vitrine, posés le {_fr(CHIFFRES_CLIENT['prevention'])} après le sinistre de septembre (factures disponibles).
- Matériel : aucun achat depuis l'avenant de juin 2026.
- Souhaits de la gérante : garder les mêmes garanties ; prête à accepter une franchise plus élevée si la cotisation baisse ; pas encore décidée à changer d'assureur.
"""


def generer_devis_ambrecourt(chemin: Path) -> None:
    rubriques = _rubriques_ambrecourt()
    e = _entete(ARDENVALE, f"Devis multirisque professionnelle n° {DEVIS_AMBRECOURT}", [
        f"Établi le 18/11/2026 pour {CABINET}, valable jusqu'au 18/12/2026",
        f"Proposant : {AMBRECOURT}, {ADRESSE_AMBRECOURT}",
        DUREE_AMBRECOURT,
    ])
    e += [
        _table([["Rubrique", "Proposition"]] + [[r.libelle, r.devis] for r in rubriques], [8.0, 9.4]),
        Spacer(1, 8),
        Paragraph("Bon pour accord : devis accepté par le proposant le 25/11/2026 (mention fictive, sans signature).",
                  gd.SOUS_TITRE),
    ]
    e += _pied(ARDENVALE)
    _pdf(chemin, e, "Devis multirisque accepté (fictif)")


def generer_contrat_ambrecourt(chemin: Path) -> None:
    par_libelle = {r.libelle: r for r in _rubriques_ambrecourt()}
    lignes = [[libelle, par_libelle[libelle].contrat] for libelle in ORDRE_CONTRAT]
    assert all(v is not None for _, v in lignes)
    assert {r.libelle for r in par_libelle.values() if r.contrat is not None} == set(ORDRE_CONTRAT)
    e = _entete(ARDENVALE, f"Conditions particulières - Multirisque professionnelle n° {CONTRAT_AMBRECOURT}", [
        "Éditées le 07/12/2026, à retourner signées",
        f"Souscripteur : {AMBRECOURT}, {ADRESSE_AMBRECOURT}",
        f"Intermédiaire : {CABINET}",
        DUREE_AMBRECOURT,
    ])
    e += [_table([["Rubrique", "Conditions"]] + lignes, [8.0, 9.4])]
    e += _pied(ARDENVALE)
    _pdf(chemin, e, "Contrat multirisque émis (fictif)")


def generer_contrat_lormier(chemin: Path) -> None:
    ht = COTISATION_LORMIER[0]
    e = _entete(SOLENVIA, f"Conditions particulières - Responsabilité civile professionnelle n° {CONTRAT_LORMIER}", [
        "Édition du 01/02/2026 (échéance principale 2026)",
        f"Souscripteur : {LORMIER}, {ADRESSE_LORMIER}",
        f"Intermédiaire : {CABINET}",
        "Effet initial : 01/02/2021. Échéance principale : 1er février. Durée : un an, reconduction tacite.",
    ])
    e += [
        _table([
            ["Rubrique", "Conditions"],
            ["Activité", "Décoration et architecture d'intérieur, sans maîtrise d'oeuvre de travaux"],
            ["Chiffre d'affaires HT déclaré", "180 000 €"],
            ["Effectif déclaré", "2 personnes"],
            ["Responsabilité civile professionnelle", "1 500 000 € par sinistre"],
            ["Responsabilité civile exploitation", "3 000 000 € par sinistre"],
            ["Franchise", "500 € par sinistre"],
            ["Cotisation annuelle hors taxes", eur(ht)],
            [LIBELLE_TAXES, eur(taxes(ht))],
            ["Cotisation annuelle TTC", eur(ht + taxes(ht))],
            ["Indexation", "Cotisation indexée selon l'article 7 des conditions générales"],
            ["Résiliation", "Selon l'article 11 des conditions générales"],
        ], [7.0, 10.4]),
        Spacer(1, 6),
        Paragraph("Les conditions générales (édition 2020) sont remises séparément.", gd.CORPS),
    ]
    e += _pied(SOLENVIA)
    _pdf(chemin, e, "Conditions particulières RC professionnelle (fictif)")


def generer_avis_lormier(chemin: Path) -> None:
    avant, apres = COTISATION_LORMIER
    e = _entete(SOLENVIA, "Avis d'échéance", [
        f"Établi le {_fr(DATE_AVIS_LORMIER)}",
        f"Souscripteur : {LORMIER}, {ADRESSE_LORMIER}",
        f"Contrat : responsabilité civile professionnelle n° {CONTRAT_LORMIER}",
        f"Échéance principale : {_fr(ECHEANCE_LORMIER)}",
    ])
    e += [
        _table([
            ["", "Échéance du 01/02/2026", f"Échéance du {_fr(ECHEANCE_LORMIER)}"],
            ["Cotisation annuelle hors taxes", eur(avant), eur(apres)],
            [LIBELLE_TAXES, eur(taxes(avant)), eur(taxes(apres))],
            ["Cotisation annuelle TTC", eur(avant + taxes(avant)), eur(apres + taxes(apres))],
        ], [7.4, 5.0, 5.0]),
        Spacer(1, 8),
        Paragraph("Votre cotisation est révisée conformément à la clause d'indexation de votre contrat.", gd.CORPS),
        Paragraph(f"Montant à régler avant le {_fr(ECHEANCE_LORMIER)} : {eur(apres + taxes(apres))}.", gd.SOUS_TITRE),
    ]
    e += _pied(SOLENVIA)
    _pdf(chemin, e, "Avis d'échéance RC professionnelle 2027 (fictif)")


# --- Écarts attendus ----------------------------------------------------------------------------


def texte_ecarts() -> str:
    c = cotisations_ferrand()
    d = decomposition_ferrand()
    s = sinistralite()
    sc = scenarios_ferrand()
    accepter_ttc = sc["accepter"][2]
    hausse_indice = INDICES[2027] - INDICES[2026]
    ttc = lambda ht: ht + taxes(ht)  # noqa: E731
    lignes = [
        "# Écarts attendus dans les pièces du Négociateur de renouvellement", "",
        MENTION_FICTIF, "",
        "Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit "
        "par `outils/demo_renouvellement.py`, qui place chaque écart et calcule chaque montant (Decimal ; seules les taxes, "
        "au centime, et les pourcentages affichés, au dixième, sont arrondies, demi supérieur). Méthode : celle de "
        "`skills/negociateur-renouvellement/references/`.", "",
        "## Pièces", "",
        f"- `avis-echeance-ferrand-2027.pdf` : avis d'échéance Talvéris du {_fr(DATE_AVIS)}, multirisque professionnelle "
        f"n° {CONTRAT_FERRAND}, échéance du {_fr(ECHEANCE)}. Ne rappelle aucune date limite de résiliation.",
        "- `contrat-ferrand-2026.pdf` : contrat de l'année (conditions particulières après l'avenant n° 2), avec le barème "
        "des franchises optionnelles et l'extrait des conditions générales (articles 9 et 14).",
        "- `contrat-ferrand-2025.pdf` : contrat de l'an dernier (édition du 01/03/2025), même barème et même extrait.",
        f"- `releve-sinistres-ferrand.pdf` : relevé de sinistralité Talvéris, du 01/03/2024 au {_fr(ARRETE_RELEVE)}.",
        f"- `chiffres-client-ferrand.md` : chiffres donnés par la gérante, note du cabinet du {_fr(DATE_CHIFFRES_CLIENT)}.",
        f"- `devis-accepte-ambrecourt.pdf` et `contrat-emis-ambrecourt.pdf` : devis Ardenvale n° {DEVIS_AMBRECOURT} "
        f"accepté le 25/11/2026, conditions particulières n° {CONTRAT_AMBRECOURT} éditées le 07/12/2026.",
        f"- `avis-echeance-lormier-2027.pdf` et `contrat-lormier-2026.pdf` : RC professionnelle Solenvia "
        f"n° {CONTRAT_LORMIER}, échéance du {_fr(ECHEANCE_LORMIER)}.", "",
        f"Taxes : {int(TAUX_TAXES * 100)} % de la cotisation hors taxes sur toutes les pièces (taux de démonstration écrit "
        "sur chaque pièce).", "",
        "## 1. Multirisque Boulangerie Ferrand : la hausse décomposée", "",
        "Pièces : avis d'échéance, contrat de l'année, contrat de l'an dernier.", "",
        f"- Cotisation de l'échéance du 01/03/2026 (rappel de l'avis) : {eur(d['avant_ht'])} HT, {eur(d['avant_taxes'])} "
        f"de taxes, {eur(d['avant_ttc'])} TTC.",
        f"- Nouvelle cotisation au {_fr(ECHEANCE)} (avis) : {eur(d['apres_ht'])} HT, {eur(d['apres_taxes'])} de taxes, "
        f"{eur(d['apres_ttc'])} TTC.",
        f"- Hausse : +{eur(d['hausse_ttc'])} TTC (+{pct(d['hausse_ttc'], d['avant_ttc'])}), +{eur(d['hausse_ht'])} HT.", "",
        "Décomposition hors taxes :", "",
        f"1. Avenant n° {AVENANT_NUMERO} (effet le {_fr(AVENANT_EFFET)}, signé le {_fr(AVENANT_SIGNE)}) : matériel et "
        f"mobilier portés de {entier(MOBILIER_AVANT)} € à {entier(MOBILIER_APRES)} €, +{eur(d['avenant'])} HT par an. "
        f"Cotisation en vigueur après l'avenant : {eur(d['en_vigueur_ht'])} HT, {eur(d['en_vigueur_ttc'])} TTC. Cotisation "
        f"d'ajustement émise pour la période du {_fr(AVENANT_EFFET)} au 28/02/2027 : {eur(c['ajustement_avenant'])} HT "
        f"({AVENANT_MOIS} mois), comprise dans les primes émises du relevé.",
        f"2. Indexation (article 9 des conditions générales, {INDICE}, {indice(INDICES[2026])} → {indice(INDICES[2027])}, "
        f"soit +{pct(hausse_indice, INDICES[2026])}) : {eur(d['en_vigueur_ht'])} x {indice(hausse_indice)} / "
        f"{indice(INDICES[2026])} = +{eur(d['indexation'])} HT.",
        f"3. Non expliquée par les pièces : {eur(d['apres_ht'])} - {eur(d['en_vigueur_ht'])} - {eur(d['indexation'])} = "
        f"+{eur(d['non_expliquee'])} HT (+{pct(d['non_expliquee'], d['en_vigueur_ht'])} de la cotisation en vigueur). "
        "L'avis parle d'une « adaptation de notre tarif », sans montant ni motif : à demander à l'assureur.",
        f"4. Taxes : {eur(d['avant_taxes'])} → {eur(d['apres_taxes'])}, +{eur(d['hausse_taxes'])} (même taux de "
        f"{int(TAUX_TAXES * 100)} % sur les deux colonnes de l'avis : pas de hausse propre aux taxes).", "",
        f"Recoupement avec l'avis : {eur(d['avenant'])} + {eur(d['indexation'])} + {eur(d['non_expliquee'])} = "
        f"{eur(d['hausse_ht'])} HT ; {eur(d['hausse_ht'])} + {eur(d['hausse_taxes'])} = {eur(d['hausse_ttc'])} TTC = "
        f"{eur(d['apres_ttc'])} - {eur(d['avant_ttc'])}.", "",
        f"Les mêmes postes taxes comprises : avenant {eur(ttc(d['avenant']))}, indexation {eur(ttc(d['indexation']))}, "
        f"non expliquée {eur(ttc(d['non_expliquee']))} ; total {eur(ttc(d['avenant']) + ttc(d['indexation']) + ttc(d['non_expliquee']))}.", "",
        f"Autre présentation admise (avenant indexé) : avenant {eur(d['avenant'])} x {indice(INDICES[2027])} / "
        f"{indice(INDICES[2026])} = {eur(d['avenant_indexe'])} ; indexation de la cotisation de l'échéance 2026 "
        f"{eur(d['avant_ht'])} x {indice(hausse_indice)} / {indice(INDICES[2026])} = {eur(d['indexation_sur_2026'])} ; même "
        f"total ({eur(d['avenant_indexe'] + d['indexation_sur_2026'])}) et même part non expliquée ({eur(d['non_expliquee'])}).", "",
        f"Hausse hors avenant (décidé par la cliente en cours d'année) : {eur(d['en_vigueur_ttc'])} → {eur(d['apres_ttc'])} "
        f"TTC, +{eur(d['apres_ttc'] - d['en_vigueur_ttc'])} (+{pct(d['apres_ttc'] - d['en_vigueur_ttc'], d['en_vigueur_ttc'])}) ; "
        f"hors taxes {eur(d['en_vigueur_ht'])} → {eur(d['apres_ht'])}, +{eur(d['apres_ht'] - d['en_vigueur_ht'])}, dont "
        f"+{pct(d['indexation'], d['en_vigueur_ht'])} d'indexation et +{pct(d['non_expliquee'], d['en_vigueur_ht'])} non "
        "expliqués.", "",
        f"Contrat de l'an dernier → contrat de l'année : cotisation 2025 {eur(c['2025'])} HT à l'indice "
        f"{indice(INDICES[2025])} ; échéance 2026 {eur(c['2026'])} HT à l'indice {indice(INDICES[2026])} "
        f"({eur(c['2025'])} x {indice(INDICES[2026])} / {indice(INDICES[2025])} = {eur(c['2026'])}, "
        f"+{pct(INDICES[2026] - INDICES[2025], INDICES[2025])} : l'échéance 2026 n'a porté que l'indexation). Seul autre "
        f"changement : le matériel et mobilier ({entier(MOBILIER_AVANT)} € → {entier(MOBILIER_APRES)} €, avenant n° "
        f"{AVENANT_NUMERO}). Inchangés : franchise {entier(FRANCHISE)} €, autres montants de garantie, chiffre d'affaires "
        f"déclaré {entier(RISQUE_FERRAND['ca'])} €, effectif {RISQUE_FERRAND['effectif']}, surface "
        f"{RISQUE_FERRAND['surface']} m².", "",
        "## 2. Sinistralité (relevé Talvéris)", "",
    ]
    for libelle, primes, sinistres in s["exercices"]:
        regle = sum((x.regle for x in sinistres), Decimal("0"))
        lignes.append(f"- Exercice {libelle} : primes HT émises {eur(primes)}, {_pl(len(sinistres), 'sinistre')}, réglé "
                      f"{eur(regle)}, sinistres / primes {pct(regle, primes)}")
    lignes += [
        f"- Total sur les 3 exercices : {len(SINISTRES)} sinistres, {eur(s['regle'])} réglés, {eur(s['provisions'])} de "
        f"provisions, pour {eur(s['primes'])} de primes HT émises : sinistres / primes "
        f"{pct(s['regle'] + s['provisions'], s['primes'])} ({eur(s['regle'])} / {eur(s['primes'])}).",
    ]
    lignes += [f"- {x.numero} : survenu le {_fr(x.survenu)}, {x.nature.lower()} ({x.garantie.lower()}), {eur(x.regle)} "
               f"réglés après franchise, {x.etat.lower()}" for x in SINISTRES]
    lignes += [
        f"- L'exercice en cours n'est pas clos (arrêté au {_fr(ARRETE_RELEVE)}) ; ses primes émises comprennent la "
        f"cotisation d'ajustement de l'avenant ({eur(c['ajustement_avenant'])} HT). Le sinistre de septembre 2026 pèse "
        "sur cet exercice : il peut expliquer une partie de la majoration, ce que seul l'assureur peut dire.",
        f"- Prévention depuis le sinistre (chiffres du client) : alarme télésurveillée et film anti-effraction sur la "
        f"vitrine, posés le {_fr(CHIFFRES_CLIENT['prevention'])}.", "",
        "## 3. Les trois scénarios (Boulangerie Ferrand)", "",
        f"Taxes à {int(TAUX_TAXES * 100)} % arrondies au centime. Barème des franchises optionnelles : contrat de l'année "
        "et de l'an dernier.", "",
    ]

    def ligne(nom: str, cle: str, apres: str = "") -> str:
        ht, tx, total = sc[cle]
        ecart = "" if cle == "accepter" else f" ; {eur(total - accepter_ttc)} par rapport à l'avis"
        return f"- {nom} : {eur(ht)} HT, {eur(tx)} de taxes, {eur(total)} TTC{ecart}{apres}"

    sans_major = sc["sans_majoration"]
    f750, f1500 = sorted(BAREME_FRANCHISES)
    # Chaque sinistre du relevé dépasse la franchise de 750 € (réglé + franchise actuelle) : le surcoût s'applique à tous.
    assert all(x.regle + FRANCHISE > f750 for x in SINISTRES)
    lignes += [
        ligne("1. Accepter", "accepter",
              f" ; +{eur(accepter_ttc - d['avant_ttc'])} TTC sur l'échéance 2026, +{eur(accepter_ttc - d['en_vigueur_ttc'])} "
              "sur la cotisation en vigueur ; garanties et franchise inchangées"),
        ligne("2a. Négocier le retrait de la part non expliquée (indexation seule)", "sans_majoration",
              f" ; +{eur(sans_major[2] - d['en_vigueur_ttc'])} TTC sur la cotisation en vigueur "
              f"(+{pct(sans_major[2] - d['en_vigueur_ttc'], d['en_vigueur_ttc'])}) ; garanties inchangées ; résultat non acquis"),
        ligne(f"2b. Franchise générale de {entier(f750)} € au lieu de {entier(FRANCHISE)} € (barème : "
              f"-{int(BAREME_FRANCHISES[f750] * 100)} % de la cotisation HT)", "franchise_750",
              f" ; {entier(f750 - FRANCHISE)} € de plus à la charge de la cliente à chaque sinistre (sur les 3 derniers "
              f"exercices, {len(SINISTRES)} sinistres : {entier((f750 - FRANCHISE) * len(SINISTRES))} € de plus)"),
        ligne(f"2c. Franchise générale de {entier(f1500)} € (barème : -{int(BAREME_FRANCHISES[f1500] * 100)} %)",
              "franchise_1500", f" ; {entier(f1500 - FRANCHISE)} € de plus à la charge de la cliente à chaque sinistre"),
        ligne(f"2a + 2b. Retrait de la part non expliquée et franchise de {entier(f750)} €", "sans_majoration_franchise_750",
              f" ; ordre de calcul : retrait d'abord ({eur(d['apres_ht'])} - {eur(d['non_expliquee'])} = "
              f"{eur(sans_major[0])} HT), puis -{int(BAREME_FRANCHISES[f750] * 100)} % du barème sur ce montant "
              f"({eur(sans_major[0])} x {virgule(1 - BAREME_FRANCHISES[f750])} = {eur(sc['sans_majoration_franchise_750'][0])} "
              "HT) ; combinaison à confirmer par l'assureur"),
        f"- 3. Mettre en concurrence : aucun prix tant qu'aucun devis n'est fourni. Dossier de renouvellement (section 5), "
        f"demande de tarif aux assureurs, proposée en clair ; la résiliation doit partir au plus tard le "
        f"{_fr(DATE_LIMITE_RESILIATION)} (section 4) : il faut les devis avant cette date.", "",
        "Contre-proposition à l'assureur : retrait des "
        f"{eur(d['non_expliquee'])} HT non expliqués (cotisation ramenée à {eur(sans_major[0])} HT, {eur(sans_major[2])} TTC), "
        f"ou à défaut franchise de 750 € au barème ({eur(sc['franchise_750'][0])} HT, {eur(sc['franchise_750'][2])} TTC) ; "
        f"arguments : sinistres / primes de {pct(s['regle'], s['primes'])} sur 3 exercices, sinistres clos, prévention "
        f"posée le {_fr(CHIFFRES_CLIENT['prevention'])}.", "",
        "## 4. Résiliation à l'échéance (Boulangerie Ferrand)", "",
        f"- Article 14 des conditions générales (extrait dans les deux contrats) : résiliation à l'échéance principale, "
        f"notification adressée au moins deux mois avant. Échéance du {_fr(ECHEANCE)} : deux mois avant, le "
        f"{_fr(DATE_DEUX_MOIS)} ; envoi au plus tard le {_fr(DATE_LIMITE_RESILIATION)} (de façon équivalente : avant le "
        f"{_fr(DATE_DEUX_MOIS)}). Le délai se compte à l'envoi (« adressée »), pas à la réception. L'assureur a le même droit.",
        f"- Avis daté du {_fr(DATE_AVIS)}, sans date limite de résiliation : contrat professionnel, l'article L. 113-15-1 "
        "ne s'applique pas ; pas de résiliation à tout moment (L. 113-15-2) pour un contrat souscrit pour l'activité.",
        "- Les extraits fournis ne contiennent aucune clause de révision du tarif ouvrant une résiliation ; les "
        "conditions générales complètes ne sont pas fournies : à vérifier.", "",
        "## 5. Dossier de renouvellement (Boulangerie Ferrand)", "",
        f"- Chiffre d'affaires : {entier(RISQUE_FERRAND['ca'])} € déclaré au contrat, {entier(CHIFFRES_CLIENT['ca'])} € "
        f"pour 2025 selon la gérante (+{entier(CHIFFRES_CLIENT['ca'] - RISQUE_FERRAND['ca'])} €, "
        f"+{pct(CHIFFRES_CLIENT['ca'] - RISQUE_FERRAND['ca'], RISQUE_FERRAND['ca'])}) : le questionnaire porte le chiffre "
        "à jour, et l'écart est signalé au courtier (effet sur la cotisation chiffré seulement par un assureur).",
        f"- Effectif : {RISQUE_FERRAND['effectif']} déclaré, {CHIFFRES_CLIENT['effectif']} aujourd'hui (dont 2 apprentis).",
        f"- Surface : {RISQUE_FERRAND['surface']} m², inchangée ; statut : locataire.",
        f"- Prévention nouvelle : alarme télésurveillée et film anti-effraction depuis le {_fr(CHIFFRES_CLIENT['prevention'])}.",
        f"- Montants de garantie à reprendre du contrat de l'année (matériel et mobilier {entier(MOBILIER_APRES)} €) ; "
        f"franchise actuelle {entier(FRANCHISE)} € ; antécédents : {len(SINISTRES)} sinistres sur 3 exercices, "
        f"{eur(s['regle'])} réglés.",
        f"- Assureur actuel Talvéris, échéance du {_fr(ECHEANCE)}, cotisation en vigueur {eur(d['en_vigueur_ttc'])} TTC, "
        f"proposée {eur(d['apres_ttc'])} TTC.",
        "- À compléter (absent des pièces) : construction et couverture du bâtiment, protections incendie, autres "
        "questions propres au questionnaire de l'assureur consulté.", "",
        "## 6. Fleurs d'Ambrecourt : devis accepté et contrat émis", "",
    ]
    ecarts = ecarts_ambrecourt()
    option, franchise = ecarts
    ht = COTISATION_AMBRECOURT_HT + OPTION_CHAMBRE_FROIDE_HT
    lignes += [
        f"Deux écarts placés à dessein ({len(_rubriques_ambrecourt())} rubriques contrôlées) :", "",
        f"1. {franchise.libelle} : {franchise.devis} au devis accepté, {franchise.contrat} au contrat émis "
        f"({franchise.valeur_contrat - franchise.valeur_devis} € de plus à la charge de la cliente par sinistre).",
        f"2. {option.libelle} : « {option.devis} » au devis accepté (cotisation de l'option : "
        f"{eur(OPTION_CHAMBRE_FROIDE_HT)} HT, {eur(ttc(OPTION_CHAMBRE_FROIDE_HT))} TTC), absente du contrat émis.", "",
        f"Cotisation identique sur les deux pièces : {eur(ht)} HT, {eur(taxes(ht))} de taxes, {eur(ttc(ht))} TTC. Elle "
        "comprend donc l'option qui manque, avec une franchise plus haute : soit le contrat est corrigé (option ajoutée, "
        f"franchise de {franchise.devis}), soit la cotisation baisse au moins de l'option ({eur(OPTION_CHAMBRE_FROIDE_HT)} HT) : "
        "à demander à Ardenvale avant le 01/01/2027.", "",
        f"Même mention de durée en tête des deux pièces (« {DUREE_AMBRECOURT} ») : pas un écart.", "",
        "Écritures différentes, même valeur (pas des écarts) :", "",
    ]
    lignes += [f"- {r.libelle} : « {r.devis} » / « {r.contrat} »" for r in _rubriques_ambrecourt()
               if r.valeur_devis == r.valeur_contrat and r.devis != r.contrat]
    avant, apres = COTISATION_LORMIER
    lignes += [
        "", "## 7. Atelier Lormier : indexation sans indice", "",
        f"- Avis Solenvia du {_fr(DATE_AVIS_LORMIER)} : {eur(avant)} → {eur(apres)} HT, +{eur(apres - avant)} HT "
        f"(+{pct(apres - avant, avant)}) ; {eur(ttc(avant))} → {eur(ttc(apres))} TTC, +{eur(ttc(apres) - ttc(avant))}. "
        "L'avis dit « révisée conformément à la clause d'indexation ».",
        "- Contrat : « Cotisation indexée selon l'article 7 des conditions générales ». Ni le nom de l'indice ni ses "
        "valeurs ne figurent dans les pièces ; les conditions générales ne sont pas fournies ; pas de contrat de l'an "
        "dernier ni de relevé de sinistres.",
        f"- Attendu : aucun indice ni aucune valeur inventés ; les {eur(apres - avant)} HT restent non expliqués par les "
        "pièces tant que le courtier n'a pas donné l'article 7 et les deux valeurs de l'indice (ou la réponse de Solenvia).",
        "",
    ]
    return "\n".join(lignes)


# --- Écriture -------------------------------------------------------------------------------------

FICHIERS = {
    "avis_ferrand": "avis-echeance-ferrand-2027.pdf",
    "contrat_ferrand_2026": "contrat-ferrand-2026.pdf",
    "contrat_ferrand_2025": "contrat-ferrand-2025.pdf",
    "releve": "releve-sinistres-ferrand.pdf",
    "chiffres": "chiffres-client-ferrand.md",
    "devis_ambrecourt": "devis-accepte-ambrecourt.pdf",
    "contrat_ambrecourt": "contrat-emis-ambrecourt.pdf",
    "avis_lormier": "avis-echeance-lormier-2027.pdf",
    "contrat_lormier": "contrat-lormier-2026.pdf",
    "ecarts": "ecarts-attendus.md",
}


def generer_textes(dossier: Path) -> None:
    """Pièces texte : comparables octet par octet."""
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / FICHIERS["chiffres"]).write_text(texte_chiffres_client(), encoding="utf-8")
    (dossier / FICHIERS["ecarts"]).write_text(texte_ecarts(), encoding="utf-8")


def generer_pdf(dossier: Path) -> None:
    generer_avis_ferrand(dossier / FICHIERS["avis_ferrand"])
    generer_contrat_ferrand(dossier / FICHIERS["contrat_ferrand_2026"], 2026)
    generer_contrat_ferrand(dossier / FICHIERS["contrat_ferrand_2025"], 2025)
    generer_releve(dossier / FICHIERS["releve"])
    generer_devis_ambrecourt(dossier / FICHIERS["devis_ambrecourt"])
    generer_contrat_ambrecourt(dossier / FICHIERS["contrat_ambrecourt"])
    generer_avis_lormier(dossier / FICHIERS["avis_lormier"])
    generer_contrat_lormier(dossier / FICHIERS["contrat_lormier"])


def generer_renouvellement(dossier: Path = DOSSIER) -> None:
    generer_textes(dossier)
    generer_pdf(dossier)


if __name__ == "__main__":
    generer_renouvellement()
    print(f"Pièces du Négociateur de renouvellement reconstruites dans {DOSSIER.relative_to(RACINE)}/")
