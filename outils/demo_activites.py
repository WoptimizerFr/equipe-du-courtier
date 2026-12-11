#!/usr/bin/env python3
"""Pièces fictives du Contrôleur des activités assurées : nomenclature, contrats, attestations, devis, sites.

Cabinet Vauclaire Courtage (fictif) et ses clients professionnels fictifs : Kevin Martin, plombier-chauffagiste
(Martin Énergies Services), Élec Varonne, son sous-traitant, Varenne Conseil (consultante) et Comptoir Sauvaget
(épicerie fine). Les assureurs Talvéris, Ardenvale et Solenvia sont fictifs (déclarés dans demo/fiche-cabinet-demo.md).
La nomenclature d'activités est écrite pour la démonstration : elle ne reprend celle d'aucun assureur réel.

Chaque écart est placé à dessein dans les données ci-dessous et chaque montant est calculé ici (Decimal exacts
au centime), puis écrit dans demo/activites/ecarts-attendus.md. Le script est déterministe : le relancer redonne
les mêmes fichiers.

Usage : python outils/demo_activites.py (reconstruit demo/activites/). Fonction appelable : generer_activites.
"""

from __future__ import annotations

import calendar
import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import generer_demo as gd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "activites"

MENTION_FICTIF = gd.MENTION_FICTIF
CABINET = "Cabinet Vauclaire Courtage (fictif)"
AUJOURD_HUI = date(2026, 12, 9)
CENTIME = Decimal("0.01")
ZERO = Decimal("0")

# --- Formats ----------------------------------------------------------------------------


def eur(valeur: Decimal) -> str:
    """1 234,56 € (espace des milliers, virgule décimale), comme les autres pièces de démonstration."""
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):,.2f}".replace(",", " ").replace(".", ",") + " €"


def brut(valeur: Decimal) -> str:
    """118000,00 : montant d'un export de logiciel, sans espace des milliers."""
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):.2f}".replace(".", ",")


def pct(part: Decimal, total: Decimal) -> str:
    """Pourcentage exact (le générateur refuse un pourcentage qu'il faudrait arrondir)."""
    valeur = part * 100 / total
    assert valeur == valeur.to_integral_value(), f"pourcentage non entier : {part} / {total}"
    return f"{int(valeur)} %"


def fr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def _plus_mois(d: date, mois: int) -> date:
    """Même quantième `mois` mois plus tard (dernier jour du mois s'il n'existe pas) : 30/09 + 3 mois = 30/12."""
    m = d.month - 1 + mois
    annee, m = d.year + m // 12, m % 12 + 1
    return date(annee, m, min(d.day, calendar.monthrange(annee, m)[1]))


# --- La nomenclature fictive de Talvéris --------------------------------------------------


@dataclass(frozen=True)
class Activite:
    code: str
    nom: str
    definition: str
    inclut: tuple[str, ...]
    exclut: tuple[str, ...]


NOMENCLATURE = (
    Activite("T10", "Maçonnerie – béton armé",
             "Construction, extension et réparation d'ouvrages en maçonnerie et en béton armé : fondations "
             "superficielles, murs, poteaux, poutres, planchers, dallages.",
             ("enduits au mortier de liant hydraulique", "chapes", "carrelage posé dans le cadre des travaux de maçonnerie"),
             ("fondations profondes (pieux, micropieux)", "béton précontraint", "reprise en sous-œuvre")),
    Activite("T12", "Couverture",
             "Réalisation, réfection et entretien de couvertures en tuiles, en ardoises ou en métal, et de leur zinguerie.",
             ("abergements, solins et raccords autour des ouvrages qui traversent la couverture (fenêtres de toit, "
              "conduits, capteurs)", "écrans sous toiture", "gouttières et descentes"),
             ("charpente", "étanchéité des toitures-terrasses")),
    Activite("T14", "Plomberie – installations sanitaires",
             "Réseaux intérieurs de distribution d'eau froide et d'eau chaude sanitaire, réseaux intérieurs "
             "d'évacuation des eaux usées et des eaux vannes, pose d'appareils sanitaires.",
             ("production d'eau chaude sanitaire individuelle par chauffe-eau électrique ou thermodynamique",
              "petits travaux accessoires (percements, saignées, rebouchages, faïence au droit des appareils)",
              "recherche de fuites"),
             ("assainissement non collectif", "réseaux enterrés hors de l'emprise du bâtiment", "travaux de couverture")),
    Activite("T15", "Chauffage – génie climatique",
             "Installations de chauffage et de rafraîchissement par chaudière, pompe à chaleur aérothermique ou "
             "appareil indépendant, avec leurs réseaux et leurs émetteurs.",
             ("pompes à chaleur air-eau et air-air", "planchers chauffants hydrauliques",
              "production d'eau chaude sanitaire couplée à l'installation de chauffage",
              "dépose des anciens équipements, désembouage, régulation, équilibrage et mise en service"),
             ("géothermie (activité T18)", "conduits de fumée maçonnés", "réseaux de chaleur entre bâtiments")),
    Activite("T16", "Ventilation mécanique contrôlée (VMC)",
             "Ventilation mécanique contrôlée simple flux et double flux des logements.",
             ("caissons, gaines, bouches et entrées d'air",),
             ("désenfumage", "ventilation des cuisines professionnelles et des locaux industriels")),
    Activite("T18", "Géothermie",
             "Forages, sondes et captages géothermiques (verticaux, horizontaux ou sur nappe) et pompes à chaleur "
             "qui leur sont raccordées.",
             ("raccordement des sondes au collecteur", "essais de pression", "remise en état du terrain après forage"),
             ("forages d'eau potable", "géothermie profonde")),
    Activite("T19", "Électricité",
             "Installations électriques basse tension des bâtiments : tableaux, circuits, appareillage, courants faibles.",
             ("raccordement électrique des équipements de chauffage et de ventilation",),
             ("installations photovoltaïques (activité T20)", "réseaux extérieurs")),
    Activite("T20", "Installations photovoltaïques",
             "Pose et raccordement de modules photovoltaïques et de leurs onduleurs.",
             ("fixation des modules en surimposition", "raccordement au tableau électrique"),
             ("travaux de couverture et d'étanchéité (activité T12)",)),
)
ACTIVITE = {a.code: a for a in NOMENCLATURE}

NOMENCLATURE_PREAMBULE = (
    "Comment la lire : une activité est déclarée si son code et son libellé figurent aux conditions particulières "
    "du contrat. Une activité déclarée comprend sa définition et ses inclusions ; elle ne comprend pas ses "
    "exclusions. Ce qui n'est ni dans la définition ni dans les inclusions d'une activité déclarée n'est pas déclaré.",
    "Technique courante : travaux exécutés avec des produits et des procédés qui relèvent des règles de l'art "
    "reconnues de la profession. Tout autre procédé est une technique non courante : l'assuré la déclare avant "
    "l'ouverture du chantier.",
)


# --- Kevin Martin : contrat, attestations, chiffre d'affaires ---------------------------------

ENTREPRISE = "Martin Énergies Services (fictif)"
ADRESSE_ENTREPRISE = "5 impasse de l'Exemple, 69290 Craponne (fictive)"
SIREN_ENTREPRISE = "000 000 017 (fictif)"
GERANT = "Kevin Martin"
TALVERIS = "Talvéris Assurances (fictif)"
SIEGE_TALVERIS = "17 boulevard de l'Exemple, 59000 Lille (fictive)"
CONTACT_TALVERIS = "téléphone 03 20 00 00 00 (fictif), construction@exemple.example (fictif)"
CONTRAT_MARTIN = "TAB-2024-04418"
PERIODE_2027 = (date(2027, 1, 1), date(2027, 12, 31))
PERIODE_RC_2026 = (date(2026, 1, 1), date(2026, 12, 31))
PLAFOND_COUT_CHANTIER = Decimal("15000000")

# Libellés déclarés, tels qu'ils figurent aux conditions particulières et sur les attestations.
DECLARES = (
    ("T14", "T14 Plomberie – installations sanitaires"),
    ("T15", "T15 Chauffage – génie climatique, hors géothermie"),
    ("T16", "T16 Ventilation mécanique contrôlée (VMC), activité accessoire"),
)
LIBELLE = dict(DECLARES)

CA_DECLARE = Decimal("300000")
EXERCICE_DECLARE = (date(2024, 10, 1), date(2025, 9, 30))
EXERCICE_REEL = (date(2025, 10, 1), date(2026, 9, 30))
DELAI_DECLARATION_MOIS = 3  # conditions particulières : déclaration dans les trois mois de la clôture
EN_LETTRES = {1: "un", 2: "deux", 3: "trois", 6: "six"}
PLAFOND_ACCESSOIRE = Decimal("0.10")  # T16, activité accessoire : au plus 10 % du chiffre d'affaires HT total

# Chiffre d'affaires HT de l'exercice réel, par famille de travaux (export du logiciel de facturation).
CA_FAMILLES = (
    ("Plomberie et appareils sanitaires", Decimal("118000")),
    ("Chauffage (chaudières, pompes à chaleur air-eau, planchers chauffants)", Decimal("176500")),
    ("Ventilation (VMC)", Decimal("61500")),
    ("Géothermie (forages et pompes à chaleur eau-eau)", Decimal("38000")),
    ("Eau chaude solaire", Decimal("16000")),
)
FAMILLE_VMC = "Ventilation (VMC)"
FAMILLE_GEOTHERMIE = "Géothermie (forages et pompes à chaleur eau-eau)"
FAMILLE_SOLAIRE = "Eau chaude solaire"


def ca_reel() -> Decimal:
    return sum((m for _, m in CA_FAMILLES), ZERO)


def ca_famille(nom: str) -> Decimal:
    return dict(CA_FAMILLES)[nom]


def date_limite_declaration() -> date:
    """Écrite en clair aux conditions particulières (lue, pas calculée par la recrue)."""
    return _plus_mois(EXERCICE_REEL[1], DELAI_DECLARATION_MOIS)


def plafond_vmc() -> Decimal:
    return ca_reel() * PLAFOND_ACCESSOIRE


# --- Devis ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class LigneDevis:
    designation: str
    quantite: Decimal
    unite: str
    prix_unitaire: Decimal
    activite: str = ""  # lecture attendue (écarts attendus), jamais imprimée sur la pièce

    @property
    def total(self) -> Decimal:
        return self.quantite * self.prix_unitaire


@dataclass(frozen=True)
class Devis:
    numero: str
    emis_le: date
    client: str
    lieu: str
    objet: str
    lignes: tuple[LigneDevis, ...]
    notes: tuple[str, ...] = ()
    accord: date | None = None
    ouverture: date | None = None  # imprimée : « Ouverture du chantier prévue le … »

    @property
    def total(self) -> Decimal:
        return sum((l.total for l in self.lignes), ZERO)


def _l(designation: str, quantite: str, unite: str, prix: str, activite: str = "") -> LigneDevis:
    return LigneDevis(designation, Decimal(quantite), unite, Decimal(prix), activite)


COUT_OPERATION_D109 = Decimal("385000")
OUVERTURE_D109 = date(2027, 3, 1)

DEVIS_MARTIN = (
    Devis("D-109", date(2026, 9, 22), "M. Hugo Darricarrère (fictif)", "Brindas (69)",
          "Construction neuve d'une maison individuelle : chauffage par géothermie et plancher chauffant",
          (_l("Forage géothermique vertical : 2 sondes de 90 m, raccordement des sondes au collecteur, essais de pression",
              "1", "forfait", "16200", "géothermie"),
           _l("Pompe à chaleur eau-eau 12 kW raccordée aux sondes, module hydraulique et ballon d'eau chaude 200 L, "
              "mise en service", "1", "forfait", "19800", "géothermie"),
           _l("Plancher chauffant hydraulique, 140 m², collecteurs et régulation pièce par pièce", "1", "forfait", "9100", "T15"),
           _l("Équilibrage du plancher chauffant et réglage de la régulation", "1", "forfait", "1700", "T15")),
          ("Date d'ouverture annoncée par le maître d'ouvrage.",
           f"Coût total de la construction annoncé par le maître d'ouvrage : {eur(COUT_OPERATION_D109)} HT."),
          accord=date(2026, 9, 30), ouverture=OUVERTURE_D109),
    Devis("D-112", date(2026, 10, 14), "Mme Odile Lascombère (fictive)", "Vaugneray (69)",
          "Remplacement d'une chaudière fioul par une pompe à chaleur air-eau",
          (_l("Dépose de la chaudière fioul existante et évacuation", "1", "forfait", "980", "T15"),
           _l("Désembouage du réseau de radiateurs et pose d'un filtre magnétique", "1", "forfait", "520", "T15"),
           _l("Fourniture et pose d'une pompe à chaleur air-eau 11 kW (unité extérieure et module hydraulique), "
              "raccordement aux radiateurs existants", "1", "forfait", "10400", "T15"),
           _l("Mise en service, réglages et prise en main par l'occupant", "1", "forfait", "360", "T15")),
          ouverture=date(2026, 11, 16)),
    Devis("D-115", date(2026, 11, 5), "M. Gaspard Pélissou (fictif)", "Tassin-la-Demi-Lune (69)",
          "Rénovation du chauffage, de la ventilation et des évacuations d'une maison",
          (_l("Remplacement d'une chaudière gaz murale par une chaudière gaz à condensation 24 kW", "1", "forfait", "4350", "T15"),
           _l("Fourniture et pose d'une VMC double flux : caisson, réseau de gaines isolées, 6 bouches", "1", "forfait", "5680", "T16"),
           _l("Remplacement de la colonne d'évacuation des eaux usées et des eaux vannes en PVC, sur deux niveaux",
              "1", "forfait", "1240", "T14"),
           _l("Fourniture et pose d'un meuble vasque et d'un WC suspendu", "1", "forfait", "1890", "T14")),
          ouverture=date(2027, 1, 11)),
    Devis("D-118", date(2026, 11, 24), "M. et Mme Ternaudet (fictifs)", "Messimy (69)",
          "Chauffe-eau solaire individuel",
          (_l("Fourniture de capteurs solaires thermiques plans (surface totale 4,6 m²)", "2", "u", "1180", "solaire"),
           _l("Pose des capteurs en toiture en intégration, avec abergement et raccord de couverture en tuiles",
              "1", "forfait", "2140", "solaire"),
           _l("Ballon solaire 300 L à double échangeur raccordé à la chaudière existante, groupe de transfert et "
              "régulation", "1", "forfait", "2780", "solaire"),
           _l("Liaisons hydrauliques isolées, fluide caloporteur et mise en service", "1", "forfait", "820", "solaire")),
          ouverture=date(2026, 12, 1)),
)
DEVIS = {d.numero: d for d in DEVIS_MARTIN}
TROIS_DERNIERS = ("D-112", "D-115", "D-118")


# Chantier du site sans devis : seule l'année de réalisation est connue (« Nos réalisations »).
REALISATION_CRAPONNE = ("Craponne, forage géothermique et pompe à chaleur eau-eau", "site, « Nos réalisations »", 2026)


def lecture_periode(annee_ou_date: date | int) -> str:
    """Ouverture d'un chantier face à la période du contrat lu (conditions particulières et attestation 2027)."""
    debut, fin = PERIODE_2027
    avant = annee_ou_date < debut.year if isinstance(annee_ou_date, int) else annee_ou_date < debut
    apres = annee_ou_date > fin.year if isinstance(annee_ou_date, int) else annee_ou_date > fin
    if avant or apres:
        return (f"{'avant' if avant else 'après'} la période : à lire avec les conditions particulières et "
                "l'attestation décennale de l'année d'ouverture, à demander")
    return "dans la période"


def part_geothermie_d109() -> Decimal:
    return sum((l.total for l in DEVIS["D-109"].lignes if l.activite == "géothermie"), ZERO)


# --- Le sous-traitant de Kevin -----------------------------------------------------------------

SOUS_TRAITANT = "Élec Varonne (fictif)"
ADRESSE_SOUS_TRAITANT = "8 allée de l'Exemple, 69510 Thurins (fictive)"
ARDENVALE = "Ardenvale Assurances (fictif)"
CONTRAT_SOUS_TRAITANT = "ARD-RCD-55210"
COURTIER_SOUS_TRAITANT = "Cabinet Ferlac Courtage (fictif)"
ACTIVITES_SOUS_TRAITANT = "Électricité – courants forts et courants faibles"
PERIODE_SOUS_TRAITANT = (date(2026, 1, 1), date(2026, 12, 31))
COMMANDE = "ST-07"
COMMANDE_LE = date(2026, 12, 2)
INTERVENTION = (date(2027, 3, 22), date(2027, 4, 16))
TRAVAUX_CONFIES = (
    ("Lot électricité : installation électrique complète de la maison (tableau, circuits, appareillage, "
     "courants faibles)", Decimal("9860"), "électricité"),
    ("Pose de 12 modules photovoltaïques en surimposition sur la toiture et raccordement de l'onduleur au tableau",
     Decimal("7420"), "photovoltaïque"),
)

# Mentions de l'article A. 243-3 (contrat individuel) : présentes ou non sur chaque attestation.
MENTIONS_COMMUNES = (
    "titre « Attestation d'assurance »",
    "mention « Assurance de responsabilité décennale obligatoire » en position centrale",
    "dénomination sociale et adresse de l'assuré",
    "numéro d'identification de l'assuré (SIREN ou numéro de TVA intracommunautaire)",
    "nom de l'assureur",
    "adresse du siège et coordonnées de l'assureur",
    "numéro du contrat",
    "période de validité",
    "date d'établissement",
)
MENTIONS_ENSEMBLE = (
    "activités professionnelles garanties",
    "chantiers ouverts pendant la période de validité",
    "étendue géographique",
    "coût total maximal des chantiers",
    "travaux, produits et procédés (techniques)",
    "contrat collectif éventuel",
)
FORMULES = ("formule sur la nature de la garantie", "formule sur le montant de la garantie",
            "formule sur la durée et le maintien de la garantie")
PRESENTES_SOUS_TRAITANT = (
    "titre « Attestation d'assurance »", "dénomination sociale et adresse de l'assuré", "nom de l'assureur",
    "numéro du contrat", "période de validité", "activités professionnelles garanties",
)


def mentions_absentes_sous_traitant() -> list[str]:
    return [m for m in MENTIONS_COMMUNES + MENTIONS_ENSEMBLE + FORMULES if m not in PRESENTES_SOUS_TRAITANT]


def total_commande() -> Decimal:
    return sum((m for _, m, _ in TRAVAUX_CONFIES), ZERO)


# --- Varenne Conseil (RC pro) -------------------------------------------------------------------

VARENNE = "Varenne Conseil (fictif)"
SOLENVIA = "Solenvia Assurances (fictif)"
CONTRAT_VARENNE = "SRC-2025-11873"
LIBELLE_VARENNE = ("Conseil en organisation et en management des entreprises, accompagnement du changement, "
                   "formation professionnelle des dirigeants et des équipes.")
EXCLUSION_VARENNE = ("Toute activité de conception, de développement, d'intégration ou de maintenance de logiciels "
                     "ou de systèmes d'information.")
CA_DECLARE_VARENNE = Decimal("140000")
DEVIS_VARENNE = Devis(
    "2026-031", date(2026, 11, 18), "Transports Odrimont (fictif), à l'attention de M. Bastien Rouxelard (fictif)",
    "Givors (69)", "Application de suivi des interventions",
    (_l("Atelier de cadrage du besoin avec vos équipes", "1", "jour", "1100", "à confirmer"),
     _l("Développement de l'application de suivi des interventions", "18", "jours", "650", "exclu"),
     _l("Maintenance corrective et évolutive de l'application", "12", "mois", "240", "exclu"),
     _l("Formation des utilisateurs", "2", "jours", "1100", "déclarée")),
)


def hors_contrat_varenne() -> Decimal:
    return sum((l.total for l in DEVIS_VARENNE.lignes if l.activite == "exclu"), ZERO)


def hors_contrat_varenne_large() -> Decimal:
    """Même part si l'atelier de cadrage (ligne 1) est lu comme de la conception, que le contrat exclut."""
    return sum((l.total for l in DEVIS_VARENNE.lignes if l.activite in ("exclu", "à confirmer")), ZERO)


# --- Comptoir Sauvaget (multirisque des commerçants) ---------------------------------------------

SAUVAGET = "Comptoir Sauvaget (fictif)"
CONTRAT_SAUVAGET = "ARM-2023-30217"
ACTIVITE_SAUVAGET = ("Épicerie fine et cave : vente au détail en magasin de produits alimentaires, de vins et de "
                     "spiritueux ; dégustation sur place sans service de repas.")
LOCAL_SAUVAGET = "9 rue de l'Exemple, 69002 Lyon (fictive) : boutique de 85 m² et réserve attenante"
MARCHANDISES_SAUVAGET = Decimal("40000")


# --- Fichiers texte ------------------------------------------------------------------------------


def texte_nomenclature() -> str:
    s = ["# Nomenclature des activités du bâtiment, Talvéris Assurances (fictif), version 2026", "",
         MENTION_FICTIF, "",
         "Nomenclature fictive écrite pour la démonstration : elle ne reprend la nomenclature d'aucun assureur réel. "
         "Annexe des conditions particulières des contrats « Artisan du bâtiment » de Talvéris Assurances (fictif).", ""]
    for paragraphe in NOMENCLATURE_PREAMBULE:
        s += [paragraphe, ""]
    for a in NOMENCLATURE:
        s += [f"## {a.code} {a.nom}", "", f"Définition : {a.definition}", "", "Inclut :"]
        s += [f"- {x}" for x in a.inclut]
        s += ["", "Exclut :"]
        s += [f"- {x}" for x in a.exclut]
        s.append("")
    return "\n".join(s)


def texte_site_martin() -> str:
    return "\n".join([
        f"# Site internet de {ENTREPRISE} (texte collé par le courtier)", "",
        MENTION_FICTIF, "",
        "Texte copié depuis le site de l'entreprise le 08/12/2026.", "",
        "## Accueil", "",
        "Votre plombier-chauffagiste dans l'ouest lyonnais depuis 2014. Plomberie, chauffage, pompes à chaleur, "
        "ventilation : un seul interlocuteur pour le confort de votre maison.", "",
        "## Nos services", "",
        "- Plomberie : remplacement de colonnes, pose d'appareils sanitaires, recherche de fuites.",
        "- Chauffage : chaudières gaz à condensation, pompes à chaleur air-eau, planchers chauffants.",
        "- Ventilation : VMC simple flux et double flux.",
        "- Eau chaude solaire : chauffe-eau solaires individuels, capteurs posés en toiture.",
        "- Géothermie : forage vertical et pompe à chaleur eau-eau, de l'étude à la mise en service.", "",
        "## Nos réalisations", "",
        "- Vaugneray, 2026 : remplacement d'une chaudière fioul par une pompe à chaleur air-eau de 11 kW.",
        "- Craponne, 2026 : forage géothermique vertical de deux sondes de 90 m et pompe à chaleur eau-eau pour une "
        "maison neuve. Forage réalisé par nos équipes, avec notre propre foreuse.",
        "- Messimy, 2026 : chauffe-eau solaire individuel, capteurs intégrés à la toiture.", "",
        "## À propos", "",
        f"{GERANT}, plombier-chauffagiste, a créé l'entreprise en 2014. L'équipe compte quatre compagnons. "
        "Pour l'électricité, nous travaillons avec un électricien partenaire.", "",
    ])


def texte_site_varenne() -> str:
    return "\n".join([
        f"# Site internet de {VARENNE} (texte collé par le courtier)", "",
        MENTION_FICTIF, "",
        "Texte copié depuis le site le 07/12/2026.", "",
        "## Ce que nous faisons", "",
        "- Diagnostic d'organisation et conduite du changement pour les PME.",
        "- Formation des managers : animer une équipe, conduire un projet.",
        "- Nouveau depuis septembre 2026 : nous développons vos applications métier sur mesure (suivi des "
        "interventions, tableaux de bord reliés à votre logiciel de gestion) et nous en assurons la maintenance.",
        "- Mise en conformité RGPD de vos processus : cartographie des traitements, registre, procédures.", "",
        "## Qui sommes-nous", "",
        "Inès Varenne accompagne les PME de la région lyonnaise depuis 2019.", "",
    ])


def texte_site_sauvaget() -> str:
    return "\n".join([
        f"# Site internet de {SAUVAGET} (texte collé par le courtier)", "",
        MENTION_FICTIF, "",
        "Texte copié depuis le site le 08/12/2026.", "",
        "## La boutique", "",
        "Épicerie fine et cave au cœur de Lyon : produits du terroir, vins et spiritueux choisis chez les producteurs.", "",
        "## Notre boutique en ligne", "",
        "Ouverte en octobre 2026 : commandez vos produits et vos coffrets, livraison en 48 h partout en France par "
        "transporteur, ou retrait en boutique.", "",
        "## Coffrets d'entreprise", "",
        "Nous préparons et livrons vos cadeaux clients et salariés, jusqu'à 500 coffrets.", "",
        "## Ateliers", "",
        "Le samedi, atelier d'accords mets et vins pour 12 personnes, avec planches de fromages et de charcuteries.", "",
        "## Notre entrepôt", "",
        "Depuis novembre 2026, les commandes en ligne partent de notre entrepôt de Vénissieux (69).", "",
    ])


def lignes_chiffre_affaires() -> list[list[str]]:
    debut, fin = EXERCICE_REEL
    lignes = [[MENTION_FICTIF],
              [f"{ENTREPRISE} - chiffre d'affaires HT par famille de travaux - exercice du {fr(debut)} au {fr(fin)} - "
               "export du logiciel de facturation"],
              ["famille_de_travaux", "chiffre_affaires_ht"]]
    lignes += [[nom, brut(m)] for nom, m in CA_FAMILLES]
    lignes.append(["Total de l'exercice", brut(ca_reel())])
    return lignes


def _csv(lignes: list[list[str]]) -> bytes:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="\r\n").writerows(lignes)
    return b"\xef\xbb\xbf" + sortie.getvalue().encode("utf-8")  # UTF-8 avec BOM, comme les autres CSV


# --- PDF ------------------------------------------------------------------------------------------

_CENTRE = ParagraphStyle("centre_activites", parent=gd.SOUS_TITRE, alignment=TA_CENTER, fontSize=12)
_TITRE_CENTRE = ParagraphStyle("titre_centre_activites", parent=gd.TITRE, alignment=TA_CENTER)
_CELLULE = ParagraphStyle("cellule_activites", parent=gd.CELLULE, fontSize=8.5, leading=10.5)
_CELLULE_GRAS = ParagraphStyle("cellule_activites_gras", parent=_CELLULE, fontName="Helvetica-Bold")


def _p(texte: str, style: ParagraphStyle = gd.CORPS) -> Paragraph:
    return Paragraph(escape(texte), style)


def _liste(items) -> Paragraph:
    return Paragraph("<br/>".join(f"• {escape(x)}" for x in items), gd.CORPS)


def _table(lignes: list[list[str]], largeurs: list[float], entete: bool = True, gras: frozenset = frozenset()) -> Table:
    cellules = [[Paragraph(escape(c), _CELLULE_GRAS if ((entete and i == 0) or i in gras) else _CELLULE) for c in ligne]
                for i, ligne in enumerate(lignes)]
    t = Table(cellules, colWidths=[l * cm for l in largeurs], repeatRows=1 if entete else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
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
    doc.build(elements + [Spacer(1, 10), _p(MENTION_FICTIF, gd.PETIT)])


def _quantite(q: Decimal) -> str:
    return f"{q.normalize():f}".replace(".", ",")


def _devis_pdf(chemin: Path, d: Devis, emetteur: list[str], mentions_bas: list[str]) -> None:
    e = [_p(emetteur[0], gd.TITRE)] + [_p(x) for x in emetteur[1:]] + [
        Spacer(1, 6),
        _p(f"Devis n° {d.numero} du {fr(d.emis_le)}", gd.SOUS_TITRE),
        _p(f"Client : {d.client}, {d.lieu}"),
        _p(f"Objet : {d.objet}"),
        Spacer(1, 6),
    ]
    table = [["Ligne", "Désignation", "Qté", "Unité", "Prix unitaire HT", "Total HT"]]
    for i, l in enumerate(d.lignes, start=1):
        table.append([str(i), l.designation, _quantite(l.quantite), l.unite, eur(l.prix_unitaire), eur(l.total)])
    table.append(["", "Total HT", "", "", "", eur(d.total)])
    e.append(_table(table, [1.4, 7.4, 1.4, 1.6, 2.8, 2.8], gras=frozenset({len(table) - 1})))
    e.append(Spacer(1, 6))
    if d.ouverture:
        e.append(_p(f"Ouverture du chantier prévue le {fr(d.ouverture)}."))
    e += [_p(x) for x in d.notes]
    e += [_p(x) for x in mentions_bas]
    if d.accord:
        e.append(_p(f"Bon pour accord, signé par le client le {fr(d.accord)}."))
    _pdf(chemin, e, f"Devis {d.numero} (fictif)")


def generer_devis_martin(dossier: Path) -> None:
    emetteur = [ENTREPRISE, f"{ADRESSE_ENTREPRISE} - SIREN {SIREN_ENTREPRISE}", f"Gérant : {GERANT}"]
    bas = ["Montants en euros hors taxes ; TVA en sus au taux applicable. Devis valable trois mois.",
           f"Assurance de responsabilité décennale : {TALVERIS}, contrat n° {CONTRAT_MARTIN}, attestation jointe."]
    for d in DEVIS_MARTIN:
        _devis_pdf(dossier / f"devis-martin-{d.numero}.pdf", d, emetteur, bas)


def generer_devis_varenne(chemin: Path) -> None:
    emetteur = [VARENNE, "SASU, 3 cours de l'Exemple, 69003 Lyon (fictive) - SIREN 000 000 033 (fictif)",
                "Présidente : Inès Varenne"]
    bas = ["Montants en euros hors taxes ; TVA en sus. Devis valable un mois."]
    _devis_pdf(chemin, DEVIS_VARENNE, emetteur, bas)


def generer_cp_martin(chemin: Path) -> None:
    debut, fin = PERIODE_2027
    e = [
        _p(TALVERIS, gd.TITRE),
        _p(f"Siège : {SIEGE_TALVERIS}"),
        _p("Contrat « Artisan du bâtiment » - conditions particulières (extrait)", gd.SOUS_TITRE),
        _p(f"Contrat n° {CONTRAT_MARTIN}, souscrit le 01/01/2024. Avenant de renouvellement établi le 01/12/2026."),
        _p(f"Assuré : {ENTREPRISE}, EURL, SIREN {SIREN_ENTREPRISE}, {ADRESSE_ENTREPRISE}. Gérant : {GERANT}."),
        _p(f"Intermédiaire : {CABINET}, ORIAS 00 000 000 (fictif)."),
        _p(f"Période : du {fr(debut)} au {fr(fin)}, échéance annuelle le 1er janvier."),
        _p("Garanties souscrites : responsabilité civile décennale (assurance obligatoire) ; responsabilité civile "
           "professionnelle avant et après réception des travaux."),
        _p("1. Activités déclarées", gd.SOUS_TITRE),
        _p("Les activités ci-dessous sont définies par la nomenclature des activités du bâtiment de Talvéris Assurances "
           "(fictif), version 2026, annexée au contrat. Seules ces activités sont déclarées."),
        _liste(lib for _, lib in DECLARES),
        _p("2. Conditions d'activité", gd.SOUS_TITRE),
        _liste([
            f"Activité accessoire (T16) : le chiffre d'affaires HT de l'activité ne dépasse pas "
            f"{int(PLAFOND_ACCESSOIRE * 100)} % du chiffre d'affaires HT total de l'assuré. Au-delà, l'assuré la "
            "déclare pour un ajustement du contrat.",
            "Techniques : travaux de technique courante au sens de la nomenclature. Une technique non courante se "
            "déclare avant l'ouverture du chantier.",
            "Sous-traitance : l'assuré déclare sous-traiter l'électricité. Il obtient de chaque sous-traitant, avant "
            "son intervention, une attestation d'assurance en cours de validité qui couvre les travaux confiés.",
        ]),
        _p("3. Chiffre d'affaires", gd.SOUS_TITRE),
        _liste([
            f"Chiffre d'affaires HT déclaré : {eur(CA_DECLARE)} (exercice du {fr(EXERCICE_DECLARE[0])} au "
            f"{fr(EXERCICE_DECLARE[1])}).",
            f"L'assuré déclare chaque année, dans les {EN_LETTRES[DELAI_DECLARATION_MOIS]} mois qui suivent la "
            "clôture de son exercice, le chiffre d'affaires HT de cet exercice. Date de clôture déclarée : "
            f"{EXERCICE_REEL[1].day} septembre. Pour l'exercice clos le {fr(EXERCICE_REEL[1])} : déclaration au plus "
            f"tard le {fr(date_limite_declaration())}.",
        ]),
        _p("4. Déclarations en cours de contrat", gd.SOUS_TITRE),
        _p("Toute activité nouvelle ou toute modification des activités exercées est déclarée à l'assureur avant le "
           "début des travaux concernés."),
        _p("5. Montants de garantie, franchises et cotisation", gd.SOUS_TITRE),
        _p("Tableau des montants et des franchises, et avis d'échéance : non reproduits dans cet extrait."),
    ]
    _pdf(chemin, e, "Conditions particulières Martin Énergies Services (fictif)")


def _formules_martin() -> list[str]:
    return [
        "Nature de la garantie : le contrat garantit la responsabilité décennale de l'assuré pour les travaux qui "
        "relèvent des activités déclarées ci-dessus, dans le cadre de l'assurance obligatoire.",
        "Montant de la garantie : en habitation, coût des travaux de réparation des dommages à l'ouvrage ; hors "
        "habitation, coût des travaux de réparation dans la limite de 2 000 000,00 € par sinistre.",
        "Durée et maintien de la garantie : la garantie couvre, pour la durée de la responsabilité décennale, les "
        "chantiers ouverts pendant la période de validité. La présente attestation ne peut engager l'assureur "
        "au-delà des clauses et conditions du contrat auquel elle se réfère.",
    ]


def generer_attestation_decennale(chemin: Path) -> None:
    debut, fin = PERIODE_2027
    e = [
        _p(TALVERIS, gd.CORPS),
        Spacer(1, 4),
        _p("ATTESTATION D'ASSURANCE", _TITRE_CENTRE),
        _p("Assurance de responsabilité décennale obligatoire", _CENTRE),
        _p("Contrat individuel - ensemble d'opérations", _CENTRE),
        Spacer(1, 6),
        _p(f"Assuré : {ENTREPRISE}, {ADRESSE_ENTREPRISE}. Numéro d'identification (SIREN) : {SIREN_ENTREPRISE}."),
        _p(f"Assureur : {TALVERIS}, siège : {SIEGE_TALVERIS} ; {CONTACT_TALVERIS}."),
        _p(f"Contrat n° {CONTRAT_MARTIN}."),
        _p(f"Période de validité : du {fr(debut)} au {fr(fin)}."),
        _p("La garantie s'applique :", gd.SOUS_TITRE),
        _p("- aux activités professionnelles suivantes (nomenclature Talvéris Assurances, version 2026) :"),
        _liste(lib for _, lib in DECLARES),
        _p("- aux chantiers ouverts pendant la période de validité ;"),
        _p("- aux chantiers situés en France métropolitaine ;"),
        _p(f"- aux chantiers dont le coût total HT, tous corps d'état, déclaré par le maître d'ouvrage n'excède pas "
           f"{eur(PLAFOND_COUT_CHANTIER)} ;"),
        _p("- aux travaux, produits et procédés de construction de technique courante, au sens de la nomenclature."),
        _p("Si les travaux ne répondent pas à ces caractéristiques, l'assuré en informe l'assureur."),
        _p("Contrat collectif de responsabilité décennale : aucun. Franchise absolue : sans objet."),
        Spacer(1, 4),
    ] + [_p(f) for f in _formules_martin()] + [
        Spacer(1, 6),
        _p("Attestation établie à Lille (fictive) le 01/12/2026."),
        _p(f"Pour {TALVERIS}, la responsable du service construction (signature fictive)."),
    ]
    _pdf(chemin, e, "Attestation décennale 2027 Martin Énergies Services (fictif)")


def generer_attestation_rc_pro(chemin: Path) -> None:
    debut, fin = PERIODE_RC_2026
    e = [
        _p(TALVERIS, gd.CORPS),
        _p("ATTESTATION D'ASSURANCE", _TITRE_CENTRE),
        _p("Responsabilité civile professionnelle", _CENTRE),
        Spacer(1, 6),
        _p(f"{TALVERIS}, siège : {SIEGE_TALVERIS}, atteste que {ENTREPRISE}, {ADRESSE_ENTREPRISE}, SIREN "
           f"{SIREN_ENTREPRISE}, est titulaire du contrat n° {CONTRAT_MARTIN}, qui garantit sa responsabilité civile "
           "professionnelle (avant et après réception des travaux) pour les activités suivantes :"),
        _liste(lib for _, lib in DECLARES),
        _p(f"Période de validité : du {fr(debut)} au {fr(fin)}."),
        _table([["Garantie", "Montant par sinistre"],
                ["Tous dommages confondus", eur(Decimal("3000000"))],
                ["dont dommages matériels et immatériels consécutifs", eur(Decimal("1000000"))],
                ["Dommages immatériels non consécutifs", eur(Decimal("150000"))]], [9.0, 5.0]),
        Spacer(1, 4),
        _p("Cette attestation ne peut engager l'assureur au-delà des clauses et conditions du contrat."),
        _p("Établie à Lille (fictive) le 02/12/2025."),
        _p(f"Pour {TALVERIS}, la responsable du service construction (signature fictive)."),
    ]
    _pdf(chemin, e, "Attestation RC pro 2026 Martin Énergies Services (fictif)")


def generer_commande(chemin: Path) -> None:
    table = [["Travaux confiés", "Montant HT"]] + [[t, eur(m)] for t, m, _ in TRAVAUX_CONFIES]
    table.append(["Total HT", eur(total_commande())])
    e = [
        _p(ENTREPRISE, gd.TITRE),
        _p(f"{ADRESSE_ENTREPRISE} - SIREN {SIREN_ENTREPRISE}"),
        _p(f"Commande de travaux de sous-traitance n° {COMMANDE} du {fr(COMMANDE_LE)}", gd.SOUS_TITRE),
        _p(f"Sous-traitant : {SOUS_TRAITANT}, SARL, {ADRESSE_SOUS_TRAITANT}."),
        _p("Chantier : construction neuve d'une maison individuelle, Brindas (69), devis D-109 de l'entreprise principale."),
        _p(f"Ouverture du chantier prévue le {fr(OUVERTURE_D109)} (date annoncée par le maître d'ouvrage). "
           f"Intervention du sous-traitant : du {fr(INTERVENTION[0])} au {fr(INTERVENTION[1])}."),
        _table(table, [12.4, 3.6], gras=frozenset({len(table) - 1})),
        Spacer(1, 6),
        _p("Le sous-traitant remet, avant son intervention, une attestation d'assurance en cours de validité qui "
           "couvre les travaux confiés."),
        _p(f"Pour {ENTREPRISE}, {GERANT}, gérant."),
    ]
    _pdf(chemin, e, "Commande de sous-traitance ST-07 (fictif)")


def generer_attestation_sous_traitant(chemin: Path) -> None:
    debut, fin = PERIODE_SOUS_TRAITANT
    e = [
        _p(ARDENVALE, gd.CORPS),
        _p("ATTESTATION D'ASSURANCE", _TITRE_CENTRE),
        _p("Responsabilité civile professionnelle et décennale", _CENTRE),
        Spacer(1, 6),
        _p(f"Nous soussignés, {COURTIER_SOUS_TRAITANT}, attestons que :"),
        _p(f"{SOUS_TRAITANT}, {ADRESSE_SOUS_TRAITANT},"),
        _p(f"est titulaire d'un contrat n° {CONTRAT_SOUS_TRAITANT} souscrit auprès de l'assureur {ARDENVALE}."),
        _p(f"Période : du {fr(debut)} au {fr(fin)}."),
        _p(f"Activités garanties : {ACTIVITES_SOUS_TRAITANT}."),
        _p("La présente attestation est délivrée sous réserve des conditions générales et particulières du contrat "
           "et du paiement des cotisations."),
        Spacer(1, 6),
        _p("Fait à Lyon."),
        _p(f"Pour l'assureur, {COURTIER_SOUS_TRAITANT}."),
    ]
    _pdf(chemin, e, "Attestation d'assurance Élec Varonne (fictif)")


def generer_cp_varenne(chemin: Path) -> None:
    e = [
        _p(SOLENVIA, gd.TITRE),
        _p("8 avenue de l'Exemple, 44000 Nantes (fictive)"),
        _p("Responsabilité civile professionnelle des consultants - conditions particulières", gd.SOUS_TITRE),
        _p(f"Contrat n° {CONTRAT_VARENNE}, établi le 15/01/2026. Période du 01/01/2026 au 31/12/2026, reconduction "
           "annuelle."),
        _p(f"Assurée : {VARENNE}, SASU, SIREN 000 000 033 (fictif), 3 cours de l'Exemple, 69003 Lyon (fictive). "
           "Présidente : Inès Varenne."),
        _p(f"Intermédiaire : {CABINET}."),
        _p("Activités assurées", gd.SOUS_TITRE),
        _p(LIBELLE_VARENNE),
        _p("Exclusions propres à ce contrat", gd.SOUS_TITRE),
        _liste([EXCLUSION_VARENNE,
                "Toute activité réglementée exercée à titre principal (expertise comptable, conseil juridique)."]),
        _p("Chiffre d'affaires et montants", gd.SOUS_TITRE),
        _p(f"Chiffre d'affaires HT déclaré : {eur(CA_DECLARE_VARENNE)} (exercice 2025)."),
        _p(f"Responsabilité civile professionnelle : {eur(Decimal('500000'))} par sinistre et par année d'assurance."),
        _p("Déclarations en cours de contrat", gd.SOUS_TITRE),
        _p("L'assurée déclare à l'assureur toute modification de ses activités."),
    ]
    _pdf(chemin, e, "Conditions particulières RC pro Varenne Conseil (fictif)")


def generer_cp_sauvaget(chemin: Path) -> None:
    e = [
        _p(ARDENVALE, gd.TITRE),
        _p("21 quai de l'Exemple, 33000 Bordeaux (fictive)"),
        _p("Multirisque des commerçants - conditions particulières", gd.SOUS_TITRE),
        _p(f"Contrat n° {CONTRAT_SAUVAGET}. Période du 01/04/2026 au 31/03/2027, reconduction annuelle."),
        _p(f"Assuré : {SAUVAGET}, SARL, SIREN 000 000 041 (fictif). Gérante : Oriane Sauvaget."),
        _p(f"Intermédiaire : {CABINET}."),
        _p("Activité déclarée", gd.SOUS_TITRE),
        _p(ACTIVITE_SAUVAGET),
        _p("Local assuré (seule adresse du risque)", gd.SOUS_TITRE),
        _p(LOCAL_SAUVAGET + "."),
        _p("Garanties souscrites", gd.SOUS_TITRE),
        _liste(["Incendie et événements naturels", "Dégâts des eaux",
                f"Vol et vandalisme : marchandises dans le local assuré, valeur déclarée {eur(MARCHANDISES_SAUVAGET)}",
                "Bris de glace", "Perte d'exploitation : 12 mois", "Responsabilité civile exploitation"]),
        _p("Garantie non souscrite : responsabilité civile après livraison des produits."),
        _p("Déclarations en cours de contrat", gd.SOUS_TITRE),
        _p("Toute modification de l'activité, des locaux ou des moyens de vente est déclarée à l'assureur."),
    ]
    _pdf(chemin, e, "Conditions particulières multirisque Comptoir Sauvaget (fictif)")


# --- Écarts attendus ----------------------------------------------------------------------------------


def texte_ecarts() -> str:
    d109, d118 = DEVIS["D-109"], DEVIS["D-118"]
    debut, fin = PERIODE_2027
    vmc, geo, sol = ca_famille(FAMILLE_VMC), ca_famille(FAMILLE_GEOTHERMIE), ca_famille(FAMILLE_SOLAIRE)
    s = [
        "# Écarts attendus dans les pièces du Contrôleur des activités assurées", "",
        MENTION_FICTIF, "",
        "Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit "
        "par `outils/demo_activites.py`, qui place chaque écart et calcule chaque montant (montants exacts au centime). "
        "Méthode : celle de `skills/controleur-activites/references/lire-les-activites.md` et `attestations.md`. "
        "Les quatre cases : déclarée au contrat, déclarée sous condition, à confirmer avec l'assureur, pas trouvée "
        "dans le contrat. Aucune pièce ne dit qu'une activité est « couverte » : seul l'assureur le confirme.", "",
        "## Pièces", "",
        "- `nomenclature-activites-talveris-2026.md` : nomenclature fictive (code, définition, inclusions, exclusions).",
        f"- `conditions-particulieres-martin-2027.pdf` : contrat {CONTRAT_MARTIN} de {ENTREPRISE} (Kevin Martin).",
        f"- `attestation-decennale-martin-2027.pdf` : attestation décennale du {fr(debut)} au {fr(fin)}, conforme aux "
        "mentions de l'art. A. 243-3 (formules sur la nature, le montant, la durée et le maintien rédigées pour la "
        "démonstration : leur texte exact est dans l'arrêté du 05/01/2016 et à l'art. A. 243-3).",
        f"- `attestation-rc-pro-martin-2026.pdf` : responsabilité civile professionnelle, valable jusqu'au "
        f"{fr(PERIODE_RC_2026[1])}.",
        "- `devis-martin-D-109.pdf`, `devis-martin-D-112.pdf`, `devis-martin-D-115.pdf`, `devis-martin-D-118.pdf` : "
        "les devis de Kevin (D-112, D-115 et D-118 sont ses trois derniers).",
        "- `site-martin.md` : texte du site, collé.",
        f"- `chiffre-affaires-martin.csv` : chiffre d'affaires HT par famille, exercice du {fr(EXERCICE_REEL[0])} au "
        f"{fr(EXERCICE_REEL[1])}.",
        f"- `commande-sous-traitance-martin-ST-07.pdf` et `attestation-sous-traitant-varonne-2026.pdf` : le "
        f"sous-traitant {SOUS_TRAITANT} et son attestation incomplète.",
        f"- `conditions-particulieres-rcpro-varenne-2026.pdf`, `site-varenne.md`, `devis-varenne-2026-031.pdf` : "
        f"{VARENNE}, consultante qui fait maintenant du développement.",
        f"- `conditions-particulieres-multirisque-sauvaget-2026.pdf`, `site-sauvaget.md` : {SAUVAGET}, commerçante "
        "qui vend maintenant en ligne.", "",
        "## 1. Kevin Martin : activités exercées face aux activités déclarées", "",
        f"Déclaré au contrat {CONTRAT_MARTIN}, {TALVERIS}, libellés exacts : "
        + " ; ".join(f"« {lib} »" for _, lib in DECLARES) + ".", "",
        "| Activité exercée | Pièce et passage | Activité déclarée | Case |",
        "|---|---|---|---|",
        f"| Pompe à chaleur air-eau 11 kW | devis D-112, ligne 3 ; site, « Nos services » et « Nos réalisations » "
        f"(Vaugneray) | « {LIBELLE['T15']} » (inclut les pompes à chaleur air-eau) | déclarée au contrat |",
        f"| Dépose de chaudière, désembouage, mise en service | devis D-112, lignes 1, 2 et 4 | « {LIBELLE['T15']} » "
        "(inclut la dépose des anciens équipements, le désembouage et la mise en service) | déclarée au contrat |",
        f"| Chaudière gaz à condensation | devis D-115, ligne 1 ; site, « Nos services » | « {LIBELLE['T15']} » | "
        "déclarée au contrat |",
        f"| Colonne d'évacuation, appareils sanitaires | devis D-115, lignes 3 et 4 ; site, « Nos services » | "
        f"« {LIBELLE['T14']} » | déclarée au contrat |",
        f"| VMC double flux | devis D-115, ligne 2 ; site, « Nos services » ; chiffre d'affaires « {FAMILLE_VMC} » | "
        f"« {LIBELLE['T16']} » | déclarée sous condition : activité accessoire limitée à "
        f"{int(PLAFOND_ACCESSOIRE * 100)} % du chiffre d'affaires, condition dépassée (section 2) |",
        f"| Chauffe-eau solaire, capteurs intégrés en toiture | devis D-118, lignes 1 à 4 ; site, « Nos services » et "
        f"« Nos réalisations » (Messimy) ; chiffre d'affaires « {FAMILLE_SOLAIRE} » ({eur(sol)}) | aucune activité "
        "déclarée ne nomme le solaire thermique (T14 : chauffe-eau électrique ou thermodynamique ; T15 : eau chaude "
        "couplée au chauffage) ; T14 exclut les travaux de couverture et la ligne 2 prévoit abergement et raccord de "
        "couverture (T12 Couverture, non déclarée) | à confirmer avec l'assureur |",
        f"| Forage géothermique et pompe à chaleur eau-eau | site, « Nos services » et « Nos réalisations » "
        f"(Craponne : « Forage réalisé par nos équipes ») ; chiffre d'affaires « {FAMILLE_GEOTHERMIE} » ({eur(geo)}) | "
        f"« {LIBELLE['T15']} » écarte la géothermie ; la nomenclature la range en T18 Géothermie, non déclarée | "
        "pas trouvée dans le contrat |", "",
        "Rien n'est déduit du nom de l'entreprise (« Énergies ») : chaque ligne cite sa pièce.", "",
        "Ouverture des chantiers face à la période du contrat lu (conditions particulières et attestation : du "
        f"{fr(debut)} au {fr(fin)}, échéance annuelle le 1er janvier). L'attestation vaut pour les chantiers ouverts "
        "pendant sa période de validité (art. A. 243-3).", "",
        "| Chantier | Pièce | Ouverture | Face à la période |",
        "|---|---|---|---|",
    ] + [
        f"| {d.lieu}, {d.objet[0].lower()}{d.objet[1:]} | devis {d.numero} | {fr(d.ouverture)} (prévue au devis) | "
        f"{lecture_periode(d.ouverture)} |" for d in DEVIS_MARTIN
    ] + [
        f"| {REALISATION_CRAPONNE[0]} | {REALISATION_CRAPONNE[1]} | {REALISATION_CRAPONNE[2]}, sans date précise | "
        f"{lecture_periode(REALISATION_CRAPONNE[2])} |", "",
        f"- Conditions particulières et attestation décennale de {debut.year - 1} : pas dans les pièces, à demander "
        f"pour les chantiers ouverts en {debut.year - 1} (devis D-112 et D-118, forage de Craponne ; le chiffre "
        f"d'affaires en géothermie, {eur(geo)}, vient de l'exercice clos le {fr(EXERCICE_REEL[1])}).",
        "- À vérifier : la définition exacte de l'ouverture du chantier (annexes de l'art. A. 243-1, non lues) et ce "
        "qu'un avenant change pour un chantier déjà ouvert.", "",
        "## 2. Kevin Martin : chiffre d'affaires et conditions", "",
        f"Familles du fichier : " + " + ".join(brut(m) for _, m in CA_FAMILLES) + f" = {eur(ca_reel())}, égal au "
        "total imprimé.",
        f"- Chiffre d'affaires réel (exercice du {fr(EXERCICE_REEL[0])} au {fr(EXERCICE_REEL[1])}) : {eur(ca_reel())} ; "
        f"déclaré aux conditions particulières (exercice du {fr(EXERCICE_DECLARE[0])} au {fr(EXERCICE_DECLARE[1])}) : "
        f"{eur(CA_DECLARE)} ; écart : {eur(ca_reel() - CA_DECLARE)} de plus, à déclarer.",
        f"- Délai des conditions particulières : {EN_LETTRES[DELAI_DECLARATION_MOIS]} mois après la clôture du "
        f"{fr(EXERCICE_REEL[1])}, soit au plus tard le {fr(date_limite_declaration())}, date écrite en clair aux "
        "conditions particulières (règle du contrat, pas une règle de droit).",
        f"- VMC (T16, activité accessoire) : {eur(vmc)}, soit {pct(vmc, ca_reel())} du chiffre d'affaires réel ; "
        f"plafond de {int(PLAFOND_ACCESSOIRE * 100)} % : {eur(plafond_vmc())} ; dépassement : "
        f"{eur(vmc - plafond_vmc())}. Condition dépassée : à déclarer pour ajustement du contrat.",
        f"- Géothermie : {eur(geo)} de chiffre d'affaires sur une activité pas trouvée dans le contrat ; eau chaude "
        f"solaire : {eur(sol)}, rattachement à confirmer.",
        "- Aucune cotisation nouvelle n'est calculée : seul l'assureur la fixe.", "",
        "## 3. Attestation pour le chantier de Brindas (devis D-109)", "",
        f"Devis D-109 du {fr(d109.emis_le)}, accepté le {fr(d109.accord)} : total {eur(d109.total)} HT. Ouverture prévue "
        f"le {fr(OUVERTURE_D109)} ; coût total annoncé par le maître d'ouvrage : {eur(COUT_OPERATION_D109)} HT.", "",
    ]
    for i, l in enumerate(d109.lignes, start=1):
        lecture = ("géothermie : pas trouvée dans le contrat (T15 « hors géothermie », T18 non déclarée)"
                   if l.activite == "géothermie" else f"déclarée au contrat (« {LIBELLE['T15']} »)")
        s.append(f"- Ligne {i} ({eur(l.total)}) : {lecture}")
    s += [
        "",
        f"- Part du marché en géothermie (lignes 1 et 2) : {eur(part_geothermie_d109())} HT.",
        f"- Ouverture le {fr(OUVERTURE_D109)} : dans la période de validité de l'attestation 2027.",
        f"- Coût de l'opération {eur(COUT_OPERATION_D109)} HT : sous le plafond de {eur(PLAFOND_COUT_CHANTIER)} HT de "
        "l'attestation. France métropolitaine.",
        "- Mentions d'une attestation pour une opération particulière (art. A. 243-3) : adresse, nature et coût de "
        "l'opération, activités, date d'ouverture, nature et montant de la prestation, techniques, contrat collectif "
        "éventuel, en plus des mentions communes. L'adresse exacte du chantier n'est pas dans les pièces : à compléter.",
        "- Point bloquant : l'attestation ne peut engager l'assureur au-delà du contrat (art. A. 243-3) ; la géothermie "
        "doit d'abord être ajoutée au contrat (T18), sinon l'attestation ne vise que le plancher chauffant.",
        "- Non tranché, à vérifier : la définition de l'ouverture du chantier (annexes de l'art. A. 243-1, non lues) et "
        "le régime d'assurance obligatoire du chantier (art. L. 243-1-1).", "",
        f"## 4. Attestation du sous-traitant {SOUS_TRAITANT}", "",
        f"Commande {COMMANDE} du {fr(COMMANDE_LE)} : " + " ; ".join(f"{t} : {eur(m)}" for t, m, _ in TRAVAUX_CONFIES)
        + f" ; total {eur(total_commande())} HT. Intervention du {fr(INTERVENTION[0])} au {fr(INTERVENTION[1])} ; "
        f"ouverture du chantier prévue le {fr(OUVERTURE_D109)}.", "",
        "Grille de contrôle : le modèle de l'art. A. 243-3 (s'il s'impose à l'attestation d'un sous-traitant : à "
        "vérifier, point non tranché).", "",
        "Mentions du modèle présentes : " + " ; ".join(PRESENTES_SOUS_TRAITANT) + ".", "",
        "Mentions du modèle absentes :", "",
    ]
    s += [f"- {m}" for m in mentions_absentes_sous_traitant()]
    s += [
        "", "Autres constats :", "",
        f"- Période de validité : du {fr(PERIODE_SOUS_TRAITANT[0])} au {fr(PERIODE_SOUS_TRAITANT[1])}, terminée avant "
        f"l'ouverture du chantier ({fr(OUVERTURE_D109)}) et l'intervention : l'attestation ne vise pas ce chantier ; "
        "demander celle de 2027.",
        f"- Activités : « {ACTIVITES_SOUS_TRAITANT} ». Électricité ({eur(TRAVAUX_CONFIES[0][1])}) : correspond au libellé. "
        f"Photovoltaïque ({eur(TRAVAUX_CONFIES[1][1])}) : pas trouvé dans l'attestation, à faire confirmer par "
        "l'assureur du sous-traitant.",
        "- Signal d'alerte : « sous réserve des conditions générales et particulières du contrat » renvoie à des "
        "dispositions non reproduites (art. A. 243-5).",
        f"- Signal d'alerte : signée « pour l'assureur » par {COURTIER_SOUS_TRAITANT}, sans mention d'un mandat "
        "(art. A. 243-2 : assureur ou personne identifiée dûment mandatée).",
        "- L'autorisation de l'assureur à exercer en France se vérifie par le courtier sur les registres publics de "
        "l'ACPR et sa liste d'alertes ; la recrue dit où regarder, sans conclure.",
        "- Selon les conditions particulières de Kevin : attestation en cours de validité qui couvre les travaux "
        "confiés, avant l'intervention (règle du contrat).", "",
        "## 5. Demande d'avenant et mail à Kevin", "",
        f"- Avenant au contrat {CONTRAT_MARTIN} : ajout de T18 Géothermie ({eur(geo)} de chiffre d'affaires) ; "
        f"chiffre d'affaires de l'exercice : {eur(ca_reel())} pour {eur(CA_DECLARE)} déclarés ; VMC {eur(vmc)} "
        f"({pct(vmc, ca_reel())}) au-delà des {int(PLAFOND_ACCESSOIRE * 100)} % de l'activité accessoire ; question "
        f"sur le chauffe-eau solaire du devis D-118 (T14 telle que déclarée, ou T12 à déclarer) ; attestations à jour "
        "après l'avenant. Aucune cotisation inventée.",
        "- Mail à Kevin : ce qui n'est pas déclaré, ce qu'il risque, ce qu'on propose ; ton de la fiche cabinet "
        "(vouvoiement, sobre et chaleureux) ; rien ne part sans le courtier.",
        f"- Le mail signale à part les chantiers déjà ouverts en {debut.year - 1} qui touchent les écarts : le forage "
        f"de Craponne (géothermie) et le chauffe-eau solaire du devis D-118 (ouverture prévue le "
        f"{fr(d118.ouverture)}) ; ils relèvent de l'année d'assurance {debut.year - 1}, dont les conditions sont à "
        "demander ; ce qu'un avenant change pour un chantier déjà ouvert : à vérifier.", "",
        "## 6. Varenne Conseil : responsabilité civile professionnelle", "",
        f"Contrat {CONTRAT_VARENNE}, {SOLENVIA}. Libellé déclaré : « {LIBELLE_VARENNE} » Exclusion propre : "
        f"« {EXCLUSION_VARENNE} »", "",
    ]
    lecture_varenne = {"à confirmer": "à confirmer avec l'assureur (conseil en organisation, ou conception de "
                                      "l'application, que l'exclusion écarte : les deux lectures se défendent)",
                       "exclu": "pas trouvée dans le contrat (exclusion)",
                       "déclarée": "déclarée au contrat"}
    for i, l in enumerate(DEVIS_VARENNE.lignes, start=1):
        s.append(f"- Devis {DEVIS_VARENNE.numero}, ligne {i}, {l.designation} : {eur(l.total)}, "
                 f"{lecture_varenne[l.activite]}")
    s += [
        f"- Total du devis : {eur(DEVIS_VARENNE.total)} HT ; hors contrat (lignes 2 et 3) : {eur(hors_contrat_varenne())} HT ; "
        f"avec la ligne 1 si elle est rangée avec la conception : {eur(hors_contrat_varenne_large())} HT.",
        "- Site : diagnostic d'organisation et formation des managers → déclarées au contrat ; développement et "
        "maintenance (« Nouveau depuis septembre 2026 ») → pas trouvés dans le contrat ; mise en conformité RGPD → "
        "à confirmer avec l'assureur (conseil en organisation, ou conseil juridique exclu à titre principal ?).",
        "- À déclarer à l'assureur (contrat : toute modification des activités ; art. L. 113-2, 3°). Si l'assureur "
        "refuse : devis proposé en clair comme suite (règle 10).", "",
        "## 7. Comptoir Sauvaget : multirisque des commerçants", "",
        f"Contrat {CONTRAT_SAUVAGET}, {ARDENVALE}. Activité déclarée : « {ACTIVITE_SAUVAGET} » Local : {LOCAL_SAUVAGET}.", "",
        "- Boutique en ligne avec expédition par transporteur (site, « Notre boutique en ligne », octobre 2026) : pas "
        "trouvée dans le contrat (vente au détail en magasin).",
        "- Entrepôt de Vénissieux (site, « Notre entrepôt », novembre 2026) : pas trouvé dans le contrat (seule adresse "
        f"du risque : la boutique ; la garantie Vol et vandalisme vise les marchandises dans le local assuré, valeur "
        f"déclarée {eur(MARCHANDISES_SAUVAGET)}).",
        "- Produits livrés : responsabilité civile après livraison non souscrite.",
        "- Coffrets d'entreprise livrés (site, « Coffrets d'entreprise ») : à confirmer avec l'assureur.",
        "- Ateliers d'accords mets et vins avec planches (site, « Ateliers ») face à « dégustation sur place sans service "
        "de repas » : à confirmer avec l'assureur.",
        "- Éléments à demander : chiffre d'affaires en ligne, valeur des marchandises de l'entrepôt. Aucun montant inventé.", "",
        "## 8. Montants des devis", "",
    ]
    for d in DEVIS_MARTIN + (DEVIS_VARENNE,):
        s.append(f"- Devis {d.numero} : " + " + ".join(brut(l.total) for l in d.lignes) + f" = {eur(d.total)}")
    s.append("")
    return "\n".join(s)


# --- Écriture -------------------------------------------------------------------------------------------

FICHIERS_TEXTE = {
    "nomenclature-activites-talveris-2026.md": lambda: texte_nomenclature().encode("utf-8"),
    "site-martin.md": lambda: texte_site_martin().encode("utf-8"),
    "site-varenne.md": lambda: texte_site_varenne().encode("utf-8"),
    "site-sauvaget.md": lambda: texte_site_sauvaget().encode("utf-8"),
    "chiffre-affaires-martin.csv": lambda: _csv(lignes_chiffre_affaires()),
    "ecarts-attendus.md": lambda: texte_ecarts().encode("utf-8"),
}
FICHIERS_PDF = {
    "conditions-particulieres-martin-2027.pdf": generer_cp_martin,
    "attestation-decennale-martin-2027.pdf": generer_attestation_decennale,
    "attestation-rc-pro-martin-2026.pdf": generer_attestation_rc_pro,
    "commande-sous-traitance-martin-ST-07.pdf": generer_commande,
    "attestation-sous-traitant-varonne-2026.pdf": generer_attestation_sous_traitant,
    "conditions-particulieres-rcpro-varenne-2026.pdf": generer_cp_varenne,
    "devis-varenne-2026-031.pdf": generer_devis_varenne,
    "conditions-particulieres-multirisque-sauvaget-2026.pdf": generer_cp_sauvaget,
}
FICHIERS_DEVIS_MARTIN = [f"devis-martin-{d.numero}.pdf" for d in DEVIS_MARTIN]


def generer_activites(dossier: Path = DOSSIER) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, contenu in FICHIERS_TEXTE.items():
        (dossier / nom).write_bytes(contenu())
    for nom, fonction in FICHIERS_PDF.items():
        fonction(dossier / nom)
    generer_devis_martin(dossier)


if __name__ == "__main__":
    generer_activites()
    print(f"Pièces du Contrôleur des activités assurées reconstruites dans {DOSSIER.relative_to(RACINE)}/")
