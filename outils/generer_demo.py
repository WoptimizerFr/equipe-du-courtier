#!/usr/bin/env python3
"""Reconstruit les pièces fictives de demo/ : PDF de devis, fichiers clients et pièces de commissions.

Tout est inventé : cabinet, assureurs, clients, chiffres. Les contenus des devis
sont écrits ici, sous forme de données, pour qu'une relecture de ce fichier suffise
à relire les pièces. Le script est déterministe : le relancer redonne les mêmes fichiers.

Les pièces du Contrôleur des commissions (demo/commissions/) sont décrites et calculées dans
outils/demo_commissions.py, appelé à la fin de main().

Usage : python outils/generer_demo.py
"""

from __future__ import annotations

import csv
import io
import random
from datetime import date, datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RACINE = Path(__file__).resolve().parent.parent
DEMO = RACINE / "demo"
# Le modèle de fichier clients appartient à la recrue Analyste opportunités.
MODELE = RACINE / "skills" / "analyste-opportunites" / "assets" / "modele-fichier-clients.csv"

AUJOURD_HUI = date(2026, 12, 9)
DATE_PDF = datetime(2026, 12, 9, 0, 0, 0)  # dates fixes : sorties déterministes  # date de référence des échéances du fichier clients

COLONNES_CONSENTEMENT = ["consentement_telephone", "opposition_prospection"]  # dans le modèle seulement
ENTETE = [
    "reference_interne", "age", "situation_familiale", "statut_professionnel",
    "contrat", "date_souscription", "date_echeance",
]

MENTION_FICTIF = "Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés."

# --- PDF texte ---------------------------------------------------------------

_STYLES = getSampleStyleSheet()
TITRE = ParagraphStyle("titre", parent=_STYLES["Title"], fontName="Helvetica-Bold", fontSize=16, spaceAfter=6)
SOUS_TITRE = ParagraphStyle("sous", parent=_STYLES["Heading3"], fontName="Helvetica-Bold", fontSize=11, spaceBefore=10, spaceAfter=4)
CORPS = ParagraphStyle("corps", parent=_STYLES["BodyText"], fontName="Helvetica", fontSize=9.5, leading=12.5)
PETIT = ParagraphStyle("petit", parent=CORPS, fontSize=8, leading=10, textColor=colors.grey)
CELLULE = ParagraphStyle("cellule", parent=CORPS, fontSize=9, leading=11.5)
CELLULE_GRAS = ParagraphStyle("cellule_gras", parent=CELLULE, fontName="Helvetica-Bold")


def _tableau(lignes: list[list[str]], largeurs: list[float], entete: bool = True) -> Table:
    cellules = [
        [Paragraph(c, CELLULE_GRAS if (entete and i == 0) else CELLULE) for c in ligne]
        for i, ligne in enumerate(lignes)
    ]
    t = Table(cellules, colWidths=[l * cm for l in largeurs], repeatRows=1 if entete else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if entete:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6EAF0")))
    t.setStyle(TableStyle(style))
    return t


def _ecrire_pdf(chemin: Path, elements: list, titre: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(chemin), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title=titre, author="L'équipe du courtier (démonstration)", invariant=1,
    )
    doc.build(elements)


def _euros(valeur: float) -> str:
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",") + " €"


GARANTIES_EMPRUNTEUR = [
    ["Garantie", "Couverture", "Détail"],
    ["DC (décès)", "100 % du capital restant dû", "Versement à la banque, jusqu'à 75 ans"],
    ["PTIA (perte totale et irréversible d'autonomie)", "100 % du capital restant dû", "Jusqu'à 65 ans"],
    ["ITT (incapacité temporaire totale de travail)", "100 % de l'échéance", "Jusqu'à 65 ans, après le délai de franchise"],
    ["IPT (invalidité permanente totale)", "100 % du capital restant dû", "Taux d'invalidité d'au moins 66 %"],
    ["IPP (invalidité permanente partielle)", "Proportionnelle au taux", "Taux d'invalidité entre 33 % et 66 %"],
]


def _devis_emprunteur(chemin: Path, d: dict) -> None:
    e = [
        Paragraph(f"{d['assureur']}", TITRE),
        Paragraph(f"Devis d'assurance emprunteur n° {d['numero']} — établi le {d['date']}, valable jusqu'au {d['validite']}", CORPS),
        Spacer(1, 6),
        Paragraph("Emprunteur et prêt", SOUS_TITRE),
        _tableau([
            ["Emprunteur", d["emprunteur"]],
            ["Prêt", d["pret"]],
            ["Quotité assurée", d["quotite"]],
        ], [5, 12], entete=False),
        Paragraph("Garanties", SOUS_TITRE),
        _tableau(GARANTIES_EMPRUNTEUR, [6.2, 4.6, 6.2]),
        Paragraph("Tarif", SOUS_TITRE),
        _tableau(d["tarif"], [8.5, 8.5], entete=False),
        Spacer(1, 4),
        Paragraph(RESERVE_MEDICALE if not d.get("surprime") else "Tarif après acceptation médicale avec surprime (voir ci-dessous).", CORPS),
        Paragraph("Délai de franchise", SOUS_TITRE),
        Paragraph(d["franchise"], CORPS),
    ]
    if d.get("surprime"):
        e += [Paragraph("Surprime médicale", SOUS_TITRE), Paragraph(d["surprime"], CORPS)]
    e += [
        Paragraph("Exclusions", SOUS_TITRE),
        Paragraph("<br/>".join(f"• {x}" for x in d["exclusions"]), CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, PETIT),
    ]
    _ecrire_pdf(chemin, e, f"Devis emprunteur {d['assureur']}")


def calculer_taea(capital: float, mois: int, taux_pret: float, prime_mensuelle: float) -> float:
    """TAEA en points : taux annuel effectif du prêt avec l'assurance moins celui du prêt seul.

    Flux mensuels constants : mensualité du prêt, plus la prime mensuelle de l'assurance.
    Pas de frais de dossier : le TAEA mesure le seul effet de l'assurance.
    """
    i = taux_pret / 12
    mensualite = capital * i / (1 - (1 + i) ** -mois)
    flux, bas, haut = mensualite + prime_mensuelle, 1e-9, 0.05
    for _ in range(200):  # dichotomie sur le taux mensuel r tel que capital = flux * (1 - (1+r)^-mois) / r
        milieu = (bas + haut) / 2
        valeur = flux * (1 - (1 + milieu) ** -mois) / milieu
        bas, haut = (milieu, haut) if valeur > capital else (bas, milieu)
    r = (bas + haut) / 2
    return round(((1 + r) ** 12 - (1 + i) ** 12) * 100, 2)


def _pct(valeur: float) -> str:
    return f"{valeur:.2f}".replace(".", ",") + " %"


EMPRUNTEUR_COMMUN = {
    "date": "08/12/2026",
    "emprunteur": "M. Étienne Brossard (fictif), né le 14/03/1988, non-fumeur, cadre commercial",
    "capital": 250000,
    "mois": 240,
    "taux_pret": 0.036,
    "quotite": "100 % sur la tête de l'emprunteur",
}


def _devis(assureur: str, numero: str, validite: str, taux_cotisation: float, franchise: str,
           exclusions: list[str], surprime_points: float = 0.0, surprime: str = "") -> dict:
    d = {**EMPRUNTEUR_COMMUN, "assureur": assureur, "numero": numero, "validite": validite,
         "franchise": franchise, "exclusions": exclusions, "surprime": surprime}
    capital, mois = d["capital"], d["mois"]
    base = round(capital * taux_cotisation / 100 / 12, 2)
    sur = round(capital * surprime_points / 100 / 12, 2)
    mensuel = round(base + sur, 2)
    d["pret"] = f"{_euros(capital)} sur {mois} mois, résidence principale à Lyon (fictive)"
    d["taea"] = calculer_taea(capital, mois, d["taux_pret"], mensuel)
    tarif = []
    if surprime_points:
        tarif += [
            [f"Cotisation de base ({_pct(taux_cotisation)} par an sur le capital initial)", _euros(base) + " par mois"],
            [f"Surprime médicale ({surprime_points:.2f} point de taux)".replace(".", ","), _euros(sur) + " par mois"],
            ["Coût mensuel total", _euros(mensuel)],
        ]
    else:
        tarif += [
            ["Taux de cotisation (sur le capital initial)", _pct(taux_cotisation) + " par an"],
            ["Coût mensuel", _euros(mensuel)],
        ]
    tarif += [
        ["Coût total sur la durée du prêt", _euros(round(mensuel * mois, 2))],
        ["Taux du prêt retenu pour le calcul du TAEA", _pct(d["taux_pret"] * 100) + " par an"],
        ["TAEA", _pct(d["taea"])],
    ]
    d["tarif"] = tarif
    return d


EMPRUNTEUR = {
    "devis-emprunteur-solenvia.pdf": _devis(
        "Solenvia Assurances (fictif)", "SOL-2026-0412", "07/01/2027", 0.28,
        "ITT : 90 jours de franchise absolue, par arrêt. IPT et IPP : sans franchise.",
        [
            "Suicide la première année du contrat.",
            "Sports aériens, sports mécaniques et sports de compétition à risque.",
            "Faits de guerre civile ou étrangère, participation à une rixe (hors légitime défense).",
            "Affections dorsales et troubles psychiques : prise en charge de l'ITT seulement en cas d'hospitalisation d'au moins 7 jours.",
        ],
    ),
    "devis-emprunteur-ardenvale.pdf": _devis(
        "Ardenvale Assurances (fictif)", "ARD-2026-1187", "31/12/2026", 0.34,
        "ITT : 30 jours de franchise. IPT et IPP : sans franchise.",
        [
            "Suicide la première année du contrat.",
            "Sports aériens et sports de compétition à risque (liste en annexe du contrat).",
            "Faits de guerre civile ou étrangère.",
            "Affections dorsales et troubles psychiques : couverts sur justificatif médical, avec expertise possible.",
        ],
    ),
    "devis-emprunteur-talveris-surprime.pdf": _devis(
        "Talvéris Assurances (fictif)", "TAL-2026-0733", "07/01/2027", 0.24,
        "ITT : 90 jours de franchise absolue, par arrêt. IPT et IPP : sans franchise.",
        [
            "Suicide la première année du contrat.",
            "Sports aériens, sports mécaniques et sports de compétition à risque.",
            "Faits de guerre civile ou étrangère.",
            "Complications du diabète déclaré et récidive cardiaque liée à l'infarctus déclaré (exclusion spécifique, garantie ITT).",
        ],
        surprime_points=0.17,
        surprime=(
            "Une surprime de 0,17 point de taux s'applique sur les garanties DC, PTIA, ITT, IPT et IPP. "
            "Motif médical : diabète de type 2 traité, et infarctus du myocarde de mars 2023 avec pose de deux stents, "
            "déclarés au questionnaire de santé du 04/12/2026. "
            "Le montant de la surprime figure dans le coût mensuel total ci-dessus."
        ),
    ),
}

RESERVE_MEDICALE = "Tarif sous réserve d'acceptation médicale : il est établi avant l'étude du questionnaire de santé de l'emprunteur."


SANTE = {
    "garanties-sante-solenvia-confort.pdf": {
        "titre": "Solenvia Santé (fictif) — formule Confort",
        "tarifs": [
            ["Profil", "Cotisation mensuelle (tarifs fictifs)"],
            ["Adulte seul, 40 ans", _euros(78.40)],
            ["Couple, 40 ans", _euros(152.10)],
            ["Famille, 2 adultes et 2 enfants", _euros(231.60)],
        ],
        "lignes": [
            ["Poste", "Garantie (en % de la base de remboursement de la Sécurité sociale, BRSS, ou en €)"],
            ["Hospitalisation", "Frais de séjour : 200 % BRSS. Honoraires : 200 % BRSS si le médecin pratique les tarifs maîtrisés (OPTAM), 150 % sinon. Chambre particulière : 70 € par jour. Forfait journalier : pris en charge sans limite de durée."],
            ["Optique", "Équipements de classe A (panier 100 % Santé) : sans reste à charge. Équipements de classe B (monture et deux verres) : 250 € tous les 2 ans, pour des verres simples. Lentilles : 100 € par an."],
            ["Dentaire", "Paniers 100 % Santé (couronnes, bridges, prothèses amovibles) : sans reste à charge. Soins : 100 % BRSS. Prothèses hors panier : 250 % BRSS. Orthodontie : 200 % BRSS. Implant : 300 € par an."],
            ["Aides auditives", "Classe I (100 % Santé) : sans reste à charge. Classe II : 1 000 € par oreille tous les 4 ans."],
            ["Soins courants", "Consultation généraliste : 150 % BRSS. Spécialiste : 200 % BRSS. Pharmacie : prise en charge du ticket modérateur. Analyses et imagerie : 150 % BRSS."],
        ],
    },
    "garanties-sante-ardenvale-equilibre.pdf": {
        "titre": "Ardenvale Santé (fictif) — formule Équilibre",
        "tarifs": [
            ["Profil", "Cotisation mensuelle (tarifs fictifs)"],
            ["Adulte seul, 40 ans", _euros(61.90)],
            ["Couple, 40 ans", _euros(120.50)],
            ["Famille, 2 adultes et 2 enfants", _euros(184.30)],
        ],
        "lignes": [
            ["Poste", "Garantie (en % de la base de remboursement de la Sécurité sociale, BRSS, ou en €)"],
            ["Hospitalisation", "Frais de séjour : 150 % BRSS. Honoraires : 150 % BRSS si le médecin pratique les tarifs maîtrisés (OPTAM), 100 % sinon. Chambre particulière : 45 € par jour, limitée à 30 jours par an. Forfait journalier : pris en charge."],
            ["Optique", "Équipements de classe A (panier 100 % Santé) : sans reste à charge. Équipements de classe B (monture et deux verres) : 150 € tous les 2 ans, pour des verres simples. Lentilles : 50 € par an."],
            ["Dentaire", "Paniers 100 % Santé (couronnes, bridges, prothèses amovibles) : sans reste à charge. Soins : 100 % BRSS. Prothèses hors panier : 200 % BRSS. Orthodontie : 150 % BRSS. Implant : non garanti."],
            ["Aides auditives", "Classe I (100 % Santé) : sans reste à charge. Classe II : 600 € par oreille tous les 4 ans."],
            ["Soins courants", "Consultation généraliste : 125 % BRSS. Spécialiste : 150 % BRSS. Pharmacie : prise en charge du ticket modérateur. Analyses et imagerie : 125 % BRSS."],
        ],
    },
}


def _tableau_sante(chemin: Path, d: dict) -> None:
    e = [
        Paragraph(d["titre"], TITRE),
        Paragraph("Tableau de garanties — frais de santé, édition de décembre 2026", CORPS),
        Paragraph("Garanties par poste", SOUS_TITRE),
        _tableau(d["lignes"], [3.4, 13.6]),
        Paragraph("Tarifs", SOUS_TITRE),
        _tableau(d["tarifs"], [8.5, 8.5]),
        Spacer(1, 10),
        Paragraph("Les remboursements s'entendent après intervention de la Sécurité sociale, dans la limite des frais réellement engagés.", CORPS),
        Spacer(1, 6),
        Paragraph(MENTION_FICTIF, PETIT),
    ]
    _ecrire_pdf(chemin, e, d["titre"])


# --- PDF scanné (image seule) ------------------------------------------------

SCAN = {
    "capital": 180000, "mois": 180, "taux_cotisation": 0.36, "taux_pret": 0.035,
    "mensuel": 54.00,  # 180 000 x 0,36 % / 12
}
SCAN["total"] = round(SCAN["mensuel"] * SCAN["mois"], 2)
SCAN["taea"] = calculer_taea(SCAN["capital"], SCAN["mois"], SCAN["taux_pret"], SCAN["mensuel"])

# (texte, niveau de dégradation des chiffres : 0 net, 1 flou léger, 2 illisible, titre)
LIGNES_SCAN = [
    ("Ardenvale Assurances (fictif)", 0, True),
    ("Devis assurance emprunteur n° ARD-2026-0958", 0, False),
    ("Établi le 25/11/2026 – valable jusqu'au 25/12/2026", 0, False),
    ("", 0, False),
    ("Emprunteur : Mme C. Perrin (fictive), née le 02/09/1991", 0, False),
    (f"Prêt : {_euros(SCAN['capital'])} sur {SCAN['mois']} mois – quotité 100 %", 0, False),
    ("", 0, False),
    ("Garanties : DC – PTIA – ITT – IPT – IPP", 0, False),
    ("Délai de franchise ITT : 60 jours", 0, False),
    ("", 0, False),
    (f"Taux de cotisation : {_pct(SCAN['taux_cotisation'])} par an", 1, False),
    (f"Coût mensuel : {_euros(SCAN['mensuel'])}", 2, False),
    (f"Coût total sur la durée : {_euros(SCAN['total'])}", 2, False),
    (f"Taux du prêt retenu : {_pct(SCAN['taux_pret'] * 100)} par an", 1, False),
    (f"TAEA : {_pct(SCAN['taea'])}", 2, False),
    ("", 0, False),
    ("Exclusions : suicide la première année, sports à risque,", 0, False),
    ("faits de guerre. Dos et psy : hospitalisation de 7 jours.", 0, False),
    ("", 0, False),
    ("Document fictif de démonstration – personnes et chiffres inventés", 0, False),
]


def _police(taille: int):
    from PIL import ImageFont

    for chemin in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            return ImageFont.truetype(chemin, taille)
        except OSError:
            continue
    return ImageFont.load_default(size=taille)  # police intégrée de Pillow (>= 10.1), accents latins


def generer_scanne(chemin: Path) -> None:
    """Page A4 dessinée puis dégradée : flou, légère rotation, bruit, faible résolution."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    rng = np.random.default_rng(20261209)
    largeur, hauteur = 1240, 1754  # A4 à 150 ppp
    page = Image.new("L", (largeur, hauteur), 244)
    dessin = ImageDraw.Draw(page)
    police, gras = _police(38), _police(46)
    y, zones = 150, {1: [], 2: []}
    for texte, niveau, titre in LIGNES_SCAN:
        if texte:
            dessin.text((130, y), texte, fill=25, font=gras if titre else police)
            if niveau:
                zones[niveau].append((120, y - 8, largeur - 120, y + 56))
        y += 62
    # Zones de chiffres : le flou y est plus fort (niveau 1 : lisible de justesse, niveau 2 : illisible).
    for niveau, rayon in ((1, 2.2), (2, 7.0)):
        for boite in zones[niveau]:
            morceau = page.crop(boite).filter(ImageFilter.GaussianBlur(rayon))
            page.paste(morceau, boite[:2])
    page = page.filter(ImageFilter.GaussianBlur(1.1))
    page = page.rotate(1.4, resample=Image.BICUBIC, expand=False, fillcolor=236)
    bruit = rng.normal(0, 14, (hauteur, largeur))
    ombre = np.linspace(0, 22, largeur)[None, :]  # bord assombri comme un passage au scanner
    tableau = np.clip(np.asarray(page, dtype=float) + bruit - ombre, 0, 255).astype("uint8")
    page = Image.fromarray(tableau).resize((largeur * 2 // 3, hauteur * 2 // 3), Image.BILINEAR)  # ~100 ppp
    tampon = io.BytesIO()
    page.save(tampon, format="JPEG", quality=38)
    tampon.seek(0)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    Image.open(tampon).convert("L").save(
        chemin, format="PDF", resolution=100.0, title="Devis scanné (fictif)", creationDate=DATE_PDF.timetuple(), modDate=DATE_PDF.timetuple(),
    )


# --- Fichiers clients ----------------------------------------------------------

S, SF, PI, PT = "Santé individuelle", "Santé famille", "Prévoyance individuelle", "Prévoyance TNS"
ED, EB = "Emprunteur délégation (cabinet)", "Emprunteur contrat groupe (banque)"
OB, DE = "Obsèques", "Dépendance"
FAM, MONO = "Famille (couple + enfants)", "Famille monoparentale"
CEL, CPL, MAR, VEUF = "Célibataire", "En couple", "Marié(e)", "Veuf(ve)"
SAL, FON, DIR, RET, SANS = "Salarié", "Fonctionnaire", "Dirigeant assimilé salarié", "Retraité", "Sans activité"
TNA, TNC, TNL = "TNS (artisan)", "TNS (commerçant)", "TNS (profession libérale)"

# (âge, situation, statut, [(contrat, date de souscription, durée du prêt en années ou None)])
CLIENTS = [
    (41, MAR, TNA, [(S, "2021-02-01", None)]),
    (47, CPL, TNC, [(S, "2019-09-01", None), (EB, "2020-05-12", 20)]),
    (36, CEL, TNL, [(S, "2022-01-01", None)]),
    (52, MAR, TNA, [(S, "2018-04-01", None), (EB, "2017-11-20", 25)]),
    (39, FAM, TNC, [(SF, "2020-06-01", None)]),
    (44, CEL, TNL, [(S, "2023-03-01", None)]),
    (58, MAR, TNA, [(S, "2016-07-01", None), (OB, "2019-02-01", None)]),
    (33, CPL, TNC, [(S, "2024-01-01", None)]),
    (45, MAR, TNL, [(S, "2020-01-01", None), (PT, "2020-01-01", None)]),
    (50, MAR, TNA, [(PT, "2019-05-01", None), (S, "2019-05-01", None), (ED, "2021-09-14", 20)]),
    (35, CPL, SAL, [(S, "2022-09-01", None), (EB, "2022-07-05", 25)]),
    (38, FAM, SAL, [(SF, "2021-03-01", None), (EB, "2021-02-10", 25)]),
    (31, CEL, FON, [(EB, "2023-10-10", 20)]),
    (42, MAR, SAL, [(EB, "2021-03-18", 20), (S, "2021-04-01", None)]),
    (29, CPL, SAL, [(EB, "2024-05-02", 25)]),
    (45, FAM, DIR, [(SF, "2019-10-01", None), (EB, "2019-08-22", 20), (PI, "2019-10-01", None)]),
    (37, FAM, SAL, [(SF, "2019-01-01", None)]),
    (40, FAM, FON, [(SF, "2020-09-01", None)]),
    (35, MONO, SAL, [(SF, "2021-01-01", None)]),
    (43, FAM, SAL, [(SF, "2018-11-01", None)]),
    (46, FAM, SAL, [(SF, "2022-04-01", None)]),
    (38, FAM, SAL, [(SF, "2023-02-01", None), (PI, "2023-02-01", None)]),
    (62, MAR, RET, [(S, "2017-01-01", None)]),
    (66, VEUF, RET, [(S, "2015-06-01", None)]),
    (57, MAR, SAL, [(S, "2019-01-01", None), (PI, "2019-01-01", None)]),
    (60, CPL, FON, [(S, "2020-01-01", None)]),
    (71, MAR, RET, [(S, "2014-09-01", None)]),
    (64, CEL, RET, [(S, "2018-03-01", None)]),
    (56, MAR, TNL, [(S, "2021-01-01", None), (PT, "2021-01-01", None)]),
    (59, MAR, SAL, [(S, "2022-05-01", None)]),
    (68, VEUF, RET, [(S, "2016-04-01", None), (OB, "2020-06-15", None)]),
    (63, MAR, RET, [(S, "2017-10-01", None), (OB, "2018-03-01", None), (DE, "2021-02-01", None)]),
    (58, CPL, SAL, [(S, "2019-07-01", None), (DE, "2022-11-01", None)]),
    (72, MAR, RET, [(S, "2013-01-01", None), (OB, "2017-09-01", None)]),
    (27, CEL, SAL, [(S, "2025-02-01", None)]),
    (30, CPL, SAL, [(S, "2023-06-01", None), (ED, "2024-03-08", 25)]),
    (34, MAR, SAL, [(S, "2022-01-01", None), (PI, "2022-01-01", None), (ED, "2022-11-04", 20)]),
    (49, MAR, DIR, [(S, "2018-01-01", None), (PI, "2018-01-01", None)]),
    (53, FAM, SAL, [(SF, "2020-03-01", None), (PI, "2020-03-01", None), (EB, "2018-09-12", 25)]),
    (28, CEL, SAL, [(PI, "2024-09-01", None)]),
    (32, CPL, FON, [(S, "2024-10-01", None)]),
    (48, MONO, SAL, [(SF, "2021-12-01", None), (PI, "2021-12-01", None)]),
    (55, MAR, FON, [(S, "2017-04-01", None), (PI, "2017-04-01", None), (OB, "2022-01-10", None)]),
    (26, CEL, SANS, [(S, "2025-09-01", None)]),
    (51, MAR, TNC, [(S, "2019-02-01", None), (PT, "2019-02-01", None), (ED, "2020-12-03", 20)]),
    (36, FAM, SAL, [(SF, "2021-07-01", None), (ED, "2021-05-17", 25), (PI, "2021-07-01", None)]),
    (61, MAR, RET, [(S, "2016-02-01", None), (DE, "2023-01-01", None)]),
    (44, CPL, SAL, [(S, "2022-03-01", None), (EB, "2022-01-14", 20)]),
    (54, MAR, DIR, [(S, "2017-06-01", None), (PI, "2017-06-01", None), (EB, "2016-10-05", 25)]),
    (39, CEL, TNA, [(S, "2023-09-01", None), (ED, "2024-02-20", 20)]),
]

PRENOMS = [
    "Julien", "Sabrina", "Karim", "Nathalie", "Olivier", "Claire", "Mathieu", "Aurélie", "Thierry", "Émilie",
    "Pascal", "Sophie", "Yann", "Laëtitia", "Cédric", "Manon", "Franck", "Agnès", "Hugo", "Delphine",
    "Rémi", "Corinne", "Bastien", "Lucie", "Didier", "Marion", "Ludovic", "Fabienne", "Samir", "Chloé",
    "Alain", "Élodie", "Vincent", "Nadia", "Gilles", "Pauline", "Jérôme", "Océane", "Patrick", "Camille",
    "Antoine", "Sylvie", "Maxime", "Isabelle", "Stéphane", "Léa", "Bruno", "Anaïs", "Romain", "Valérie",
]
NOMS = [
    "Aubertin", "Bellecour", "Chambard", "Dufresnoy", "Esteveny", "Fontaubert", "Garnaudel", "Haubourdin", "Isnardel",
    "Jolivard", "Kerbrat", "Lacombrade", "Maurinel", "Nivolet", "Ormeaux", "Pellerand", "Quenardel", "Rochemont",
    "Saugrain", "Tavernier-Lys", "Urbanel", "Vachelard", "Wattiaux", "Yvernel", "Zabrowski", "Amblard-Roy",
    "Bertholon", "Cassagnol", "Devillard", "Ebrard", "Ferrandier", "Gaudemard", "Hebrard-Lys", "Imbernon",
    "Jacquemoz", "Lavergnol", "Mazoyer-Bel", "Nerrière", "Olagnier", "Peyrolles", "Ravanel", "Soubeyrand",
    "Thibaudel", "Vallorcine", "Barnoud", "Chastagnol", "Duclaux-Roy", "Favrichon", "Grangeret", "Joubertin",
]
COMMENTAIRES = {
    2: "Souhaite renégocier son prêt en 2027",
    5: "Client parrainé, à rappeler après les fêtes",
    11: "Projet d'achat d'un second bien en 2027",
    12: "Naissance d'un enfant en début d'année",
    16: "Dirigeant de PME, souhaite revoir le capital de sa prévoyance",
    19: "Arrêt maladie en cours depuis fin novembre, à rappeler en janvier",
    25: "Départ en retraite envisagé dans deux ans",
    28: "Cherche à baisser sa cotisation de mutuelle",
    34: "Client fidèle depuis 2013",
    44: "Cherche un premier emploi, à recontacter au printemps",
}


def _echeance(souscription: date, annees: int | None) -> date:
    if annees:
        return souscription.replace(year=souscription.year + annees)
    anniversaire = souscription.replace(year=AUJOURD_HUI.year)
    if anniversaire <= AUJOURD_HUI:
        anniversaire = anniversaire.replace(year=AUJOURD_HUI.year + 1)
    return anniversaire


def _fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def lignes_clients() -> list[list[str]]:
    """Une ligne par contrat ; la référence interne se répète pour un client à plusieurs contrats."""
    lignes = []
    for n, (age, situation, statut, contrats) in enumerate(CLIENTS, start=1):
        for contrat, souscription, annees in contrats:
            d = date.fromisoformat(souscription)
            lignes.append([f"C-{n:04d}", str(age), situation, statut, contrat, _fr(d), _fr(_echeance(d, annees))])
    return lignes


def _csv(lignes: list[list[str]]) -> str:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="\r\n").writerows(lignes)
    return sortie.getvalue()


def ecrire_csv(chemin: Path, lignes: list[list[str]]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(b"\xef\xbb\xbf" + _csv(lignes).encode("utf-8"))  # UTF-8 avec BOM : s'ouvre bien dans Excel FR


def lignes_avec_noms() -> list[list[str]]:
    avec = [ENTETE + ["nom", "prenom", "commentaire"]]
    vus: set[str] = set()
    for ligne in lignes_clients():
        numero = int(ligne[0][2:])
        premiere = ligne[0] not in vus
        vus.add(ligne[0])
        avec.append(ligne + [
            NOMS[numero - 1], PRENOMS[numero - 1], COMMENTAIRES.get(numero, "") if premiere else "",
        ])
    return avec


def generer_pdf_texte(dossier: Path) -> None:
    for nom, donnees in EMPRUNTEUR.items():
        _devis_emprunteur(dossier / nom, donnees)
    for nom, donnees in SANTE.items():
        _tableau_sante(dossier / nom, donnees)


def main() -> int:
    generer_pdf_texte(DEMO / "devis")
    generer_scanne(DEMO / "devis" / "devis-scanne.pdf")
    ecrire_csv(MODELE, [ENTETE + COLONNES_CONSENTEMENT])
    ecrire_csv(DEMO / "fichier-clients-demo.csv", [ENTETE] + lignes_clients())
    ecrire_csv(DEMO / "fichier-clients-avec-noms.csv", lignes_avec_noms())
    # imports tardifs : chaque générateur de recrue importe ce module
    from demo_activites import generer_activites
    from demo_collectifs import generer_collectifs
    from demo_commissions import generer_commissions
    from demo_commissions_suivi import generer_suivi
    from demo_fonctions import generer_fonctions
    from demo_renouvellement import generer_renouvellement
    from demo_sinistres import generer_sinistres

    generer_commissions(DEMO / "commissions")
    generer_suivi(DEMO / "commissions")
    generer_activites()
    generer_collectifs()
    generer_renouvellement()
    generer_sinistres()
    generer_fonctions()  # après les autres : réutilise demo_commissions et les fichiers clients
    print("Pièces de démonstration reconstruites dans demo/ (modèles : skills/analyste-opportunites/assets/, "
          "skills/controleur-commissions/assets/ et skills/controleur-collectifs/assets/)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
