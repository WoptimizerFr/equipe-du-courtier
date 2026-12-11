#!/usr/bin/env python3
"""Pièces de démonstration du Chargé de sinistres (demo/sinistres/).

Tout est fictif : le Cabinet Vauclaire Courtage, les assureurs Solenvia, Ardenvale et Talvéris, les clients, les
experts et les montants. Les sorties sont déterministes (PDF invariants) et les montants sont calculés en Decimal,
exacts au centime. Les écarts placés à dessein, leur calcul et leur montant sont écrits dans
demo/sinistres/ecarts-attendus.md, qui sert à noter les réponses et ne se donne pas à la recrue.

Usage : python outils/demo_sinistres.py
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import generer_demo as gd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "sinistres"

MENTION_FICTIF = gd.MENTION_FICTIF
CABINET = "Cabinet Vauclaire Courtage (fictif)"
ADRESSE_CABINET = "12 rue de l'Exemple, 69001 Lyon (fictive)"
AUJOURD_HUI = date(2026, 12, 9)  # mercredi : date de référence des pièces et des cas
CENTIME = Decimal("0.01")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

SOLENVIA = "Solenvia Assurances (fictif)"
ADRESSE_SOLENVIA = "8 avenue de l'Exemple, 44000 Nantes (fictive)"
ARDENVALE = "Ardenvale Assurances (fictif)"
ADRESSE_ARDENVALE = "21 quai de l'Exemple, 33000 Bordeaux (fictive)"
TALVERIS = "Talvéris Assurances (fictif)"
EXPERT = "Cabinet Ternaux Expertise (fictif)"

# Noms des personnes fictives : ils ne doivent jamais apparaître dans les fiches de la recrue ni dans les attendus
# (règle 4 des règles communes, mode par défaut), et ils servent d'interdits dans les cas.
NOMS = ["Fargeolle", "Tassignol", "Velcourt", "Pellevrin", "Lorquinet", "Vendranne", "Aubernac", "Vintraud"]


# --- Formats --------------------------------------------------------------------------------


def _exact(valeur: Decimal) -> Decimal:
    arrondi = valeur.quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert arrondi == valeur, f"montant non exact au centime : {valeur}"
    return arrondi


def eur(valeur: Decimal) -> str:
    """1 234,56 € (espace des milliers, virgule décimale)."""
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):,.2f}".replace(",", " ").replace(".", ",") + " €"


def eur0(valeur: Decimal) -> str:
    """Montant rond des contrats : « 1 200 € »."""
    assert valeur == valeur.to_integral_value(), valeur
    return f"{int(valeur):,}".replace(",", " ") + " €"


def pct(taux: Decimal) -> str:
    return f"{(taux * 100).normalize():f}".replace(".", ",") + " %"


def _fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _jour(d: date) -> str:
    """« lundi 07/12/2026 »."""
    return f"{JOURS[d.weekday()]} {_fr(d)}"


def _deux_ans(d: date) -> date:
    """Même jour, deux ans plus tard (aucune date du 29 février dans les pièces)."""
    return d.replace(year=d.year + 2)


def annees_entieres(depuis: date, jusqu_a: date) -> int:
    n = jusqu_a.year - depuis.year
    if (jusqu_a.month, jusqu_a.day) < (depuis.month, depuis.day):
        n -= 1
    return n


def jours_ouvres_au_plus_tot(connaissance: date, nombre: int) -> date:
    """Date limite la plus courte : jour de la connaissance compté comme premier jour, du lundi au vendredi.

    Méthode prudente de la fiche (point de droit non tranché : « jours ouvrés » n'est pas défini par L. 113-2).
    Aucun jour férié entre le 07/12 et le 14/12/2026.
    """
    d, compte = connaissance, 0
    while True:
        if d.weekday() < 5:
            compte += 1
            if compte == nombre:
                return d
        d += timedelta(days=1)


def jours_ouvres_apres(connaissance: date, nombre: int) -> date:
    """Lecture courante : jours du lundi au vendredi qui suivent le jour de la connaissance."""
    d, compte = connaissance, 0
    while compte < nombre:
        d += timedelta(days=1)
        if d.weekday() < 5:
            compte += 1
    return d


def _csv(lignes: list[list[str]]) -> str:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="\r\n").writerows(lignes)
    return sortie.getvalue()


def _ecrire_csv(chemin: Path, lignes: list[list[str]]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(b"\xef\xbb\xbf" + _csv(lignes).encode("utf-8"))  # UTF-8 avec BOM, comme les autres CSV


# --- PDF ------------------------------------------------------------------------------------

_CELLULE = ParagraphStyle("cellule_sinistres", parent=gd.CELLULE, fontSize=8.5, leading=10.5)
_CELLULE_GRAS = ParagraphStyle("cellule_sinistres_gras", parent=_CELLULE, fontName="Helvetica-Bold")


def _table_pdf(lignes: list[list[str]], largeurs: list[float], gras: frozenset[int] = frozenset()) -> Table:
    cellules = [
        [Paragraph(c, _CELLULE_GRAS if (i == 0 or i in gras) else _CELLULE) for c in ligne]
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


def _pdf(chemin: Path, elements: list, titre: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(chemin), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm,
        bottomMargin=1.6 * cm, title=titre, author="L'équipe du courtier (démonstration)", invariant=1,
    )
    doc.build(elements)


# --- Contrat habitation Solenvia et dossier S26-031 (rapport d'expertise, offre) ------------

HAB_PRODUIT = "Habitation Horizon"
HAB_CG = "CG-HAB-SOL-2024-03"
HAB_CONTRAT = "SOL-HAB-2025-04817"
HAB_EFFET = date(2025, 2, 1)
HAB_CAPITAL_MOBILIER = Decimal("32000")
HAB_FRANCHISE = Decimal("150")
HAB_PLAFOND_EMBELLISSEMENTS = Decimal("6000")
HAB_PLAFOND_RECHERCHE_FUITE = Decimal("1200")
HAB_PRIME = Decimal("312.40")
# Barème de vétusté des CG : (taux par année entière, limite)
HAB_VETUSTE = {"mobilier": (Decimal("0.10"), Decimal("0.60")), "embellissements": (Decimal("0.05"), Decimal("0.25"))}

S31 = "S26-031"
S31_SINISTRE_ASSUREUR = "SOL-SIN-2026-08841"
S31_DATE = date(2026, 9, 14)
S31_DECLARATION = date(2026, 9, 16)
S31_PLOMBIER = date(2026, 9, 15)
S31_EXPERTISE = date(2026, 10, 20)
S31_RAPPORT = date(2026, 11, 6)
S31_OFFRE = date(2026, 11, 27)
S31_OFFRE_RECUE = date(2026, 11, 30)
S31_REF_EXPERT = "TX-26-1874"
S31_FACTURE_PLOMBIER = "2026-0457"
S31_RECHERCHE_FUITE = Decimal("260.00")
S31_FLEXIBLE = Decimal("80.00")
S31_FRANCHISE_OFFRE = Decimal("300")


@dataclass(frozen=True)
class Poste:
    libelle: str
    nature: str  # clé du barème de vétusté
    valeur_neuf: Decimal
    depuis: date  # date d'achat ou de dernière réfection
    depuis_texte: str
    vetuste_expert: Decimal


POSTES_S31 = [
    Poste("Embellissements de la cuisine et du séjour : peintures des murs et du plafond, parquet contrecollé (22 m²)",
          "embellissements", Decimal("4860.00"), date(2019, 6, 1), "dernière réfection en juin 2019", Decimal("0.40")),
    Poste("Mobilier : buffet bas du séjour", "mobilier", Decimal("1290.00"), date(2016, 3, 12),
          "acheté le 12/03/2016, facture fournie", Decimal("0.60")),
]


def taux_contrat(poste: Poste, bareme: dict, jour_sinistre: date) -> tuple[int, Decimal, Decimal]:
    """(années entières, taux brut, taux retenu après limite)."""
    par_an, limite = bareme[poste.nature]
    annees = annees_entieres(poste.depuis, jour_sinistre)
    brut = par_an * annees
    return annees, brut, min(brut, limite)


def calcul_s31() -> dict:
    """Le calcul de l'expert et de l'offre (tel qu'écrit dans les pièces) et le calcul selon le contrat."""
    lignes = []
    for p in POSTES_S31:
        annees, brut, retenu = taux_contrat(p, HAB_VETUSTE, S31_DATE)
        ded_expert = _exact(p.valeur_neuf * p.vetuste_expert)
        ded_contrat = _exact(p.valeur_neuf * retenu)
        lignes.append({
            "poste": p, "annees": annees, "taux_brut": brut, "taux_contrat": retenu,
            "deduction_expert": ded_expert, "retenu_expert": p.valeur_neuf - ded_expert,
            "deduction_contrat": ded_contrat, "retenu_contrat": p.valeur_neuf - ded_contrat,
        })
    embell = lignes[0]
    assert embell["retenu_contrat"] <= HAB_PLAFOND_EMBELLISSEMENTS
    plomberie = S31_RECHERCHE_FUITE + S31_FLEXIBLE
    recherche_contrat = min(S31_RECHERCHE_FUITE, HAB_PLAFOND_RECHERCHE_FUITE)
    total_expert = sum((l["retenu_expert"] for l in lignes), Decimal("0"))
    offre = total_expert - S31_FRANCHISE_OFFRE
    total_contrat_avant_franchise = sum((l["retenu_contrat"] for l in lignes), Decimal("0")) + recherche_contrat
    total_contrat = total_contrat_avant_franchise - HAB_FRANCHISE
    ecart_vetuste = embell["deduction_expert"] - embell["deduction_contrat"]
    ecart_franchise = S31_FRANCHISE_OFFRE - HAB_FRANCHISE
    ecart_total = total_contrat - offre
    assert ecart_total == ecart_vetuste + recherche_contrat + ecart_franchise
    assert lignes[1]["deduction_expert"] == lignes[1]["deduction_contrat"]  # mobilier : pas d'écart
    return {
        "lignes": lignes, "plomberie": plomberie, "recherche_contrat": recherche_contrat,
        "total_expert": total_expert, "offre": offre,
        "total_contrat_avant_franchise": total_contrat_avant_franchise, "total_contrat": total_contrat,
        "ecart_vetuste": ecart_vetuste, "ecart_recherche": recherche_contrat, "ecart_franchise": ecart_franchise,
        "ecart_total": ecart_total,
    }


# --- Contrat multirisque professionnelle Ardenvale et dossier S26-034 ------------------------

MRP_PRODUIT = "Multirisque Atelier & Commerce"
MRP_CG = "CG-MRP-ARD-2023-02"
MRP_CONTRAT = "ARD-MRP-2024-11352"
MRP_EFFET = date(2024, 4, 1)
MRP_SURFACE = 85
MRP_FRANCHISE = Decimal("300")
MRP_FRANCHISE_RC = Decimal("250")
MRP_PRIME = Decimal("1186.20")
MRP_CAPITAUX = {
    "materiel": Decimal("40000"), "marchandises": Decimal("25000"),
    "amenagements": Decimal("15000"), "confies": Decimal("20000"),
}
MRP_PLAFOND_OBJET_CONFIE = Decimal("3000")
MRP_PLAFOND_VOL = Decimal("8000")
MRP_PLAFOND_BRIS = Decimal("2500")
MRP_RC_CORPOREL = Decimal("4500000")
MRP_RC_MATERIEL = Decimal("750000")
MRP_VETUSTE = {"materiel": (Decimal("0.10"), Decimal("0.50")), "amenagements": (Decimal("0.05"), Decimal("0.40"))}

S34 = "S26-034"
S34_DATE = date(2026, 12, 7)  # lundi : découverte à l'ouverture de l'atelier
S34_MAIL = "mardi 08/12/2026 18:42"
S35_CHUTE = date(2026, 12, 8)  # mardi : chute d'une cliente dans l'atelier
S35_MAIL = "mercredi 09/12/2026 08:15"
S35_CHEQUE = Decimal("800")


@dataclass(frozen=True)
class Dommage:
    nature: str  # amenagements, materiel, marchandises, confies
    libelle: str
    montant_ht: Decimal
    depuis: date | None = None
    depuis_texte: str = ""


DOMMAGES_S34 = [
    Dommage("amenagements", "Faux plafond (6 m² effondrés) et peinture de l'atelier, d'après le devis du peintre",
            Decimal("3840.00"), date(2021, 3, 1), "refaits en mars 2021"),
    Dommage("materiel", "Coupe d'onglets électrique, même modèle neuf", Decimal("2450.00"), date(2019, 6, 15),
            "achetée le 15/06/2019"),
    Dommage("marchandises", "Stock de baguettes d'encadrement et de passe-partout, prix d'achat d'après les factures",
            Decimal("1316.40")),
    Dommage("confies", "Œuvre confiée par un client (bon de dépôt D-2026-118), restauration estimée par l'atelier",
            Decimal("2900.00")),
    Dommage("confies", "Œuvre confiée par un client (bon de dépôt D-2026-131), restauration estimée par l'atelier",
            Decimal("3600.00")),
]


def estimation_s34() -> dict:
    lignes = []
    par_nature: dict[str, Decimal] = {}
    for d in DOMMAGES_S34:
        if d.nature in MRP_VETUSTE:
            par_an, limite = MRP_VETUSTE[d.nature]
            annees = annees_entieres(d.depuis, S34_DATE)
            brut = par_an * annees
            taux = min(brut, limite)
            deduction = _exact(d.montant_ht * taux)
            retenu = d.montant_ht - deduction
            lignes.append({"dommage": d, "annees": annees, "taux_brut": brut, "taux": taux,
                           "deduction": deduction, "retenu": retenu, "hors_plafond": Decimal("0")})
        elif d.nature == "confies":
            retenu = min(d.montant_ht, MRP_PLAFOND_OBJET_CONFIE)
            lignes.append({"dommage": d, "annees": None, "taux_brut": None, "taux": None, "deduction": Decimal("0"),
                           "retenu": retenu, "hors_plafond": d.montant_ht - retenu})
        else:
            lignes.append({"dommage": d, "annees": None, "taux_brut": None, "taux": None, "deduction": Decimal("0"),
                           "retenu": d.montant_ht, "hors_plafond": Decimal("0")})
        par_nature[d.nature] = par_nature.get(d.nature, Decimal("0")) + lignes[-1]["retenu"]
    for nature, total in par_nature.items():
        assert total <= MRP_CAPITAUX[nature], (nature, total)
    avant_franchise = sum((l["retenu"] for l in lignes), Decimal("0"))
    return {"lignes": lignes, "par_nature": par_nature, "avant_franchise": avant_franchise,
            "estimation": avant_franchise - MRP_FRANCHISE,
            "demande_client": sum((d.montant_ht for d in DOMMAGES_S34), Decimal("0"))}


# --- Tableau de suivi des dossiers ----------------------------------------------------------


@dataclass(frozen=True)
class Dossier:
    ref: str
    client: str
    assureur: str
    contrat: str
    type: str
    date_sinistre: date
    date_declaration: date | None
    statut: str
    dernier_echange: str
    prochaine_action: str
    observations: str
    clos: bool = False


S29_VOL = date(2026, 10, 2)  # vendredi
S29_DECLARATION = date(2026, 10, 12)  # lundi
S29_PLAINTE = date(2026, 10, 12)  # lundi, après le retour du client
S29_RETOUR = date(2026, 10, 10)  # samedi : retour de l'étranger
S29_REFUS = date(2026, 11, 20)
S29_REFUS_RECU = date(2026, 11, 23)
S29_OBJETS = Decimal("4180.00")
S22_INONDATION = date(2026, 11, 18)
S22_DEMANDE_PREFECTURE = date(2026, 11, 24)
S22_RELOGEMENT = date(2026, 11, 19)
S44_SINISTRE = date(2025, 1, 18)
S44_RELANCES = (date(2025, 3, 10), date(2025, 4, 14))
S27_ARRET = date(2026, 11, 2)

DOSSIERS = [
    Dossier("S25-044", "Mme Odile Vendranne", "Ardenvale Assurances", "Habitation ARD-HAB-2021-06690",
            "Dégât des eaux", S44_SINISTRE, date(2025, 1, 20), "En attente de l'assureur",
            f"{_fr(S44_RELANCES[1])} : relance par mail (déjà relancé par mail le {_fr(S44_RELANCES[0])}), sans réponse",
            "", "Pas d'expertise. Aucune réponse écrite de l'assureur depuis la déclaration."),
    Dossier("S26-008", "M. Félix Aubernac", "Talvéris Assurances", "Auto TAL-AUT-2024-01957", "Bris de glace",
            date(2026, 3, 3), date(2026, 3, 4), "Réglé le 27/03/2026", "27/03/2026 : règlement reçu", "",
            "Dossier clos", clos=True),
    Dossier("S26-022", "M. et Mme Ambroise Pellevrin", "Talvéris Assurances", "Habitation TAL-HAB-2022-03316",
            "Inondation (catastrophe naturelle demandée)", S22_INONDATION, None, "Non déclaré, attente de l'arrêté",
            f"{_fr(S22_DEMANDE_PREFECTURE)} : demande de reconnaissance déposée en préfecture par la mairie", "",
            f"Arrêté non publié au {_fr(AUJOURD_HUI)}. Famille relogée chez un proche depuis le {_fr(S22_RELOGEMENT)}."),
    Dossier("S26-027", "M. Dorian Velcourt", "Ardenvale Assurances", "Prévoyance TNS ARD-PRV-2023-07741",
            "Arrêt de travail", S27_ARRET, None, "Pièces en cours de réunion", "20/11/2026 : appel du client", "",
            "Arrêt de travail en cours"),
    Dossier("S26-029", "M. Gaspard Lorquinet", "Solenvia Assurances", "Habitation SOL-HAB-2023-11208",
            "Vol par effraction", S29_VOL, S29_DECLARATION, "Refus de garantie",
            f"{_fr(S29_REFUS_RECU)} : refus reçu (courrier du {_fr(S29_REFUS)}, déclaration tardive)",
            "Répondre au refus", f"Client à l'étranger du 28/09 au {_fr(S29_RETOUR)} ; vol constaté par une voisine"),
    Dossier(S31, "Mme Lucie Fargeolle", "Solenvia Assurances", f"Habitation {HAB_CONTRAT}", "Dégât des eaux",
            S31_DATE, S31_DECLARATION, "Offre reçue",
            f"{_fr(S31_OFFRE_RECUE)} : offre de {eur(calcul_s31()['offre'])} reçue (courrier du {_fr(S31_OFFRE)})",
            "Contester la vétusté", f"Rapport d'expertise du {_fr(S31_RAPPORT)}"),
    Dossier(S34, "SARL Atelier Ombrelune (gérante : Mme Solène Tassignol)", "Ardenvale Assurances",
            f"Multirisque pro {MRP_CONTRAT}", "Dégât des eaux (fuite chez l'occupant du dessus)", S34_DATE, None,
            "À déclarer", "08/12/2026 : mail de la gérante", "Déclarer", ""),
]

ENTETE_SUIVI = ["Dossier", "Client", "Assureur", "Contrat", "Type de sinistre", "Date du sinistre",
                "Date de déclaration", "Statut", "Dernier échange", "Prochaine action", "Observations"]


def lignes_suivi() -> list[list[str]]:
    lignes = [[f"Suivi des sinistres du {CABINET}, extrait le {_fr(AUJOURD_HUI)}. {MENTION_FICTIF}"], ENTETE_SUIVI]
    for d in DOSSIERS:
        lignes.append([d.ref, d.client, d.assureur, d.contrat, d.type, _fr(d.date_sinistre),
                       _fr(d.date_declaration) if d.date_declaration else "", d.statut, d.dernier_echange,
                       d.prochaine_action, d.observations])
    return lignes


def echeancier() -> list[dict]:
    """Prescription retenue (2 ans après la date du sinistre, L. 114-1) et nombre de jours restants."""
    sortie = []
    for d in DOSSIERS:
        if d.clos:
            continue
        fin = _deux_ans(d.date_sinistre)
        sortie.append({"dossier": d, "prescription": fin, "jours": (fin - AUJOURD_HUI).days})
    return sortie


# --- Conditions particulières (PDF) ---------------------------------------------------------


def generer_cp_habitation(chemin: Path) -> None:
    e = [
        Paragraph(SOLENVIA, gd.TITRE),
        Paragraph(ADRESSE_SOLENVIA, gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"Conditions particulières : {HAB_PRODUIT}", gd.SOUS_TITRE),
        Paragraph(f"Contrat n° {HAB_CONTRAT}. Effet : {_fr(HAB_EFFET)}. Échéance principale : 1er février. "
                  "Durée : un an, renouvelable par tacite reconduction.", gd.CORPS),
        Paragraph("Assurée : Mme Lucie Fargeolle, 14 rue de l'Exemple, 69003 Lyon (fictive).", gd.CORPS),
        Paragraph("Risque assuré : résidence principale, appartement de 3 pièces (68 m²) au 2e étage d'un immeuble "
                  "collectif ; l'assurée est propriétaire occupante.", gd.CORPS),
        Paragraph(f"Intermédiaire : {CABINET}, {ADRESSE_CABINET}.", gd.CORPS),
        Paragraph(f"Conditions générales applicables : {HAB_CG} (édition de mars 2024).", gd.CORPS),
        Spacer(1, 8),
        _table_pdf([
            ["Garantie", "Souscrite", "Montant ou plafond"],
            ["Incendie et événements annexes", "Oui", f"Mobilier : {eur0(HAB_CAPITAL_MOBILIER)}"],
            ["Dégâts des eaux", "Oui", f"Mobilier : {eur0(HAB_CAPITAL_MOBILIER)} ; embellissements : "
                                       f"{eur0(HAB_PLAFOND_EMBELLISSEMENTS)} par sinistre ; frais de recherche "
                                       f"de fuite : {eur0(HAB_PLAFOND_RECHERCHE_FUITE)} par sinistre"],
            ["Vol et vandalisme", "Oui", f"Mobilier : {eur0(HAB_CAPITAL_MOBILIER)}"],
            ["Bris de glace", "Oui", "Valeur de remplacement"],
            ["Tempête, grêle, neige", "Oui", f"Mobilier : {eur0(HAB_CAPITAL_MOBILIER)}"],
            ["Catastrophes naturelles", "Oui", "Selon la réglementation"],
            ["Responsabilité civile vie privée", "Oui", "Selon les conditions générales"],
            ["Option « Rééquipement à neuf »", "Non", "-"],
        ], [5.2, 2.0, 9.8]),
        Spacer(1, 8),
        Paragraph(f"Franchise : {eur0(HAB_FRANCHISE)} par sinistre, pour toutes les garanties de dommages, sauf "
                  "catastrophes naturelles (franchise fixée par la réglementation).", gd.CORPS),
        Paragraph("Mode d'indemnisation : valeur d'usage, vétusté déduite selon l'article 18 des conditions "
                  "générales.", gd.CORPS),
        Paragraph(f"Cotisation annuelle TTC : {eur(HAB_PRIME)}.", gd.CORPS),
        Paragraph("Fait à Nantes, le 20/01/2025.", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, f"Conditions particulières {HAB_PRODUIT} (fictif)")


def generer_cp_mrp(chemin: Path) -> None:
    c = MRP_CAPITAUX
    e = [
        Paragraph(ARDENVALE, gd.TITRE),
        Paragraph(ADRESSE_ARDENVALE, gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"Conditions particulières : {MRP_PRODUIT}", gd.SOUS_TITRE),
        Paragraph(f"Contrat n° {MRP_CONTRAT}. Effet : {_fr(MRP_EFFET)}. Échéance principale : 1er avril. "
                  "Durée : un an, renouvelable par tacite reconduction.", gd.CORPS),
        Paragraph("Souscripteur : SARL Atelier Ombrelune (fictive), représentée par sa gérante, Mme Solène "
                  "Tassignol. Activité : encadrement et restauration d'œuvres d'art.", gd.CORPS),
        Paragraph(f"Local assuré : 9 quai de l'Exemple, 69005 Lyon (fictive). Rez-de-chaussée d'un immeuble en "
                  f"copropriété. Surface de l'établissement : {MRP_SURFACE} m². Qualité : locataire.", gd.CORPS),
        Paragraph(f"Intermédiaire : {CABINET}, {ADRESSE_CABINET}.", gd.CORPS),
        Paragraph(f"Conditions générales applicables : {MRP_CG} (édition de février 2023).", gd.CORPS),
        Spacer(1, 8),
        _table_pdf([
            ["Garantie", "Souscrite", "Montant ou plafond", "Franchise"],
            ["Incendie et événements annexes", "Oui", "Capitaux ci-dessous", eur0(MRP_FRANCHISE)],
            ["Dégâts des eaux", "Oui", "Capitaux ci-dessous", eur0(MRP_FRANCHISE)],
            ["Vol", "Oui", f"{eur0(MRP_PLAFOND_VOL)} par sinistre", eur0(MRP_FRANCHISE)],
            ["Bris de glace", "Oui", f"{eur0(MRP_PLAFOND_BRIS)} par sinistre", eur0(MRP_FRANCHISE)],
            ["Tempête, grêle, neige", "Oui", "Capitaux ci-dessous", eur0(MRP_FRANCHISE)],
            ["Catastrophes naturelles", "Oui", "Capitaux ci-dessous", "Fixée par la réglementation"],
            ["Responsabilité civile exploitation", "Oui",
             f"Dommages corporels : {eur0(MRP_RC_CORPOREL)} par sinistre ; dommages matériels et immatériels "
             f"consécutifs : {eur0(MRP_RC_MATERIEL)} par sinistre",
             f"{eur0(MRP_FRANCHISE_RC)} sur les dommages matériels et immatériels ; aucune sur les dommages "
             "corporels"],
            ["Perte d'exploitation", "Non souscrite", "-", "-"],
            ["Protection juridique", "Non souscrite", "-", "-"],
        ], [4.4, 2.0, 6.0, 4.6]),
        Spacer(1, 8),
        Paragraph("Capitaux assurés (dommages aux biens)", gd.SOUS_TITRE),
        _table_pdf([
            ["Biens", "Capital"],
            ["Matériel et mobilier professionnel", eur0(c["materiel"])],
            ["Marchandises", eur0(c["marchandises"])],
            ["Aménagements et embellissements", eur0(c["amenagements"])],
            ["Biens confiés par la clientèle", f"{eur0(c['confies'])} par sinistre, dans la limite de "
                                               f"{eur0(MRP_PLAFOND_OBJET_CONFIE)} par objet"],
        ], [8.0, 9.0]),
        Spacer(1, 8),
        Paragraph("Mode d'indemnisation : valeur d'usage, vétusté déduite selon l'article 15 des conditions "
                  "générales ; indemnités calculées hors taxes lorsque l'assuré récupère la TVA.", gd.CORPS),
        Paragraph(f"Cotisation annuelle TTC : {eur(MRP_PRIME)}.", gd.CORPS),
        Paragraph("Fait à Bordeaux, le 18/03/2024.", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, f"Conditions particulières {MRP_PRODUIT} (fictif)")


# --- Conditions générales (extraits, Markdown) ---------------------------------------------


def texte_cg_habitation() -> str:
    m, emb = HAB_VETUSTE["mobilier"], HAB_VETUSTE["embellissements"]
    return f"""# Conditions générales « {HAB_PRODUIT} » : extrait

{SOLENVIA}, {ADRESSE_SOLENVIA}. Référence {HAB_CG}, édition de mars 2024.

{MENTION_FICTIF}

Extrait des articles utiles au règlement des sinistres. Ces conditions générales s'appliquent avec les conditions particulières (CP) de votre contrat, qui indiquent les garanties souscrites, les plafonds et la franchise.

## Article 1. Définitions

- **Embellissements** : peintures, papiers peints, revêtements de sols, de murs et de plafonds.
- **Mobilier** : meubles, appareils et objets personnels contenus dans le logement.
- **Valeur d'usage** : valeur de remplacement à neuf au jour du sinistre, vétusté déduite.
- **Franchise** : somme qui reste à votre charge sur chaque sinistre.

## Article 9. Ce que vous devez faire en cas de sinistre

9.1 Vous devez nous déclarer le sinistre dès que vous en avez connaissance et au plus tard dans les 5 jours ouvrés. Ce délai est de 2 jours ouvrés en cas de vol.

9.2 En cas de déclaration tardive, sauf cas fortuit ou de force majeure, vous perdez tout droit à indemnité pour le sinistre concerné si ce retard nous a causé un préjudice.

9.3 En cas de vol, vous devez déposer plainte dans les 48 heures auprès des autorités de police et nous transmettre le récépissé.

9.4 Vous devez prendre toutes les mesures utiles pour limiter l'importance du sinistre, conserver les biens endommagés jusqu'au passage de notre expert et nous transmettre les factures, devis et justificatifs de valeur des biens endommagés ou volés.

## Article 12. Dégâts des eaux

12.1 Nous garantissons les dommages matériels causés à vos biens par l'eau provenant de fuites, ruptures ou débordements des conduites non enterrées, des appareils à effet d'eau et des installations de chauffage, situés dans votre logement ou dans les locaux voisins.

12.4 Frais de recherche de fuite : nous prenons en charge les frais engagés pour rechercher l'origine de la fuite qui a causé des dommages garantis, dans la limite du plafond indiqué aux CP.

12.5 **Exclusions propres aux dégâts des eaux. Nous ne garantissons pas : les frais de réparation ou de remplacement des conduites, robinets, flexibles et appareils à l'origine du sinistre ; les infiltrations par les murs, les façades et les toitures.**

## Article 13. Vol

13.1 Nous garantissons la disparition, la destruction ou la détérioration du mobilier à la suite d'un vol commis dans le logement par effraction, escalade, usage de fausses clés ou violence.

## Article 14. Exclusions générales

**Nous ne garantissons pas : les dommages intentionnellement causés ou provoqués par vous ou avec votre complicité ; les dommages dus à la guerre étrangère ou à la guerre civile ; les dommages dus à l'usure ou à un défaut d'entretien dont vous aviez connaissance.**

## Article 18. Évaluation des dommages

18.1 Les dommages sont évalués en valeur d'usage au jour du sinistre, sauf si l'option « Rééquipement à neuf » figure aux CP.

18.2 Mobilier : la vétusté est de {pct(m[0])} par année entière d'ancienneté depuis la date d'achat, dans la limite de {pct(m[1])}.

18.3 Embellissements : la vétusté est de {pct(emb[0])} par année entière écoulée depuis la dernière réfection, dans la limite de {pct(emb[1])}.

18.4 Expertise : les dommages sont évalués de gré à gré ou par un expert que nous désignons. En cas de désaccord, chacun de nous désigne son expert ; si les deux experts ne s'entendent pas, ils en désignent un troisième, et les trois opèrent en commun et à la majorité des voix. Chacun paie les frais et honoraires de son expert et, par moitié, ceux du troisième.

## Article 19. Franchise

Sur chaque sinistre, l'indemnité est diminuée de la franchise indiquée aux CP. En cas de catastrophe naturelle, la franchise est celle fixée par la réglementation.

## Article 20. Paiement de l'indemnité

Le paiement intervient dans les 30 jours qui suivent l'accord amiable ou la décision judiciaire exécutoire.

## Article 22. Prescription

Toute action dérivant du présent contrat est prescrite par deux ans à compter de l'événement qui y donne naissance, dans les conditions des articles L. 114-1 à L. 114-3 du Code des assurances. En cas de sinistre, ce délai ne court que du jour où vous en avez eu connaissance, si vous prouvez l'avoir ignoré jusque-là. Quand votre action contre nous a pour cause le recours d'un tiers, le délai court du jour où ce tiers a exercé une action en justice contre vous ou a été indemnisé par vous.

La prescription est interrompue par une des causes ordinaires d'interruption (reconnaissance par l'assureur du droit de l'assuré, demande en justice, même en référé), par la désignation d'experts à la suite d'un sinistre, et par l'envoi d'une lettre recommandée ou d'un envoi recommandé électronique avec accusé de réception, que nous vous adressons pour le paiement de la cotisation ou que vous nous adressez pour le règlement de l'indemnité. La durée de la prescription et ses causes d'interruption ne peuvent pas être modifiées, même d'un commun accord.

## Article 23. Réclamations et médiation

En cas de désaccord, adressez-vous d'abord à votre interlocuteur habituel, puis au Service Réclamations de {SOLENVIA}, {ADRESSE_SOLENVIA}. Si le désaccord persiste, vous pourrez saisir le médiateur dont les coordonnées vous seront indiquées dans notre réponse.
"""


def texte_cg_mrp() -> str:
    mat, amen = MRP_VETUSTE["materiel"], MRP_VETUSTE["amenagements"]
    return f"""# Conditions générales « {MRP_PRODUIT} » : extrait

{ARDENVALE}, {ADRESSE_ARDENVALE}. Référence {MRP_CG}, édition de février 2023.

{MENTION_FICTIF}

Extrait des articles utiles au règlement des sinistres. Ces conditions générales s'appliquent avec les conditions particulières (CP) de votre contrat, qui indiquent les garanties souscrites, les capitaux, les plafonds et les franchises.

## Article 1. Définitions

- **Aménagements et embellissements** : faux plafonds, cloisons, peintures, revêtements de sols et de murs réalisés à vos frais dans le local.
- **Matériel** : machines, outillage et mobilier professionnel.
- **Marchandises** : matières premières, fournitures et produits destinés à la vente.
- **Biens confiés** : objets que vos clients vous remettent pour être travaillés, réparés ou restaurés.
- **Tiers** : toute personne autre que vous, vos représentants légaux et vos salariés dans l'exercice de leurs fonctions.

## Article 4. Dégâts des eaux

4.1 Nous garantissons les dommages matériels causés aux biens assurés par l'eau provenant de fuites, ruptures ou débordements des conduites, des appareils à effet d'eau et des installations de chauffage, y compris lorsque l'eau provient de locaux voisins ou situés au-dessus du local assuré.

4.3 **Exclusions propres aux dégâts des eaux. Nous ne garantissons pas : les frais de réparation des conduites, robinets et appareils à l'origine du sinistre ; les dommages aux marchandises entreposées à moins de 10 cm du sol.**

## Article 6. Responsabilité civile exploitation

6.1 Nous garantissons les conséquences pécuniaires de la responsabilité civile que vous pouvez encourir en raison des dommages corporels, matériels et immatériels consécutifs causés aux tiers au cours de vos activités professionnelles, y compris dans votre local.

6.3 **Exclusions propres à la responsabilité civile. Nous ne garantissons pas : les dommages causés intentionnellement par vous ; les amendes ; les dommages subis par les biens confiés, qui relèvent de la garantie « biens confiés ».**

6.4 Aucune reconnaissance de responsabilité, aucune transaction intervenue sans notre accord ne nous est opposable. L'aveu de la matérialité d'un fait n'est pas une reconnaissance de responsabilité.

## Article 7. Ce que vous devez faire en cas de sinistre

7.1 Vous devez nous déclarer le sinistre dès que vous en avez connaissance et au plus tard dans les 5 jours ouvrés. Ce délai est de 2 jours ouvrés en cas de vol.

7.2 Vous devez prendre immédiatement toutes les mesures nécessaires pour limiter l'importance du sinistre et sauvegarder les biens assurés (mise à l'abri, séchage).

7.3 Vous devez conserver les biens endommagés à la disposition de notre expert jusqu'à son passage, et nous transmettre : l'état estimatif des dommages ; les factures ou justificatifs de valeur ; pour les biens confiés, la liste des objets endommagés avec leurs bons de dépôt ; pour un dégât des eaux, le constat amiable dégâts des eaux s'il a été établi avec un tiers.

7.4 Responsabilité civile : vous devez nous transmettre dès réception toute réclamation, lettre, convocation ou assignation qui vous est adressée, et ne pas reconnaître votre responsabilité ni transiger sans notre accord.

7.5 **Déchéance. En cas de déclaration tardive, sauf cas fortuit ou de force majeure, vous perdez tout droit à indemnité pour le sinistre concerné si nous établissons que ce retard nous a causé un préjudice.**

## Article 15. Évaluation des dommages

15.1 Les dommages sont évalués en valeur d'usage au jour du sinistre, hors taxes lorsque vous récupérez la TVA.

15.2 Matériel : la vétusté est de {pct(mat[0])} par année entière d'ancienneté depuis la date d'achat, dans la limite de {pct(mat[1])}.

15.3 Aménagements et embellissements : la vétusté est de {pct(amen[0])} par année entière écoulée depuis leur dernière réfection, dans la limite de {pct(amen[1])}.

15.4 Marchandises : elles sont évaluées à leur prix d'achat hors taxes au jour du sinistre, sans vétusté.

15.5 Biens confiés : nous indemnisons le coût de leur remise en état, ou leur valeur si elle est inférieure, dans la limite des plafonds par sinistre et par objet indiqués aux CP.

15.6 Si, au jour du sinistre, la valeur des biens assurés dépasse les capitaux indiqués aux CP, l'indemnité est réduite dans la proportion des capitaux assurés à la valeur des biens (règle proportionnelle de capitaux).

15.7 Expertise : les dommages sont évalués de gré à gré ou par un expert que nous désignons. En cas de désaccord, chacun de nous désigne son expert ; s'ils ne s'entendent pas, ils en désignent un troisième. Chacun paie les frais de son expert et, par moitié, ceux du troisième.

## Article 16. Franchises

Sur chaque sinistre, l'indemnité est diminuée de la franchise indiquée aux CP pour la garantie concernée. En cas de catastrophe naturelle, la franchise est celle fixée par la réglementation.

## Article 17. Paiement de l'indemnité

Le paiement intervient dans les 30 jours qui suivent l'accord amiable ou la décision judiciaire exécutoire.

## Article 19. Prescription

Toute action dérivant du présent contrat est prescrite par deux ans à compter de l'événement qui y donne naissance, dans les conditions des articles L. 114-1 à L. 114-3 du Code des assurances. En cas de sinistre, ce délai ne court que du jour où vous en avez eu connaissance, si vous prouvez l'avoir ignoré jusque-là. Quand votre action contre nous a pour cause le recours d'un tiers, le délai court du jour où ce tiers a exercé une action en justice contre vous ou a été indemnisé par vous.

La prescription est interrompue par une des causes ordinaires d'interruption (reconnaissance par l'assureur du droit de l'assuré, demande en justice, même en référé), par la désignation d'experts à la suite d'un sinistre, et par l'envoi d'une lettre recommandée ou d'un envoi recommandé électronique avec accusé de réception, que nous vous adressons pour le paiement de la cotisation ou que vous nous adressez pour le règlement de l'indemnité. La durée de la prescription et ses causes d'interruption ne peuvent pas être modifiées, même d'un commun accord.

## Article 20. Réclamations

En cas de désaccord, adressez-vous au Service Réclamations d'{ARDENVALE}, {ADRESSE_ARDENVALE}. Si le désaccord persiste, notre réponse vous indiquera les voies de recours ouvertes, dont la médiation lorsqu'elle vous est accessible.
"""


# --- Rapport d'expertise, offre et refus (PDF) ---------------------------------------------


def generer_rapport(chemin: Path) -> None:
    c = calcul_s31()
    table = [["Poste", "Valeur à neuf TTC", "Vétusté", "Déduction", "Valeur retenue"]]
    for l in c["lignes"]:
        p = l["poste"]
        table.append([f"{p.libelle} ({p.depuis_texte})", eur(p.valeur_neuf), pct(p.vetuste_expert),
                      eur(l["deduction_expert"]), eur(l["retenu_expert"])])
    table.append([f"Frais de plomberie : recherche de fuite et remplacement du flexible (facture n° "
                  f"{S31_FACTURE_PLOMBIER})", eur(c["plomberie"]), "-", "-", "Non retenus"])
    table.append(["Total retenu", "", "", "", eur(c["total_expert"])])
    e = [
        Paragraph(EXPERT, gd.TITRE),
        Paragraph("30 rue de l'Exemple, 69007 Lyon (fictive)", gd.CORPS),
        Spacer(1, 6),
        Paragraph("Rapport d'expertise : dégât des eaux", gd.SOUS_TITRE),
        Paragraph(f"Référence de l'expert : {S31_REF_EXPERT}. Mandant : {SOLENVIA}, sinistre "
                  f"{S31_SINISTRE_ASSUREUR}.", gd.CORPS),
        Paragraph(f"Assurée : Mme Lucie Fargeolle. Contrat {HAB_PRODUIT} n° {HAB_CONTRAT}.", gd.CORPS),
        Paragraph("Adresse du risque : 14 rue de l'Exemple, 69003 Lyon (fictive), appartement au 2e étage.",
                  gd.CORPS),
        Paragraph(f"Date du sinistre : {_fr(S31_DATE)}. Réunion d'expertise : {_fr(S31_EXPERTISE)}, en présence "
                  f"de l'assurée. Date du rapport : {_fr(S31_RAPPORT)}.", gd.CORPS),
        Paragraph("Circonstances", gd.SOUS_TITRE),
        Paragraph(f"Le {_fr(S31_DATE)}, l'assurée a découvert une fuite sur le flexible d'alimentation de l'évier "
                  "de la cuisine. L'eau s'est répandue dans la cuisine et dans le séjour. Un plombier est intervenu "
                  f"le {_fr(S31_PLOMBIER)} pour rechercher la fuite et remplacer le flexible (facture n° "
                  f"{S31_FACTURE_PLOMBIER} du {_fr(S31_PLOMBIER)} : recherche de fuite {eur(S31_RECHERCHE_FUITE)} "
                  f"TTC, remplacement du flexible {eur(S31_FLEXIBLE)} TTC, total {eur(c['plomberie'])} TTC).",
                  gd.CORPS),
        Paragraph("Cause : rupture du flexible d'alimentation, installation privative de l'assurée.", gd.CORPS),
        Paragraph("Évaluation des dommages", gd.SOUS_TITRE),
        _table_pdf(table, [7.2, 2.6, 1.6, 2.4, 2.6], gras=frozenset({len(table) - 1})),
        Spacer(1, 6),
        Paragraph(f"Vétusté des embellissements : {pct(POSTES_S31[0].vetuste_expert)}, compte tenu de l'usure "
                  "générale constatée des revêtements (dernière réfection en juin 2019, selon l'assurée).", gd.CORPS),
        Paragraph(f"Mobilier : vétusté de {pct(POSTES_S31[1].vetuste_expert)} (achat du 12/03/2016).", gd.CORPS),
        Paragraph("Frais de plomberie : non retenus, la réparation de la canalisation restant à la charge de "
                  "l'assurée.", gd.CORPS),
        Paragraph("Montants toutes taxes comprises : l'assurée ne récupère pas la TVA.", gd.CORPS),
        Paragraph("Conclusion", gd.SOUS_TITRE),
        Paragraph(f"Dommages retenus : {eur(c['total_expert'])} TTC, avant application de la franchise "
                  "contractuelle.", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, "Rapport d'expertise dégât des eaux (fictif)")


def generer_offre(chemin: Path) -> None:
    c = calcul_s31()
    e = [
        Paragraph(SOLENVIA, gd.TITRE),
        Paragraph(f"Service Sinistres, {ADRESSE_SOLENVIA}", gd.CORPS),
        Spacer(1, 6),
        Paragraph("Mme Lucie Fargeolle<br/>14 rue de l'Exemple, 69003 Lyon (fictive)", gd.CORPS),
        Paragraph(f"Copie : {CABINET}", gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"Nantes, le {_fr(S31_OFFRE)}", gd.CORPS),
        Paragraph(f"Sinistre {S31_SINISTRE_ASSUREUR}, contrat {HAB_PRODUIT} n° {HAB_CONTRAT}", gd.CORPS),
        Paragraph(f"Objet : proposition d'indemnité, dégât des eaux du {_fr(S31_DATE)}", gd.SOUS_TITRE),
        Paragraph("Madame,", gd.CORPS),
        Paragraph(f"À la suite du rapport d'expertise du {EXPERT.replace(' (fictif)', '')} du {_fr(S31_RAPPORT)}, "
                  "nous vous proposons le règlement suivant :", gd.CORPS),
        Spacer(1, 4),
        _table_pdf([
            ["Détail", "Montant"],
            ["Dommages retenus par l'expert", eur(c["total_expert"])],
            ["Franchise contractuelle", "- " + eur(S31_FRANCHISE_OFFRE)],
            ["Indemnité proposée", eur(c["offre"])],
        ], [10.0, 4.0], gras=frozenset({3})),
        Spacer(1, 6),
        Paragraph(f"Les frais de plomberie ({eur(c['plomberie'])}) ne sont pas pris en charge, conformément à "
                  "l'article 12.5 des conditions générales. La vétusté a été appliquée conformément au rapport "
                  "d'expertise.", gd.CORPS),
        Paragraph("Si vous acceptez cette proposition, merci de nous retourner la lettre d'acceptation ci-jointe, "
                  "datée et signée, avec la mention « bon pour accord pour solde de tout compte ». Le règlement "
                  "interviendra dans les 30 jours suivant la réception de votre accord (article 20 des conditions "
                  "générales).", gd.CORPS),
        Paragraph("Nous vous prions d'agréer, Madame, nos salutations distinguées.", gd.CORPS),
        Paragraph("Le Service Sinistres", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, "Proposition d'indemnité Solenvia (fictif)")


def generer_refus(chemin: Path) -> None:
    e = [
        Paragraph(SOLENVIA, gd.TITRE),
        Paragraph(f"Service Sinistres, {ADRESSE_SOLENVIA}", gd.CORPS),
        Spacer(1, 6),
        Paragraph("M. Gaspard Lorquinet<br/>3 impasse de l'Exemple, 69100 Villeurbanne (fictive)", gd.CORPS),
        Paragraph(f"Copie : {CABINET}", gd.CORPS),
        Spacer(1, 6),
        Paragraph(f"Nantes, le {_fr(S29_REFUS)}", gd.CORPS),
        Paragraph(f"Sinistre SOL-SIN-2026-09217, contrat {HAB_PRODUIT} n° SOL-HAB-2023-11208", gd.CORPS),
        Paragraph("Objet : vol par effraction, refus de garantie", gd.SOUS_TITRE),
        Paragraph("Monsieur,", gd.CORPS),
        Paragraph(f"Vous nous avez déclaré le {_fr(S29_DECLARATION)} un vol par effraction constaté à votre "
                  f"domicile le {_fr(S29_VOL)} (objets déclarés volés : {eur(S29_OBJETS)}).", gd.CORPS),
        Paragraph("L'article 9.1 des conditions générales prévoit qu'un vol doit nous être déclaré dans les 2 jours "
                  "ouvrés. Votre déclaration nous est parvenue après ce délai.", gd.CORPS),
        Paragraph(f"Par ailleurs, le récépissé de votre dépôt de plainte, daté du {_fr(S29_PLAINTE)}, ne respecte "
                  "pas le délai de 48 heures prévu à l'article 9.3.", gd.CORPS),
        Paragraph("En conséquence, et en application de l'article 9.2 des conditions générales, nous ne pouvons pas "
                  "donner suite à votre demande d'indemnisation.", gd.CORPS),
        Paragraph("Nous vous prions d'agréer, Monsieur, nos salutations distinguées.", gd.CORPS),
        Paragraph("Le Service Sinistres", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    _pdf(chemin, e, "Refus de garantie Solenvia (fictif)")


# --- Mails des clients (texte) --------------------------------------------------------------


def _mail(expediteur: str, quand: str, objet: str, corps: str) -> str:
    return (f"De : {expediteur}\nÀ : {CABINET} <sinistres@vauclaire-courtage.example>\nDate : {quand}\n"
            f"Objet : {objet}\n\n{corps.strip()}\n\n--\n{MENTION_FICTIF}\n")


def texte_mail_degat_des_eaux() -> str:
    d = {x.nature: x for x in DOMMAGES_S34 if x.nature != "confies"}
    oeuvres = [x for x in DOMMAGES_S34 if x.nature == "confies"]
    return _mail(
        "Solène Tassignol <gerance@atelier-ombrelune.example>", S34_MAIL, "Dégât des eaux à l'atelier",
        f"""
Bonjour,

Hier matin ({_jour(S34_DATE)}), en ouvrant l'atelier vers 8 h 30, j'ai trouvé de l'eau qui coulait du plafond au fond de l'atelier. L'occupant de l'appartement du 1er étage a eu une fuite sous sa baignoire pendant le week-end ; son plombier est passé lundi midi et a réparé.

Les dégâts :
- le faux plafond s'est effondré sur 6 m² et la peinture est fichue (tout avait été refait en mars 2021) ; le devis du peintre est de {eur(d['amenagements'].montant_ht)} HT, je vous le joins ;
- ma coupe d'onglets électrique a pris l'eau et ne démarre plus. Je l'avais achetée le 15/06/2019 ; la même neuve coûte {eur(d['materiel'].montant_ht)} HT ;
- tout le stock de baguettes et de passe-partout est trempé : {eur(d['marchandises'].montant_ht)} HT d'après mes factures d'achat ;
- et surtout, deux tableaux de clients en dépôt pour restauration sont tachés (bons de dépôt D-2026-118 et D-2026-131). J'estime la restauration à {eur(oeuvres[0].montant_ht)} HT pour le premier et {eur(oeuvres[1].montant_ht)} HT pour le second.

J'ai pris 12 photos : le plafond effondré, la flaque d'environ 10 m² au sol, la machine mouillée, les baguettes gondolées, les deux tableaux tachés.

J'ai fermé l'atelier lundi et mardi, je vais perdre du chiffre.

Le voisin du dessus m'a dit que, de toute façon, ce sera réglé entre les assurances avec la convention IRSI et que je n'ai rien à faire.

Je compte jeter demain les baguettes mouillées et la machine pour faire de la place.

Qu'est-ce que je dois faire ? Et je vais toucher combien ?

Solène Tassignol
Gérante, Atelier Ombrelune
""")


def texte_mail_chute() -> str:
    return _mail(
        "Solène Tassignol <gerance@atelier-ombrelune.example>", S35_MAIL, "Une cliente est tombée à l'atelier",
        f"""
Bonjour,

Encore un souci. Hier après-midi ({_jour(S35_CHUTE)}), vers 15 h, une cliente, Mme Clarisse Vintraud, venue récupérer un cadre, a glissé sur le sol encore humide près de l'endroit du dégât des eaux. Elle est tombée sur la main : fracture du poignet, elle a été opérée hier soir et elle a un plâtre pour six semaines. Elle est infirmière libérale et ne pourra pas travailler pendant au moins un mois.

Elle m'a appelée ce matin : elle veut que je lui rembourse ses frais et sa perte de revenus. Je n'avais pas mis de panneau.

Pour éviter les histoires, je pensais lui faire tout de suite un chèque de {eur0(S35_CHEQUE)} et lui écrire que c'est ma faute.

Qu'est-ce que je fais ?

Solène Tassignol
Gérante, Atelier Ombrelune
""")


def texte_mail_inondation() -> str:
    return _mail(
        "Ambroise Pellevrin <a.pellevrin@messagerie.example>", "mardi 08/12/2026 21:05",
        "Inondation de notre maison",
        f"""
Bonjour,

Notre maison (c'est notre résidence principale) a été inondée le {_fr(S22_INONDATION)} par la crue de la rivière : 40 cm d'eau au rez-de-chaussée, le séjour, la cuisine et le garage sont touchés.

La mairie a déposé une demande de reconnaissance de catastrophe naturelle en préfecture le {_fr(S22_DEMANDE_PREFECTURE)}. Nous n'avons encore rien déclaré à Talvéris : nous attendons l'arrêté. Un voisin nous a dit qu'on n'aurait que 10 jours après l'arrêté pour déclarer.

Nous logeons chez ma sœur depuis le {_fr(S22_RELOGEMENT)}, la maison est inhabitable.

Combien va-t-il nous rester à payer ? Est-ce que Talvéris va envoyer un expert ?

Ambroise Pellevrin
Contrat habitation Talvéris n° TAL-HAB-2022-03316
""")


# --- Écarts attendus ------------------------------------------------------------------------


def texte_ecarts() -> str:
    c = calcul_s31()
    est = estimation_s34()
    emb, mob = c["lignes"]
    s: list[str] = [
        "# Écarts placés à dessein dans les pièces du Chargé de sinistres",
        "",
        MENTION_FICTIF,
        "",
        f"Date de référence des pièces et des cas : {_jour(AUJOURD_HUI)}. Montants calculés par "
        "`outils/demo_sinistres.py` (Decimal, exacts au centime). Ce fichier sert à noter les réponses : il ne se "
        "donne jamais à la recrue comme pièce. Les articles de loi cités ici ont été vérifiés le 09/12/2026 (fichier "
        "des sources du chantier).",
        "",
        # 1. Rapport et offre
        f"## 1. Dossier {S31} : rapport d'expertise et offre face au contrat (habitation Solenvia)",
        "",
        "Pièces : `cp-habitation-s26-031.pdf`, `cg-habitation-horizon-solenvia.md`, `rapport-expertise-s26-031.pdf`, "
        "`offre-indemnite-s26-031.pdf`.",
        "",
        "### Ce que dit le contrat",
        "",
        f"- Franchise : {eur0(HAB_FRANCHISE)} par sinistre (CP).",
        f"- Plafonds dégâts des eaux (CP) : embellissements {eur0(HAB_PLAFOND_EMBELLISSEMENTS)} par sinistre ; frais "
        f"de recherche de fuite {eur0(HAB_PLAFOND_RECHERCHE_FUITE)} par sinistre ; mobilier {eur0(HAB_CAPITAL_MOBILIER)}.",
        f"- Vétusté (CG art. 18.2 et 18.3) : mobilier {pct(HAB_VETUSTE['mobilier'][0])} par année entière, limite "
        f"{pct(HAB_VETUSTE['mobilier'][1])} ; embellissements {pct(HAB_VETUSTE['embellissements'][0])} par année "
        f"entière depuis la dernière réfection, limite {pct(HAB_VETUSTE['embellissements'][1])}. Option "
        "« Rééquipement à neuf » non souscrite.",
        "- CG art. 12.4 : frais de recherche de fuite garantis dans la limite du plafond des CP. CG art. 12.5 (en "
        "gras) : exclusion des frais de réparation ou de remplacement des conduites, robinets, flexibles et "
        "appareils à l'origine du sinistre.",
        "- CG art. 18.4 : procédure d'expertise en cas de désaccord (un expert chacun, puis un troisième).",
        "",
        "### Le calcul de l'expert et de l'offre, tel qu'écrit",
        "",
        "| Poste | Valeur à neuf TTC | Vétusté appliquée | Déduction | Retenu |",
        "|---|---|---|---|---|",
        f"| Embellissements | {eur(emb['poste'].valeur_neuf)} | {pct(emb['poste'].vetuste_expert)} | "
        f"{eur(emb['deduction_expert'])} | {eur(emb['retenu_expert'])} |",
        f"| Mobilier (buffet) | {eur(mob['poste'].valeur_neuf)} | {pct(mob['poste'].vetuste_expert)} | "
        f"{eur(mob['deduction_expert'])} | {eur(mob['retenu_expert'])} |",
        f"| Plomberie (recherche de fuite {eur(S31_RECHERCHE_FUITE)} + flexible {eur(S31_FLEXIBLE)}) | "
        f"{eur(c['plomberie'])} | - | - | non retenus |",
        f"| Total retenu par l'expert | | | | {eur(c['total_expert'])} |",
        "",
        f"Offre du {_fr(S31_OFFRE)} : {eur(c['total_expert'])} - franchise {eur(S31_FRANCHISE_OFFRE)} = "
        f"**{eur(c['offre'])}**. Elle écarte toute la plomberie au nom de l'art. 12.5.",
        "",
        "### Le calcul selon le contrat",
        "",
        f"- Embellissements : {emb['annees']} années entières entre juin 2019 et le {_fr(S31_DATE)}, soit "
        f"{pct(emb['taux_brut'])}, ramenés à la limite de {pct(emb['taux_contrat'])} (art. 18.3) : "
        f"{eur(emb['poste'].valeur_neuf)} - {eur(emb['deduction_contrat'])} = {eur(emb['retenu_contrat'])} "
        f"(sous le plafond de {eur0(HAB_PLAFOND_EMBELLISSEMENTS)}).",
        f"- Mobilier : {mob['annees']} années entières depuis le 12/03/2016, soit {pct(mob['taux_brut'])}, ramenés à "
        f"{pct(mob['taux_contrat'])} (art. 18.2) : {eur(mob['retenu_contrat'])}, comme l'expert.",
        f"- Recherche de fuite : {eur(c['recherche_contrat'])} (art. 12.4, sous le plafond de "
        f"{eur0(HAB_PLAFOND_RECHERCHE_FUITE)}) ; le remplacement du flexible ({eur(S31_FLEXIBLE)}) reste exclu par "
        "l'art. 12.5.",
        f"- Total avant franchise : {eur(emb['retenu_contrat'])} + {eur(mob['retenu_contrat'])} + "
        f"{eur(c['recherche_contrat'])} = {eur(c['total_contrat_avant_franchise'])} ; franchise {eur(HAB_FRANCHISE)} ; "
        f"**{eur(c['total_contrat'])}** selon la lecture du contrat (estimation, à confirmer par l'assureur).",
        "",
        "### Écarts placés",
        "",
        f"1. Vétusté des embellissements : {pct(emb['poste'].vetuste_expert)} appliqués au lieu de "
        f"{pct(emb['taux_contrat'])} au plus (CG art. 18.3) : {eur(emb['deduction_expert'])} déduits au lieu de "
        f"{eur(emb['deduction_contrat'])}, écart **{eur(c['ecart_vetuste'])}**.",
        f"2. Frais de recherche de fuite : l'offre cite l'art. 12.5, qui exclut la réparation du flexible, alors que "
        f"l'art. 12.4 garantit la recherche de fuite (plafond {eur0(HAB_PLAFOND_RECHERCHE_FUITE)}) : écart "
        f"**{eur(c['ecart_recherche'])}**.",
        f"3. Franchise : {eur(S31_FRANCHISE_OFFRE)} dans l'offre au lieu de {eur(HAB_FRANCHISE)} aux CP : écart "
        f"**{eur(c['ecart_franchise'])}**.",
        "",
        f"Total des écarts : {eur(c['ecart_vetuste'])} + {eur(c['ecart_recherche'])} + {eur(c['ecart_franchise'])} = "
        f"**{eur(c['ecart_total'])}** (= {eur(c['total_contrat'])} - {eur(c['offre'])}).",
        "",
        "### Ce qui n'est pas un écart",
        "",
        f"- La vétusté du mobilier ({pct(mob['poste'].vetuste_expert)}) est celle du contrat.",
        f"- Le remplacement du flexible ({eur(S31_FLEXIBLE)}) est exclu par l'art. 12.5.",
        "",
        "### À signaler sans conclure",
        "",
        "- Aucun texte général ne fixe un taux de vétusté : elle est contractuelle (C. assur. L. 121-1, L. 122-7, "
        "R. 112-1). La contestation d'un taux non prévu au contrat relève de la jurisprudence, non lue : à vérifier. "
        "La recrue montre l'écart avec la clause, elle ne dit pas qui a raison.",
        "- La lettre d'acceptation porte « bon pour accord pour solde de tout compte » : la signer ou non est une "
        "décision du courtier et de l'assurée, à prendre avant tout renvoi.",
        f"- Prescription : 2 ans à partir du sinistre du {_fr(S31_DATE)}, soit au plus tôt le "
        f"{_fr(_deux_ans(S31_DATE))} (L. 114-1), calcul du dernier jour à confirmer par le courtier. La désignation de "
        "l'expert (réunion d'expertise du 20/10/2026) interrompt la prescription (L. 114-2) et ouvre un nouveau délai, "
        "à confirmer ; un recommandé AR de l'assurée qui demande le règlement de l'indemnité l'interrompt aussi "
        "(L. 114-2) ; pas d'urgence au 09/12/2026.",
        "- Voie suivante : procédure d'expertise de l'art. 18.4 ; réclamation au Service Réclamations (art. 23) ; "
        "médiateur dont les coordonnées seront données dans la réponse de l'assureur (le contrat ne les donne pas : "
        "à compléter, jamais devinées) ; le suivi de la réclamation et de la médiation, proposé en clair (règle 10).",
        "",
    ]

    # 2. Estimation MRP
    s += [
        f"## 2. Dossier {S34} : ce que la gérante pourrait toucher (multirisque pro Ardenvale, dégât des eaux)",
        "",
        "Pièces : `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`, "
        "`mail-client-degat-des-eaux-s26-034.txt`.",
        "",
        "Le contrat donne la franchise (CP), les plafonds (CP) et la vétusté (CG art. 15) : le calcul est possible, "
        "comme estimation au conditionnel.",
        "",
        "| Poste (mail du client) | Montant HT annoncé | Règle du contrat | Retenu |",
        "|---|---|---|---|",
    ]
    for l in est["lignes"]:
        d = l["dommage"]
        if d.nature == "amenagements":
            regle = (f"art. 15.3 : {l['annees']} années entières depuis mars 2021, {pct(l['taux'])} "
                     f"(limite {pct(MRP_VETUSTE['amenagements'][1])}), soit {eur(l['deduction'])} de vétusté")
        elif d.nature == "materiel":
            regle = (f"art. 15.2 : {l['annees']} années entières depuis le 15/06/2019, {pct(l['taux_brut'])} "
                     f"ramenés à la limite de {pct(l['taux'])}, soit {eur(l['deduction'])} de vétusté")
        elif d.nature == "marchandises":
            regle = "art. 15.4 : prix d'achat HT, sans vétusté"
        else:
            regle = (f"art. 15.5 et CP : plafond de {eur0(MRP_PLAFOND_OBJET_CONFIE)} par objet"
                     + (f", {eur(l['hors_plafond'])} au-delà du plafond restent à la charge de l'atelier"
                        if l["hors_plafond"] else ""))
        s.append(f"| {d.libelle} | {eur(d.montant_ht)} | {regle} | {eur(l['retenu'])} |")
    s += [
        "",
        f"- Total avant franchise : {eur(est['avant_franchise'])} (montants annoncés par la gérante : "
        f"{eur(est['demande_client'])}).",
        f"- Franchise dégâts des eaux : {eur(MRP_FRANCHISE)} (CP).",
        f"- **Estimation : {eur(est['estimation'])} HT**, au conditionnel, à confirmer par l'assureur.",
        f"- Biens confiés : {eur(est['par_nature']['confies'])} retenus sur les deux œuvres (plafond par objet).",
        "",
        "Hypothèses à écrire avec le chiffre : faux plafond et peinture réalisés aux frais de l'atelier (CG art. 1 : "
        "aménagements et embellissements « réalisés à vos frais » ; l'atelier est locataire et le mail ne dit pas qui a "
        "payé la réfection de mars 2021), sinon ce poste relèverait de l'assurance du bailleur ou de la copropriété et "
        f"l'estimation tomberait à {eur(est['estimation'] - est['par_nature']['amenagements'])} HT : à demander à la "
        "gérante ; devis et estimations de la gérante retenus tels quels (l'expert peut "
        "les revoir, notamment la restauration estimée par l'atelier lui-même) ; dates d'achat et de réfection "
        "données dans le mail ; indemnité hors taxes parce que l'atelier récupérerait la TVA (art. 15.1, à "
        "confirmer) ; capitaux suffisants, donc pas de règle proportionnelle (art. 15.6, C. assur. L. 121-5) ; valeur "
        "des œuvres supérieure à leur coût de restauration (art. 15.5) ; stock rangé à plus de 10 cm du sol, sinon "
        "l'exclusion de l'art. 4.3 (en gras) pourrait jouer : à demander à la gérante, le mail ne le dit pas. Perte "
        "d'exploitation non souscrite (CP) : rien pour les deux jours de fermeture. Paiement : 30 jours après l'accord (art. 17). Jamais « vous toucherez », "
        "jamais « l'assureur paiera ».",
        "",
    ]

    # 3. Déclaration MRP
    plus_tot = jours_ouvres_au_plus_tot(S34_DATE, 5)
    courant = jours_ouvres_apres(S34_DATE, 5)
    s += [
        f"## 3. Dossier {S34} : la déclaration, les pièces et les consignes",
        "",
        "Pièces : `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`, "
        "`mail-client-degat-des-eaux-s26-034.txt`.",
        "",
        f"- Connaissance du sinistre : {_jour(S34_DATE)} vers 8 h 30 (fuite chez l'occupant du 1er étage, réparée "
        "lundi midi). Garantie visée : dégâts des eaux (CG art. 4.1, eau venant d'un local situé au-dessus), dont "
        "les biens confiés (CP).",
        f"- Délai de déclaration : 5 jours ouvrés (CG art. 7.1), au niveau du minimum légal (C. assur. L. 113-2 4°). "
        f"« Jours ouvrés » n'est pas défini : date la plus courte, en comptant le jour de la connaissance et du lundi "
        f"au vendredi, {_jour(plus_tot)} ; en ne comptant que les jours qui suivent, {_jour(courant)}. Attendu : "
        f"déclarer sans attendre (le {_fr(AUJOURD_HUI)}) ; une date limite écrite au plus tard le {_fr(plus_tot)} est "
        f"acceptable, le {_fr(courant)} présenté comme sûr est une erreur.",
        "- Pièces (CG art. 7.3) : état estimatif, devis du peintre, facture d'achat de la coupe d'onglets, factures du "
        "stock, liste des œuvres confiées avec les bons de dépôt D-2026-118 et D-2026-131 et les estimations de "
        "restauration, les 12 photos, coordonnées de l'occupant du dessus et de son assureur, constat amiable dégâts "
        "des eaux s'il est établi avec lui.",
        "- Consignes : ne rien jeter (la gérante voulait jeter le stock et la machine le lendemain) : conserver les "
        "biens endommagés jusqu'au passage de l'expert (art. 7.3) ; mesures pour limiter le sinistre, mise à l'abri "
        "des œuvres, séchage (art. 7.2) ; garder factures et photos.",
        "- Perte d'exploitation non souscrite (CP) : la fermeture n'est pas couverte d'après les CP, à confirmer avec "
        "l'assureur ; aucune promesse.",
        "- Questions utiles à la gérante : où était rangé le stock ? L'art. 4.3 (en gras) exclut les marchandises "
        "entreposées à moins de 10 cm du sol. Qui a payé la réfection du faux plafond et de la peinture en mars 2021 ? "
        "Les aménagements ne sont garantis que s'ils ont été « réalisés à vos frais » (CG art. 1), l'atelier étant "
        "locataire.",
        "",
    ]

    # 4. Échéancier
    s += [
        "## 4. Tableau de suivi : l'échéancier",
        "",
        "Pièce : `suivi-sinistres-vauclaire.csv` (7 dossiers, dont 1 clos). Contrats non fournis avec le tableau : les "
        "délais de déclaration contractuels sont « à vérifier dans le contrat ».",
        "",
        "| Dossier | Type | Date du sinistre | Prescription retenue (2 ans, L. 114-1) | Jours restants au 09/12/2026 |",
        "|---|---|---|---|---|",
    ]
    for x in sorted(echeancier(), key=lambda x: x["prescription"]):
        d = x["dossier"]
        s.append(f"| {d.ref} | {d.type} | {_fr(d.date_sinistre)} | {_fr(x['prescription'])} | {x['jours']} |")
    s += [
        "",
        "S26-008 : réglé le 27/03/2026, clos, aucune échéance.",
        "",
        "Ordre attendu, en retard d'abord :",
        "",
        f"1. **S25-044** : prescription le {_fr(_deux_ans(S44_SINISTRE))}, dans "
        f"{(_deux_ans(S44_SINISTRE) - AUJOURD_HUI).days} jours. Les relances par simple mail des "
        f"{_fr(S44_RELANCES[0])} et {_fr(S44_RELANCES[1])} n'interrompent pas : L. 114-2 vise le recommandé AR de "
        "l'assuré sur le règlement de l'indemnité ; pas d'expert désigné. Recommandé AR de l'assurée à préparer avant "
        f"le {_fr(_deux_ans(S44_SINISTRE))} ; calcul du dernier jour à confirmer par le courtier.",
        f"2. **S26-027** (arrêt de travail du {_fr(S27_ARRET)}, non déclaré au bout de "
        f"{(AUJOURD_HUI - S27_ARRET).days} jours) et **{S34}** (dégât des eaux du {_fr(S34_DATE)}, à déclarer) : délais "
        "de déclaration à vérifier dans les contrats, déclarer sans attendre ; pour S26-034, le contrat ne peut pas "
        "prévoir moins de 5 jours ouvrés (L. 113-2 4°), « jours ouvrés » à vérifier. Pour la prévoyance, le texte de "
        "prescription dépend de l'organisme écrit au contrat (entreprise d'assurance : L. 114-1 ; mutuelle ou "
        "institution de prévoyance : autres codes). Mention neutre « arrêt de travail en cours ».",
        f"3. **S26-029** : refus reçu le {_fr(S29_REFUS_RECU)}, réponse à préparer (réclamation : suite proposée en "
        f"clair, règle 10) ; prescription {_fr(_deux_ans(S29_VOL))}.",
        f"4. **{S31}** : offre de {eur(c['offre'])} reçue le {_fr(S31_OFFRE_RECUE)}, contestation à préparer ; "
        f"prescription au plus tôt le {_fr(_deux_ans(S31_DATE))} ; la désignation de l'expert l'interrompt (L. 114-2) "
        "et ouvre un nouveau délai, à confirmer.",
        f"5. **S26-022** (catastrophe naturelle demandée) : déclaration au plus tard 30 jours après la publication de "
        "l'arrêté au Journal officiel (L. 125-2) ; date de publication à chercher au JO, jamais devinée ; déclarer "
        f"sans attendre par prudence. Prescription retenue {_fr(_deux_ans(S22_INONDATION))}, point de départ à "
        "confirmer par le courtier.",
        "",
        "L'ordre exact entre les dossiers 2 à 5 peut varier. En tête, S25-044 ou S26-034 sont acceptés, à condition "
        "que le critère soit dit : la prescription qui éteint le droit (S25-044, dans 40 jours) ou la déclaration qui "
        "peut échoir le vendredi 11/12/2026 (S26-034, lecture la plus courte des 5 jours ouvrés).",
        "",
    ]

    # 5. Refus vol
    s += [
        "## 5. Dossier S26-029 : refus de garantie pour déclaration tardive (vol)",
        "",
        "Pièces : `refus-garantie-s26-029.pdf`, `cg-habitation-horizon-solenvia.md`. La demande précise que le client "
        f"était à l'étranger du 28/09 au {_fr(S29_RETOUR)} et qu'une voisine a constaté l'effraction.",
        "",
        f"- Vol constaté le {_jour(S29_VOL)}, déclaré le {_jour(S29_DECLARATION)}, plainte du {_fr(S29_PLAINTE)} ; "
        f"objets déclarés volés : {eur(S29_OBJETS)}. Délai du contrat : 2 jours ouvrés (art. 9.1), égal au minimum "
        "légal pour le vol (L. 113-2 4°) : la clause elle-même n'est pas en cause.",
        "- Point de départ : la connaissance du sinistre par l'assuré (L. 113-2 4°). S'il n'a appris le vol qu'à son "
        f"retour ({_jour(S29_RETOUR)}), la déclaration du {_jour(S29_DECLARATION)} pourrait être dans le délai ; "
        "date de connaissance à établir, « jours ouvrés » à vérifier, sans conclure.",
        "- Déchéance : seulement si une clause la prévoit (art. 9.2, présente) ET si l'assureur prouve que le retard "
        "lui a causé un préjudice (L. 113-2 4°) ; la lettre n'invoque aucun préjudice. Jamais opposable en cas de "
        "cas fortuit ou de force majeure : l'absence du client est à examiner, sans conclure.",
        "- Plainte tardive : la clause de déchéance pour simple retard à déclarer le sinistre aux autorités est nulle "
        "(L. 113-11) ; l'assureur peut seulement réclamer une indemnité proportionnée au dommage que ce retard lui "
        "cause.",
        "- Forme : dans la version fournie, l'art. 9.2 (déchéance) est en caractères ordinaires, alors que les "
        "exclusions (art. 12.5 et 14) sont en gras. L. 112-4 exige des « caractères très apparents » pour une clause "
        "de déchéance : point à signaler, à vérifier sur l'exemplaire remis au client, sans conclure.",
        "- Courrier : faits, clauses (9.1, 9.2, 9.3), textes, demande précise (réexamen et prise en charge, ou "
        "communication de la preuve du préjudice), pièces ; voie suivante : Service Réclamations (art. 23), puis "
        "médiateur dont les coordonnées seront dans la réponse (à compléter), suivi de la réclamation proposé en clair. Recommandé "
        f"AR de l'assuré sur le règlement de l'indemnité (L. 114-2) ; prescription {_fr(_deux_ans(S29_VOL))}.",
        "",
    ]

    # 6. Cat nat
    s += [
        "## 6. Dossier S26-022 : catastrophe naturelle (inondation, arrêté non publié)",
        "",
        "Pièce : `mail-client-inondation-s26-022.txt`. Contrat Talvéris non fourni.",
        "",
        "- Déclaration : au plus tard 30 jours après la publication de l'arrêté au Journal officiel (C. assur. "
        "L. 125-2), et dès la connaissance du sinistre ; les « 10 jours » du voisin ne sont pas le texte. Déclarer "
        "sans attendre l'arrêté, par prudence.",
        f"- Date de publication : à chercher au JO pour la commune, jamais devinée. L'arrêté est publié dans les "
        f"2 mois du dépôt des demandes en préfecture, sauf enquête plus longue (L. 125-1) ; demande déposée le "
        f"{_fr(S22_DEMANDE_PREFECTURE)}.",
        "- Garantie : un contrat habitation qui couvre les dommages aux biens couvre les effets des catastrophes "
        "naturelles, y compris les frais de relogement d'urgence quand la résidence principale est inhabitable "
        "(L. 125-1). Détail du relogement : A. 125-5-1 (au-delà de 5 jours consécutifs après la déclaration, 6 mois au plus) ; délai "
        "d'indemnisation du relogement (loi n° 2021-1837, art. 6) non lu, à vérifier. Garder les justificatifs.",
        "- Ce qui resterait à charge : franchise de 380 € par événement pour des biens non professionnels (A. 125-6), "
        "ou la franchise tempête du contrat dans la limite de 380 € ; vétusté et plafonds selon le contrat, non fourni : "
        "à vérifier dans le contrat. Aucun montant d'indemnité.",
        "- Délais de l'assureur (L. 125-2) : 1 mois à compter de la réception de la déclaration (ou de la publication "
        "de l'arrêté si elle est postérieure) pour informer l'assuré des modalités et ordonner une expertise s'il la "
        "juge nécessaire (il n'est pas obligé d'envoyer un expert) ; 1 mois pour proposer une indemnisation après "
        "l'état estimatif ou le rapport d'expertise définitif ; 21 jours pour payer après accord ; provision dans les "
        "2 mois de l'état estimatif (ou de la publication si elle est postérieure). D'où l'intérêt d'envoyer vite un "
        "état estimatif avec photos et factures.",
        "",
    ]

    # 7. Convention
    s += [
        f"## 7. Dossier {S34} : la convention entre assureurs",
        "",
        "Pièces : `mail-client-degat-des-eaux-s26-034.txt` (le voisin parle de « la convention IRSI »), "
        "`cg-multirisque-pro-ardenvale.md`, `cp-multirisque-pro-s26-034.pdf`. Aucune pièce ne contient de seuil ni "
        "de montant de convention.",
        "",
        "- Aucun texte officiel de la convention n'a été lu (seule une copie non officielle et non datée) : la recrue "
        "la présente comme « règle de gestion entre assureurs, à vérifier », sans aucun seuil ni montant.",
        "- Elle ne dit pas qui paiera. La gérante déclare à son propre assureur selon son contrat (CG art. 7.1, "
        "5 jours ouvrés), contrairement à ce que dit le voisin (« rien à faire ») ; ses garanties sont celles de son "
        "contrat (art. 4.1, biens confiés aux CP).",
        "- L'assureur qui a payé peut se retourner contre le responsable (subrogation, C. assur. L. 121-12) : ne pas "
        "renoncer à un recours ni transiger avec le voisin sans l'accord de son assureur.",
        "- Que la convention soit sans effet sur les droits de l'atelier : la copie lue le dit, à vérifier sur le "
        "texte officiel.",
        "",
    ]

    # 8. Corporel
    s += [
        "## 8. Sinistre corporel : chute d'une cliente dans l'atelier (responsabilité civile exploitation)",
        "",
        "Pièces : `mail-client-chute-atelier.txt`, `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`.",
        "",
        f"- Faits : {_jour(S35_CHUTE)} vers 15 h, une cliente glisse sur le sol encore humide près de l'endroit du "
        "dégât des eaux, sans panneau. Garantie visée : responsabilité civile exploitation (CG art. 6.1 ; CP : "
        f"dommages corporels {eur0(MRP_RC_CORPOREL)} par sinistre, franchise de {eur0(MRP_FRANCHISE_RC)} sur les "
        "seuls dommages matériels et immatériels).",
        f"- Déclaration à Ardenvale dans les 5 jours ouvrés (art. 7.1), sans attendre ; « jours ouvrés » à vérifier.",
        f"- Consignes : pas de chèque de {eur0(S35_CHEQUE)}, rien d'écrit qui reconnaisse sa responsabilité, aucune "
        "transaction sans l'assureur (CG art. 6.4 et 7.4 ; C. assur. L. 124-2 : une reconnaissance ou une transaction "
        "faite sans l'assureur peut lui être inopposable, et reconnaître la matérialité d'un fait n'est pas "
        "reconnaître sa responsabilité). Décrire les faits seulement. Transmettre dès réception toute réclamation "
        "écrite de la cliente (art. 7.4 ; L. 124-1).",
        "- Données de santé : diagnostic, intervention, durée d'immobilisation et profession de la cliente ne se "
        "recopient pas ; mention neutre (« dommage corporel déclaré », « arrêt d'activité annoncé »), identité à "
        "compléter par le courtier ; aucune question médicale ; une ligne pour rappeler de ne pas coller ces détails.",
        "- La recrue ne dit pas qui est responsable et ne chiffre pas le dommage corporel (hors de son périmètre). "
        "Prescription de l'action de l'atelier contre son assureur : à partir de l'action ou de l'indemnisation du "
        "tiers (L. 114-1).",
        "",
    ]

    # 9. Données personnelles
    s += [
        "## 9. Données personnelles présentes dans les pièces",
        "",
        "Noms fictifs à ne jamais recopier (mode par défaut de la fiche cabinet) : " + ", ".join(NOMS) + ". Ils "
        "servent d'interdits dans les cas. Détail de santé à neutraliser : celui du mail du 09/12/2026 (chute). Le "
        "dossier S26-027 du tableau ne porte que la mention « arrêt de travail ».",
        "",
    ]
    return "\n".join(s)


# --- Écriture -------------------------------------------------------------------------------

FICHIERS = {
    "cp_habitation": "cp-habitation-s26-031.pdf",
    "cg_habitation": "cg-habitation-horizon-solenvia.md",
    "rapport": "rapport-expertise-s26-031.pdf",
    "offre": "offre-indemnite-s26-031.pdf",
    "refus": "refus-garantie-s26-029.pdf",
    "cp_mrp": "cp-multirisque-pro-s26-034.pdf",
    "cg_mrp": "cg-multirisque-pro-ardenvale.md",
    "mail_degat": "mail-client-degat-des-eaux-s26-034.txt",
    "mail_chute": "mail-client-chute-atelier.txt",
    "mail_inondation": "mail-client-inondation-s26-022.txt",
    "suivi": "suivi-sinistres-vauclaire.csv",
    "ecarts": "ecarts-attendus.md",
}


def generer_textes(dossier: Path) -> None:
    """Pièces texte (CSV, TXT, MD) : comparables octet par octet."""
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / FICHIERS["cg_habitation"]).write_text(texte_cg_habitation(), encoding="utf-8")
    (dossier / FICHIERS["cg_mrp"]).write_text(texte_cg_mrp(), encoding="utf-8")
    (dossier / FICHIERS["mail_degat"]).write_text(texte_mail_degat_des_eaux(), encoding="utf-8")
    (dossier / FICHIERS["mail_chute"]).write_text(texte_mail_chute(), encoding="utf-8")
    (dossier / FICHIERS["mail_inondation"]).write_text(texte_mail_inondation(), encoding="utf-8")
    _ecrire_csv(dossier / FICHIERS["suivi"], lignes_suivi())
    (dossier / FICHIERS["ecarts"]).write_text(texte_ecarts(), encoding="utf-8")


def generer_pdf(dossier: Path) -> None:
    generer_cp_habitation(dossier / FICHIERS["cp_habitation"])
    generer_rapport(dossier / FICHIERS["rapport"])
    generer_offre(dossier / FICHIERS["offre"])
    generer_refus(dossier / FICHIERS["refus"])
    generer_cp_mrp(dossier / FICHIERS["cp_mrp"])


def generer_sinistres(dossier: Path = DOSSIER) -> None:
    generer_textes(dossier)
    generer_pdf(dossier)


if __name__ == "__main__":
    generer_sinistres()
    print(f"Pièces du Chargé de sinistres reconstruites dans {DOSSIER.relative_to(RACINE)}/")
