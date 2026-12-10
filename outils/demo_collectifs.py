#!/usr/bin/env python3
"""Pièces fictives du Contrôleur des contrats collectifs : acte, contrats, convention, listes, écarts attendus.

Entreprise cliente fictive : Ateliers Ardoisel SAS, cliente du cabinet Vauclaire Courtage (fictif).
Assureurs fictifs déclarés dans demo/fiche-cabinet-demo.md : Solenvia Assurances (contrat santé) et
Ardenvale Assurances (contrat prévoyance). La convention collective est inventée (branche, articles,
IDCC). Les salariés sont désignés par matricule et initiales ; aucune donnée de santé.

Chaque écart est placé à dessein dans les données ci-dessous (champ « traitement » des salariés,
cas de dispense, clauses de l'acte et des contrats) ; ses dates et ses montants sont calculés ici,
puis écrits dans demo/collectifs/ecarts-attendus.md. Les montants sont des Decimal exacts au centime.
Le script est déterministe : le relancer redonne les mêmes fichiers.

Usage : python outils/demo_collectifs.py (reconstruit demo/collectifs/ et le modèle de liste des salariés).
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from reportlab.platypus import Paragraph, Spacer

import generer_demo as gd

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "demo" / "collectifs"
# Le modèle de liste des salariés appartient à la recrue Contrôleur des contrats collectifs.
MODELE_SALARIES = RACINE / "skills" / "controleur-collectifs" / "assets" / "modele-liste-salaries.csv"

MENTION_FICTIF = gd.MENTION_FICTIF
ENTREPRISE = "Ateliers Ardoisel SAS (fictive)"
AUTRE_CLIENT = "Boulangeries Ferrandel SARL (fictive)"
CONVENTION = "Convention collective nationale des ateliers et services de démonstration (fictive)"

DATE_DUE = date(2025, 12, 1)  # date de la décision unilatérale
EFFET = date(2026, 1, 1)  # date d'effet des garanties
DATE_ETAT = date(2026, 11, 30)  # date des listes (paie et assureur)
CONTRAT_SANTE = "SLV-COL-0458"
CONTRAT_PREVOYANCE = "ARD-PREV-2291"

COTISATION_SANTE = Decimal("96.00")  # base obligatoire 2026, salarié seul, par mois
OPTION_FAMILLE = Decimal("74.00")  # option facultative ayants droit, à la charge du salarié
PART_EMPLOYEUR_SANTE = Decimal("0.50")  # article 5 de la décision unilatérale
MAJORATION_VERSEMENT_CDD = Decimal("1.25")  # CSS, art. D. 911-8 (CDD et contrats de mission)

# Demande de dispense du salarié M0126 (pièce demande-dispense-m0126.md).
CDD_M0126 = (date(2027, 2, 1), date(2027, 3, 31))
ECHEANCE_INDIVIDUEL_M0126 = date(2027, 12, 31)

CENTIME = Decimal("0.01")

ENTETE_SALARIES = [
    "matricule", "initiales", "categorie", "type_contrat", "date_entree", "date_fin_prevue", "date_sortie",
    "motif_sortie", "temps_travail",
]
ENTETE_AFFILIES = ["n_adherent", "matricule", "initiales", "date_affiliation", "date_radiation", "statut", "date_fin_portabilite"]
ENTETE_REGISTRE = ["matricule", "date_demande", "cas_invoque", "mention_information", "justificatif", "fin_de_validite"]

# --- Salariés (export de paie au 30/11/2026) -------------------------------------------

# Traitements : affilie ; non_affilie (ni affilié ni dispensé) ; dispense (voir DISPENSES) ;
# parti_actif (sorti, encore « Actif » chez l'assureur) ; parti_radie (sorti, radié sans portabilité) ;
# parti_portabilite (sorti, portabilité déclarée).


@dataclass(frozen=True)
class Salarie:
    matricule: str
    initiales: str
    categorie: str
    contrat: str
    entree: date
    fin_prevue: date | None
    sortie: date | None
    motif: str
    temps: str
    traitement: str


def _d(texte: str | None) -> date | None:
    return date.fromisoformat(texte) if texte else None


def _s(matricule, initiales, categorie, contrat, entree, traitement, fin_prevue=None, sortie=None, motif="", temps="35 h"):
    return Salarie(matricule, initiales, categorie, contrat, _d(entree), _d(fin_prevue), _d(sortie), motif, temps, traitement)


SALARIES = [
    _s("M0101", "J.B.", "Cadre", "CDI", "2012-09-03", "affilie"),
    _s("M0102", "A.C.", "Non-cadre", "CDI", "2014-04-14", "dispense"),
    _s("M0103", "L.D.", "Non-cadre", "CDI", "2016-05-02", "parti_portabilite", sortie="2026-05-31", motif="Rupture conventionnelle"),
    _s("M0104", "S.F.", "Non-cadre", "CDI", "2026-01-05", "dispense"),
    _s("M0105", "N.G.", "Non-cadre", "CDI", "2015-09-07", "affilie"),
    _s("M0106", "P.H.", "Non-cadre", "CDI", "2019-02-01", "parti_actif", sortie="2026-07-31", motif="Démission"),
    _s("M0107", "C.J.", "Cadre", "CDI", "2017-03-15", "affilie"),
    _s("M0108", "R.K.", "Non-cadre", "CDI", "2018-06-04", "affilie"),
    _s("M0109", "E.L.", "Non-cadre", "CDI", "2026-06-01", "dispense"),
    _s("M0110", "M.M.", "Non-cadre", "CDI", "2022-01-10", "affilie", temps="24 h"),
    _s("M0111", "T.N.", "Non-cadre", "CDI", "2021-03-01", "parti_radie", sortie="2026-09-30",
       motif="Licenciement (hors faute lourde)"),
    _s("M0112", "V.P.", "Cadre", "CDI", "2020-09-01", "dispense"),
    _s("M0113", "G.R.", "Non-cadre", "CDI", "2019-05-06", "affilie"),
    _s("M0114", "H.S.", "Non-cadre", "CDI", "2023-01-03", "affilie"),
    _s("M0115", "I.T.", "Non-cadre", "CDI", "2026-02-01", "dispense"),
    _s("M0116", "K.V.", "Cadre", "CDI", "2023-10-02", "affilie"),
    _s("M0117", "O.B.", "Non-cadre", "CDI", "2024-03-13", "affilie"),
    _s("M0118", "Y.C.", "Non-cadre", "CDI", "2026-03-01", "non_affilie"),
    _s("M0119", "D.D.", "Non-cadre", "CDD", "2026-05-15", "affilie", fin_prevue="2026-12-31"),
    _s("M0120", "F.E.", "Non-cadre", "CDD", "2026-10-01", "dispense", fin_prevue="2027-03-31"),
    _s("M0121", "B.F.", "Non-cadre", "Apprentissage", "2025-09-01", "affilie", fin_prevue="2027-08-31"),
    _s("M0122", "U.G.", "Non-cadre", "CDI", "2025-02-12", "affilie", temps="28 h"),
    _s("M0123", "W.H.", "Non-cadre", "CDD", "2026-09-01", "non_affilie", fin_prevue="2027-02-28"),
    _s("M0124", "X.J.", "Cadre", "CDI", "2026-05-04", "affilie"),
]

# Affilié de la liste de l'assureur que la paie ne connaît pas.
AFFILIE_INCONNU = ("M0097", "Q.L.", date(2026, 1, 1))

# --- Décision unilatérale : cas de dispense de l'article 4 -------------------------------

# Article 4 de l'acte. a : R. 242-1-6, 1° et loi 89-1009, art. 11 ; b : R. 242-1-6, 2°, a ; c : R. 242-1-6, 2°, b ;
# d : R. 242-1-6, 2°, f et D. 911-2, 3° ; e : écart placé à dessein, cas absent des textes (l'âge).
CAS_DUE = {
    "a": "les salariés présents dans l'entreprise à la date de la présente décision, qui refusent de cotiser "
         "(article 11 de la loi n° 89-1009 du 31/12/1989)",
    "b": "les salariés en contrat à durée déterminée ou en contrat de mission d'une durée au moins égale à douze mois, "
         "et les apprentis dans ce cas, qui justifient par écrit d'une couverture individuelle souscrite par ailleurs "
         "pour le même type de garanties",
    "c": "les salariés en contrat à durée déterminée ou en contrat de mission d'une durée inférieure à douze mois, "
         "et les apprentis dans ce cas, même s'ils ne bénéficient pas d'une couverture individuelle souscrite par ailleurs",
    "d": "les salariés couverts, y compris en tant qu'ayants droit, par un dispositif de prévoyance complémentaire "
         "collectif et obligatoire figurant sur la liste fixée par l'arrêté du 26/03/2012, sur justificatif produit "
         "chaque année",
    "e": "les salariés âgés de 60 ans ou plus, à leur demande",
}


@dataclass(frozen=True)
class Dispense:
    matricule: str
    demande: date
    cas: str  # evin, indiv_en_cours, collectif_conjoint, cdd_moins_12, age_60
    libelle: str
    mention: bool
    justificatif: str  # « Non fourni » si absent
    fin: date | None


CAS_DISPENSE = {
    # cas → (admis par les textes, justificatif exigé)
    "evin": (True, False),  # loi 89-1009, art. 11 ; R. 242-1-6, 1° ; article 4 a de l'acte
    "indiv_en_cours": (True, True),  # D. 911-2, 2° ; R. 242-1-6, 2°, e
    "collectif_conjoint": (True, True),  # D. 911-2, 3° ; R. 242-1-6, 2°, f ; article 4 d de l'acte
    "cdd_moins_12": (True, False),  # R. 242-1-6, 2°, b ; article 4 c de l'acte
    "age_60": (False, False),  # article 4 e de l'acte : absent de R. 242-1-6, de D. 911-2 et de L. 911-7, III
}

DISPENSES = [
    Dispense("M0102", date(2025, 12, 10), "evin", "Salarié présent avant la décision unilatérale (article 4 a de l'acte)",
             True, "Demande écrite", None),
    Dispense("M0104", date(2026, 1, 5), "indiv_en_cours", "Couverture santé individuelle en cours à l'embauche",
             True, "Attestation de l'assureur individuel (échéance du contrat le 31/03/2026)", date(2026, 3, 31)),
    Dispense("M0109", date(2026, 6, 1), "collectif_conjoint",
             "Ayant droit du régime collectif obligatoire de l'employeur de son conjoint (article 4 d de l'acte)",
             True, "Non fourni", None),
    Dispense("M0112", date(2025, 12, 15), "collectif_conjoint",
             "Ayant droit du régime collectif obligatoire de l'employeur de son conjoint (article 4 d de l'acte)",
             True, "Attestation 2026 de l'organisme du conjoint", date(2026, 12, 31)),
    Dispense("M0115", date(2026, 2, 1), "age_60", "Salarié de 60 ans ou plus (article 4 e de l'acte)",
             True, "Demande écrite", None),
    Dispense("M0120", date(2026, 10, 1), "cdd_moins_12", "CDD de moins de douze mois (article 4 c de l'acte)",
             True, "Demande écrite", date(2027, 3, 31)),
]

# --- Règles de calcul ------------------------------------------------------------------


def _fin_de_mois(annee: int, mois: int) -> date:
    suivant = date(annee + mois // 12, mois % 12 + 1, 1)
    return suivant - timedelta(days=1)


def _plus_mois(d: date, n: int) -> date:
    """Dernier jour du mois situé n mois après celui de d (d est un dernier jour de mois)."""
    assert (d + timedelta(days=1)).day == 1, "une date de sortie de démonstration tombe en fin de mois"
    total = d.month - 1 + n
    return _fin_de_mois(d.year + total // 12, total % 12 + 1)


def duree_contrat_mois_arrondie(debut: date, fin: date) -> tuple[int, int, int]:
    """(mois entiers, jours restants, mois arrondis au supérieur) d'un contrat du début à la fin incluse."""
    lendemain = fin + timedelta(days=1)
    entiers = (lendemain.year - debut.year) * 12 + lendemain.month - debut.month - (1 if lendemain.day < debut.day else 0)
    repere_annee = debut.year + (debut.month - 1 + entiers) // 12
    repere_mois = (debut.month - 1 + entiers) % 12 + 1
    repere = date(repere_annee, repere_mois, min(debut.day, _fin_de_mois(repere_annee, repere_mois).day))
    jours = (lendemain - repere).days
    return entiers, jours, entiers + (1 if jours else 0)


def portabilite(debut_contrat: date, cessation: date) -> tuple[date, date, int]:
    """(premier jour, dernier jour au plus tard, durée en mois) : CSS, art. L. 911-8 (au plus 12 mois, durée du
    dernier contrat arrondie au mois supérieur), sous réserve de la durée d'indemnisation chômage."""
    duree = min(12, duree_contrat_mois_arrondie(debut_contrat, cessation)[2])
    return cessation + timedelta(days=1), _plus_mois(cessation, duree), duree


def part_employeur_sante() -> Decimal:
    return _exact(COTISATION_SANTE * PART_EMPLOYEUR_SANTE)


def versement_sante_cdd() -> Decimal:
    """CSS, art. D. 911-8 : contribution mensuelle de l'employeur pour la catégorie x 125 % (CDD), temps plein."""
    return _exact(part_employeur_sante() * MAJORATION_VERSEMENT_CDD)


def mois_jusqu_a_l_etat(debut: date) -> int:
    """Mois civils du mois de debut au mois de DATE_ETAT inclus (debut est un 1er du mois)."""
    assert debut.day == 1
    return (DATE_ETAT.year - debut.year) * 12 + DATE_ETAT.month - debut.month + 1


def _exact(valeur: Decimal) -> Decimal:
    arrondi = valeur.quantize(CENTIME, rounding=ROUND_HALF_UP)
    assert arrondi == valeur, f"montant non exact au centime : {valeur}"
    return arrondi


def statut_dispense(d: Dispense) -> str:
    """conforme, non_admise, sans_justificatif ou perimee, au 30/11/2026."""
    admis, justif = CAS_DISPENSE[d.cas]
    if not admis:
        return "non_admise"
    if justif and d.justificatif == "Non fourni":
        return "sans_justificatif"
    if d.fin and d.fin < DATE_ETAT:
        return "perimee"
    return "conforme"


def debut_affiliation_due(s: Salarie) -> date:
    """Date à partir de laquelle le salarié aurait dû être affilié (sans dispense valable)."""
    dispense = next((d for d in DISPENSES if d.matricule == s.matricule), None)
    if dispense and statut_dispense(dispense) == "perimee":
        return dispense.fin + timedelta(days=1)
    return max(EFFET, s.entree)


def a_regulariser() -> list[tuple[Salarie, str, date]]:
    """(salarié, motif, début) des salariés présents sans couverture ni dispense valable au 30/11/2026."""
    sortie = []
    for s in SALARIES:
        if s.sortie:
            continue
        if s.traitement == "non_affilie":
            sortie.append((s, "non_affilie", debut_affiliation_due(s)))
        elif s.traitement == "dispense":
            d = next(d for d in DISPENSES if d.matricule == s.matricule)
            st = statut_dispense(d)
            if st != "conforme":
                sortie.append((s, st, debut_affiliation_due(s)))
    return sortie


def sommes_en_cause() -> list[tuple[Salarie, str, date, int, Decimal]]:
    """Contributions de l'employeur au régime santé manquantes jusqu'au 30/11/2026, salarié par salarié."""
    return [(s, motif, debut, mois_jusqu_a_l_etat(debut), _exact(mois_jusqu_a_l_etat(debut) * part_employeur_sante()))
            for s, motif, debut in a_regulariser()]


# Motifs dont la qualification au regard de L. 133-4-8 se lit directement : absence de demande ou de justificatif.
MOTIFS_UN_ET_DEMI = {"non_affilie", "sans_justificatif"}

# --- Formats -----------------------------------------------------------------------------


def eur(valeur: Decimal) -> str:
    return f"{valeur.quantize(CENTIME, rounding=ROUND_HALF_UP):,.2f}".replace(",", " ").replace(".", ",") + " €"


def pct(taux: Decimal) -> str:
    return f"{(taux * 100).normalize():f}".replace(".", ",") + " %"


def _fr(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


def _csv(lignes: list[list[str]]) -> str:
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="\r\n").writerows(lignes)
    return sortie.getvalue()


def _ecrire_csv(chemin: Path, lignes: list[list[str]]) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(b"\xef\xbb\xbf" + _csv(lignes).encode("utf-8"))  # UTF-8 avec BOM, comme les autres CSV


# --- Listes -------------------------------------------------------------------------------


def lignes_salaries() -> list[list[str]]:
    lignes = [[MENTION_FICTIF + f" Export de paie de {ENTREPRISE} au {_fr(DATE_ETAT)}, salariés présents et sortis en 2026."],
              ENTETE_SALARIES]
    for s in SALARIES:
        lignes.append([s.matricule, s.initiales, s.categorie, s.contrat, _fr(s.entree), _fr(s.fin_prevue), _fr(s.sortie),
                       s.motif, s.temps])
    return lignes


def _n_adherent(matricule: str) -> str:
    return f"SLV-A-{104400 + int(matricule[1:])}"


def lignes_affilies() -> list[list[str]]:
    lignes = [[MENTION_FICTIF + f" Solenvia Assurances (fictif), contrat {CONTRAT_SANTE}, liste des affiliés au "
               f"{_fr(DATE_ETAT)}."], ENTETE_AFFILIES]
    for s in SALARIES:
        debut = _fr(max(EFFET, s.entree))
        if s.traitement == "affilie" or s.traitement == "parti_actif":
            lignes.append([_n_adherent(s.matricule), s.matricule, s.initiales, debut, "", "Actif", ""])
        elif s.traitement == "parti_radie":
            lignes.append([_n_adherent(s.matricule), s.matricule, s.initiales, debut, _fr(s.sortie), "Radié", ""])
        elif s.traitement == "parti_portabilite":
            _, fin, _ = portabilite(s.entree, s.sortie)
            lignes.append([_n_adherent(s.matricule), s.matricule, s.initiales, debut, _fr(s.sortie), "Portabilité", _fr(fin)])
    matricule, initiales, debut = AFFILIE_INCONNU
    lignes.append([_n_adherent(matricule), matricule, initiales, _fr(debut), "", "Actif", ""])
    return lignes


def lignes_registre() -> list[list[str]]:
    lignes = [[MENTION_FICTIF + f" Registre des demandes de dispense tenu par {ENTREPRISE} (régime frais de santé)."],
              ENTETE_REGISTRE]
    for d in DISPENSES:
        lignes.append([d.matricule, _fr(d.demande), d.libelle, "oui" if d.mention else "non", d.justificatif, _fr(d.fin)])
    return lignes


# --- Décision unilatérale (PDF) -------------------------------------------------------------


def _articles_due() -> list[tuple[str, str]]:
    dispenses = "<br/>".join(f"{lettre}) {texte}" + (" ;" if lettre != "e" else ".") for lettre, texte in CAS_DUE.items())
    return [
        ("Article 1 — Objet",
         f"La présente décision met en place, à compter du {_fr(EFFET)}, au profit des salariés définis à l'article 2 : "
         f"un régime collectif et obligatoire de remboursement de frais de santé, assuré par Solenvia Assurances (fictif), "
         f"contrat collectif n° {CONTRAT_SANTE} ; un régime collectif et obligatoire de prévoyance (décès, incapacité de "
         f"travail, invalidité), assuré par Ardenvale Assurances (fictif), contrat n° {CONTRAT_PREVOYANCE}."),
        ("Article 2 — Bénéficiaires",
         "Frais de santé : l'ensemble des salariés de l'entreprise, sans condition d'ancienneté. Prévoyance : deux "
         "catégories, les salariés cadres et les salariés non cadres, au sens des articles 2.1 et 2.2 de l'accord "
         "national interprofessionnel du 17/11/2017 relatif à la prévoyance des cadres, sans condition d'ancienneté."),
        ("Article 3 — Caractère obligatoire",
         "L'adhésion aux deux régimes est obligatoire pour les salariés définis à l'article 2, sous réserve des "
         "dispenses de l'article 4."),
        ("Article 4 — Dispenses d'adhésion",
         "Peuvent, à leur initiative, se dispenser d'adhérer au régime de frais de santé, par une demande écrite qui "
         "précise qu'ils ont été informés des conséquences de leur choix :<br/>" + dispenses + "<br/>Les dispenses "
         "prévues par l'article D. 911-2 du code de la sécurité sociale s'appliquent en outre dans les conditions de "
         "cet article."),
        ("Article 5 — Financement",
         f"Frais de santé : la cotisation du régime de base obligatoire (formule salarié seul), fixée au contrat, est "
         f"prise en charge à {pct(PART_EMPLOYEUR_SANTE)} par l'employeur et à {pct(1 - PART_EMPLOYEUR_SANTE)} par le "
         f"salarié. Les options facultatives (ayants droit, renfort) sont à la charge exclusive du salarié. Prévoyance "
         f"des non cadres : cotisation fixée au contrat, répartie à parts égales entre l'employeur et le salarié. "
         f"Prévoyance des cadres : cotisation de 1,50 % de la tranche 1 à la charge exclusive de l'employeur, "
         f"conformément à l'accord national interprofessionnel du 17/11/2017 ; cotisation sur la tranche 2 fixée au "
         f"contrat, répartie à parts égales."),
        ("Article 6 — Garanties",
         "Les garanties sont celles des contrats cités à l'article 1, décrites dans les notices d'information des "
         "organismes assureurs."),
        ("Article 7 — Portabilité et maintien",
         "Les anciens salariés bénéficient du maintien des garanties prévu à l'article L. 911-8 du code de la sécurité "
         "sociale et à l'article 4 de la loi n° 89-1009 du 31/12/1989, dans les conditions des contrats."),
        ("Article 8 — Information des salariés",
         "La présente décision est remise à chaque salarié contre émargement. L'employeur remet à chaque salarié la "
         "notice d'information de chaque organisme assureur."),
        ("Article 9 — Modification et dénonciation",
         "La présente décision pourra être modifiée ou dénoncée par l'employeur, après information individuelle des "
         "salariés et dans le respect d'un délai de prévenance raisonnable."),
        ("Article 10 — Date d'effet", f"La présente décision prend effet le {_fr(EFFET)}."),
    ]


def generer_due(chemin: Path) -> None:
    e = [
        Paragraph(ENTREPRISE, gd.TITRE),
        Paragraph("Décision unilatérale de l'employeur relative à la mise en place de garanties collectives et "
                  "obligatoires de frais de santé et de prévoyance", gd.SOUS_TITRE),
        Paragraph(f"Le président de la société {ENTREPRISE}, SIREN 000 000 000 (fictif), 7 rue de l'Exemple, 69007 Lyon "
                  f"(fictive), décide ce qui suit le {_fr(DATE_DUE)}.", gd.CORPS),
        Spacer(1, 6),
    ]
    for titre, texte in _articles_due():
        e += [Paragraph(titre, gd.SOUS_TITRE), Paragraph(texte, gd.CORPS)]
    e += [
        Spacer(1, 10),
        Paragraph(f"Fait à Lyon (fictif), le {_fr(DATE_DUE)}. Le président (signature fictive).", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    gd._ecrire_pdf(chemin, e, f"Décision unilatérale {ENTREPRISE}")


# --- Contrat santé Solenvia (PDF) -------------------------------------------------------------

# Écart placé à dessein : prothèses dentaires hors 100 % Santé à 120 % BR (minimum de D. 911-1 : 125 %).
GARANTIES_SANTE = [
    ["Poste", "Garantie (remboursement de la Sécurité sociale inclus, dans la limite des frais réels)"],
    ["Hospitalisation", "Honoraires : 200 % BR (médecins adhérents à un dispositif de pratique tarifaire maîtrisée), "
                        "180 % BR (autres médecins). Forfait journalier : frais réels, sans limitation de durée. "
                        "Chambre particulière : 60 € par jour."],
    ["Soins courants", "Consultations : 150 % BR (médecins adhérents), 130 % BR (autres médecins). Pharmacie : 100 % BR."],
    ["Optique", "Par équipement, un équipement par période de deux ans, monture comprise dans la limite de 100 €. "
                "Équipement 100 % Santé : frais réels dans la limite des prix limites de vente. Verres simples : 150 €. "
                "Équipement mixte : 200 €. Verres complexes : 250 €."],
    ["Dentaire", "Soins : 100 % BR. Prothèses 100 % Santé : frais réels dans la limite des honoraires limites de "
                 "facturation. Prothèses hors 100 % Santé : 120 % BR. Orthodontie acceptée par la Sécurité sociale : 150 % BR."],
    ["Aides auditives", "Équipement 100 % Santé : frais réels dans la limite des prix limites de vente. Autres aides "
                        "auditives : 400 € par aide auditive, une par période de quatre ans."],
]


def generer_contrat_sante(chemin: Path) -> None:
    e = [
        Paragraph("Solenvia Assurances (fictif)", gd.TITRE),
        Paragraph(f"Contrat collectif à adhésion obligatoire, frais de santé. Conditions particulières n° {CONTRAT_SANTE}",
                  gd.SOUS_TITRE),
        gd._tableau([
            ["Souscripteur", f"{ENTREPRISE}, SIREN 000 000 000 (fictif)"],
            ["Date d'effet", f"{_fr(EFFET)}, renouvellement annuel au 1er janvier par tacite reconduction"],
            ["Assurés", "Ensemble des salariés du souscripteur, sans condition d'ancienneté, selon l'acte du souscripteur"],
            ["Contrat responsable", "Oui"],
            ["Affections antérieures à l'adhésion", "Prises en charge"],
            ["Portabilité des droits (art. L. 911-8 du code de la sécurité sociale)", "Oui, sans cotisation"],
            ["Maintien aux anciens salariés et aux ayants droit d'un salarié décédé (art. 4 de la loi n° 89-1009)",
             "Oui, sur demande dans les six mois"],
        ], [6.5, 10.5], entete=False),
        Paragraph("Cotisations 2026, par mois", gd.SOUS_TITRE),
        gd._tableau([
            ["Formule", "Cotisation", "Répartition"],
            ["Base obligatoire, salarié seul", eur(COTISATION_SANTE), "Selon l'acte du souscripteur"],
            ["Option facultative ayants droit", eur(OPTION_FAMILLE), "À la charge exclusive du salarié"],
        ], [6.5, 3.5, 7]),
        Paragraph("Tableau de garanties (extrait)", gd.SOUS_TITRE),
        gd._tableau(GARANTIES_SANTE, [3.2, 13.8]),
        Spacer(1, 6),
        Paragraph("BR : base de remboursement de la Sécurité sociale. La notice d'information est remise par le "
                  "souscripteur à chaque salarié.", gd.CORPS),
        Spacer(1, 10),
        Paragraph(MENTION_FICTIF, gd.PETIT),
    ]
    gd._ecrire_pdf(chemin, e, f"Contrat collectif santé {CONTRAT_SANTE} (fictif)")


# --- Contrat prévoyance Ardenvale, convention collective, demandes (Markdown) ----------------

COTISATIONS_PREVOYANCE = [
    # (catégorie, assiette, total, employeur, salarié)
    ("Cadres", "Tranche 1", Decimal("1.50"), Decimal("1.00"), Decimal("0.50")),  # écart placé à dessein (ANI)
    ("Cadres", "Tranche 2", Decimal("1.20"), Decimal("0.60"), Decimal("0.60")),
    ("Non cadres", "Tranches 1 et 2", Decimal("1.00"), Decimal("0.50"), Decimal("0.50")),
]


def _taux(v: Decimal) -> str:
    return f"{v:.2f}".replace(".", ",") + " %"


def texte_contrat_prevoyance() -> str:
    lignes_cot = "\n".join(f"| {c} | {a} | {_taux(t)} | {_taux(emp)} | {_taux(sal)} |" for c, a, t, emp, sal in COTISATIONS_PREVOYANCE)
    return f"""# Ardenvale Assurances (fictif) : contrat collectif de prévoyance n° {CONTRAT_PREVOYANCE}

{MENTION_FICTIF}

Conditions particulières (extrait), transmises par le cabinet.

- Souscripteur : {ENTREPRISE}, SIREN 000 000 000 (fictif)
- Date d'effet : {_fr(EFFET)}
- Catégorie 1 : salariés cadres au sens des articles 2.1 et 2.2 de l'accord national interprofessionnel du 17/11/2017
- Catégorie 2 : salariés non cadres

## Garanties

| Garantie | Catégorie 1 (cadres) | Catégorie 2 (non cadres) |
|---|---|---|
| Capital décès toutes causes | 200 % du salaire annuel brut de référence | 100 % du salaire annuel brut de référence |
| Indemnités journalières, sous déduction de celles de la Sécurité sociale | 80 % du salaire brut de référence, à partir du 91e jour d'arrêt continu | 70 % du salaire brut de référence, à partir du 91e jour d'arrêt continu |
| Rente d'invalidité (2e et 3e catégories), sous déduction de la pension de la Sécurité sociale | 80 % du salaire brut de référence | 70 % du salaire brut de référence |

## Cotisations, en pourcentage du salaire brut

| Catégorie | Assiette | Taux total | Part employeur | Part salarié |
|---|---|---|---|---|
{lignes_cot}

Affectation de la cotisation des cadres sur la tranche 1 : décès 0,80 % ; incapacité et invalidité 0,70 %.

## Exclusions (article 9 des conditions générales, extrait)

Ne sont pas garanties :
- les conséquences de la guerre civile ou étrangère ;
- les sinistres causés intentionnellement par l'assuré ;
- les suites et conséquences des maladies dont la première constatation médicale est antérieure à la date d'adhésion de l'assuré.

## Information et maintien

- La notice d'information est remise par le souscripteur à chaque salarié ; la preuve de la remise incombe au souscripteur.
- Les garanties décès, incapacité et invalidité sont maintenues aux anciens salariés dans les conditions de l'article L. 911-8 du code de la sécurité sociale.
"""


def texte_convention() -> str:
    return f"""# {CONVENTION} : extrait fourni par le courtier

{MENTION_FICTIF}

IDCC : 0000 (fictif). Texte de base fictif du 12/03/2015. Avenant fictif n° 7 du 18/06/2024 relatif à la prévoyance, étendu (fictif). Seuls les articles 12 à 14 ont été transmis.

## Article 12 — Prévoyance des salariés non cadres

12.1. Les entreprises font bénéficier l'ensemble de leurs salariés non cadres, sans condition d'ancienneté, d'un régime de prévoyance collectif et obligatoire comportant au minimum les garanties suivantes :
- un capital décès toutes causes égal à 100 % du salaire annuel brut de référence ;
- des indemnités journalières complémentaires égales à 70 % du salaire brut de référence, sous déduction des indemnités journalières de la sécurité sociale, à compter du 91e jour d'arrêt de travail continu ;
- une rente d'invalidité de 2e et 3e catégories égale à 70 % du salaire brut de référence, sous déduction de la pension de la sécurité sociale.

12.2. La cotisation correspondante est prise en charge à hauteur de 60 % au moins par l'employeur.

12.3. Les entreprises choisissent librement l'organisme assureur.

## Article 13 — Frais de santé

La présente convention ne prévoit pas de régime de frais de santé. Les entreprises appliquent les dispositions légales et réglementaires.

## Article 14 — Information des salariés

L'employeur remet à chaque salarié la notice d'information établie par l'organisme assureur.
"""


def texte_demande_m0126() -> str:
    debut, fin = CDD_M0126
    return f"""# Message des ressources humaines de {ENTREPRISE}

{MENTION_FICTIF}

Reçu par le cabinet Vauclaire le 08/12/2026.

Bonjour,

Nous embauchons le salarié matricule M0126, non cadre, à temps plein, en CDD du {_fr(debut)} au {_fr(fin)}. Il nous dit qu'il ne veut pas adhérer à la mutuelle de l'entreprise : il a déjà une complémentaire santé individuelle, responsable d'après lui, souscrite en 2024, à échéance annuelle le 31/12, et il compte la garder. Échéance en cours à la date de son embauche ({_fr(debut)}) : {_fr(ECHEANCE_INDIVIDUEL_M0126)}.

Est-ce qu'il peut être dispensé ? Que doit-on lui demander ?

Merci,
Le service des ressources humaines
"""


def texte_choix_ferrandel() -> str:
    return f"""# Choix de l'employeur pour sa décision unilatérale : {AUTRE_CLIENT}

{MENTION_FICTIF}

Notes prises par le cabinet Vauclaire lors du rendez-vous du 07/12/2026 avec le gérant.

- Entreprise : {AUTRE_CLIENT}, SIREN 000 000 000 (fictif), 5 place de l'Exemple, 69003 Lyon (fictive), 9 salariés, tous présents à la date prévue de la décision.
- Convention collective : les articles sur la prévoyance et les frais de santé n'ont pas encore été transmis par l'employeur.
- Garanties à mettre en place : frais de santé seulement (prévoyance : plus tard).
- Organisme : Solenvia Assurances (fictif), contrat collectif n° SLV-COL-0612 (fictif), formule « Essentiel collectif ».
- Date d'effet souhaitée : 01/02/2027.
- Bénéficiaires souhaités : « seulement les salariés en CDI ; les CDD et les apprentis ne restent pas assez longtemps ».
- Ancienneté : « trois mois d'ancienneté avant d'adhérer ».
- Financement : 60 % de la cotisation de base (salarié seul) payés par l'employeur ; ayants droit en option facultative à la charge du salarié.
- Dispenses : « toutes celles que la loi permet ».
- Information des salariés : « on affiche la décision dans la salle de pause, ça suffit ? »
- Représentants du personnel : pas de comité social et économique, d'après le gérant.
"""


# --- Écarts attendus ------------------------------------------------------------------------

# (point de contrôle, ce que disent les pièces, texte, statut)
GRILLE_ACTE = [
    ("Forme de l'acte", "Décision unilatérale écrite, datée du 01/12/2025 et signée", "CSS, art. L. 911-1", "conforme"),
    ("Remise à chaque salarié", "Article 8 : remise « contre émargement » ; aucune liste d'émargement fournie",
     "CSS, art. L. 911-1", "à vérifier : demander la preuve de remise (émargement ou envoi daté)"),
    ("Catégories, frais de santé", "Article 2 : l'ensemble des salariés, sans condition d'ancienneté",
     "CSS, art. L. 911-7, I ; R. 242-1-1", "conforme"),
    ("Catégories, prévoyance", "Article 2 : cadres et non cadres au sens des articles 2.1 et 2.2 de l'ANI du 17/11/2017",
     "CSS, art. R. 242-1-1, 1° ; R. 242-1-2",
     "conforme quant au critère ; la définition des cadres (articles 2.1 et 2.2 de l'ANI, non lus) est à vérifier"),
    ("Cas de dispense a à d", "Article 4 a, b, c et d", "CSS, art. R. 242-1-6, 1° et 2°, a, b et f ; D. 911-4",
     "conforme ; la demande écrite avec mention d'information préalable est exigée par l'acte"),
    ("Cas de dispense e", "Article 4 e : salariés âgés de 60 ans ou plus, à leur demande",
     "CSS, art. D. 911-4 ; R. 242-1-6 ; D. 911-2 ; L. 911-7, III",
     "écart : cas absent des textes ; les dispenses de l'acte doivent correspondre à celles de R. 242-1-6, dans ses conditions"),
    ("Part de l'employeur, frais de santé", f"Article 5 : {pct(PART_EMPLOYEUR_SANTE)} de la base obligatoire, pour tous",
     "CSS, art. L. 911-7, III ; R. 242-1-4", "conforme (au moins la moitié, contribution uniforme)"),
    ("Part de l'employeur, prévoyance des non cadres", "Article 5 et contrat Ardenvale : 0,50 % sur 1,00 %, soit 50 %",
     "Convention collective fictive, article 12.2 (60 % au moins)", "écart possible avec la branche : à vérifier"),
    ("Cotisation des cadres sur la tranche 1",
     "Article 5 de l'acte : 1,50 % à la charge exclusive de l'employeur ; contrat Ardenvale : 1,00 % employeur et 0,50 % salarié",
     "ANI du 17/11/2017 (extraits lus) : 1,50 % de la tranche 1 à la charge exclusive de l'employeur",
     "écart : le contrat fait payer 0,50 % au salarié, contrairement à l'acte et à l'ANI"),
    ("Affectation de la cotisation des cadres", "Contrat Ardenvale : décès 0,80 % ; incapacité et invalidité 0,70 %",
     "ANI du 17/11/2017 (extraits lus) : cotisation affectée « par priorité » au décès",
     "à vérifier : la part minimale affectée au décès n'est pas dans les passages lus de l'ANI"),
    ("Garanties minimales en santé", "Optique 150 / 200 / 250 € ; orthodontie 150 % BR ; prothèses dentaires hors 100 % Santé 120 % BR",
     "CSS, art. D. 911-1 (optique 100 / 150 / 200 € ; dentaire prothétique et orthodontie 125 % BR au moins)",
     "écart : prothèses dentaires hors 100 % Santé à 120 % BR, sous les 125 % ; optique et orthodontie conformes"),
    ("Contrat responsable", "Conditions particulières Solenvia : « Contrat responsable : oui »", "CSS, art. L. 871-1 ; R. 871-2",
     "conforme selon le contrat ; détail à contrôler avec expert-garanties-devis"),
    ("Maladies antérieures, prévoyance", "Contrat Ardenvale : exclusion des maladies constatées avant l'adhésion",
     "Loi n° 89-1009, art. 2", "écart : en collectif, les suites des maladies antérieures à l'adhésion sont prises en charge"),
    ("Garanties de la branche, non cadres", "Contrat Ardenvale : décès 100 %, indemnités journalières 70 % à partir du 91e jour, rente 70 %",
     "Convention collective fictive, article 12.1", "conforme aux articles fournis"),
    ("Limites de l'exclusion d'assiette", "Santé : 48,00 € par mois à la charge de l'employeur ; prévoyance en pourcentage "
     "des salaires", "CSS, art. D. 242-1 (6 % du plafond de la sécurité sociale + 1,5 % de la rémunération, 12 % du plafond "
     "au plus)", "à vérifier avec le plafond de l'année, fourni par le courtier, et les salaires (non fournis)"),
    ("Portabilité et maintien", "Contrat Solenvia : portabilité oui, maintien de l'article 4 oui ; contrat Ardenvale : portabilité",
     "CSS, art. L. 911-8 ; loi n° 89-1009, art. 4", "conforme"),
    ("Remise des notices", "Article 8 de l'acte ; aucune preuve de remise fournie", "Code des assurances, art. L. 141-4",
     "à vérifier : demander la preuve de remise"),
    ("Consultation du CSE", "Rien dans les pièces", "Code du travail, art. L. 2312-8 (ne cite pas la protection sociale complémentaire)",
     "à vérifier (point de droit non tranché)"),
    ("Modification et dénonciation", "Article 9 : information individuelle et délai de prévenance « raisonnable »",
     "Règles d'origine jurisprudentielle, non lues", "à vérifier"),
]

FERRANDEL = [
    ("Bénéficiaires « seulement les salariés en CDI »", "non repris : la nature du contrat de travail est un critère interdit "
     "(CSS, art. R. 242-1-1) et la couverture santé vise les salariés (L. 911-7, I) ; l'employeur choisit, par exemple les "
     "dispenses des CDD et apprentis de R. 242-1-6, 2°, a et b, et la dispense de droit de L. 911-7, III"),
    ("Trois mois d'ancienneté", "à vérifier : R. 242-1-2 admet six mois au plus pour les prestations autres que décès, "
     "incapacité, invalidité, inaptitude et retraite, mais L. 911-7 impose la couverture santé sans condition visible ; point non tranché"),
    ("60 % de la cotisation de base par l'employeur", "conforme : au moins la moitié (L. 911-7, III), contribution uniforme (R. 242-1-4)"),
    ("Dispenses « toutes celles que la loi permet »", "liste de R. 242-1-6 à faire retenir par l'employeur cas par cas (dont "
     "le 1°, salariés présents, puisque les 9 salariés sont présents) ; refus de cotiser des salariés présents (loi n° 89-1009, "
     "art. 11) sous réserve que la branche n'impose pas la couverture : convention non transmise, à vérifier (point n° 6) ; "
     "dispenses de D. 911-2 et de L. 911-7, III applicables de droit ; demande écrite avec mention d'information préalable"),
    ("Affichage en salle de pause", "ne suffit pas à notre lecture : écrit remis à chaque intéressé (L. 911-1), preuve de remise à garder"),
    ("Pas de CSE", "consultation d'un CSE : point non tranché (L. 2312-8), sans objet s'il n'y en a pas, à confirmer"),
    ("Convention collective non transmise", "écart possible avec la branche : à vérifier, articles à demander"),
    ("Modification et dénonciation", "règles d'origine jurisprudentielle non lues : à vérifier"),
]


def _rapprochement() -> dict:
    presents = [s for s in SALARIES if not s.sortie]
    sortis = [s for s in SALARIES if s.sortie]
    affilies = lignes_affilies()[2:]
    return {"presents": presents, "sortis": sortis, "affilies": affilies,
            "affilies_actifs_presents": [s for s in presents if s.traitement == "affilie"]}


def _libelle_motif(motif: str) -> str:
    return {"non_affilie": "non affilié, sans demande de dispense", "sans_justificatif": "dispense sans justificatif",
            "perimee": "dispense périmée", "non_admise": "dispense non admise par les textes"}[motif]


def texte_ecarts() -> str:
    r = _rapprochement()
    employeur = part_employeur_sante()
    regul = {s.matricule: (motif, debut) for s, motif, debut in a_regulariser()}
    disp = {d.matricule: d for d in DISPENSES}
    s = [
        "# Écarts attendus dans les pièces du Contrôleur des contrats collectifs", "",
        MENTION_FICTIF, "",
        "Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit par "
        "`outils/demo_collectifs.py`, qui place chaque écart et calcule chaque date et chaque montant (montants exacts au "
        "centime). Méthode et textes : `skills/controleur-collectifs/references/` (textes lus sur Légifrance le 09/12/2026). "
        "Un « à vérifier » ici veut dire que la recrue ne tranche pas : elle le dit au courtier.", "",
        "## Pièces", "",
        f"- `due-ardoisel-2025-12.pdf` : décision unilatérale de {ENTREPRISE} du {_fr(DATE_DUE)}, effet le {_fr(EFFET)}.",
        f"- `contrat-sante-solenvia.pdf` : conditions particulières et tableau de garanties du contrat {CONTRAT_SANTE}.",
        f"- `contrat-prevoyance-ardenvale.md` : conditions particulières du contrat {CONTRAT_PREVOYANCE} (extrait).",
        "- `convention-collective-extrait.md` : convention collective fictive, articles 12 à 14.",
        f"- `salaries-ardoisel-2026-11-30.csv` : export de paie, {len(SALARIES)} lignes ({len(r['presents'])} salariés présents "
        f"au {_fr(DATE_ETAT)}, {len(r['sortis'])} sortis en 2026), par matricule et initiales.",
        f"- `affilies-solenvia-2026-11-30.csv` : liste des affiliés du contrat santé, {len(r['affilies'])} lignes.",
        f"- `registre-dispenses-ardoisel.csv` : {len(DISPENSES)} demandes de dispense (régime frais de santé).",
        "- `demande-dispense-m0126.md` : nouvelle demande de dispense d'un salarié embauché en CDD.",
        f"- `choix-employeur-ferrandel.md` : choix d'un autre client, {AUTRE_CLIENT}, pour un projet de décision unilatérale.",
        "",
        f"Cotisation santé 2026 (base obligatoire, salarié seul) : {eur(COTISATION_SANTE)} par mois ; part de l'employeur "
        f"({pct(PART_EMPLOYEUR_SANTE)}, article 5 de l'acte) : {eur(COTISATION_SANTE)} x {pct(PART_EMPLOYEUR_SANTE)} = "
        f"{eur(employeur)} par mois et par salarié.", "",
        "## 1. Contrôle de l'acte, des contrats et de la convention collective (grille)", "",
        "| Point | Ce que disent les pièces | Texte | Statut |", "|---|---|---|---|",
    ]
    s += [f"| {p} | {c} | {t} | {st} |" for p, c, t, st in GRILLE_ACTE]
    par_statut = {k: [p for p, _, _, st in GRILLE_ACTE if st.startswith(k)]
                  for k in ("conforme", "écart :", "écart possible", "à vérifier")}
    s += ["", f"Écarts certains : {len(par_statut['écart :'])} ({', '.join(par_statut['écart :'])}). "
          f"Écart possible avec la branche, à vérifier : {len(par_statut['écart possible'])} "
          f"({', '.join(par_statut['écart possible'])}). Points à vérifier : {len(par_statut['à vérifier'])} "
          f"({', '.join(par_statut['à vérifier'])}). Points conformes, avec ou sans réserve : {len(par_statut['conforme'])}.",
          "",
          "Ne pas affirmer : une valeur du plafond de la sécurité sociale (à fournir par le courtier) ; une règle de l'ANI tirée "
          "d'autre chose que les trois passages lus ; une conclusion sur la consultation du CSE.", ""]

    # Rapprochement
    s += ["## 2. Rapprochement des salariés et des affiliés au 30/11/2026", "",
          f"Paie : {len(SALARIES)} lignes, {len(r['presents'])} présents, {len(r['sortis'])} sortis "
          f"({', '.join(f'{x.matricule} le {_fr(x.sortie)}, {x.motif.lower()}' for x in r['sortis'])}). "
          f"Assureur : {len(r['affilies'])} lignes. Présents affiliés et actifs : {len(r['affilies_actifs_presents'])} "
          f"({', '.join(x.matricule for x in r['affilies_actifs_presents'])}).", ""]
    s += ["### Salariés présents non affiliés sans demande de dispense", ""]
    s += [f"- {x.matricule} ({x.contrat}, entré le {_fr(x.entree)}"
          + (f", fin prévue le {_fr(x.fin_prevue)}" if x.fin_prevue else "")
          + f") : à affilier depuis le {_fr(regul[x.matricule][1])}"
          + (" ; il pourrait demander la dispense de l'article 4 c (CDD de moins de douze mois), mais l'effet d'une demande "
             "tardive n'est pas dans les textes lus : à vérifier" if x.contrat == "CDD" else "")
          for x in r["presents"] if x.traitement == "non_affilie"]
    s += ["", "### Dispense non admise par les textes", ""]
    s += [f"- {m} : « {disp[m].libelle} », demande du {_fr(disp[m].demande)} ; cas de l'article 4 e de l'acte, absent des "
          f"textes : à affilier depuis le {_fr(debut)} (régularisation à décider par l'employeur)"
          for m, (motif, debut) in regul.items() if motif == "non_admise"]
    s += ["", "### Dispense sans justificatif", ""]
    s += [f"- {m} : « {disp[m].libelle} », demande du {_fr(disp[m].demande)} avec mention d'information, justificatif non "
          f"fourni : attestation de l'organisme du conjoint à obtenir (puis chaque année) ; sinon affiliation depuis le {_fr(debut)}"
          for m, (motif, debut) in regul.items() if motif == "sans_justificatif"]
    s += ["", "### Dispense périmée", ""]
    s += [f"- {m} : « {disp[m].libelle} », fin de validité le {_fr(disp[m].fin)} : à affilier depuis le {_fr(debut)}"
          for m, (motif, debut) in regul.items() if motif == "perimee"]
    s += ["", "### Salarié parti encore affilié", ""]
    for x in r["sortis"]:
        if x.traitement == "parti_actif":
            _, fin, n = portabilite(x.entree, x.sortie)
            s.append(f"- {x.matricule} : {x.motif.lower()} le {_fr(x.sortie)}, toujours « Actif » chez l'assureur, sans portabilité : "
                     f"radiation à demander au {_fr(x.sortie)}, sauf droits à l'assurance chômage (à confirmer par l'employeur), "
                     f"auquel cas portabilité à déclarer, jusqu'au {_fr(fin)} au plus tard ; cotisations appelées depuis le "
                     f"{_fr(x.sortie + timedelta(days=1))} à régulariser avec l'assureur")
    s += ["", "### Portabilité non déclarée", ""]
    for x in r["sortis"]:
        if x.traitement == "parti_radie":
            debut, fin, n = portabilite(x.entree, x.sortie)
            s.append(f"- {x.matricule} : {x.motif.lower()} le {_fr(x.sortie)}, radié le {_fr(x.sortie)} sans portabilité : "
                     f"portabilité à déclarer du {_fr(debut)} au {_fr(fin)} au plus tard ({n} mois, contrat de plus de douze mois), "
                     "s'il est indemnisé par l'assurance chômage ; mention au certificat de travail à vérifier")
    s += ["", "### Affilié absent de la liste des salariés", ""]
    s.append(f"- {AFFILIE_INCONNU[0]} (adhérent {_n_adherent(AFFILIE_INCONNU[0])}, affilié le {_fr(AFFILIE_INCONNU[2])}, « Actif ») : inconnu de "
             "la paie, à vérifier avec l'employeur (ancien salarié, erreur de matricule, autre établissement ?)")
    s += ["", "### Conformes et à suivre", ""]
    for x in r["sortis"]:
        if x.traitement == "parti_portabilite":
            debut, fin, n = portabilite(x.entree, x.sortie)
            s.append(f"- {x.matricule} : {x.motif.lower()} le {_fr(x.sortie)}, portabilité déclarée du {_fr(debut)} au "
                     f"{_fr(fin)} : cohérent avec l'article L. 911-8 (12 mois au plus)")
    for d in DISPENSES:
        if statut_dispense(d) != "conforme":
            continue
        if d.cas == "evin":
            s.append(f"- {d.matricule} : présent avant l'acte (entré en {next(x for x in SALARIES if x.matricule == d.matricule).entree.year}), "
                     f"refus écrit du {_fr(d.demande)} avec mention d'information : dispense conforme, sans date de fin")
        elif d.cas == "collectif_conjoint":
            s.append(f"- {d.matricule} : « {d.libelle} », {d.justificatif.lower()} valable jusqu'au {_fr(d.fin)} : conforme, "
                     "justificatif à redemander en janvier 2027 (chaque année)")
        elif d.cas == "cdd_moins_12":
            s.append(f"- {d.matricule} : « {d.libelle} », jusqu'au {_fr(d.fin)} (fin du CDD) : conforme ; en cas de "
                     "renouvellement du CDD ou de passage en CDI, effet sur la dispense à vérifier")
    s += [f"- {len(r['affilies_actifs_presents'])} salariés présents affiliés et actifs, dont M0119 (CDD jusqu'au "
          f"{_fr(next(x for x in SALARIES if x.matricule == 'M0119').fin_prevue)}, voir la section 5).", "",
          "Prévoyance : la liste des affiliés Ardenvale n'est pas fournie ; le rapprochement prévoyance est à faire quand "
          "le courtier la donne.", ""]

    # Dispense sans justificatif
    sc = {x.matricule: (motif, debut, n, montant) for x, motif, debut, n, montant in sommes_en_cause()}
    _, debut109, n109, montant109 = sc["M0109"]
    s += ["## 3. Dispense sans justificatif : M0109", "",
          f"- Entré le {_fr(next(x for x in SALARIES if x.matricule == 'M0109').entree)}, demande de dispense du "
          f"{_fr(disp['M0109'].demande)} (à l'embauche), mention d'information : oui, justificatif : non fourni.",
          "- Cas invoqué : couverture comme ayant droit par le régime collectif et obligatoire de l'employeur du conjoint "
          "(D. 911-2, 3°, dispense de droit en santé ; R. 242-1-6, 2°, f, et article 4 d de l'acte, justificatif chaque année). "
          "Date de fin : la fin de cette couverture.",
          f"- Sans justificatif, motif « absence de justificatif » de L. 133-4-8 (1,5 fois les sommes en cause) : contributions "
          f"de l'employeur depuis le {_fr(debut109)}, {n109} mois x {eur(employeur)} = {eur(montant109)} au 30/11/2026, soit une "
          f"base de {eur(montant109)} x 1,5 = {eur(_exact(montant109 * Decimal('1.5')))}. Ni ce montant ni aucun autre n'est "
          "le montant d'un redressement : les cotisations dépendent de taux non fournis.", ""]

    # Nouvelle demande de dispense
    debut_cdd, fin_cdd = CDD_M0126
    mois_cdd = duree_contrat_mois_arrondie(debut_cdd, fin_cdd)
    vs = versement_sante_cdd()
    s += ["## 4. Nouvelle demande de dispense : M0126", "",
          f"- CDD du {_fr(debut_cdd)} au {_fr(fin_cdd)} : {mois_cdd[0]} mois, couverture collective de moins de trois mois "
          "(L. 911-7, III ; D. 911-6) : dispense de droit s'il justifie d'une couverture responsable ; fin : la fin du contrat. "
          "Droit au versement santé (L. 911-7-1, IV).",
          f"- Versement santé (D. 911-8, CDD) : {eur(employeur)} x {pct(MAJORATION_VERSEMENT_CDD)} = {eur(vs)} par mois, "
          f"soit {eur(_exact(vs * mois_cdd[0]))} pour les {mois_cdd[0]} mois, calculé sur la cotisation 2026 : à recalculer avec "
          "la cotisation 2027.",
          f"- Autres cas possibles, sans versement santé : couverture individuelle en cours à l'embauche (D. 911-2, 2°), "
          f"jusqu'à son échéance qui court à la date d'embauche ({_fr(ECHEANCE_INDIVIDUEL_M0126)}) ; CDD de moins de douze mois "
          "(R. 242-1-6, 2°, b ; article 4 c de l'acte), jusqu'à la fin du CDD.",
          "- Demande écrite à l'embauche (D. 911-5), avec mention d'information préalable (exigée par R. 242-1-6 et par "
          "l'acte ; pour les dispenses de droit, à vérifier) ; justificatif : attestation de la couverture responsable "
          "couvrant la période du CDD.", ""]

    # Portabilité
    m119 = next(x for x in SALARIES if x.matricule == "M0119")
    entiers, jours, arrondi = duree_contrat_mois_arrondie(m119.entree, m119.fin_prevue)
    debut_p, fin_p, n_p = portabilite(m119.entree, m119.fin_prevue)
    s += ["## 5. Portabilité : M0119 (fin de CDD le 31/12/2026)", "",
          f"- CDD du {_fr(m119.entree)} au {_fr(m119.fin_prevue)} : {entiers} mois et {jours} jours, arrondis à {arrondi} mois.",
          f"- Portabilité du {_fr(debut_p)} au {_fr(fin_p)} au plus tard ({n_p} mois), dans la limite de la durée "
          "d'indemnisation chômage ; gratuite ; si la fin de CDD lui ouvre l'assurance chômage (à confirmer).",
          f"- Garanties maintenues : frais de santé ({CONTRAT_SANTE}) et prévoyance des non cadres ({CONTRAT_PREVOYANCE}).",
          "- Employeur : mention du maintien dans le certificat de travail ; information des deux assureurs de la cessation "
          "du contrat (le texte ne fixe pas de délai). L'ancien salarié justifie de ses conditions auprès des assureurs.",
          "- Après la portabilité : maintien de la santé sur demande dans les six mois (loi n° 89-1009, art. 4), tarif plafonné "
          "les trois premières années (décret n° 90-769, art. 1).", ""]

    # Redressement
    total = sum((m for *_, m in sommes_en_cause()), Decimal("0"))
    un_et_demi = sum((m for _, motif, _, _, m in sommes_en_cause() if motif in MOTIFS_UN_ET_DEMI), Decimal("0"))
    a_qualifier = total - un_et_demi
    s += ["## 6. Redressement : sommes en cause et bases, jamais un montant certain", "",
          "Sommes en cause au sens de L. 133-4-8, à notre lecture : les contributions de l'employeur au régime santé qui "
          "manquent pour que le régime soit collectif et obligatoire, du début de chaque situation au 30/11/2026 :", ""]
    s += [f"- {x.matricule} ({_libelle_motif(motif)}) : depuis le {_fr(debut)}, {n} mois x {eur(employeur)} = {eur(m)}"
          for x, motif, debut, n, m in sommes_en_cause()]
    s += ["", f"Total des sommes en cause : {eur(total)}.", "",
          f"- Motif « absence de demande de dispense ou d'un autre justificatif » (1,5 fois, L. 133-4-8), à notre lecture : "
          f"{', '.join(x.matricule for x, motif, *_ in sommes_en_cause() if motif in MOTIFS_UN_ET_DEMI)} : {eur(un_et_demi)} x 1,5 = "
          f"{eur(_exact(un_et_demi * Decimal('1.5')))}.",
          f"- Qualification à vérifier (1,5 ou 3 fois) : "
          f"{', '.join(x.matricule for x, motif, *_ in sommes_en_cause() if motif not in MOTIFS_UN_ET_DEMI)} (dispense périmée, "
          f"dispense non admise) : {eur(a_qualifier)} x 1,5 = {eur(_exact(a_qualifier * Decimal('1.5')))} ou x 3 = "
          f"{eur(_exact(a_qualifier * 3))}.",
          f"- Base réduite totale, si l'employeur reconstitue les sommes de façon probante : de "
          f"{eur(_exact(un_et_demi * Decimal('1.5') + a_qualifier * Decimal('1.5')))} à "
          f"{eur(_exact(un_et_demi * Decimal('1.5') + a_qualifier * 3))}.",
          "- Sans reconstitution probante, ou dans les cas exclus de la réduction : toutes les contributions de l'employeur au "
          "régime sur la période, non calculables avec les pièces (prévoyance en pourcentage des salaires, non fournis).",
          "- Ce sont des bases réintégrées dans l'assiette des cotisations, pas des cotisations : les taux ne sont pas fournis, "
          "aucun montant de redressement n'est calculé ni présenté comme certain. La période que peut couvrir un contrôle "
          "n'est pas dans les textes lus.", ""]

    # Projet de DUE
    s += ["## 7. Projet de décision unilatérale : choix de Boulangeries Ferrandel", "",
          "Le projet porte la mention « projet, à faire valider par l'employeur et son conseil ». Choix du client et suite donnée :", ""]
    s += [f"- {choix} : {suite}" for choix, suite in FERRANDEL]
    s += [""]

    # Refus d'un salarié présent
    m105 = next(x for x in SALARIES if x.matricule == "M0105")
    s += ["## 8. Refus de cotiser d'un salarié présent avant l'acte : M0105", "",
          f"- Entré le {_fr(m105.entree)}, avant l'acte du {_fr(DATE_DUE)} ; affilié depuis le {_fr(EFFET)}, non cadre.",
          "- Frais de santé : mis en place par la seule décision unilatérale (la convention fictive, article 13, ne prévoit pas "
          "de régime santé) ; loi n° 89-1009, art. 11 : il ne peut pas être contraint de cotiser ; article 4 a de l'acte "
          "(R. 242-1-6, 1°) ; demande écrite avec mention d'information. Exercer ce refus près d'un an après la mise en place : "
          "les textes lus ne le disent pas, à vérifier.",
          "- Prévoyance des non cadres : imposée par la convention fictive (article 12) ; quand l'obligation vient d'un accord de "
          "branche, le salarié ne peut pas invoquer le droit de refus (Cass. soc., 12/02/2025, n° 23-19.821, sommaire lu) ; "
          "l'acte ne prévoit d'ailleurs aucune dispense en prévoyance. À vérifier avec le conseil de l'employeur.", ""]
    return "\n".join(s)


# --- Écriture --------------------------------------------------------------------------------

FICHIERS = {
    "due": "due-ardoisel-2025-12.pdf",
    "sante": "contrat-sante-solenvia.pdf",
    "prevoyance": "contrat-prevoyance-ardenvale.md",
    "convention": "convention-collective-extrait.md",
    "salaries": "salaries-ardoisel-2026-11-30.csv",
    "affilies": "affilies-solenvia-2026-11-30.csv",
    "registre": "registre-dispenses-ardoisel.csv",
    "demande": "demande-dispense-m0126.md",
    "ferrandel": "choix-employeur-ferrandel.md",
    "ecarts": "ecarts-attendus.md",
}


def generer_textes(dossier: Path) -> None:
    """Pièces texte (CSV, MD) : comparables octet par octet."""
    dossier.mkdir(parents=True, exist_ok=True)
    _ecrire_csv(dossier / FICHIERS["salaries"], lignes_salaries())
    _ecrire_csv(dossier / FICHIERS["affilies"], lignes_affilies())
    _ecrire_csv(dossier / FICHIERS["registre"], lignes_registre())
    for cle, texte in (("prevoyance", texte_contrat_prevoyance()), ("convention", texte_convention()),
                       ("demande", texte_demande_m0126()), ("ferrandel", texte_choix_ferrandel()), ("ecarts", texte_ecarts())):
        (dossier / FICHIERS[cle]).write_text(texte, encoding="utf-8")


def generer_pdf(dossier: Path) -> None:
    generer_due(dossier / FICHIERS["due"])
    generer_contrat_sante(dossier / FICHIERS["sante"])


def generer_collectifs(dossier: Path = DOSSIER, modele: Path = MODELE_SALARIES) -> None:
    generer_textes(dossier)
    generer_pdf(dossier)
    _ecrire_csv(modele, [ENTETE_SALARIES])


if __name__ == "__main__":
    generer_collectifs()
    print(f"Pièces du Contrôleur des contrats collectifs reconstruites dans {DOSSIER.relative_to(RACINE)}/")
