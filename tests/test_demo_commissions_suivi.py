"""Pièces du suivi des commissions : tout est recalculé depuis les fichiers, sans le générateur."""
import csv
import sys
from decimal import Decimal
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))
import demo_commissions_suivi as suivi  # noqa: E402
import evaluer  # noqa: E402
import generer_demo  # noqa: E402

D = RACINE / "demo" / "commissions"
PIECES = ["bordereau-atrelys-2026-12.csv", "portefeuille-solenvia-emprunteur.csv", "convention-solenvia-emprunteur.md",
          "bordereau-solenvia-emprunteur-2026-12.csv", "bordereau-autre-cabinet-2026-12.csv", "ecarts-attendus-suivi.md"]
SKILL = RACINE / "skills" / "controleur-commissions"


def _dec(t):
    return Decimal(t.replace(" ", "").replace(",", ".").rstrip("%"))


def _lignes(nom):
    brut = list(csv.reader((D / nom).read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
    return [dict(zip(brut[1], l)) for l in brut[2:]]


def _attendu(numero):
    return " ".join(next(c for c in evaluer.charger_cas(RACINE / "tests" / "cas") if c.id == f"commissions-{numero}").attendu)


def test_pieces_fictives_et_egales_au_generateur(tmp_path):
    suivi.generer_suivi(tmp_path)
    for nom in PIECES:
        assert (tmp_path / nom).read_bytes() == (D / nom).read_bytes(), nom
        assert generer_demo.MENTION_FICTIF in (D / nom).read_text(encoding="utf-8-sig"), nom


def test_atrelys_deux_mois_recalcules():
    def payes(nom):
        sortie = {}
        for l in _lignes(nom):
            if l["Type"] == "Frais Courtage":
                continue
            n = l["N° dossier / Adhésion"].split(" / ")[1].replace("-", "")
            sortie.setdefault(n, []).append((l["Mois Comm"], _dec(l["Comm"]), l["Taux"], _dec(l["Base HT"])))
        return sortie

    nov, dec = payes("bordereau-atrelys-2026-11.csv"), payes("bordereau-atrelys-2026-12.csv")
    portefeuille = {l["numero_contrat"]: l for l in _lignes("portefeuille-vauclaire.csv") if l["grossiste"] == "Atrelys Courtage"}
    tns = {n for n, l in portefeuille.items() if l["produit"] == "Santé TNS" and not l["date_resiliation"]}
    # Compte par mois manquant : le mois est dû s'il n'est payé ni par son bordereau ni par le suivant.
    payes_par_mois = {(n, m) for mois in (nov, dec) for n, ls in mois.items() for m, *_ in ls}
    manquants = sorted((n, m) for n in tns for m in ("Nov 2026", "Dec 2026") if (n, m) not in payes_par_mois)
    assert manquants == [("600104538", "Dec 2026"), ("600104538", "Nov 2026"), ("600104560", "Nov 2026")]
    absents = sum(_dec(portefeuille[n]["prime_mensuelle_ht"]) * Decimal("0.15") for n, _ in manquants)
    taux = sum(b * Decimal("0.05") for mois in (nov, dec) for n in tns & set(mois) for _, _, t, b in mois[n] if t == "10%")
    reprise = Decimal("177.12") - Decimal("49.20") * Decimal("0.30") * 7
    assert (absents, taux, reprise) == (Decimal("59.79"), Decimal("27.72"), Decimal("73.80"))
    assert f"{absents + taux + reprise:.2f}".replace(".", ",") == "161,31"
    assert "43,50 + 16,29 + 27,72 + 73,80 = 161,31 €, dont 125,70 € pour novembre et 35,61 € pour décembre" in _attendu("10")
    for n, total in (("600104511", "23.58"), ("600208024", "10.52"), ("600208062", "195.12"), ("600104541", "27.66"), ("600104560", "16.29"),
                     ("600208055", "-35.64"), ("600104527", "-15.36"), ("600104545", "-12.69")):
        assert sum(m for _, m, _, _ in dec[n]) == Decimal(total), n


def test_solenvia_emprunteur_total_virement_et_delais():
    lignes = _lignes("bordereau-solenvia-emprunteur-2026-12.csv")
    detail, total = lignes[:-1], lignes[-1]
    assert total["Code courtier"] == "TOTAL"
    for l in detail:
        assert _dec(l["Commission"]) == _dec(l["Prime HT mensuelle"]) * 12 * Decimal("0.20")
        assert _dec(l["Total"]) == _dec(l["Commission"]) + _dec(l["Frais de dossier"])
    for colonne, attendu in (("Commission", "495.60"), ("Frais de dossier", "340.00"), ("Total", "835.60")):
        assert sum(_dec(l[colonne]) for l in detail) == _dec(total[colonne]) == Decimal(attendu)
    ecrits = {l["N° adhésion"] for l in detail}
    etats = {}
    for c in _lignes("portefeuille-solenvia-emprunteur.csv"):
        jour, mois, _ = map(int, c["date_effet"].split("/"))
        prevu = mois + 2 + (jour > 20)
        present = c["numero_contrat"] in ecrits or c["numero_bordereau"] in ecrits - {""}
        etats[c["numero_contrat"][-1]] = "paye" if present else {11: "a_fournir", 12: "a_verifier", 13: "pas_du"}[prevu]
    assert etats == {"1": "paye", "2": "pas_du", "3": "pas_du", "4": "paye", "5": "paye", "6": "a_verifier",
                     "7": "a_fournir", "8": "paye", "9": "a_verifier"}
    attendu = _attendu("11")
    for montant in ("92,40", "146,40", "120,00", "96,00", "69,60", "80,00 € à réclamer", "835,60"):
        assert montant in attendu, montant


def test_bordereau_d_un_autre_cabinet():
    lignes = _lignes("bordereau-autre-cabinet-2026-12.csv")
    assert all("VAUCLAIRE" not in l["Nom du Courtier"] for l in lignes)
    connus = {l["numero_contrat"] for l in _lignes("portefeuille-vauclaire.csv")}
    assert not connus & {l["Numéro du Contrat"] for l in lignes}


def test_regles_du_suivi_dans_les_fiches():
    skill = " ".join((SKILL / "SKILL.md").read_text(encoding="utf-8").split())
    methode = " ".join((SKILL / "references" / "rapprochement.md").read_text(encoding="utf-8").split())
    regles = " ".join((RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8").split())
    for texte in ("« à vérifier », pas « à réclamer »", "même si ce suivant paie son propre mois", "Ne réclame pas deux fois", "sans attendre un bordereau de plus", "Un bordereau annonce, le virement paie",
                  "Le courtier est libre de les laisser ou de les retirer", "toujours en vigueur", "autre cabinet"):
        assert texte in skill, texte
    for titre in ("## 9. Où en est chaque contrat", "## 10. Les frais de dossier et de courtage", "## 11. Est-ce le bon document ?"):
        assert titre in methode
    assert "le courtier est libre de laisser les noms de ses clients dans ses bordereaux" in regles
    assert "Les détails de santé restent soumis à cette règle." in regles
    for nom in suivi.NOMS:
        assert nom.casefold() not in (skill + methode).casefold(), nom
