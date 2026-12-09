"""Décisions de l'ACPR lues par le code, par liste blanche (relecture 10b, tour 3)."""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from outils.veille import decisions_acpr as d

FIXTURES = Path(__file__).parent / "fixtures"
TITRE = "Décision n° 2026-C-99 du 1er décembre 2026 portant approbation du transfert"
S = "dont le siège social est situé à Lyon (69000), 3, rue de l'Exemple"
SB = "dont le siège social est situé à Paris (75008), 3, bd. Haussmann"
DEB = ("Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
       "qui s'y rattachent, de la société Alpha (SIREN : 1), ")
UN_TRANSFERT = DEB + f"{S}, à la société Beta (SIREN : 2), {S}."
ALPHA_BETA = (("transfert", "Alpha", "Beta"),)
AGREMENT = (f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations de la "
            "branche 9.")


def _fixture(nom: str) -> dict:
    return json.loads((FIXTURES / nom).read_text(encoding="utf-8"))


def _lue(corps: str) -> d.Decision | None:
    return d.lire(TITRE + "\n\n" + corps)


# --- Sondes du relecteur (synth2.py, tour 3) -----------------------------------------

@pytest.mark.parametrize("corps", [
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}, et à la société Gamma (SIREN : 3).",
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}, ainsi qu'à la société Gamma.",
    DEB + f"{S}, à la société Beta (SIREN : 2), {S} et à la société Gamma.",
    DEB + f"{S}, à la société Beta (SIREN : 2), {SB}, et à la société Gamma (SIREN : 3), {S}.",
    DEB + f"{S}, à la société Beta (SIREN : 2), {SB}, et à la société Gamma (SIREN : 3).",
    DEB + f"{S}, à la société Beta (SIREN : 2), {S} ; et à la société Gamma (SIREN : 3).",
    "Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha et de la société Delta (SIREN : 1), {S}, à la société Beta "
    f"(SIREN : 2), {S}.",
    f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations de la "
    "branche 9, ainsi que la société Delta.",
    AGREMENT + " Il en va de même pour la société Delta.",
    UN_TRANSFERT + " Article 2 Le portefeuille de la société Delta est également transféré à la société Epsilon.",
    UN_TRANSFERT + " Article 2 Le transfert prend effet au 1er janvier 2027 pour les contrats visés à l'art. 3 et au "
    "1er avril 2027 pour les autres.",
    UN_TRANSFERT + " Article 2 La présente décision prend effet à compter du 1er janvier 2027. Article 3 Les contrats "
    "souscrits après le 1er avril 2027 restent gérés par la société Alpha.",
    "Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Caisse à Alpha (SIREN : 1), {S}, à la société Beta (SIREN : 2), {S}.",
])
def test_toute_phrase_hors_gabarit_ou_partie_de_trop_rend_la_decision_illisible(corps):
    assert _lue(UN_TRANSFERT) == d.Decision(ALPHA_BETA)
    assert _lue(corps) is None


@pytest.mark.parametrize("effet", [
    "Sous réserve de l'approbation de l'autorité de contrôle belge, la présente décision prend effet à compter du "
    "1er janvier 2027.",
    "La présente décision prend effet le 1er janvier 2027 sous réserve de la réalisation de la fusion.",
    "La présente décision prend effet le 1er janvier 2027 pour les contrats collectifs.",
    # Tour 1 : ligne fixe ; depuis la liste blanche, les opérations restent lues et la date n'est pas écrite.
    "Le transfert prend effet au 1er janvier 2027 pour les contrats collectifs et au 1er avril 2027 pour les autres.",
])
def test_date_d_effet_a_condition_ou_a_portee_jamais_ecrite(effet):
    assert _lue(UN_TRANSFERT + " Article 2 " + effet) == d.Decision(ALPHA_BETA, effet=d.EFFET_A_VERIFIER)
    assert d.resume(TITRE, TITRE + "\n\n" + UN_TRANSFERT + " Article 2 " + effet) == (
        "Transfert de Alpha vers Beta. Date d'effet : à vérifier dans le texte.")


def test_deux_formulations_reelles_combinees_jamais_lues_a_moitie():
    # 2022-C-32 (« et à la société X (SIREN …) ») + 2019-C-33 (« dont le siège est situé ») : la blacklist du
    # tour 2 lisait [('transfert', 'BPCE Prévoyance', 'BPCE Assurances')] et oubliait BPCE Vie.
    texte = _fixture("legifrance_decisions_acpr_reelles.json")["JORFTEXT000046562366"].replace(" dénommée", "")
    combine = texte.replace("et à la société BPCE Vie (SIREN : 349 004 341), dont le siège social est situé",
                            "et à la société BPCE Vie (SIREN : 349 004 341), dont le siège est situé")
    assert combine != texte and d.lire(combine) is None and d.lire(texte) is None
    # « dont le siège est situé » seul est une forme réelle (2019-C-33), lue comme « siège social ».
    reelle = _fixture("legifrance_decisions_acpr_corpus.json")["JORFTEXT000039121448"]["texte"]
    assert "dont le siège est situé" in reelle
    assert d.lire(reelle) == d.Decision((("transfert", "PREVOIR-RISQUES DIVERS", "PREVOIR-VIE"),))


@pytest.mark.parametrize("corps", [
    # Troisième partie sans siège, « ainsi que », abréviation suivie d'une autre partie.
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}, à la société Gamma.",
    DEB + f"{SB}, à la société Beta (SIREN : 2), {SB}, et à la société Gamma (SIREN : 3).",
    AGREMENT.rstrip(".") + ", ainsi que la société Delta.",
    # Seconde opération sans « approuvé » ni « agréée », après un agrément ou un transfert.
    AGREMENT + " Le portefeuille de la société Delta est également transféré à la société Epsilon.",
    UN_TRANSFERT + " Le portefeuille de la société Delta est également transféré à la société Epsilon.",
    # Texte avant le premier article ; article vide ; numéro d'article dans une phrase.
    "Vu le code des assurances ; " + UN_TRANSFERT,
    UN_TRANSFERT + " Article 2",
    UN_TRANSFERT[:-1] + " visé à l'Article 3 ci-dessous.",
    # Date d'effet cachée dans une liste de branches (forme de 2023-C-43).
    f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations mentionnées à "
    "l'article R. 321-5-1 du code précité à compter du 1er janvier 2024 : 1 - Non-vie ; 2 - Vie.",
    # Effet ou caducité qui nomme une partie ; nom lu qui contient un lien.
    UN_TRANSFERT + " Article 2 La présente décision prend effet à compter du 1er janvier 2027 pour la société Delta.",
    UN_TRANSFERT + " Article 2 Est constatée la caducité de l'agrément accordé à la société Delta et à la société "
    f"Epsilon, {S}.",
    "Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha de la société Delta (SIREN : 1), {S}, à la société Beta (SIREN : 2), "
    f"{S}.",
])
def test_liste_blanche_refuse_ce_que_la_liste_noire_laissait_passer(corps):
    assert _lue(corps) is None


@pytest.mark.parametrize("corps", [
    # Chaque marque interdite, seule à pouvoir arrêter la lecture (sans « société », SIREN ni « , à »).
    DEB + f"{S}, à la société Beta (SIREN : 2), {S} et à Gamma.",  # « et à »
    DEB + f"{S}, à la société Beta (SIREN : 2), {S} et pour partie à la Gamma.",  # « à la »
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}, ainsi qu'à Gamma.",  # « ainsi qu »
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}, puis Gamma, dont le siège est situé à Nice (06000).",  # siège
    DEB + f"{S}, à la société Beta (SIREN : 2), {S} et le portefeuille de Gamma est transféré à Delta.",  # transfert
    f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations de la branche 9 "
    "et Gamma est agréée pour la branche 10.",  # agréée
    # Fin de phrase collée à la suite ; caducité seule, sans opération à écrire.
    DEB + f"{S}, à la société Beta (SIREN : 2), {S}.fr, la présente décision prend effet le 1er janvier 2027.",
    f"Article 1 Est constatée la caducité de l'agrément accordé à la mutuelle Alpha, {S}. Article 2 La présente "
    "décision sera publiée au Journal officiel de la République française.",
])
def test_chaque_garde_arrete_seule_la_lecture(corps):
    assert _lue(corps) is None


def test_abreviations_d_adresse_et_renvois_ne_coupent_pas_la_phrase():
    assert _lue(DEB + f"{S}, à la société Beta (SIREN : 2), {SB}.") == d.Decision(ALPHA_BETA)
    reelles = _fixture("legifrance_decisions_acpr_reelles.json")
    assert "ul. Władysława" in reelles["JORFTEXT000055112259"]  # adresse en Pologne
    assert d.lire(reelles["JORFTEXT000055112259"]) == d.Decision(
        (("transfert", "PREVOIR-VIE GROUPE PREVOIR", "SALTUS Towarzystwo Ubezpieczeń na Życie Spółka Akcyjna"),),
        date(2026, 12, 31))


# --- Gabarits ------------------------------------------------------------------------

@pytest.mark.parametrize("corps, operations", [
    (DEB + f"{S}, au profit de la société Beta (SIREN : 2), {S}.", ALPHA_BETA),
    (DEB + f"{S}, à la société Beta (SIREN : 2), dont le siège social est situé à la même adresse.", ALPHA_BETA),
    ("Article 1 Est approuvé le transfert total du portefeuille de bulletins d'adhésion à des règlements et de "
     "contrats, avec les droits et obligations qui s'y rattachent, de la mutuelle dénommée Alpha (REGISTRE : "
     f"FL-0002.304.360-5), {S}, à LA SOCIÉTÉ MUTUELLE BETA ET GAMMA (LEI : 5299008FXA9QQZ79GM59), {S}.",
     (("transfert", "Alpha", "LA SOCIÉTÉ MUTUELLE BETA ET GAMMA"),)),
    (f"Article 1er L'entreprise Beta (SIREN : 2), dont le siège social est à Lyon (69000), n° 3, rue de l'Exemple, "
     "est agréée pour pratiquer en France les opérations correspondant aux branches suivantes mentionnées à "
     "l'article R. 321-1 du code précité : - 1. Accidents ; - 2. Maladie ; - 20. Vie-Décès.",
     (("agrement", "", "Beta"),)),
    (f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations suivantes "
     "mentionnées à l'article R. 321-5-1 du code des assurances : - 1 : non vie ;", (("agrement", "", "Beta"),)),
    (f"Article 1 La Société de réassurance interne du groupe Exemple (SIREN : 2), {S}, est agréée pour pratiquer en "
     "France les opérations de retraite professionnelle supplémentaire.",
     (("agrement", "", "Société de réassurance interne du groupe Exemple"),)),
    # Caducités (non écrites dans la ligne) : avec ou sans siège, branches numérotées « 1. … (…). 2. … ».
    (UN_TRANSFERT + " Article 2 Est constatée la caducité de l'agrément accordé à la mutuelle Alpha (SIREN : 1) pour "
     "pratiquer les opérations relevant des branches suivantes : 1. Accidents (y compris les accidents de travail). "
     "2. Maladie.", ALPHA_BETA),
    (UN_TRANSFERT + f" Article 2 Est constatée la caducité totale des agréments accordés à la mutuelle dénommée Alpha, "
     f"{S} pour pratiquer les opérations relevant des branches suivantes : - 1 : Accident ; - 2 : Maladie.",
     ALPHA_BETA),
    # Publication, avec le délai d'observation des créanciers.
    (UN_TRANSFERT + " Article 2 En l'absence d'observations des créanciers dans le délai prévu au deuxième alinéa "
     "de l'article L. 324-1 du Code des assurances, la présente décision sera publiée au Journal officiel de la "
     "République française.", ALPHA_BETA),
    (UN_TRANSFERT + " Article 2 En l'absence d'observations des créanciers dans le délai prévu au deuxième alinéa "
     "de l'article 4-II de l'ordonnance n° 2017-484 du 6 avril 2017, la présente décision sera publiée au Journal "
     "officiel de la République française.", ALPHA_BETA),
])
def test_gabarits_reels_lus(corps, operations):
    assert _lue(corps) == d.Decision(operations)


@pytest.mark.parametrize("effet, jour", [
    ("La présente décision prendra effet à compter du 31 décembre 2026.", date(2026, 12, 31)),
    ("La présente décision entre en vigueur au 1er décembre 2025.", date(2025, 12, 1)),
    ("L'opération prendra effet au 31 décembre 2024.", date(2024, 12, 31)),
    ("La présente décision sera publiée au Journal officiel de la République française et entrera en vigueur le "
     "1er janvier 2027.", date(2027, 1, 1)),
    ("Le transfert d'une partie du portefeuille de contrats, avec les droits et obligations qui s'y rattachent, est "
     "approuvé à la date d'effet du 31 décembre 2026.", date(2026, 12, 31)),
])
def test_date_d_effet_ecrite_quand_la_phrase_ne_dit_que_la_date(effet, jour):
    assert _lue(UN_TRANSFERT + " Article 2 " + effet) == d.Decision(ALPHA_BETA, jour)


def test_phrase_d_effet_sans_date_ou_a_l_immatriculation():
    assert _lue(UN_TRANSFERT + " Article 2 La présente décision entre en vigueur dès sa notification.") == \
        d.Decision(ALPHA_BETA, effet=d.EFFET_A_LIRE)
    corpus = _fixture("legifrance_decisions_acpr_corpus.json")
    # 2025-C-63 et C-64 : « prendra effet à compter de l'immatriculation de la société au RCS ».
    for ident in ("JORFTEXT000054224203", "JORFTEXT000053051823"):
        assert "prendra effet à compter de l'immatriculation" in corpus[ident]["texte"]
        assert corpus[ident]["ligne"].endswith(". Date d'effet : à vérifier dans le texte.")
        assert d.resume(corpus[ident]["texte"].splitlines()[0], corpus[ident]["texte"]) == corpus[ident]["ligne"]
    # Deux dates d'effet différentes ; un rappel de date avec deux transferts : ligne fixe.
    assert _lue(UN_TRANSFERT + " Article 2 La présente décision prend effet le 1er janvier 2027. Le transfert prend "
                "effet le 1er avril 2027.") is None


# --- Décisions réelles -----------------------------------------------------------------

@pytest.mark.parametrize("ident, denommee", [
    ("JORFTEXT000046562366", "la société dénommée BPCE"),  # 2022-C-32 : un cédant, deux bénéficiaires
    ("JORFTEXT000044793659", "l'entreprise d'assurance dénommée PREVOYANCE"),  # 2021-C-37 : idem
    ("JORFTEXT000050855315", "la mutuelle dénommée Mutuelle des Services"),  # 2024-C-47 : deux transferts + agrément
])
def test_decisions_reelles_a_plusieurs_parties_jamais_lues_a_moitie(ident, denommee):
    texte = _fixture("legifrance_decisions_acpr_reelles.json")[ident]
    assert denommee in texte
    assert d.lire(texte) is None and d.lire(texte.replace(" dénommée", "")) is None


def test_corpus_reel_ligne_par_ligne():
    """86 décisions réelles (Légifrance, textes rendus par textes_jorf) : les 84 que le code lit, et deux
    lignes fixes connues (2023-C-49 : succursale immatriculée dans l'adresse ; 2025-C-61 : nom avec sigle
    entre parenthèses)."""
    corpus = _fixture("legifrance_decisions_acpr_corpus.json")
    assert len(corpus) == 86
    for ident, cas in corpus.items():
        assert d.resume(cas["texte"].splitlines()[0], cas["texte"]) == cas["ligne"], ident
    fixes = sorted(i for i, cas in corpus.items() if cas["ligne"].endswith(f": {d.A_LIRE_DANS_LE_TEXTE}."))
    assert fixes == ["JORFTEXT000048567772", "JORFTEXT000053094443"]
    assert corpus["JORFTEXT000052843637"]["ligne"] == (
        "Transfert de AXA France Vie vers AXA Health Insurance. Date d'effet : 1er décembre 2025.")
    assert corpus["JORFTEXT000050855334"]["ligne"] == (
        "Transfert de LA PROBITE vers HARMONIE MUTUELLE. Date d'effet : 31 décembre 2024.")


def test_ligne_fixe_sans_nom_ni_date():
    assert d.ligne_a_lire(TITRE) == ("Décision n° 2026-C-99 de l'ACPR (approbation du transfert) : opérations à lire "
                                     "dans le texte.")
    assert d.ligne_a_lire("Décision sans forme connue") == "Décision de l'ACPR : opérations à lire dans le texte."
    assert d.resume(TITRE, TITRE + "\n\n" + UN_TRANSFERT + " Article 2 Texte inconnu.") == d.ligne_a_lire(TITRE)


def test_retraite_n_est_pas_un_retrait():
    agrement = (f"Article 1 La société Exemple Retraite Supplémentaire (SIREN : 9), {S}, est agréée pour pratiquer "
                "les opérations de retraite professionnelle supplémentaire.")
    assert _lue(agrement) == d.Decision((("agrement", "", "Exemple Retraite Supplémentaire"),))
    assert _lue(UN_TRANSFERT + " Article 2 Est prononcé le retrait de l'agrément de la société Beta.") is None

# --- Phrases des relectures des tours 1 et 2 (déplacées de test_edition.py) --------------

@pytest.mark.parametrize("corps", [
    # Phrases du relecteur (revue du tour 1).
    f"Article 1 Est approuvé le transfert par voie de fusion-absorption des portefeuilles d'opérations, avec les "
    f"droits et obligations qui s'y rattachent, de la mutuelle Alpha (SIREN : 1), {S}, et de la mutuelle Beta "
    f"(SIREN : 2), {S}, à la mutuelle Gamma (SIREN : 3), {S}.",
    f"Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha (SIREN : 1), {S}, à la société Beta (SIREN : 2), {S}, ainsi que de la "
    f"société Delta (SIREN : 4), {S}, à la société Epsilon (SIREN : 5), {S}.",
    UN_TRANSFERT + " Article 2 Le transfert du portefeuille de contrats de la société Delta à la société Epsilon, "
    "avec les droits et obligations qui s'y rattachent, est approuvé à la date d'effet du 31 décembre 2026.",
    UN_TRANSFERT + f" Article 2 La société Beta (SIREN : 2), {S}, est également agréée pour pratiquer en France "
    "les opérations de la branche 9.",
    UN_TRANSFERT + " Article 2 Les sociétés Beta et Delta sont agréées pour pratiquer en France les opérations de "
    "la branche 9.",
    UN_TRANSFERT + " Article 2 L'agrément pour pratiquer les opérations de la branche 9 est accordé à la société "
    f"Delta (SIREN : 4), {S}.",
    # Bénéficiaire sans siège écrit : jamais avalé par l'adresse du cédant ni collé au nom lu.
    f"Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha (SIREN : 1), {S}, à la société Beta, et à la société Gamma "
    f"(SIREN : 3), {S}.",
    f"Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha (SIREN : 1), {S}, à Beta, à la société Gamma (SIREN : 3), {S}.",
    f"Article 1 Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations "
    f"qui s'y rattachent, de la société Alpha (SIREN : 1), {S}, à la société Beta et à la société Gamma "
    f"(SIREN : 3), {S}.",
    # Partie nommée hors de toute phrase lue ; retrait d'agrément.
    UN_TRANSFERT + f" Article 2 La présente décision est notifiée à la société Delta, {S}.",
    UN_TRANSFERT + " Article 2 Est prononcé le retrait de l'agrément de la société Beta pour la branche 10.",
    UN_TRANSFERT + " Article 2 Est prononcé le retrait de la société Beta de la liste des entreprises autorisées.",
    # Agrément dans la phrase du transfert ; deuxième partie dans la phrase d'un agrément.
    UN_TRANSFERT[:-1] + ", agréée pour pratiquer la branche 9.",
    f"Article 1 La société Beta (SIREN : 2), {S}, est agréée pour pratiquer en France les opérations de la "
    f"branche 9, de même que la société Delta (SIREN : 4), {S}.",
    # Agrément écrit dans une phrase de caducité : jamais ignoré à côté d'un transfert lu.
    UN_TRANSFERT + f" Article 2 La société Delta (SIREN : 4), {S}, est agréée pour pratiquer la branche 9 malgré la "
    "caducité constatée de son agrément pour la branche 10.",
])
def test_phrases_des_tours_precedents_toujours_illisibles(corps):
    assert _lue(corps) is None


def test_decisions_reelles_lues():
    reelles = _fixture("legifrance_decisions_acpr_reelles.json")
    assert d.lire(reelles["JORFTEXT000050855334"]) == d.Decision(
        (("transfert", "LA PROBITE", "HARMONIE MUTUELLE"),), date(2024, 12, 31))  # « L'opération prendra effet au »
    # Rappel de la date sans aucun nom (avec ou sans virgule avant « avec ») ; « au profit de ».
    assert d.lire(reelles["JORFTEXT000055003271"]) == d.Decision(
        (("transfert", "MUTUELLE DES TRANSPORTS EN COMMUN DE L'AGGLOMERATION TROYENNE", "HARMONIE MUTUELLE"),),
        date(2026, 12, 31))


# --- Contrôles du relecteur sur le corpus réel (conditions.py, audit3.py, tour 3) ---------

def test_corpus_aucune_date_ecrite_si_la_phrase_d_effet_pose_une_condition():
    for ident, cas in _fixture("legifrance_decisions_acpr_corpus.json").items():
        for article in d.articles(cas["texte"]) or []:
            bas = article.casefold()
            if ("effet" in bas or "vigueur" in bas) and d.RE_CONDITION.search(article):
                assert cas["ligne"].endswith(f": {d.A_LIRE_DANS_LE_TEXTE}.") or cas["ligne"].endswith(
                    f"Date d'effet : {d.EFFET_A_VERIFIER}."), ident


def test_corpus_chaque_siege_des_phrases_d_operation_appartient_a_une_partie_ecrite():
    """Sur le texte brut, sans les gabarits : dans les articles d'approbation ou d'agrément (hors caducité et
    rappel de date), autant de sièges que de parties écrites dans la ligne, jamais plus d'immatriculations."""
    for ident, cas in _fixture("legifrance_decisions_acpr_corpus.json").items():
        lue = d.lire(cas["texte"])
        if lue is None:
            continue
        sieges = immatriculations = 0
        for article in d.articles(cas["texte"]):
            bas = article.casefold()
            if ("approuv" in bas or "agré" in bas) and "caducit" not in bas and "date d'effet du" not in bas:
                sieges += len(re.findall(r"\bsièges?\b", bas))
                immatriculations += len(re.findall(r"\((?:siren|lei|registre)\b", bas))
        parties = sum(2 if nature == "transfert" else 1 for nature, _, _ in lue.operations)
        assert sieges == parties and immatriculations <= sieges, ident


# --- Relecture 10b, tour 4 ---------------------------------------------------------------

PUB = "La présente décision sera publiée au Journal officiel de la République française."
SA = "dont le siège social est situé à Paris (75009), 1, rue A"


def _transfert(cedant: str, beneficiaire: str) -> str:
    return ("Est approuvé le transfert d'une partie du portefeuille de contrats, avec les droits et obligations qui "
            f"s'y rattachent, de la société {cedant} (SIREN : 1), {SA}, à la société {beneficiaire} (SIREN : 2), {SA}.")


AG_ZETA = (f"La société Zeta (SIREN : 3), {SA}, est agréée pour pratiquer en France les opérations relevant des "
           "branches suivantes : 1 - Accidents.")


def _ligne(corps: str) -> str:
    return d.resume(TITRE, TITRE + "\n\n" + corps)


@pytest.mark.parametrize("corps, ligne", [
    # 2023-C-50 (JORFTEXT000048622078), noms réduits : agrément à l'article 1, transfert à l'article 2, et la
    # seule date du texte est celle du transfert (et de la caducité du cédant).
    (f"Article 1 La société MNCAP SA (SIREN : 922 807 615), {SA}, est agréée pour pratiquer en France les opérations "
     "correspondant aux branches suivantes mentionnées à l'article R. 321-1 du code précité : - 15 - Caution ; "
     "- 17 - Protection juridique. "
     "Article 2 Est approuvé le transfert de la totalité du portefeuille d'opérations, avec les droits et "
     f"obligations qui s'y rattachent, de la mutuelle MNCAP-AC (SIREN : 442 839 452), {SA}, à la société MNCAP SA "
     "(SIREN : 922 807 615), dont le siège social est situé à la même adresse. Le transfert de portefeuille prendra "
     "effet le 31 décembre 2023. "
     "Article 3 Est constatée la caducité totale des agréments accordés à la mutuelle MNCAP-AC (SIREN : 442 839 "
     f"452), {SA}, pour pratiquer les opérations relevant des branches suivantes : - 15 - Caution. La caducité "
     f"prendra effet le 31 décembre 2023. Article 4 {PUB}",
     "Agrément de MNCAP SA ; transfert de MNCAP-AC vers MNCAP SA. Date d'effet : à vérifier dans le texte."),
    # Deux transferts et « Le transfert prendra effet le … » : la date n'appartient à aucun des deux sûrement.
    (f"Article 1 {_transfert('Alpha', 'Beta')} Article 2 {_transfert('Gamma', 'Delta')} Article 3 Le transfert "
     f"prendra effet le 31 décembre 2026. Article 4 {PUB}",
     "Transfert de Alpha vers Beta ; transfert de Gamma vers Delta. Date d'effet : à vérifier dans le texte."),
    (f"Article 1 {_transfert('Alpha', 'Beta')} Le transfert prendra effet le 31 décembre 2026. "
     f"Article 2 {_transfert('Gamma', 'Delta')} Article 3 {PUB}",
     "Transfert de Alpha vers Beta ; transfert de Gamma vers Delta. Date d'effet : à vérifier dans le texte."),
    (f"Article 1 {AG_ZETA} Article 2 {_transfert('Alpha', 'Zeta')} L'opération prendra effet le 31 décembre 2026. "
     f"Article 3 {PUB}",
     "Agrément de Zeta ; transfert de Alpha vers Zeta. Date d'effet : à vérifier dans le texte."),
    # Rappel de la date du transfert à côté d'un agrément : même règle.
    (f"Article 1 {AG_ZETA} Article 2 {_transfert('Alpha', 'Zeta')} Article 3 Le transfert d'une partie du "
     "portefeuille de contrats, avec les droits et obligations qui s'y rattachent, est approuvé à la date d'effet "
     f"du 31 décembre 2026. Article 4 {PUB}",
     "Agrément de Zeta ; transfert de Alpha vers Zeta. Date d'effet : à vérifier dans le texte."),
    # Plusieurs opérations : seule une phrase dont le sujet est la décision date la ligne.
    (f"Article 1 {_transfert('Alpha', 'Beta')} Article 2 {_transfert('Gamma', 'Delta')} Article 3 La présente "
     f"décision prend effet le 31 décembre 2026. Article 4 {PUB}",
     "Transfert de Alpha vers Beta ; transfert de Gamma vers Delta. Date d'effet : 31 décembre 2026."),
    (f"Article 1 {AG_ZETA} Article 2 {_transfert('Alpha', 'Zeta')} Article 3 Cette décision prend effet le "
     f"31 décembre 2026. Le transfert prendra effet le 31 décembre 2026. Article 4 {PUB}",
     "Agrément de Zeta ; transfert de Alpha vers Zeta. Date d'effet : 31 décembre 2026."),
])
def test_plusieurs_operations_la_date_ne_vient_que_d_une_phrase_sur_la_decision(corps, ligne):
    assert _ligne(corps) == ligne


@pytest.mark.parametrize("corps, ligne", [
    # Une seule opération : « Le transfert » et « L'opération » la désignent, la date est gardée.
    (f"Article 1 {_transfert('Alpha', 'Beta')} Le transfert prendra effet le 31 décembre 2026. Article 2 {PUB}",
     "Transfert de Alpha vers Beta. Date d'effet : 31 décembre 2026."),
    (f"Article 1 {AG_ZETA} L'opération prendra effet le 31 décembre 2026. Article 2 {PUB}",
     "Agrément de Zeta. Date d'effet : 31 décembre 2026."),
    # Un agrément seul et « Le transfert prendra effet » : le sujet ne désigne pas l'opération lue.
    (f"Article 1 {AG_ZETA} Le transfert prendra effet le 31 décembre 2026. Article 2 {PUB}",
     "Agrément de Zeta. Date d'effet : à vérifier dans le texte."),
    # La date de la caducité de l'agrément du cédant n'est pas celle du transfert.
    (f"Article 1 {_transfert('Alpha', 'Beta')} Article 2 Est constatée la caducité de l'agrément accordé à la "
     f"société Alpha (SIREN : 1), {SA}. La caducité prendra effet le 31 décembre 2026. Article 3 {PUB}",
     "Transfert de Alpha vers Beta. Date d'effet : à vérifier dans le texte."),
])
def test_une_seule_operation_le_sujet_doit_la_designer(corps, ligne):
    assert _ligne(corps) == ligne


def test_decision_reelle_a_deux_operations_datee_par_la_presente_decision():
    cas = _fixture("legifrance_decisions_acpr_corpus.json")["JORFTEXT000046618294"]  # 2022-C-56, AGEAS
    assert "La présente décision prend effet le 25 novembre 2022." in cas["texte"]
    assert d.resume(cas["texte"].splitlines()[0], cas["texte"]) == (
        "Agrément de AGEAS RETRAITE ; transfert de AGEAS FRANCE vers AGEAS RETRAITE. Date d'effet : 25 novembre 2022.")


def test_caducite_acceptee_seulement_pour_un_cedant_de_la_decision():
    cedant = (f"Article 1 {_transfert('Alpha', 'Beta')} Article 2 Est constatée la caducité de l'agrément accordé à "
              f"la société ALPHA (SIREN : 1), {SA}. Article 3 {PUB}")
    assert _ligne(cedant) == "Transfert de Alpha vers Beta."
    for tiers in ("Omega", "Beta"):  # un tiers, ou le bénéficiaire : ligne fixe
        assert _lue(cedant.replace("société ALPHA", f"société {tiers}")) is None
    assert _lue(f"Article 1 {AG_ZETA} Article 2 Est constatée la caducité de l'agrément accordé à la société Omega "
                f"(SIREN : 9), {SA}, pour pratiquer les opérations relevant de la branche 15 - Caution. "
                f"Article 3 {PUB}") is None


@pytest.mark.parametrize("ajout_cedant, ajout_beneficiaire", [
    (", et de l'entreprise Delta", ""),      # sonde du relecteur : deuxième cédant sans siège ni SIREN
    ("", ", puis à l'union Gamma"),          # sonde du relecteur : deuxième bénéficiaire sans marque
    (" et de l'entreprise Delta", ""),       # chaque marque seule
    ("", ", puis Gamma"),
    ("", " et l'union Gamma"),
    ("", ", avec sa succursale Gamma"),
    ("", ", dénommée Gamma par ailleurs"),
])
def test_marques_de_partie_ajoutees_au_tour_4(ajout_cedant, ajout_beneficiaire):
    corps = ("Article 1 Est approuvé le transfert du portefeuille de contrats, avec les droits et obligations qui s'y "
             f"rattachent, de la société Alpha (SIREN : 1), {SA}{ajout_cedant}, à la société Beta (SIREN : 2), dont "
             f"le siège social est situé à Lyon (69000), 2, rue B{ajout_beneficiaire}. Article 2 {PUB}")
    assert _lue(corps.replace(ajout_cedant or ajout_beneficiaire, "", 1)) == d.Decision(ALPHA_BETA)
    assert _lue(corps) is None
