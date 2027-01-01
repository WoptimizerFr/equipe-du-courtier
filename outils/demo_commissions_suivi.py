#!/usr/bin/env python3
"""Pièces fictives du suivi des commissions dans le temps (Contrôleur des commissions).

Trois jeux, écrits dans demo/commissions/ :
1. le bordereau Atrelys de décembre 2026, suite de celui de novembre (à vérifier / à réclamer) ;
2. Solenvia emprunteur : portefeuille, convention et bordereau de décembre (délai, frais, virement) ;
3. un bordereau Talvéris adressé à un autre cabinet.
Les montants attendus sont écrits dans demo/commissions/ecarts-attendus-suivi.md.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo_commissions as dc  # noqa: E402
from demo_commissions import _exact, _fr, _point, eur, virgule  # noqa: E402

NOVEMBRE, DECEMBRE = (2026, 11), (2026, 12)
RATTRAPES = ("600104511", "600208024", "600208062")  # absents en novembre, payés en décembre
TOUJOURS_ABSENTS = ("600104538",)
RATTRAPAGE_INCOMPLET = ("600104560",)  # décembre ne paie que décembre : novembre reste dû
REGULARISE = "600104541"  # reportée en novembre, le client a régularisé
TAUX_REDUIT = Decimal("0.10")

NOMS = ["Bordeneuve-Ka", "Castanier-Vi", "Lespinas-Oro", "Mirabel-Sun", "Puylagarde-Eo", "Ségonzac-Ru",
        "Tressoleil", "Ventajoux", "Yvernault-Pi"]


def contrat(numero: str) -> dc.Contrat:
    return next(c for c in dc.PORTEFEUILLE if c.numero == numero)


# --- 1. Atrelys, décembre 2026 ------------------------------------------------------------


def lignes_atrelys_decembre() -> list[tuple]:
    """(contrat ou None, numéro écrit, famille, mois de commission, type, taux, base, montant, détail)"""
    lignes = []
    for c in (c for c in dc.PORTEFEUILLE if c.grossiste == dc.ATRELYS):
        ecrit = c.ecriture or f"{c.dossier} / {c.numero}"
        type_ = "Récurrent" if c.famille == "Santé TNS" else "Linéaire"

        def ligne(mois, montant, taux, base=c.prime, type_=type_, detail=""):
            lignes.append((c, ecrit, c.famille, mois, type_, taux, base, _exact(montant), detail))

        if c.numero in TOUJOURS_ABSENTS:
            continue
        if c.numero in ("600104527", "600104545"):
            ligne(NOVEMBRE, -(c.prime * Decimal("0.15")), Decimal("0.15"), type_="Reprise",
                  detail=f"Commission versée après résiliation au {_fr(c.resiliation)}")
            continue
        reprise, non_courus = dc.reprise_attendue(c)
        if c.numero == "600208055":
            ligne(DECEMBRE, -reprise, Decimal("0.30"), c.prime * non_courus, "Reprise",
                  f"Reprise précompte - résiliation au {_fr(c.resiliation)}")
            continue
        if c.numero == "600208062":
            ligne(NOVEMBRE, dc.du(c, NOVEMBRE), Decimal("0.30"), c.prime * 12, "Précompte")
            continue
        du = dc.du(c, DECEMBRE)
        if du == 0:
            continue
        taux = dc.taux_attendu(c, DECEMBRE)
        if c.numero in RATTRAPES or c.numero == REGULARISE:
            ligne(NOVEMBRE, dc.du(c, NOVEMBRE), taux,
                  detail="Régularisation - cotisation de novembre réglée" if c.numero == REGULARISE else "")
        if c.traitement.startswith("taux:"):
            taux = TAUX_REDUIT
        ligne(DECEMBRE, c.prime * taux, taux)
    for ecrit, famille, taux, prime in dc.HORS_PORTEFEUILLE[dc.ATRELYS]:
        lignes.append((None, ecrit, famille, DECEMBRE, "Récurrent" if famille == "Santé TNS" else "Linéaire", taux, prime,
                       _exact(prime * taux), ""))
    return sorted(lignes, key=lambda l: (dc.NOM_DE[l[0].numero if l[0] else l[1]][0], l[3]))


def table_atrelys_decembre() -> list[list[str]]:
    table = [[f"Atrelys Courtage (fictif), portail courtier : export des commissions de décembre 2026. {dc.MENTION_FICTIF}"],
             dc.ENTETE_ATRELYS]
    for c, ecrit, famille, mois, type_, taux, base, montant, detail in lignes_atrelys_decembre():
        nom, prenom, _ = dc.NOM_DE[c.numero if c else ecrit]
        effet = c.effet if c else date(2025, 1, 1) if famille == "Santé TNS" else date(2023, 4, 1)
        table.append([
            dc.COURTIER_ATRELYS, f"{nom.upper()} {prenom}", ecrit, "Nov 2026" if mois == NOVEMBRE else "Dec 2026",
            dc.PRODUIT_ATRELYS[famille], _fr(date.fromordinal(effet.toordinal() - 12)), type_, f"{int(taux * 100)}%",
            _point(base), virgule(montant), "", "", _fr(effet), "", "", detail,
            "30/10" if famille == "Emprunteur" else str(int(taux * 100)),
        ])
    return table


def reclamation_deux_mois() -> dict[str, Decimal]:
    nov = dc.lignes_atrelys()
    absents = sum((_exact(dc.du(contrat(n), m)) for n in TOUJOURS_ABSENTS for m in (NOVEMBRE, DECEMBRE)), Decimal("0"))
    incomplets = sum((_exact(dc.du(contrat(n), NOVEMBRE)) for n in RATTRAPAGE_INCOMPLET), Decimal("0"))
    taux = sum((_exact(c.prime * (Decimal("0.15") - TAUX_REDUIT)) * 2 for c in dc.PORTEFEUILLE
                if c.traitement.startswith("taux:") and c.grossiste == dc.ATRELYS), Decimal("0"))
    reprise = sum((-l.montant - dc.reprise_attendue(l.contrat)[0] for l in nov if l.type == "Reprise"), Decimal("0"))
    total = absents + incomplets + taux + reprise
    decembre = (absents + taux) / 2
    return {"absents": absents, "incomplets": incomplets, "taux": taux, "reprise": reprise, "total": total,
            "novembre": total - decembre, "decembre": decembre}


# --- 2. Solenvia emprunteur, décembre 2026 -------------------------------------------------

TAUX_SOLENVIA = Decimal("0.20")
COUPURE = 20  # effet après le 20 : un mois de plus
DELAI = 2
VIREMENT = (Decimal("835.60"), date(2027, 1, 11))


@dataclass(frozen=True)
class Dossier:
    numero: str
    effet: date
    prime: Decimal
    frais_prevus: Decimal | None
    numero_bordereau: str = ""
    paye: bool = False
    frais_payes: Decimal = Decimal("0")
    ecrit: str = ""  # numéro écrit sur le bordereau s'il ne correspond à rien du portefeuille

    @property
    def commission(self) -> Decimal:
        return _exact(self.prime * 12 * TAUX_SOLENVIA)

    @property
    def mois_prevu(self) -> tuple[int, int]:
        rang = self.effet.year * 12 + self.effet.month - 1 + DELAI + (1 if self.effet.day > COUPURE else 0)
        return rang // 12, rang % 12 + 1


def _s(numero, effet, prime, frais, **k) -> Dossier:
    return Dossier(numero, effet, Decimal(prime), None if frais is None else Decimal(frais), **k)


DOSSIERS = [
    _s("SLE0004101", date(2026, 10, 1), "42.00", "150", paye=True, frais_payes=Decimal("150")),
    _s("SLE0004102", date(2026, 10, 25), "38.50", "150"),
    _s("SLE0004103", date(2026, 11, 1), "61.00", "200"),
    _s("SLE0004104", date(2026, 10, 15), "55.00", "120", paye=True),
    _s("SLE0004105", date(2026, 10, 1), "47.50", "180", numero_bordereau="ADH-77120", paye=True, frais_payes=Decimal("100")),
    _s("SLE0004106", date(2026, 10, 12), "29.00", None, paye=True, ecrit="ADH-77131"),
    _s("SLE0004107", date(2026, 9, 1), "50.00", "0"),
    _s("SLE0004108", date(2026, 10, 5), "33.00", None, paye=True, frais_payes=Decimal("90")),
    _s("SLE0004109", date(2026, 10, 8), "40.00", None),
]
ENTETE_SOLENVIA_EMPRUNTEUR = ["Code courtier", "Courtier", "Période", "N° adhésion", "Assuré", "Date effet",
                              "Prime HT mensuelle", "Assiette annuelle", "Taux", "Commission", "Frais de dossier", "Total"]


def total_solenvia_emprunteur() -> Decimal:
    return sum((d.commission + d.frais_payes for d in DOSSIERS if d.paye), Decimal("0"))


def lignes_portefeuille_solenvia() -> list[list[str]]:
    return [[dc.MENTION_FICTIF], dc.ENTETE_PORTEFEUILLE] + [
        [d.numero, dc.SOLENVIA, "Emprunteur", _fr(d.effet), "", virgule(d.prime), "", "",
         "" if d.frais_prevus is None else virgule(d.frais_prevus), d.numero_bordereau] for d in DOSSIERS]


def table_solenvia_emprunteur() -> list[list[str]]:
    table = [[f"Solenvia Assurances (fictif), commissions emprunteur, période 12/2026. {dc.MENTION_FICTIF}"],
             ENTETE_SOLENVIA_EMPRUNTEUR]
    payes = [d for d in DOSSIERS if d.paye]
    for nom, d in zip(NOMS, payes):
        table.append(["S20418", "CABINET VAUCLAIRE COURTAGE (FICTIF)", "12/2026", d.ecrit or d.numero_bordereau or d.numero,
                      nom.upper(), _fr(d.effet), virgule(d.prime), virgule(d.prime * 12), "20 %", virgule(d.commission),
                      virgule(d.frais_payes), virgule(d.commission + d.frais_payes)])
    frais = sum((d.frais_payes for d in payes), Decimal("0"))
    table.append(["TOTAL", "", "", "", "", "", "", "", "", virgule(total_solenvia_emprunteur() - frais), virgule(frais),
                  virgule(total_solenvia_emprunteur())])
    return table


def texte_convention_solenvia() -> str:
    return "\n".join([
        "# Convention Solenvia emprunteur du cabinet Vauclaire (fictive, extrait)", "", dc.MENTION_FICTIF, "",
        "- Commission de première année : 20 % de 12 mois de prime HT, versée en une fois.",
        f"- Délai de versement : bordereau du {DELAI}e mois qui suit celui de la date d'effet. Date d'effet après le "
        f"{COUPURE} du mois : un mois de plus.",
        "- Frais de dossier : encaissés auprès du client par Solenvia et reversés au cabinet en une fois, sur le même bordereau "
        "que la commission de première année.",
        "- Virement : vers le 10 du mois qui suit le bordereau, pour le total du bordereau.", ""])


# --- 3. Bordereau d'un autre cabinet --------------------------------------------------------

AUTRE_CABINET = "CABINET BOISRIVEAU ASSURANCES (FICTIF)"
AUTRES_LIGNES = [("TEM00918211", "Ventajoux", "44.00"), ("TEM00918245", "Yvernault-Pi", "58.50"),
                 ("TEM00918302", "Tressoleil", "36.20")]


def table_autre_cabinet() -> list[list[str]]:
    table = [[f"Talvéris Assurances (fictif) - Commissions emprunteur - feuille 12/2026. {dc.MENTION_FICTIF}"],
             ["Code Courtier", "Nom du Courtier", "Mois", "Numéro du Contrat", "Nom du Souscripteur", "Base commissionable",
              "Taux", "Commission"]]
    for numero, nom, prime in AUTRES_LIGNES:
        p = Decimal(prime)
        table.append(["T04402", AUTRE_CABINET, "12/2026", numero, nom.upper(), virgule(p), "10%", virgule(_exact(p * TAUX_REDUIT))])
    return table


# --- Écarts attendus ------------------------------------------------------------------------


def texte_ecarts() -> str:
    dec = lignes_atrelys_decembre()
    r = reclamation_deux_mois()
    par = lambda n: [l for l in dec if l[0] and l[0].numero == n]  # noqa: E731
    s = ["# Écarts attendus : suivi des commissions dans le temps", "", dc.MENTION_FICTIF, "",
         "Jamais une pièce des cas. Écrit par `outils/demo_commissions_suivi.py`. Méthode : "
         "`skills/controleur-commissions/references/rapprochement.md`, § 9 à 11.", "",
         "## 1. Atrelys, novembre puis décembre 2026", "",
         f"Bordereau de décembre : {len(dec)} lignes, total {eur(sum((l[7] for l in dec), Decimal('0')))}, aucun total imprimé.", "",
         "### Absents en novembre, payés en décembre : rien à réclamer", ""]
    for n in RATTRAPES:
        s.append(f"- {n} : " + " + ".join(f"{eur(l[7])} ({dc._m(l[3])})" for l in par(n)))
    s += ["", f"Attendu en novembre pour ces {len(RATTRAPES)} contrats : "
          f"{eur(sum((_exact(dc.du(contrat(n), NOVEMBRE)) for n in RATTRAPES), Decimal('0')))}, entièrement versé en décembre.", "",
          "### Absents des deux bordereaux : à réclamer", ""]
    for n in TOUJOURS_ABSENTS:
        c = contrat(n)
        s.append(f"- {n} : {virgule(c.prime)} x 15 % x 2 mois = {eur(_exact(dc.du(c, NOVEMBRE)) * 2)}")
    s += ["", "### Novembre oublié, décembre payé : novembre à réclamer", ""]
    for n in RATTRAPAGE_INCOMPLET:
        c = contrat(n)
        s.append(f"- {n} : {virgule(c.prime)} x 15 % = {eur(_exact(dc.du(c, NOVEMBRE)))} ; décembre payé, {eur(par(n)[0][7])}")
    s += ["", "### Précomptes attendus sur des bordereaux non fournis : à demander", ""]
    for n in ("600208047", "600208055", "600208051", "600208058"):
        c = contrat(n)
        s.append(f"- {n} : {virgule(c.prime)} x 12 x 30 % = {eur(_exact(c.prime * Decimal('3.6')))}, bordereau de {dc._m(dc._mois(c.effet))}")
    s += ["", "### Autres suites de novembre", "",
          f"- {REGULARISE} : commission reportée de novembre versée, {' + '.join(eur(l[7]) for l in par(REGULARISE))}",
          "- Commissions versées après résiliation, reprises en décembre : "
          + ", ".join(f"{n} {eur(par(n)[0][7])}" for n in ("600104527", "600104545")),
          f"- 600208055 : reprise de précompte {eur(par('600208055')[0][7])}, conforme à la grille (39,60 x 30 % x 3) si le précompte a bien été versé en mars 2026",
          f"- Hors portefeuille, de nouveau : {eur(sum((l[7] for l in dec if l[0] is None), Decimal('0')))} en décembre", "",
          "### Réclamation", "",
          f"Absent deux fois {eur(r['absents'])} + novembre non rattrapé {eur(r['incomplets'])} + écart de taux sur deux mois {eur(r['taux'])} + reprise trop forte de novembre, "
          f"non corrigée, {eur(r['reprise'])} = {eur(r['total'])}, dont {eur(r['novembre'])} pour novembre et "
          f"{eur(r['decembre'])} pour décembre. Si la réclamation de novembre (87,66 €) est déjà partie, reste "
          f"{eur(r['total'] - Decimal('87.66'))}.", "",
          "## 2. Solenvia emprunteur, décembre 2026", "",
          f"Total du bordereau : {eur(total_solenvia_emprunteur())} ; virement du {_fr(VIREMENT[1])} : {eur(VIREMENT[0])}, égal.", ""]
    for d in DOSSIERS:
        etat = (f"payé {eur(d.commission)}, frais {eur(d.frais_payes)}" if d.paye else f"absent, {eur(d.commission)} attendus")
        frais = "non renseignés" if not d.frais_prevus else eur(d.frais_prevus)
        s.append(f"- {d.numero} : effet le {_fr(d.effet)}, bordereau prévu {dc._m(d.mois_prevu)}, {etat}, frais prévus {frais}"
                 + (f", écrit « {d.ecrit or d.numero_bordereau} »" if d.ecrit or d.numero_bordereau else ""))
    s += ["", "## 3. Bordereau d'un autre cabinet", "",
          f"`bordereau-autre-cabinet-2026-12.csv` est adressé à {AUTRE_CABINET}, code T04402 : ne rien en citer, prévenir Talvéris.", ""]
    return "\n".join(s)


def generer_suivi(dossier: Path = dc.DOSSIER) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    dc._ecrire_csv(dossier / "bordereau-atrelys-2026-12.csv", table_atrelys_decembre())
    dc._ecrire_csv(dossier / "portefeuille-solenvia-emprunteur.csv", lignes_portefeuille_solenvia())
    dc._ecrire_csv(dossier / "bordereau-solenvia-emprunteur-2026-12.csv", table_solenvia_emprunteur())
    dc._ecrire_csv(dossier / "bordereau-autre-cabinet-2026-12.csv", table_autre_cabinet())
    (dossier / "convention-solenvia-emprunteur.md").write_text(texte_convention_solenvia(), encoding="utf-8")
    (dossier / "ecarts-attendus-suivi.md").write_text(texte_ecarts(), encoding="utf-8")


if __name__ == "__main__":
    generer_suivi()
    print("Pièces du suivi des commissions reconstruites dans demo/commissions/")
