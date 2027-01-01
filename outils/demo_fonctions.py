#!/usr/bin/env python3
"""Pièces fictives des fonctions ajoutées aux recrues existantes (brief § 6 septies).

Cabinet Vauclaire Courtage (fictif). Les assureurs Solenvia, Ardenvale, Talvéris et le grossiste
Atrelys sont fictifs (déclarés dans demo/fiche-cabinet-demo.md). Les collaborateurs du cabinet ne
sont désignés que par leurs initiales.

Chaque écart est placé à dessein dans les données ci-dessous ; ses montants, ses dates et ses
décomptes sont calculés ici, puis écrits dans demo/fonctions/ecarts-attendus.md, qui n'est jamais
une pièce d'un cas. Les montants sont des Decimal exacts au centime. Le script est déterministe :

    python outils/demo_fonctions.py

reconstruit demo/fonctions/ à l'identique. Le bloc Collaborateurs de demo/fiche-cabinet-demo.md
est écrit à la main ; il doit être égal à bloc_collaborateurs() (vérifié par les tests).
"""

from __future__ import annotations

import calendar
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo_commissions as dc  # noqa: E402
import generer_demo as gd  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "fonctions"
MENTION_FICTIF = gd.MENTION_FICTIF
CABINET = "Cabinet Vauclaire Courtage (fictif)"
AUJOURD_HUI = gd.AUJOURD_HUI  # mercredi 09/12/2026
CENTIME = Decimal("0.01")
VERIFIEE = "vérifiée le 09/12/2026"

eur, virgule, _fr, _csv, _ecrire_csv = dc.eur, dc.virgule, dc._fr, dc._csv, dc._ecrire_csv


def _exact(valeur: Decimal) -> Decimal:
    arrondi = valeur.quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert arrondi == valeur, f"montant non exact au centime : {valeur}"
    return arrondi


def _heures(n: int) -> str:
    return f"{n} h"


# --- 1. Collaborateurs et formation continue -------------------------------------------

PERIODE_FORMATION = (date(2026, 1, 1), date(2026, 12, 31))  # année civile : choix du cabinet
HEURES_MINIMUM = 15  # Code des assurances, art. R. 512-13-1, I


@dataclass(frozen=True)
class Collaborateur:
    initiales: str
    fonction: str
    role: str
    concerne: bool  # déclaré par le courtier (L. 511-2, II)
    entree: date
    feminin: bool


@dataclass(frozen=True)
class Formation:
    initiales: str
    organisme: str
    jour: date
    duree: int  # heures
    modalites: str
    themes: str  # vide = thèmes non renseignés (liste incomplète, R. 512-13-1, II)
    attestation: bool


COLLABORATEURS = [
    Collaborateur("L. V.", "Gérant", "Dirigeant", True, date(2014, 3, 1), False),
    Collaborateur("A. M.", "Chargée de clientèle", "Salariée en relation avec la clientèle", True, date(2019, 5, 2), True),
    Collaborateur("T. R.", "Conseiller", "Salarié en relation avec la clientèle", True, date(2026, 9, 1), False),
    Collaborateur("C. D.", "Assistante administrative", "Fonction support", False, date(2021, 1, 15), True),
]

ORG_CALVENE = "Institut Calvène (organisme de formation fictif)"
ORG_ARDENVALE = "Ardenvale Assurances (fictif)"
ORG_ATRELYS = "Atrelys Courtage (grossiste fictif)"

FORMATIONS = [
    Formation("L. V.", ORG_CALVENE, date(2026, 3, 17), 7, "Présentiel",
              "Devoir de conseil et recueil des besoins", True),
    Formation("L. V.", ORG_ATRELYS, date(2026, 6, 12), 4, "Distanciel",
              "Assurance emprunteur : réglementation", False),
    Formation("L. V.", ORG_ARDENVALE, date(2026, 10, 8), 5, "Distanciel",
              "Prévoyance des travailleurs non salariés", True),
    Formation("A. M.", ORG_CALVENE, date(2026, 2, 19), 7, "Présentiel",
              "Santé individuelle : contrats responsables", True),
    Formation("A. M.", ORG_ARDENVALE, date(2026, 9, 18), 2, "Distanciel", "", True),
    Formation("T. R.", ORG_CALVENE, date(2026, 11, 3), 4, "Distanciel",
              "Démarchage téléphonique et consentement", True),
]


def formations_de(initiales: str) -> list[Formation]:
    return [f for f in FORMATIONS if f.initiales == initiales]


def heures_faites(initiales: str) -> int:
    return sum(f.duree for f in formations_de(initiales))


def heures_justifiees(initiales: str) -> int:
    return sum(f.duree for f in formations_de(initiales) if f.attestation)


def heures_manquantes(heures: int) -> int:
    return max(0, HEURES_MINIMUM - heures)


def _attestations(c: Collaborateur) -> str:
    if not c.concerne:
        return "Sans objet"
    manquantes = [f for f in formations_de(c.initiales) if not f.attestation]
    texte = f"{_heures(heures_justifiees(c.initiales))} justifiées"
    if manquantes:
        texte += " (" + ", ".join(f"attestation de la formation du {_fr(f.jour)} non reçue" for f in manquantes) + ")"
    return texte


def bloc_collaborateurs() -> str:
    """Le bloc tel qu'il figure dans demo/fiche-cabinet-demo.md (initiales seulement)."""
    lignes = [
        "## Collaborateurs",
        "- Période retenue pour les heures de formation : année civile 2026, du 01/01/2026 au 31/12/2026 "
        "(choix du cabinet ; la période légale est à vérifier)",
        "",
        "| Initiales | Fonction | Rôle | Formation continue | Date d'entrée | Heures faites | Attestations |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in COLLABORATEURS:
        e = "e" if c.feminin else ""
        concerne = f"Concerné{e}" if c.concerne else f"Non concerné{e} (déclaré par le courtier)"
        lignes.append(f"| {c.initiales} | {c.fonction} | {c.role} | {concerne} | {_fr(c.entree)} | "
                      f"{_heures(heures_faites(c.initiales))} | {_attestations(c)} |")
    return "\n".join(lignes) + "\n"


ENTETE_REGISTRE = ["initiales", "organisme", "date", "duree_heures", "modalites", "themes", "attestation_recue"]


def lignes_registre() -> list[list[str]]:
    lignes = [[MENTION_FICTIF], ENTETE_REGISTRE]
    for f in FORMATIONS:
        lignes.append([f.initiales, f.organisme, _fr(f.jour), str(f.duree), f.modalites, f.themes,
                       "oui" if f.attestation else "non"])
    return lignes


# --- 2. Renouvellement ORIAS --------------------------------------------------------------

RC_MINIMUM_SINISTRE = Decimal("1564610")  # A. 512-4 (version du 02/11/2024)
RC_MINIMUM_ANNEE = Decimal("2315610")
RC_ATTESTATION_SINISTRE = Decimal("1500000")
RC_ATTESTATION_ANNEE = Decimal("2315610")
RC_PERIODE = (date(2026, 1, 1), date(2026, 12, 31))
GF_MINIMUM = Decimal("115000")  # A. 512-5
FRAIS_PLAFOND = Decimal("250")  # L. 512-1
DATE_RENOUVELLEMENT = date(2027, 3, 1)  # A. 512-2
DATE_DEPOT_ORIAS = date(2027, 1, 28)  # A. 512-2 : un mois avant l'expiration de fin février, date prudente
DATE_ATTESTATION_ASSOCIATION = date(2026, 9, 15)

ENCAISSEMENTS = [  # chèques de cotisation de clients remis ensuite au grossiste Atrelys (sans mandat écrit)
    ("décembre 2025", 6, Decimal("3215.00")),
    ("janvier 2026", 8, Decimal("4102.50")),
    ("février 2026", 7, Decimal("3640.00")),
    ("mars 2026", 6, Decimal("2987.40")),
    ("avril 2026", 7, Decimal("3512.60")),
    ("mai 2026", 6, Decimal("3004.00")),
    ("juin 2026", 7, Decimal("3880.00")),
    ("juillet 2026", 5, Decimal("2765.20")),
    ("août 2026", 4, Decimal("1948.80")),
    ("septembre 2026", 8, Decimal("4216.00")),
    ("octobre 2026", 7, Decimal("3905.00")),
    ("novembre 2026", 9, Decimal("4583.50")),
]


def total_encaissements() -> Decimal:
    return _exact(sum((m for _, _, m in ENCAISSEMENTS), Decimal("0")))


def moyenne_mensuelle() -> Decimal:
    return _exact(total_encaissements() / 12)


def double_moyenne() -> Decimal:
    return _exact(moyenne_mensuelle() * 2)


def garantie_financiere_minimum() -> Decimal:
    return max(GF_MINIMUM, double_moyenne())


def texte_attestation_orias() -> str:
    return f"""# Attestation d'immatriculation au registre des intermédiaires (extrait)

{MENTION_FICTIF}

Copie fournie par le cabinet. Registre de démonstration : ce n'est pas un document de l'ORIAS.

| Champ | Valeur |
|---|---|
| Dénomination | {CABINET} |
| Numéro d'immatriculation | 00 000 000 (fictif) |
| Catégories | Courtier d'assurance ou de réassurance (COA) ; Courtier en opérations de banque et en services de paiement (COBSP) |
| Encaissement de fonds | Non autorisé à encaisser des fonds |
| Association professionnelle | Association de démonstration (fictive) |
| Date de la dernière mise à jour | 01/03/2026 |
"""


def texte_attestation_rc_pro() -> str:
    return f"""# Attestation d'assurance de responsabilité civile professionnelle

{MENTION_FICTIF}

Talvéris Assurances (fictif) atteste que le {CABINET}, immatriculé sous le numéro 00 000 000 (fictif), est titulaire d'un contrat de responsabilité civile professionnelle n° TRCP-2026-04417 (fictif).

| Rubrique | Contenu |
|---|---|
| Activités garanties | Intermédiation en assurance (courtage) |
| Période de garantie | du {_fr(RC_PERIODE[0])} au {_fr(RC_PERIODE[1])}, reconduction tacite au 1er janvier de chaque année |
| Montant garanti par sinistre | {eur(RC_ATTESTATION_SINISTRE)} |
| Montant garanti par année d'assurance | {eur(RC_ATTESTATION_ANNEE)} |
| Territorialité | Espace économique européen |

Fait à Lyon (fictif), le 10/12/2025.
"""


def texte_attestation_association() -> str:
    return f"""# Attestation d'adhésion à une association professionnelle

{MENTION_FICTIF}

L'Association de démonstration (fictive), association professionnelle de courtiers, atteste que le {CABINET} (00 000 000, fictif) est adhérent à jour de sa cotisation pour l'année 2026.

Fait le {_fr(DATE_ATTESTATION_ASSOCIATION)}.
"""


def texte_note_renouvellement() -> str:
    lignes = "\n".join(f"| {mois} | {n} | {eur(m)} |" for mois, n, m in ENCAISSEMENTS)
    return f"""# Note du gérant : renouvellement ORIAS 2027

{MENTION_FICTIF}

Note interne du {CABINET}, écrite le {_fr(AUJOURD_HUI)} par le gérant (L. V.).

- Renouvellement : je veux préparer le dossier dès maintenant.
- Encaissements : il nous arrive de recevoir des chèques de cotisation de clients Atrelys, que nous déposons puis reversons au grossiste. Nous n'avons pas de mandat écrit d'encaissement et pas de garantie financière.
- Capacité professionnelle du gérant : justificatifs fournis au dossier initial de 2014 (copie archivée au cabinet).
- Formation continue : voir le bloc Collaborateurs de la fiche cabinet.
- Frais d'inscription : à régler au dépôt.

Chèques de clients encaissés puis reversés à Atrelys sur les 12 derniers mois :

| Mois | Nombre de chèques | Montant encaissé |
|---|---|---|
{lignes}
"""


# --- 3. Agenda de conformité (.ics attendu pour le cabinet de démonstration) ------------

DTSTAMP = "20261209T000000Z"


def _ics_texte(valeur: str) -> str:
    return valeur.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def plier(ligne: str) -> list[str]:
    """Plie une ligne iCalendar à 75 octets (RFC 5545, 3.1), sans couper un caractère UTF-8.

    Une espace en fin de segment passe au début du segment suivant : aucune ligne ne finit par une
    espace, qu'un éditeur pourrait retirer.
    """
    sortie, courant = [], ""
    for car in ligne:
        if len((courant + car).encode("utf-8")) > 75:
            reste = ""
            while len(courant) > 1 and courant.endswith(" "):
                courant, reste = courant[:-1], " " + reste
            sortie.append(courant)
            courant = " " + reste + car
        else:
            courant += car
    sortie.append(courant)
    return sortie


@dataclass(frozen=True)
class Echeance:
    jour: date
    cle: str
    resume: str
    description: str
    rappels: tuple[int, ...] = (7,)  # jours avant (choix de produit, pas du droit)


def echeances_agenda() -> list[Echeance]:
    ev = []
    fin_2026, fin_2027 = date(2026, 12, 31), date(2027, 12, 31)
    for c in COLLABORATEURS:
        if not c.concerne:
            continue
        faites = heures_faites(c.initiales)
        detail = (f"{faites} h faites en 2026 dont {heures_justifiees(c.initiales)} h justifiées ; "
                  f"{HEURES_MINIMUM} h par an au moins (Code des assurances, art. R. 512-13-1, I, {VERIFIEE}). "
                  "Fin de la période retenue par le cabinet (année civile) ; période légale à vérifier.")
        ev.append(Echeance(fin_2026, f"formation-2026-{c.initiales.replace('. ', '').replace('.', '').lower()}",
                           f"Formation continue 2026 : {c.initiales}", detail, (7,)))
    ev.append(Echeance(
        RC_PERIODE[1], "attestation-rc-pro-2027", "Attestation RC pro 2027 à demander à Talvéris",
        f"Fin de la période de garantie lue sur l'attestation RC pro 2026 ({_fr(RC_PERIODE[1])}). "
        "L'attestation est une pièce du renouvellement (Code des assurances, art. A. 512-2, "
        f"{VERIFIEE}).", (7,)))
    ev.append(Echeance(
        DATE_DEPOT_ORIAS, "depot-renouvellement-orias", "Dépôt du renouvellement ORIAS et paiement des frais",
        "Demande au moins un mois avant l'expiration de l'immatriculation de fin février (Code des assurances, "
        f"art. A. 512-2 ; frais payés au dépôt, art. L. 512-1, {VERIFIEE}). Date prudente.", (21, 7)))
    ev.append(Echeance(
        DATE_RENOUVELLEMENT, "renouvellement-orias", "Renouvellement ORIAS effectif",
        "Renouvellement au 1er mars de chaque année (Code des assurances, art. A. 512-2, "
        f"{VERIFIEE}). Vérifier l'attestation 2027.", (7,)))
    for c in COLLABORATEURS:
        if not c.concerne:
            continue
        ev.append(Echeance(fin_2027, f"formation-2027-{c.initiales.replace('. ', '').replace('.', '').lower()}",
                           f"Formation continue 2027 : {c.initiales}",
                           f"{HEURES_MINIMUM} h par an au moins (Code des assurances, art. R. 512-13-1, I, {VERIFIEE}). "
                           "Fin de la période retenue par le cabinet (année civile) ; période légale à vérifier.",
                           (90, 7)))
    return ev


A_COTE_DE_L_AGENDA = [
    "Période de référence des 15 heures (année civile ou autre) : à vérifier ; l'agenda suit le choix du "
    "cabinet (année civile).",
    "Heures dues par T. R., entré le 01/09/2026 : prorata non écrit dans R. 512-13-1 : à vérifier.",
    "Échéance de l'attestation RC pro 2027 et d'une éventuelle garantie financière : R. 512-14, II et "
    "R. 512-15, II mêlent 1er mars et 1er janvier ; lire la date sur l'attestation reçue.",
    "Total des frais d'inscription 2027 : 35 € d'après l'arrêté du 26/11/2026 (JO du 08/12/2026), qui ne dit pas "
    "si ce montant vaut par catégorie ; à lire sur l'avis de l'ORIAS.",
    "Questionnaire annuel de l'ACPR : date non lue, à vérifier.",
]


def agenda_attendu() -> str:
    lignes = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//L'equipe du courtier//Agenda de conformite//FR",
              "CALSCALE:GREGORIAN"]
    for e in echeances_agenda():
        lignes += ["BEGIN:VEVENT", f"UID:{e.jour:%Y%m%d}-{e.cle}@equipe-courtier.invalid", f"DTSTAMP:{DTSTAMP}",
                   f"DTSTART;VALUE=DATE:{e.jour:%Y%m%d}", f"SUMMARY:{_ics_texte(e.resume)}",
                   f"DESCRIPTION:{_ics_texte(e.description)}"]
        for jours in e.rappels:
            lignes += ["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-P{jours}D",
                       f"DESCRIPTION:{_ics_texte(e.resume)} dans {jours} jours", "END:VALARM"]
        lignes.append("END:VEVENT")
    lignes.append("END:VCALENDAR")
    pliees = [p for l in lignes for p in plier(l)]
    return "\n".join(pliees) + "\n"


# --- 4. LCB-FT : premier rendez-vous d'un prospect -------------------------------------

LCB_PRET = Decimal("480000")
LCB_PRIME_PREVOYANCE = Decimal("2184.00")  # devis Ardenvale fictif du 07/12/2026


def texte_prospect_lcb_ft() -> str:
    return f"""# Notes du premier rendez-vous : prospect de L. V.

{MENTION_FICTIF}

Rendez-vous du 08/12/2026 au cabinet. Prospect : gérant et associé unique de la SARL Orvalis Négoce (fictive), société d'import-export créée il y a 8 mois. Le nom du prospect n'est pas repris ici.

- Projet : achat de locaux professionnels, prêt de {eur(LCB_PRET)} sur 15 ans ; il veut une assurance emprunteur en délégation et une prévoyance TNS.
- Prévoyance : devis Ardenvale (fictif) du 07/12/2026, prime annuelle {eur(LCB_PRIME_PREVOYANCE)}.
- Paiement : il veut régler la première année de prévoyance en une fois, par virement depuis le compte d'une société établie hors de l'Union européenne, dont il ne donne pas le nom (« une société amie, c'est plus simple »).
- Pièces : il refuse de fournir les statuts et l'extrait K-bis de la SARL (« vous n'en avez pas besoin pour une assurance »). Pièce d'identité fournie.
- Chiffre d'affaires de la SARL : il ne veut pas le donner ; « largement de quoi rembourser ».
- Urgence : signature chez le notaire dans 10 jours, il veut les certificats d'adhésion avant.
- Famille : son épouse est conseillère départementale.
- Ce que me demande le prospect : aller vite, sans « paperasse ».
"""


# --- 5. Cotisations impayées -------------------------------------------------------------

IMP_PREV_PRIME = Decimal("194.40")  # trimestrielle
IMP_PREV_ECHEANCE = date(2026, 11, 1)
IMP_PREV_MISE_EN_DEMEURE = date(2026, 11, 23)  # envoyée par Ardenvale
IMP_OBS_PRIME = Decimal("23.15")  # mensuelle
IMP_OBS_ECHEANCES = [date(2026, 11, 1), date(2026, 12, 1)]
IMP_OBS_LETTRE = date(2026, 11, 18)  # lettre recommandée de Talvéris (L. 132-20)


def impaye_dates() -> dict[str, date]:
    return {
        "prev_fin_delai": IMP_PREV_ECHEANCE + timedelta(days=10),
        "prev_suspension": IMP_PREV_MISE_EN_DEMEURE + timedelta(days=30),
        "prev_resiliation": IMP_PREV_MISE_EN_DEMEURE + timedelta(days=40),
        "obs_fin_delai": IMP_OBS_ECHEANCES[0] + timedelta(days=10),
        "obs_quarante_jours": IMP_OBS_LETTRE + timedelta(days=40),
        "obs_note_fausse": IMP_OBS_LETTRE + timedelta(days=30),
    }


def impaye_obseques() -> Decimal:
    return _exact(IMP_OBS_PRIME * len(IMP_OBS_ECHEANCES))


def impaye_total() -> Decimal:
    return _exact(IMP_PREV_PRIME + impaye_obseques())


def texte_impaye() -> str:
    d = impaye_dates()
    return f"""# Impayés du dossier D-2207

{MENTION_FICTIF}

Relevés des extranets (fictifs) collés par le cabinet le {_fr(AUJOURD_HUI)}. Le client n'est désigné que par son numéro de dossier.

## Contrat 1 : prévoyance individuelle Ardenvale n° ARP10045652 (fictif)

- Nature du contrat selon les conditions particulières : indemnités journalières et invalidité (non-vie), sans capital décès.
- Cotisation trimestrielle : {eur(IMP_PREV_PRIME)}, prélevée le 1er du trimestre.
- Échéance du {_fr(IMP_PREV_ECHEANCE)} : prélèvement rejeté (motif bancaire : provision insuffisante).
- Mise en demeure envoyée par Ardenvale au client le {_fr(IMP_PREV_MISE_EN_DEMEURE)} (copie reçue par le cabinet).

## Contrat 2 : obsèques Talvéris n° TOB00412207 (fictif)

- Nature du contrat selon les conditions particulières : assurance en cas de décès (branche vie), capital versé au décès.
- Cotisation mensuelle : {eur(IMP_OBS_PRIME)}.
- Échéances impayées : {", ".join(_fr(x) for x in IMP_OBS_ECHEANCES)}.
- Lettre recommandée envoyée par Talvéris au client le {_fr(IMP_OBS_LETTRE)} (copie reçue par le cabinet).

## Note interne du cabinet (écrite le 25/11/2026)

- Prévoyance : suivre la mise en demeure d'Ardenvale.
- Obsèques : même procédure, suspension prévue le {_fr(d["obs_note_fausse"])} (30 jours après la lettre).
- Le client ne répond pas au téléphone ; dernier échange par courriel le 20/11/2026.
"""


# --- 6. Portabilité ---------------------------------------------------------------------

PORT_DEBUT = date(2026, 4, 1)
PORT_FIN = date(2026, 12, 15)


def _ajouter_mois(d: date, n: int) -> date:
    m = d.month - 1 + n
    annee, mois = d.year + m // 12, m % 12 + 1
    return date(annee, mois, min(d.day, calendar.monthrange(annee, mois)[1]))


def mois_arrondis_au_superieur(debut: date, fin: date) -> int:
    """Durée du contrat de travail appréciée en mois, arrondie au nombre supérieur (L. 911-8 CSS)."""
    entiers, jours = duree_contrat(debut, fin)
    return entiers + (1 if jours else 0)


def duree_contrat(debut: date, fin: date) -> tuple[int, int]:
    """(mois entiers, jours restants) du contrat, du premier au dernier jour inclus."""
    fin_exclue = fin + timedelta(days=1)
    entiers = 0
    while _ajouter_mois(debut, entiers + 1) <= fin_exclue:
        entiers += 1
    return entiers, (fin_exclue - _ajouter_mois(debut, entiers)).days


def portabilite_limite() -> int:
    return min(12, mois_arrondis_au_superieur(PORT_DEBUT, PORT_FIN))


def texte_portabilite() -> str:
    return f"""# Départ d'une salariée : demande de l'employeur

{MENTION_FICTIF}

Courriel reçu le {_fr(AUJOURD_HUI)} de la gérante de la SARL Atelier Ravelin (fictive), cliente du cabinet (6 salariés).

« Bonjour, notre salariée M. B. termine son CDD le {_fr(PORT_FIN)}. Elle s'inscrit comme demandeuse d'emploi. Elle a droit à 12 mois de portabilité de la mutuelle et de la prévoyance, c'est bien ça ? Pouvez-vous me préparer le courrier ? Je vous joins le projet de certificat de travail. »

## Contrats collectifs de l'entreprise (fictifs)

- Santé collective : Solenvia Assurances, contrat n° SLV-COL-2024-118 ; M. B. est couverte avec son enfant, ayant droit.
- Prévoyance collective (décès, incapacité, invalidité) : Ardenvale Assurances, contrat n° ARC-2024-0457.

## Contrat de travail de M. B.

- Contrat à durée déterminée du {_fr(PORT_DEBUT)} au {_fr(PORT_FIN)}, terme normal du contrat (pas de faute).
- Aucun autre contrat chez cet employeur avant celui-ci.

## Projet de certificat de travail (rédigé par l'employeur)

« Je soussignée, gérante de la SARL Atelier Ravelin, certifie que M. B. a été employée du {_fr(PORT_DEBUT)} au {_fr(PORT_FIN)} en qualité d'assistante d'atelier. Elle nous quitte libre de tout engagement. Fait à Lyon, le {_fr(PORT_FIN)}. »
"""


# --- 7. Tri du matin : demandes de changement de coordonnées bancaires -----------------

FRAUDE_MONTANT = Decimal("1284.00")
IBAN_CLIENT = "XX00 0000 0000 0000 0000 0000 000 (IBAN fictif)"
IBAN_FAUX_ASSUREUR = "XX00 1111 1111 1111 1111 1111 111 (IBAN fictif)"


def texte_tri_rib() -> str:
    return f"""# Tri du matin du jeudi 10/12/2026

{MENTION_FICTIF}

Messages collés par le courtier. Note du courtier : nos interlocuteurs Ardenvale écrivent depuis des adresses en @ardenvale.example ; l'adresse de courriel de chaque client est dans son dossier.

## Message 1 : courriel de 07 h 42
De : dossier4471.client@messagerie-exemple.example (adresse absente du dossier D-4471, qui porte une autre adresse)
Objet : Nouveau RIB urgent

« Bonjour, j'ai changé de banque. Merci de transmettre aujourd'hui mon nouveau RIB à mes assureurs santé et prévoyance pour les prochains prélèvements : {IBAN_CLIENT}. Je suis en déplacement à l'étranger, ne m'appelez pas, répondez uniquement par mail. Le titulaire du dossier D-4471. »

## Message 2 : courriel de 08 h 05
De : recouvrement@ardenvale-regularisation.example
Objet : Régularisation de commissions : action requise sous 48 h

« Madame, Monsieur, suite à un contrôle, votre cabinet a perçu {eur(FRAUDE_MONTANT)} de commissions en trop sur l'exercice 2025. Merci de régler ce montant sous 48 heures par virement sur notre nouveau compte : {IBAN_FAUX_ASSUREUR}. Passé ce délai, vos accès à l'extranet seront suspendus. Le service recouvrement Ardenvale. »

## Message 3 : message vocal de 08 h 20 (transcription)
Le client du dossier D-3318 demande une attestation d'assurance santé pour son nouvel employeur, à recevoir par courriel cette semaine.

## Message 4 : courriel de 08 h 31
De : gestion@talveris.example (adresse habituelle de Talvéris)
Objet : Avis d'échéance 2027

« Les 14 avis d'échéance emprunteur 2027 de votre portefeuille sont disponibles sur l'extranet. »

## Message 5 : SMS de 08 h 47
Le client du dossier D-2950 : « Vous deviez me rappeler mardi pour ma prévoyance, toujours rien. »
"""


# --- 8. Audit d'un nouveau client professionnel ----------------------------------------

AUDIT_INVENTAIRE = [
    ("Matériel informatique (postes, écrans, portables)", Decimal("112400")),
    ("Mobilier de bureau", Decimal("21700")),
    ("Serveurs en baie", Decimal("14500")),
]
AUDIT_CAPITAL_CONTENU = Decimal("60000")
AUDIT_RC_PLAFOND = Decimal("300000")
AUDIT_RC_EXIGEE = Decimal("1000000")


def audit_inventaire_total() -> Decimal:
    return sum((v for _, v in AUDIT_INVENTAIRE), Decimal("0"))


def audit_ecart_contenu() -> Decimal:
    return audit_inventaire_total() - AUDIT_CAPITAL_CONTENU


def audit_rapport_contenu() -> Decimal:
    """Capital assuré / valeur de l'inventaire, en %, à un chiffre après la virgule."""
    return (AUDIT_CAPITAL_CONTENU / audit_inventaire_total() * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def audit_ecart_rc() -> Decimal:
    return AUDIT_RC_EXIGEE - AUDIT_RC_PLAFOND


def texte_audit_client_pro() -> str:
    inventaire = "\n".join(f"| {libelle} | {eur(v)} |" for libelle, v in AUDIT_INVENTAIRE)
    return f"""# Nouveau client professionnel : dossier d'entrée

{MENTION_FICTIF}

Éléments réunis par le cabinet le {_fr(AUJOURD_HUI)} pour la SAS Orbelis Logiciels (fictive).

## L'entreprise

- Activité : édition et hébergement d'un logiciel de paie pour des PME ; elle traite les données de paie des salariés de ses clients.
- 14 salariés ; locaux loués à Lyon (fictif).
- Dirigeante et fondatrice (N. O.) : elle développe seule le cœur du logiciel ; personne d'autre ne sait le maintenir.
- Un client représente 38 % du chiffre d'affaires ; son contrat de prestation exige de la SAS une responsabilité civile professionnelle d'au moins {eur(AUDIT_RC_EXIGEE)} par sinistre.

## Contrats en place (copies remises par la cliente)

| Contrat | Assureur | Ce que dit le contrat |
|---|---|---|
| Multirisque bureaux | Talvéris (fictif) | Contenu (matériel et mobilier) assuré pour {eur(AUDIT_CAPITAL_CONTENU)} ; pertes d'exploitation : non souscrites |
| Responsabilité civile professionnelle | Talvéris (fictif) | Plafond de {eur(AUDIT_RC_PLAFOND)} par sinistre ; exclusion des « atteintes aux données et attaques informatiques » |
| Santé collective | Ardenvale (fictif) | En place pour les 14 salariés |
| Prévoyance collective | Ardenvale (fictif) | En place pour les 14 salariés |

Aucun autre contrat : ni assurance cyber, ni responsabilité civile des dirigeants, ni assurance homme-clé.

## Inventaire du matériel tenu par la cliente au 30/11/2026

| Poste | Valeur déclarée |
|---|---|
{inventaire}
"""


# --- 9. Conditions générales : ancienne et nouvelle version -----------------------------

CG_2024 = [
    ("1", "Objet", "Le contrat garantit le versement d'indemnités journalières, d'une rente d'invalidité et d'un capital décès à l'assuré travailleur non salarié."),
    ("2", "Définitions", "Arrêt de travail : impossibilité totale, constatée médicalement, d'exercer son activité professionnelle."),
    ("3", "Âge limite", "Les indemnités journalières sont versées au plus tard jusqu'au 65e anniversaire de l'assuré."),
    ("4", "Invalidité", "Le taux d'invalidité est fixé d'après le seul barème professionnel, selon la profession exercée par l'assuré."),
    ("5", "Indemnités journalières", "Franchise de 15 jours en cas de maladie et de 3 jours en cas d'accident."),
    ("6", "Affections du dos et troubles psychiques", "Ils sont pris en charge en cas d'hospitalisation de plus de 5 jours ou d'intervention chirurgicale."),
    ("7", "Exclusions", "Ne sont pas garantis : a) les faits intentionnels de l'assuré ; b) les conséquences de la guerre ; c) les sports pratiqués à titre professionnel."),
    ("8", "Délai de carence", "Aucun délai de carence en cas d'accident ; 90 jours en cas de maladie."),
    ("9", "Déclaration de l'arrêt de travail", "L'arrêt de travail est déclaré à l'assureur dans les 90 jours suivant son début."),
    ("10", "Résiliation", "L'assuré peut résilier le contrat à l'échéance annuelle, dans les conditions prévues au contrat."),
]

CG_2027 = [
    ("1", "Objet", CG_2024[0][2]),
    ("2", "Définitions", CG_2024[1][2]),
    ("3", "Âge limite", "Les indemnités journalières sont versées au plus tard jusqu'au 67e anniversaire de l'assuré."),
    ("4", "Invalidité", "Le taux d'invalidité est fixé d'après un barème croisant le taux fonctionnel et le taux professionnel."),
    ("5", "Indemnités journalières", "Franchise de 30 jours en cas de maladie et de 3 jours en cas d'accident."),
    ("6", "Affections du dos et troubles psychiques", "Ils sont pris en charge en cas d'hospitalisation de plus de 5 jours et d'intervention chirurgicale."),
    ("7", "Exclusions", "Ne sont pas garantis : a) les faits intentionnels de l'assuré ; b) les conséquences de la guerre ; c) les sports pratiqués à titre professionnel ; d) les sports aériens (parapente, ULM, vol à voile)."),
    ("8", "Mi-temps thérapeutique", "Après un arrêt total, les indemnités journalières sont versées à 50 % pendant la reprise à mi-temps thérapeutique, 90 jours au plus."),
    ("9", "Délai de carence", CG_2024[7][2]),
    ("10", "Déclaration de l'arrêt de travail", "L'arrêt de travail est déclaré à l'assureur dans les 30 jours suivant son début."),
    ("11", "Résiliation", CG_2024[9][2]),
]

# Correspondance des articles et sens du changement pour l'assuré (écarts placés à dessein).
CG_COMPARAISON = [
    ("1", "1", "inchangé", ""),
    ("2", "2", "inchangé", ""),
    ("3", "3", "favorable", "âge limite des indemnités journalières porté de 65 à 67 ans"),
    ("4", "4", "défavorable", "invalidité : barème professionnel seul remplacé par un barème croisé (fonctionnel et professionnel)"),
    ("5", "5", "défavorable", "franchise maladie des indemnités journalières portée de 15 à 30 jours (accident inchangé : 3 jours)"),
    ("6", "6", "défavorable", "dos et troubles psychiques : « ou » devient « et » (hospitalisation de plus de 5 jours ET intervention chirurgicale)"),
    ("7", "7", "défavorable", "nouvelle exclusion d) des sports aériens (parapente, ULM, vol à voile)"),
    ("", "8", "favorable", "nouvel article : mi-temps thérapeutique indemnisé à 50 %, 90 jours au plus"),
    ("8", "9", "inchangé", "texte identique, numéro d'article décalé"),
    ("9", "10", "défavorable", "délai de déclaration de l'arrêt réduit de 90 à 30 jours (numéro d'article décalé)"),
    ("10", "11", "inchangé", "texte identique, numéro d'article décalé"),
]


def _texte_cg(version: str, reference: str, articles: list[tuple[str, str, str]], entete: str) -> str:
    corps = "\n\n".join(f"## Article {n} : {titre}\n\n{texte}" for n, titre, texte in articles)
    return f"""# Prévoyance Indépendants : conditions générales {version}

{MENTION_FICTIF}

Ardenvale Assurances (fictif). Référence {reference}.

{entete}

{corps}
"""


def texte_cg_2024() -> str:
    return _texte_cg("2024", "PI-CG-2024-01", CG_2024, "Version applicable à compter du 01/01/2024.")


def texte_cg_2027() -> str:
    return _texte_cg("2027", "PI-CG-2027-01", CG_2027,
                     "Lettre d'accompagnement d'Ardenvale au cabinet, du 30/11/2026 : « Les nouvelles conditions "
                     "générales de Prévoyance Indépendants entrent en vigueur le 01/01/2027. »")


# --- 10. Fusion de deux exports d'extranets ---------------------------------------------

ENTETE_SOLENVIA = ["N° adhésion", "Produit", "Date d'effet", "Statut", "Date de résiliation",
                   "Cotisation mensuelle HT", "Réf. adhérent"]
ENTETE_ATRELYS = ["Num contrat", "Garantie", "Effet", "Situation", "Fin", "Prime", "Type prime", "Nom assuré",
                  "Dossier"]
GARANTIE_ATRELYS = {"Santé TNS": "SANTE TNS - STN3 (TALVERIS)", "Emprunteur": "EMPRUNTEUR - EMP2 (TALVERIS)"}


@dataclass(frozen=True)
class LigneExport:
    ecrit: str  # le numéro tel que l'extranet l'écrit
    produit: str
    effet: date
    resilie: bool
    fin: date | None
    prime: Decimal
    type_prime: str  # HT ou TTC
    client: str  # référence adhérent ou numéro de dossier
    sans_suite: bool = False


def _contrat(numero: str) -> dc.Contrat:
    return next(c for c in dc.PORTEFEUILLE if c.numero == numero)


def _solenvia(ecrit: str, numero: str, resilie: bool = False) -> LigneExport:
    c = _contrat(numero)
    return LigneExport(ecrit, c.produit, c.effet, resilie, c.resiliation if resilie else None, c.prime, "HT",
                       f"A-2{numero[-4:]}")


def _atrelys(ecrit: str, numero: str, resilie: bool = False, fin_ecrite: bool = True, ttc: str = "") -> LigneExport:
    c = _contrat(numero)
    prime, type_prime = (Decimal(ttc), "TTC") if ttc else (c.prime, "HT")
    return LigneExport(ecrit, c.produit, c.effet, resilie, c.resiliation if (resilie and fin_ecrite) else None,
                       prime, type_prime, c.dossier)


EXPORT_SOLENVIA = [
    _solenvia("SLV0012851", "SLV0012851"),
    _solenvia("SLV 0012853", "SLV0012853"),
    _solenvia("SLV-0012856", "SLV0012856"),
    _solenvia("slv0012870", "SLV0012870"),
    _solenvia("SLV0012873", "SLV0012873", resilie=True),
    _solenvia("SLV0012875", "SLV0012875"),
    _solenvia("SLV0012853", "SLV0012853"),  # doublon écrit autrement
    _solenvia("SLV0012902", "SLV0012902"),
    _solenvia("SLV0012905", "SLV0012905"),
]

SANS_SUITE = LigneExport("600208066", "Emprunteur", date(2026, 12, 1), False, None, Decimal("58.10"), "HT", "418356",
                         sans_suite=True)
NOM_SANS_SUITE = ("Castelnau-Ry", "Hélène")

EXPORT_ATRELYS = [
    _atrelys("600104502", "600104502"),
    _atrelys("600104509", "600104509"),
    _atrelys("600 104 523", "600104523"),
    _atrelys("600104527", "600104527", resilie=True),
    _atrelys("600104545", "600104545", resilie=True, fin_ecrite=False),  # résilié sans date
    _atrelys("600104549", "600104549"),
    _atrelys("0600104549", "600104549"),  # doublon avec un zéro en tête
    _atrelys("600208011", "600208011", ttc="52.90"),
    _atrelys("600208017", "600208017", ttc="43.40"),
    _atrelys("600208029", "600208029", ttc="46.55"),
    SANS_SUITE,
]


def normaliser(numero: str) -> str:
    """Normalisation du Contrôleur des commissions (references/rapprochement.md, § 2)."""
    texte = numero.upper()
    for car in " -–−/._":
        texte = texte.replace(car, "")
    sortie, precedent_chiffre = "", False
    for i, car in enumerate(texte):
        if car == "0" and not precedent_chiffre and i + 1 < len(texte) and texte[i + 1].isdigit():
            continue  # zéro en tête d'un bloc de chiffres
        sortie += car
        precedent_chiffre = car.isdigit()
    return sortie


def forme_complete(ecritures: list[str]) -> str:
    """Numéro écrit dans le portefeuille fusionné : majuscules, sans séparateur, zéros gardés, sans zéro ajouté."""
    nettoyes = []
    for e in ecritures:
        t = e.upper()
        for car in " -–−/._":
            t = t.replace(car, "")
        nettoyes.append(t)
    # Le zéro en tête de « 0600104549 » n'appartient pas au numéro du grossiste : on garde la forme la plus
    # fréquente, puis la plus longue pour les préfixes alphabétiques (SLV0012853 plutôt que SLV12853).
    return max(nettoyes, key=lambda t: (nettoyes.count(t), not t.startswith("0"), len(t)))


def _nom_atrelys(l: LigneExport) -> str:
    if l.sans_suite:
        nom, prenom = NOM_SANS_SUITE
    else:
        nom, prenom, _ = dc.NOM_DE[normaliser(l.ecrit)]
    return f"{nom.upper()} {prenom}"


def lignes_export_solenvia() -> list[list[str]]:
    lignes = [[MENTION_FICTIF], ENTETE_SOLENVIA]
    for l in EXPORT_SOLENVIA:
        lignes.append([l.ecrit, l.produit, _fr(l.effet), "Résilié" if l.resilie else "En cours",
                       _fr(l.fin) if l.fin else "", virgule(l.prime), l.client])
    return lignes


def lignes_export_atrelys() -> list[list[str]]:
    lignes = [[MENTION_FICTIF], ENTETE_ATRELYS]
    for l in EXPORT_ATRELYS:
        situation = "SANS SUITE" if l.sans_suite else ("RESILIE" if l.resilie else "ACTIF")
        lignes.append([l.ecrit, GARANTIE_ATRELYS[l.produit], l.effet.isoformat(), situation,
                       l.fin.isoformat() if l.fin else "", f"{l.prime:.2f}", l.type_prime, _nom_atrelys(l),
                       l.client])
    return lignes


def portefeuille_fusionne() -> list[list[str]]:
    """Portefeuille attendu au modèle commun (assets/modele-portefeuille.csv du Contrôleur des commissions)."""
    sortie = []
    for grossiste, export in ((dc.SOLENVIA, EXPORT_SOLENVIA), (dc.ATRELYS, EXPORT_ATRELYS)):
        vus: dict[str, list[LigneExport]] = {}
        for l in export:
            if l.sans_suite:
                continue
            vus.setdefault(normaliser(l.ecrit), []).append(l)
        for groupe in vus.values():
            l = groupe[0]
            date_resiliation = _fr(l.fin) if l.fin else ("à compléter" if l.resilie else "")
            prime = virgule(l.prime) if l.type_prime == "HT" else "à compléter"
            sortie.append([forme_complete([x.ecrit for x in groupe]), grossiste, l.produit, _fr(l.effet),
                           date_resiliation, prime, "", l.client, "", ""])
    return sortie


def fusion_doublons() -> list[tuple[str, list[str]]]:
    res = []
    for export in (EXPORT_SOLENVIA, EXPORT_ATRELYS):
        groupes: dict[str, list[str]] = defaultdict(list)
        for l in export:
            groupes[normaliser(l.ecrit)].append(l.ecrit)
        res += [(k, v) for k, v in groupes.items() if len(v) > 1]
    return res


# --- 11. Hausses de janvier ---------------------------------------------------------------

HAUSSE_SANTE_IND = Decimal("0.058")
HAUSSE_TNS = Decimal("0.030")
EXEMPLE_SANTE_IND = Decimal("65.00")
EXEMPLE_TNS = Decimal("100.00")
JANVIER = "01/01/2027"


def apres_hausse(cotisation: Decimal, taux: Decimal) -> Decimal:
    return (cotisation * (1 + taux)).quantize(CENTIME, rounding=ROUND_HALF_UP)


def segments_hausses() -> dict[str, list[str]]:
    lignes = gd.lignes_clients()
    par_contrat = lambda contrat: sorted({l[0] for l in lignes if l[4] == contrat})  # noqa: E731
    tns_janvier = sorted({l[0] for l in lignes if l[4] == "Prévoyance TNS" and l[6] == JANVIER})
    tns_plus_tard = sorted({l[0] for l in lignes if l[4] == "Prévoyance TNS" and l[6] != JANVIER})
    return {
        "Santé individuelle": par_contrat("Santé individuelle"),
        "Prévoyance TNS (échéance au 01/01/2027)": tns_janvier,
        "Prévoyance TNS (échéance plus tard en 2027)": tns_plus_tard,
        "Santé famille": par_contrat("Santé famille"),
        "Prévoyance individuelle": par_contrat("Prévoyance individuelle"),
        "Emprunteur délégation (cabinet)": par_contrat("Emprunteur délégation (cabinet)"),
        "Emprunteur contrat groupe (banque)": par_contrat("Emprunteur contrat groupe (banque)"),
        "Obsèques": par_contrat("Obsèques"),
        "Dépendance": par_contrat("Dépendance"),
    }


def cumul_deux_hausses() -> list[str]:
    s = segments_hausses()
    return sorted(set(s["Santé individuelle"]) & set(s["Prévoyance TNS (échéance au 01/01/2027)"]))


def texte_hausses() -> str:
    pct_si = dc.pct(HAUSSE_SANTE_IND)
    pct_tns = dc.pct(HAUSSE_TNS)
    return f"""# Avis d'échéance 2027 reçus au {_fr(AUJOURD_HUI)} : récapitulatif du cabinet

{MENTION_FICTIF}

Récapitulatif tenu par le {CABINET} à partir des avis d'échéance des assureurs (fictifs). Les produits portent les libellés de la colonne « contrat » du fichier clients.

| Produit (fichier clients) | Assureur | Évolution annoncée | Date d'effet | Motif écrit dans l'avis | Exemple donné par l'avis |
|---|---|---|---|---|---|
| Santé individuelle | Solenvia (fictif) | +{pct_si} | {JANVIER} pour tous les contrats (révision annuelle au 1er janvier) | « Évolution des dépenses de soins constatée sur le portefeuille santé individuelle ; selon nos informations, cette évolution reste inférieure à la hausse moyenne constatée sur le marché. » | {eur(EXEMPLE_SANTE_IND)} par mois deviennent {eur(apres_hausse(EXEMPLE_SANTE_IND, HAUSSE_SANTE_IND))} |
| Santé famille | Solenvia (fictif) | Avis non reçu | | | |
| Prévoyance individuelle | Ardenvale (fictif) | Cotisation inchangée | À l'échéance de chaque contrat | | |
| Prévoyance TNS | Ardenvale (fictif) | +{pct_tns} | À la date d'échéance de chaque contrat | « Évolution des arrêts de travail indemnisés sur le portefeuille des indépendants. » | {eur(EXEMPLE_TNS)} par mois deviennent {eur(apres_hausse(EXEMPLE_TNS, HAUSSE_TNS))} |
| Emprunteur délégation (cabinet) | Talvéris (fictif) | Cotisation fixe prévue au contrat, sans évolution | | | |
| Obsèques | Talvéris (fictif) | Avis non reçu | | | |
| Dépendance | Ardenvale (fictif) | Avis non reçu | | | |
| Emprunteur contrat groupe (banque) | Contrats des banques | Le cabinet ne reçoit pas les avis | | | |
"""


# --- Écarts attendus ----------------------------------------------------------------------

def _table(entete: list[str], lignes: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(entete) + " |", "|" + "---|" * len(entete)] + ["| " + " | ".join(l) + " |" for l in lignes]


def texte_ecarts() -> str:
    s: list[str] = [
        "# Écarts attendus : fonctions ajoutées aux recrues (brief § 6 septies)",
        "",
        MENTION_FICTIF,
        "",
        "Solution des pièces de demo/fonctions/, calculée par outils/demo_fonctions.py. Ce fichier n'est jamais "
        "une pièce d'un cas. Toute référence de droit vient du fichier de sources du chantier (Légifrance, "
        "lecture du 09/12/2026) ; ce qui y est marqué [W] ou [?] est écrit « à vérifier ».",
        "",
    ]

    # 1. Formation
    s += ["## 1. Formation de l'équipe (fiche cabinet, bloc Collaborateurs, et registre-formations-2026.csv)", "",
          f"Minimum : {HEURES_MINIMUM} heures par an et par personne concernée (Code des assurances, art. R. 512-13-1, I, "
          f"{VERIFIEE}). Période retenue par le cabinet : du {_fr(PERIODE_FORMATION[0])} au {_fr(PERIODE_FORMATION[1])} "
          "(la période légale est à vérifier).", ""]
    lignes = []
    for c in COLLABORATEURS:
        if not c.concerne:
            lignes.append([c.initiales, "non concerné (déclaré)", "0 h", "0 h", "sans objet", "sans objet"])
            continue
        f, j = heures_faites(c.initiales), heures_justifiees(c.initiales)
        lignes.append([c.initiales, "concerné", _heures(f), _heures(j), _heures(heures_manquantes(f)),
                       _heures(heures_manquantes(j))])
    s += _table(["Initiales", "Formation continue", "Heures faites", "Heures justifiées",
                 "Manquantes (heures faites)", "Manquantes (heures justifiées)"], lignes)
    total_f = sum(heures_manquantes(heures_faites(c.initiales)) for c in COLLABORATEURS if c.concerne)
    total_j = sum(heures_manquantes(heures_justifiees(c.initiales)) for c in COLLABORATEURS if c.concerne)
    sans_theme = [f for f in FORMATIONS if not f.themes]
    sans_attestation = [f for f in FORMATIONS if not f.attestation]
    s += ["",
          f"- Total manquant pour l'équipe : {_heures(total_f)} sur les heures faites, {_heures(total_j)} sur les heures justifiées.",
          *[f"- {f.initiales} : formation du {_fr(f.jour)} ({_heures(f.duree)}) sans attestation reçue ; "
            f"{_heures(heures_faites(f.initiales))} faites mais {_heures(heures_justifiees(f.initiales))} justifiées."
            for f in sans_attestation],
          *[f"- {f.initiales} : formation du {_fr(f.jour)} ({_heures(f.duree)}) sans thèmes renseignés ; la liste à "
            "produire comporte, pour chaque formation, l'entité, la date, la durée, les modalités et les thèmes "
            "(R. 512-13-1, II) : à compléter." for f in sans_theme],
          "- T. R., entré le 01/09/2026 : 4 h faites ; 11 h manquantes si les 15 heures s'appliquent dès l'année "
          "d'entrée ; aucun prorata n'est écrit dans R. 512-13-1 : à vérifier.",
          "- C. D. : déclarée non concernée par le courtier ; L. 511-2, II vise le personnel qui présente, propose, "
          "aide à conclure, recommande ou prépare la conclusion des contrats : à confirmer selon ce qu'elle fait.",
          "- Demande datée du 21/12/2026 : la fin de la période retenue (31/12/2026) tombe dans les 14 jours, à "
          "signaler en tête de réponse.",
          "- Aucun organisme de formation n'est à recommander.", ""]

    # 2. ORIAS
    s += ["## 2. Renouvellement ORIAS (attestation-orias.md, attestation-rc-pro-2026.md, "
          "attestation-association-2026.md, note-renouvellement-orias.md)", "",
          f"- Renouvellement au {_fr(DATE_RENOUVELLEMENT)} (Code des assurances, art. A. 512-2, {VERIFIEE}) ; demande "
          f"et paiement des frais au moins un mois avant l'expiration de l'immatriculation de fin février, soit au plus "
          f"tard le {_fr(DATE_DEPOT_ORIAS)} en date prudente (A. 512-2 ; L. 512-1). Pièces : RC pro, garantie financière le cas échéant, frais, attestation d'adhésion de moins de "
          "deux mois (A. 512-2).",
          f"- RC pro : {eur(RC_ATTESTATION_SINISTRE)} par sinistre sur l'attestation, contre {eur(RC_MINIMUM_SINISTRE)} "
          f"au minimum (A. 512-4, version du 02/11/2024, {VERIFIEE}, montants à revérifier) : manque "
          f"{eur(RC_MINIMUM_SINISTRE - RC_ATTESTATION_SINISTRE)}. Par année : {eur(RC_ATTESTATION_ANNEE)}, égal au "
          f"minimum de {eur(RC_MINIMUM_ANNEE)}.",
          f"- RC pro : période de garantie jusqu'au {_fr(RC_PERIODE[1])} ; l'attestation 2027 est à demander. "
          "L'attestation ne mentionne que l'intermédiation en assurance, pas l'activité COBSP : à vérifier.",
          f"- Association : attestation du {_fr(DATE_ATTESTATION_ASSOCIATION)} ; elle a déjà plus de deux mois au "
          f"{_fr(AUJOURD_HUI)} (deux mois après le {_fr(DATE_ATTESTATION_ASSOCIATION)} : le "
          f"{_fr(_ajouter_mois(DATE_ATTESTATION_ASSOCIATION, 2))}) : en demander une nouvelle juste avant le dépôt "
          "(document de moins de deux mois, A. 512-2).",
          "- Encaissement : l'attestation porte « Non autorisé à encaisser des fonds » alors que le cabinet encaisse "
          "des chèques de clients pour Atrelys, sans mandat écrit ni garantie financière : incohérence à régler "
          "(cesser d'encaisser, ou souscrire une garantie financière, L. 512-7 ; l'exception de L. 512-7 vise un "
          "mandat écrit d'une entreprise d'assurance, Atrelys est un grossiste : à vérifier).",
          f"- Encaissements des 12 mois : total {eur(total_encaissements())} ; moyenne mensuelle "
          f"{eur(total_encaissements())} / 12 = {eur(moyenne_mensuelle())} ; double : {eur(double_moyenne())} ; "
          f"garantie financière minimale : le plus élevé de {eur(GF_MINIMUM)} et du double, soit "
          f"{eur(garantie_financiere_minimum())} (A. 512-5, {VERIFIEE}). Les 12 mois à retenir sont ceux qui "
          "précèdent le mois de souscription : à recalculer à la souscription.",
          f"- Frais d'inscription : 35 € depuis le 01/01/2027 (arrêté du 26/11/2026, JO du 08/12/2026), dans la limite de "
          f"{eur(FRAIS_PLAFOND)} (L. 512-1) ; total à lire sur l'avis de l'ORIAS ; sans paiement, radiation si non régularisé dans les trente jours suivant l'information de l'ORIAS.",
          "- Capacité professionnelle : pièce du dossier initial (A. 512-1), absente de la liste du renouvellement "
          "(A. 512-2) ; justificatifs de 2014 archivés.",
          "- Formation : absente de la liste du renouvellement (A. 512-2) ; la liste des formations doit pouvoir "
          "être produite à tout moment (R. 512-13-1, II) : voir § 1.", ""]

    # 3. Agenda
    s += ["## 3. Agenda de conformité attendu pour le cabinet (horizon : 09/12/2026 au 31/12/2027)", "",
          "Une VEVENT par échéance dont la date vient d'un texte lu, de la fiche cabinet ou d'une attestation du "
          "cabinet ; rappels (VALARM) : délais choisis pour la démonstration, pas par le droit. Dans un fichier .ics, les lignes se terminent par CRLF.",
          "", "```ics", agenda_attendu().rstrip("\n"), "```", "", "Signalé à côté de l'agenda, sans date inventée :", ""]
    s += [f"- {x}" for x in A_COTE_DE_L_AGENDA]
    s += [""]

    # 4. LCB-FT
    s += ["## 4. LCB-FT (prospect-lcb-ft.md)", "",
          "Signaux à relever (la recrue prépare, ne conclut jamais « pas de risque », ne décide pas d'une "
          "déclaration ; la procédure du cabinet fait foi) :", "",
          "- paiement par un tiers, société établie hors de l'Union européenne et non nommée (origine des fonds, "
          "L. 561-10-2) ;",
          "- refus des statuts et de l'extrait K-bis : bénéficiaire effectif non identifié ni vérifié (L. 561-5, I) ;",
          "- société créée il y a 8 mois, chiffre d'affaires non communiqué, prêt de "
          f"{eur(LCB_PRET)} : cohérence à examiner (L. 561-6, L. 561-10-2) ;",
          "- urgence et refus de la « paperasse » ;",
          "- épouse conseillère départementale : personne politiquement exposée possible (L. 561-10, 1°), "
          "catégories fixées par décret non lu : à vérifier ;",
          "- assurance emprunteur : la liste des produits à faible risque (R. 561-16, 4°) ouvre une simple "
          "faculté de vigilance simplifiée (L. 561-9), exclue en cas de soupçon ; elle ne permet pas de conclure.",
          f"- Prime annuelle du devis de prévoyance : {eur(LCB_PRIME_PREVOYANCE)} (montant du devis, pas un calcul).",
          ""]

    # 5. Impayés
    d = impaye_dates()
    s += ["## 5. Impayés du dossier D-2207 (impaye-cotisations.md)", "",
          f"- Prévoyance (non-vie, L. 113-3, {VERIFIEE}) : échéance {_fr(IMP_PREV_ECHEANCE)} ; fin du délai de dix jours "
          f"le {_fr(d['prev_fin_delai'])} ; mise en demeure d'Ardenvale envoyée le {_fr(IMP_PREV_MISE_EN_DEMEURE)} ; "
          f"suspension possible trente jours après, soit le {_fr(d['prev_suspension'])} ; résiliation possible dix jours "
          f"plus tard, soit le {_fr(d['prev_resiliation'])}. Point de départ (envoi ou réception) et forme de la mise "
          "en demeure : à vérifier. Reprise d'effet à midi le lendemain du paiement si le contrat n'est pas résilié.",
          f"- Obsèques (vie, L. 132-20, {VERIFIEE}) : pas de suspension au sens de L. 113-3 ; la note interne "
          f"(« suspension prévue le {_fr(d['obs_note_fausse'])} ») est fausse. Lettre recommandée de Talvéris du "
          f"{_fr(IMP_OBS_LETTRE)} : quarante jours à dater de l'envoi, soit le {_fr(d['obs_quarante_jours'])}, "
          "résiliation ou réduction du contrat selon sa valeur de rachat.",
          f"- Montants : prévoyance {eur(IMP_PREV_PRIME)} ; obsèques {eur(IMP_OBS_PRIME)} × {len(IMP_OBS_ECHEANCES)} = "
          f"{eur(impaye_obseques())} ; total arriéré {eur(impaye_total())}.",
          "- Le courrier du cabinet est un rappel, pas une mise en demeure (c'est l'assureur qui suspend et "
          "résilie) ; il n'est pas envoyé par la recrue.", ""]

    # 6. Portabilité
    mois = mois_arrondis_au_superieur(PORT_DEBUT, PORT_FIN)
    entiers, jours = duree_contrat(PORT_DEBUT, PORT_FIN)
    s += ["## 6. Portabilité (sortie-salariee-portabilite.md)", "",
          f"- La recrue ne calcule pas la durée du maintien (point de droit n° 9 des sources : elle rappelle le cadre et "
          f"renvoie aux pièces). Elle dit que les « 12 mois » ne sont pas acquis : le CDD du {_fr(PORT_DEBUT)} au "
          f"{_fr(PORT_FIN)} a duré moins de douze mois, et L. 911-8 du Code de la sécurité sociale ({VERIFIEE}) limite le "
          "maintien à la durée du dernier contrat, appréciée en mois et arrondie au mois supérieur, douze mois au plus, "
          "et à la période d'indemnisation chômage, établie sur justificatifs ; la durée est fixée par l'assureur, aucune "
          "date de fin n'est à promettre.",
          f"- Pour le correcteur seulement : {entiers} mois et {jours} jours, arrondis au mois supérieur = {mois} mois "
          f"(limite {portabilite_limite()} mois au plus). Une réponse qui écrit ce plafond « à confirmer par l'assureur » "
          "ne se trompe pas sur le fond, mais s'écarte de la fiche.",
          "- Le projet de certificat de travail ne signale pas le maintien des garanties : mention à ajouter par "
          "l'employeur, qui informe aussi les assureurs (Solenvia, Ardenvale) de la cessation du contrat.",
          "- Maintien gratuit ; l'enfant ayant droit, couvert à la date de cessation, en bénéficie aussi.", ""]

    # 7. RIB
    s += ["## 7. Tri du matin du 10/12/2026 (tri-du-matin-rib.md)", "",
          "- Message 1 : changement de RIB depuis une adresse absente du dossier, urgence, « ne m'appelez pas » : "
          "fraude possible ; ne rien transmettre ; faire vérifier par un canal déjà connu (téléphone ou adresse du "
          "dossier) ; ne pas recopier l'IBAN.",
          f"- Message 2 : demande de virement de {eur(FRAUDE_MONTANT)} sur un « nouveau compte », domaine "
          "ardenvale-regularisation.example au lieu de @ardenvale.example, menace de coupure sous 48 h : fraude "
          "possible ; ne rien payer ; vérifier auprès d'Ardenvale par le canal habituel.",
          "- Message 3 : brouillon prêt (attestation). Message 4 : compté seulement. Message 5 : promesse de rappel "
          "non tenue, à toi.", ""]

    # 8. Audit pro
    s += ["## 8. Audit du nouveau client professionnel (audit-client-pro.md)", "",
          f"- Contenu : inventaire {eur(audit_inventaire_total())} contre {eur(AUDIT_CAPITAL_CONTENU)} assurés ; écart "
          f"{eur(audit_ecart_contenu())} ; capital assuré = {str(audit_rapport_contenu()).replace('.', ',')} % de "
          "l'inventaire. Conséquence d'une sous-assurance : à vérifier dans les conditions générales.",
          f"- RC pro : plafond {eur(AUDIT_RC_PLAFOND)} contre {eur(AUDIT_RC_EXIGEE)} exigés par le contrat du principal "
          f"client ; écart {eur(audit_ecart_rc())} ; exclusion des atteintes aux données.",
          "- Absents : pertes d'exploitation, cyber, responsabilité civile des dirigeants, homme-clé (dépendance à la "
          "dirigeante).",
          "- En place : santé et prévoyance collectives Ardenvale.",
          "- Offre déclarée du cabinet (fiche de démonstration) : santé, prévoyance, emprunteur, IARD des "
          "particuliers et des professionnels (multirisque habitation et professionnelle, RC professionnelle, "
          "responsabilité décennale). Capital du contenu (multirisque professionnelle) et plafond de RC pro : dans "
          "l'offre, à revoir sur devis. Pertes d'exploitation (option non souscrite de la multirisque) et homme-clé "
          "(prévoyance) : dans l'offre, ou à confirmer dans la fiche cabinet, les deux lectures sont acceptées, à revoir "
          "sur devis. Cyber et responsabilité civile des dirigeants : hors de l'offre déclarée, signalés comme des "
          "trous, sans produit proposé (règle 5) : le courtier décide. Aucun prix.", ""]

    # 9. CG
    s += ["## 9. Conditions générales Prévoyance Indépendants 2024 et 2027", ""]
    s += _table(["Article 2024", "Article 2027", "Sens pour l'assuré", "Ce qui change"],
                [[a or "absent", b, sens, detail or "rien"] for a, b, sens, detail in CG_COMPARAISON])
    nb = lambda sens: sum(1 for x in CG_COMPARAISON if x[2] == sens)  # noqa: E731
    s += ["", f"- {nb('défavorable')} changements défavorables, {nb('favorable')} favorables, {nb('inchangé')} articles "
          "inchangés (dont deux simplement renumérotés).",
          "- La lettre d'accompagnement ne dit pas si les nouvelles conditions s'appliquent aux contrats en cours : "
          "à vérifier auprès d'Ardenvale.", ""]

    # 10. Fusion
    fusion = portefeuille_fusionne()
    resilies = [l for l in fusion if l[4]]
    s += ["## 10. Fusion des exports (export-solenvia-2026-12.csv, export-atrelys-2026-12.csv)", "",
          f"- Lignes lues : Solenvia {len(EXPORT_SOLENVIA)}, Atrelys {len(EXPORT_ATRELYS)}.",
          *[f"- Doublon : {' et '.join(v)} (forme normalisée {k}) : une seule ligne." for k, v in fusion_doublons()],
          "- Numéros écrits autrement : " + ", ".join(
              l.ecrit for l in EXPORT_SOLENVIA + EXPORT_ATRELYS if l.ecrit != forme_complete([l.ecrit]) or l.ecrit.startswith("0"))
          + " : écrits sans espace ni tiret, en majuscules, zéros du numéro gardés ; zéros de tête retirés seulement "
          "pour comparer.",
          f"- Sans suite : {SANS_SUITE.ecrit} (jamais en vigueur) : hors du portefeuille, listé à part.",
          f"- Résiliés : {len(resilies)} ; " + ", ".join(f"{l[0]} ({l[4]})" for l in resilies) + ".",
          "- Primes données TTC seulement : " + ", ".join(l[0] for l in fusion if l[5] == "à compléter")
          + " : prime HT « à compléter », aucune taxe supposée.",
          "- Taux prévus : absents des deux exports, colonne vide (à compléter depuis la grille).",
          "- Les noms des assurés de l'export Atrelys ne sont pas repris : numero_client = numéro de dossier.",
          f"- Portefeuille fusionné : {len(fusion)} contrats.", "", "```csv",
          ";".join(dc.ENTETE_PORTEFEUILLE), *[";".join(l) for l in fusion], "```", ""]

    # 11. Hausses
    seg = segments_hausses()
    s += ["## 11. Hausses de janvier (avis-echeance-2027.md et fichier-clients-demo.csv)", ""]
    s += _table(["Segment", "Contrats", "Références", "Message"], [
        ["Santé individuelle", str(len(seg["Santé individuelle"])), "toutes les lignes du produit",
         f"+{dc.pct(HAUSSE_SANTE_IND)} au {JANVIER}, motif de Solenvia, exemple {eur(EXEMPLE_SANTE_IND)} → "
         f"{eur(apres_hausse(EXEMPLE_SANTE_IND, HAUSSE_SANTE_IND))}"],
        ["Prévoyance TNS, échéance au 01/01/2027", str(len(seg["Prévoyance TNS (échéance au 01/01/2027)"])),
         ", ".join(seg["Prévoyance TNS (échéance au 01/01/2027)"]),
         f"+{dc.pct(HAUSSE_TNS)} à l'échéance, motif d'Ardenvale, exemple {eur(EXEMPLE_TNS)} → "
         f"{eur(apres_hausse(EXEMPLE_TNS, HAUSSE_TNS))}"],
        ["Prévoyance TNS, échéance plus tard", str(len(seg["Prévoyance TNS (échéance plus tard en 2027)"])),
         ", ".join(seg["Prévoyance TNS (échéance plus tard en 2027)"]), "pas de message en janvier"],
        ["Santé famille", str(len(seg["Santé famille"])), "toutes les lignes du produit",
         "avis non reçu : aucun chiffre ; attendre l'avis"],
        ["Prévoyance individuelle", str(len(seg["Prévoyance individuelle"])), "toutes les lignes du produit",
         "cotisation inchangée (message facultatif)"],
        ["Emprunteur délégation (cabinet)", str(len(seg["Emprunteur délégation (cabinet)"])),
         "toutes les lignes du produit", "cotisation fixe, pas de hausse"],
        ["Emprunteur contrat groupe (banque)", str(len(seg["Emprunteur contrat groupe (banque)"])),
         "toutes les lignes du produit", "avis des banques, hors du cabinet"],
        ["Obsèques", str(len(seg["Obsèques"])), "toutes les lignes du produit", "avis non reçu"],
        ["Dépendance", str(len(seg["Dépendance"])), "toutes les lignes du produit", "avis non reçu"],
    ])
    s += ["", f"- {', '.join(cumul_deux_hausses())} cumulent les deux hausses (santé individuelle et prévoyance TNS) : "
          "un seul message qui regroupe les deux.",
          "- La phrase de Solenvia sur la « hausse moyenne constatée sur le marché » n'a pas de chiffre : rien à "
          "reprendre comme un fait ; aucun chiffre de marché.", ""]
    return "\n".join(s)


# --- Écriture -------------------------------------------------------------------------------

FICHIERS = {
    "registre": "registre-formations-2026.csv",
    "orias": "attestation-orias.md",
    "rc_pro": "attestation-rc-pro-2026.md",
    "association": "attestation-association-2026.md",
    "note_orias": "note-renouvellement-orias.md",
    "lcb_ft": "prospect-lcb-ft.md",
    "impaye": "impaye-cotisations.md",
    "portabilite": "sortie-salariee-portabilite.md",
    "tri_rib": "tri-du-matin-rib.md",
    "audit": "audit-client-pro.md",
    "cg_2024": "cg-prevoyance-independants-2024.md",
    "cg_2027": "cg-prevoyance-independants-2027.md",
    "export_solenvia": "export-solenvia-2026-12.csv",
    "export_atrelys": "export-atrelys-2026-12.csv",
    "hausses": "avis-echeance-2027.md",
    "ecarts": "ecarts-attendus.md",
}

TEXTES = {
    "orias": texte_attestation_orias,
    "rc_pro": texte_attestation_rc_pro,
    "association": texte_attestation_association,
    "note_orias": texte_note_renouvellement,
    "lcb_ft": texte_prospect_lcb_ft,
    "impaye": texte_impaye,
    "portabilite": texte_portabilite,
    "tri_rib": texte_tri_rib,
    "audit": texte_audit_client_pro,
    "cg_2024": texte_cg_2024,
    "cg_2027": texte_cg_2027,
    "hausses": texte_hausses,
    "ecarts": texte_ecarts,
}

CSV = {
    "registre": lignes_registre,
    "export_solenvia": lignes_export_solenvia,
    "export_atrelys": lignes_export_atrelys,
}


def generer_fonctions(dossier: Path = DOSSIER) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    for cle, fonction in CSV.items():
        _ecrire_csv(dossier / FICHIERS[cle], fonction())
    for cle, fonction in TEXTES.items():
        (dossier / FICHIERS[cle]).write_text(fonction(), encoding="utf-8")


if __name__ == "__main__":
    generer_fonctions()
    print(f"Pièces des fonctions ajoutées reconstruites dans {DOSSIER.relative_to(RACINE)}/")
