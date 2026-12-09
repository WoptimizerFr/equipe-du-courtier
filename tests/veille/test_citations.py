"""Citation de l'article qui porte une date (relecture 10b, tour 4) : le code cite, il ne paraphrase pas."""

from datetime import date

import pytest

from outils.veille import citations, rediger, trier
from outils.veille.citations import Citation
from outils.veille.modele import Element, date_fr

URL_JO = "https://www.legifrance.gouv.fr/jorf/id/"
LUNDI = date(2026, 11, 23)
TITRE = "Décret n° 2026-1100 du 17 novembre 2026 relatif à l'information des emprunteurs"
ARTICLE_1 = "Article 1\nLes établissements de crédit transmettent un rapport annuel à l'Autorité."
BASE = {"pour_les_intermediaires": True, "publics_vises": "", "raison": "r", "ce_qui_sort": "Décret",
        "ce_que_ca_change": "Les règles changent pour les banques.", "statut_a_faire": "incertain",
        "passage_a_faire": "", "a_faire": "", "echeance": None, "nature_date": None, "passage_echeance": ""}
LIBELLES = {"date_limite": "Échéance", "debut_regle_lecteur": "À partir du",
            "date_d_effet_ou_vigueur": "Entrée en vigueur"}


def _texte(*articles: str) -> str:
    return "\n\n".join([TITRE, "Notice :\nPublics concernés : établissements de crédit.", ARTICLE_1, *articles])


def _point(texte: str, tronque: bool = False, **champs) -> trier.Point:
    element = Element("Légifrance : Journal officiel", date(2026, 11, 19), "Décret n° 2026-1100",
                      f"{URL_JO}JORFTEXT000000000001", "")
    return trier._point(element, dict(BASE, **champs), trier.TexteFourni(texte, integral=True, tronque=tronque), "q")


def _bloc_date(point: trier.Point) -> str:
    edition = rediger.rediger_edition([point], LUNDI)
    [ligne] = [l for l in edition.splitlines() if l.startswith(("**Échéance", "**À partir du", "**Entrée en vigueur"))]
    return ligne


# Formules réelles de condition, de portée ou de limite (sondes du relecteur, point3.py) : la phrase du texte,
# le passage que le modèle en recopie, la date qu'il propose.
FORMULES = [
    ("Le présent décret entre en vigueur à une date fixée par arrêté du ministre chargé de l'économie, et au plus "
     "tard le 1er juillet 2027.", "entre en vigueur à une date fixée par arrêté du ministre chargé de l'économie, et au "
     "plus tard le 1er juillet 2027", "2027-07-01"),
    ("Le présent décret entre en vigueur le 1er juillet 2027 ou, si elle est postérieure, à la date d'entrée en "
     "vigueur de la loi mentionnée à l'article 1er.", "entre en vigueur le 1er juillet 2027", "2027-07-01"),
    ("Le présent décret entre en vigueur le 1er janvier 2027, si la loi de finances est promulguée avant cette date.",
     "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent décret entre en vigueur le 1er janvier 2027, à moins que l'arrêté prévu à l'article 2 ne soit pas "
     "publié.", "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent arrêté entre en vigueur le 1er janvier 2027, à l'exception de l'article 3.",
     "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent arrêté entre en vigueur le 1er janvier 2027 ; toutefois, les dispositions de l'article 3 n'entrent "
     "en vigueur qu'après la publication du décret mentionné à l'article 2.",
     "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent arrêté entre en vigueur le 1er janvier 2027. Toutefois, son article 3 n'entre en vigueur qu'après "
     "la publication du décret mentionné à l'article 2.", "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent arrêté entre en vigueur le 1er décembre 2026 en métropole et dans les collectivités d'outre-mer "
     "régies par l'article 73 de la Constitution.\nIl entre en vigueur six mois après sa publication à "
     "Saint-Barthélemy.", "entre en vigueur le 1er décembre 2026", "2026-12-01"),
    ("Le présent décret entre en vigueur le 1er janvier 2027, sous réserve des dispositions de l'article 4.",
     "entre en vigueur le 1er janvier 2027", "2027-01-01"),
    ("Le présent décret entre en vigueur le 1er juillet 2027.", "entre en vigueur le 1er juillet 2027", "2027-07-01"),
]


@pytest.mark.parametrize("nature", list(LIBELLES))
@pytest.mark.parametrize("phrase, passage, echeance", FORMULES)
def test_la_date_n_est_jamais_imprimee_hors_de_la_citation_de_l_article(phrase, passage, echeance, nature):
    point = _point(_texte(f"Article 2\n{phrase}"), echeance=echeance, nature_date=nature, passage_echeance=passage)
    entier = " ".join(phrase.split())
    assert point.citation == Citation("2", entier)
    # Tour 5 : l'article cité parle d'entrée en vigueur, l'étiquette ne suit plus la nature du modèle.
    assert _bloc_date(point) == f"**Entrée en vigueur** (article 2) : « {entier} »"
    # Aucune phrase du code ne porte la date : hors de la citation, l'édition ne l'écrit nulle part.
    edition = rediger.rediger_edition([point], LUNDI)
    jour = date_fr(date.fromisoformat(echeance))
    assert jour in entier and jour not in edition.replace(entier, "")
    assert "Prend effet" not in edition and "Date d'effet" not in edition
    assert point.ce_que_ca_change == BASE["ce_que_ca_change"]


# JORFTEXT000055160117 (arrêté du 13 novembre 2026, épargne réglementée), réduit aux passages utiles : la date
# est dans l'article 1, avec sa limite territoriale et la phrase « six mois après » pour l'outre-mer.
ARRETE_REEL = "\n\n".join([
    "Arrêté du 13 novembre 2026 modifiant l'arrêté du 2 juin 2026 relatif au contrôle de la détention de produits "
    "d'épargne réglementée de même catégorie",
    "Notice :\nPublics concernés : établissements de crédit.\nEntrée en vigueur : le texte entre en vigueur au "
    "lendemain de sa publication.",
    "Article 1\nL'article 12 de l'arrêté du 2 juin 2026 relatif au contrôle de la détention de produits d'épargne "
    "réglementée de même catégorie est remplacé par les dispositions suivantes :\n"
    "« Art. 12. - I. - L'entrée en vigueur prévue à l'article 7 du décret n° 2021-277 du 12 mars 2021 relatif au "
    "contrôle de la détention des produits d'épargne réglementée est fixée au 1er décembre 2026.\n"
    "« II. - Le présent arrêté entre en vigueur le 1er décembre 2026 en métropole et dans les collectivités "
    "d'outre-mer régies par l'article 73 de la Constitution. Toutefois, en métropole et dans les collectivités "
    "d'outre-mer régies par l'article 73 de la Constitution, les établissements de crédit tenus aux obligations "
    "prévues aux articles 1er à 10 du présent arrêté s'y conforment au plus tard le 1er juillet 2027.\n"
    "« III. - Le présent arrêté entre en vigueur six mois après sa publication à Saint-Barthélemy, Saint-Martin, "
    "Saint-Pierre-et-Miquelon, en Nouvelle-Calédonie, en Polynésie française et dans les îles Wallis et Futuna. »",
    "Article 2\nLe présent arrêté sera publié au Journal officiel de la République française.",
])


@pytest.mark.parametrize("passage", [
    "entre en vigueur le 1er décembre 2026",
    "Le présent arrêté entre en vigueur le 1er décembre 2026 en métropole",
    "est fixée au 1er décembre 2026",
])
def test_texte_reel_de_novembre_2026_renvoi_a_l_article_sans_date(passage):
    point = _point(ARRETE_REEL, echeance="2026-12-01", nature_date="date_d_effet_ou_vigueur",
                   passage_echeance=passage, ce_que_ca_change="Le contrôle change pour les banques.")
    edition = rediger.rediger_edition([point], LUNDI)
    if "vigueur" in passage:
        assert point.citation == Citation("1", None)  # article de plus de 600 caractères
        assert _bloc_date(point) == "**Entrée en vigueur** : à lire dans le texte, article 1."
    else:  # le passage ne parle ni d'effet ni de vigueur : pas même le numéro
        assert _bloc_date(point) == "**Entrée en vigueur** : à lire dans le texte."
    assert "1er décembre 2026" not in edition and "Prend effet" not in edition


def test_article_court_cite_en_entier_article_long_renvoye():
    court = "Les intermédiaires remettent la fiche avant le 31 mars 2027, sauf pour les contrats en cours."
    assert len(court) <= citations.LONGUEUR_MAX
    champs = dict(echeance="2027-03-31", nature_date="date_limite", passage_echeance="avant le 31 mars 2027")
    assert _bloc_date(_point(_texte(f"Article 2\n{court}"), **champs)) == f"**Échéance** (article 2) : « {court} »"
    limite = court + " " + "x" * (citations.LONGUEUR_MAX - len(court) - 1)
    assert len(limite) == citations.LONGUEUR_MAX
    assert _point(_texte(f"Article 2\n{limite}"), **champs).citation == Citation("2", limite)
    long = _point(_texte(f"Article 2\n{limite}x"), **champs)
    assert long.citation == Citation("2", None) and long.echeance == date(2027, 3, 31)
    assert _bloc_date(long) == "**Échéance** : à lire dans le texte, article 2."
    assert "31 mars 2027" not in rediger.rediger_edition([long], LUNDI)


@pytest.mark.parametrize("texte", [
    # Passage dans la notice seulement, dans deux articles, sous un intitulé inconnu ou suivi de texte, numéro
    # d'article en double.
    "\n\n".join([TITRE, "Notice :\nLa fiche est remise avant le 31 mars 2027.", ARTICLE_1]),
    _texte("Article 2\nLa fiche est remise avant le 31 mars 2027.", "Article 3\nRemise avant le 31 mars 2027."),
    _texte("Annexe\nLa fiche est remise avant le 31 mars 2027."),
    _texte("Article 2 La fiche est remise avant le 31 mars 2027."),
    _texte("Article 2 du décret du 3 mars 2026 est remplacé par :\nLa fiche est remise avant le 31 mars 2027."),
    _texte("Article 2\nLa fiche est remise avant le 31 mars 2027.", "Annexe", "Article 2\nAutre règle."),
])
def test_article_non_retrouve_renvoi_sans_numero(texte):
    point = _point(texte, echeance="2027-03-31", nature_date="debut_regle_lecteur",
                   passage_echeance="avant le 31 mars 2027")
    assert point.citation == Citation() and point.etat_date == "debut_regle_lecteur"
    assert _bloc_date(point) == "**À partir du** : à lire dans le texte."
    assert "31 mars 2027" not in rediger.rediger_edition([point], LUNDI)


def test_passage_introuvable_ou_date_absente_du_passage():
    texte = _texte("Article 2\nLa fiche est remise avant le 31 mars 2027.")
    for champs in (dict(echeance="2027-03-31", passage_echeance="au plus tard le 31 mars 2027"),  # pas dans le texte
                   dict(echeance="2027-04-30", passage_echeance="avant le 31 mars 2027")):  # autre date
        refuse = _point(texte, nature_date="date_limite", **champs)
        assert refuse.citation is None and refuse.echeance is None
        assert _bloc_date(refuse) == "**Échéance.** À vérifier dans le texte"
        effet = _point(texte, nature_date="date_d_effet_ou_vigueur", **champs)
        assert effet.citation == Citation() and effet.ce_que_ca_change == BASE["ce_que_ca_change"]
        assert _bloc_date(effet) == "**Entrée en vigueur** : à lire dans le texte."
        assert "2027" not in rediger.rediger_edition([refuse, effet], LUNDI).replace("2027-", "")


def test_dernier_article_d_un_texte_tronque_jamais_cite():
    coupe = _texte("Article 2\nLa fiche est remise avant le 31 mars 2027, sauf") + "\n\n[Texte tronqué : la suite…]"
    point = _point(coupe, tronque=True, echeance="2027-03-31", nature_date="date_limite",
                   passage_echeance="avant le 31 mars 2027")
    assert point.citation == Citation("2", None)
    assert _bloc_date(point) == "**Échéance** : à lire dans le texte, article 2."
    entier = _texte("Article 2\nLa fiche est remise avant le 31 mars 2027.", "Article 3\nSuite coupée") + "\n\n[…]"
    assert citations.article_du_passage(entier, "avant le 31 mars 2027", tronque=True) == Citation(
        "2", "La fiche est remise avant le 31 mars 2027.")


def test_citation_exacte_intitules_et_markdown():
    texte = _texte("Art. 2 bis\nLes seuils du tableau *A* s'appliquent\nà compter du 1er mars 2027 ;\n« toutefois »…")
    cite = citations.article_du_passage(texte, "S'APPLIQUENT À COMPTER du 1er mars 2027")
    assert cite == Citation("2 bis", "Les seuils du tableau *A* s'appliquent à compter du 1er mars 2027 ; "
                                     "« toutefois »…")
    point = _point(texte, echeance="2027-03-01", nature_date="debut_regle_lecteur",
                   passage_echeance="à compter du 1er mars 2027")
    assert _bloc_date(point) == ("**À partir du** (article 2 bis) : « Les seuils du tableau \\*A\\* s'appliquent à "
                                 "compter du 1er mars 2027 ; « toutefois »… »")
    seul = "\n\n".join([TITRE, "Article 1\nLa fiche est remise avant le 31 mars 2027."])
    assert citations.article_du_passage(seul, "avant le 31 mars 2027").article == "1"
    assert citations.article_du_passage(seul, "") == citations.article_du_passage(seul, " ") == Citation()
    assert "cite lui-même l'article" in trier.CONSIGNE_REDACTION and "pas dans la notice" in trier.CONSIGNE_REDACTION


# --- Relecture 10b, tour 5 ---------------------------------------------------------------

def _element(titre: str = "Décret n° 2026-1100 du 17 novembre 2026") -> Element:
    return Element("Légifrance : Journal officiel", date(2026, 11, 19), titre, f"{URL_JO}JORFTEXT000000000001", "")


def _point_de(element: Element, texte: str, tronque: bool = False, **champs) -> trier.Point:
    return trier._point(element, dict(BASE, **champs), trier.TexteFourni(texte, integral=True, tronque=tronque), "q")


def test_r1_preuve_du_relecteur_aucune_date_du_modele_hors_citation():
    # point4.py : le texte dit « à une date fixée par arrêté…, et au plus tard le 1er juillet 2027 » et le modèle
    # écrit « entre en vigueur le 1er juillet 2027 » : la date du modèle n'atteint plus l'édition.
    article = ("Le présent décret entre en vigueur à une date fixée par arrêté du ministre chargé de l'économie, et "
               "au plus tard le 1er juillet 2027.")
    point = _point(_texte(f"Article 2\n{article}"), ce_que_ca_change="Le décret entre en vigueur le 1er juillet 2027.",
                   ce_qui_sort="Décret applicable au 1er juillet 2027", echeance="2027-07-01",
                   nature_date="debut_regle_lecteur", passage_echeance="et au plus tard le 1er juillet 2027")
    assert point.ce_que_ca_change == "Le décret entre en vigueur le à la date citée ci-dessous."
    assert point.ce_qui_sort == "Décret applicable au à la date citée ci-dessous"
    assert point.dates_retirees == ("1er juillet 2027", "1er juillet 2027")
    edition = rediger.rediger_edition([point], LUNDI)
    assert [l for l in edition.splitlines() if "2027" in l] == [f"**Entrée en vigueur** (article 2) : « {article} »"]
    notes = rediger.notes_relecture([], [], [point])
    assert "## Dates retirées du texte rédigé" in notes and "non retrouvées" not in notes
    assert notes.rstrip().endswith(": 1er juillet 2027, 1er juillet 2027.")


def test_r1_date_du_titre_gardee_et_point_sans_bloc_de_date():
    element = _element("Décret n° 2026-1100 du 17 novembre 2026 relatif à l'information des emprunteurs")
    texte = "\n\n".join([element.titre, ARTICLE_1, "Article 2\nLa fiche est remise avant le 31 mars 2027."])
    # Sans bloc de date cité : « (date : voir le texte) ». La date du titre (signature de l'acte) reste.
    point = _point_de(element, texte, statut_a_faire="le_texte_impose",
                      passage_a_faire="La fiche est remise avant le 31 mars 2027",
                      a_faire="Remets la fiche avant le 31 mars 2027.",
                      ce_qui_sort="Décret du 17 novembre 2026, publié le 19 novembre 2026",
                      ce_que_ca_change="La fiche change dès le 17 novembre, et en mars 2027 pour tous.")
    assert point.ce_qui_sort == "Décret du 17 novembre 2026, publié le (date : voir le texte)"
    assert point.ce_que_ca_change == "La fiche change dès le (date : voir le texte), et en (date : voir le texte) pour tous."
    assert point.a_faire == "Remets la fiche avant le (date : voir le texte)."
    assert point.dates_retirees == ("19 novembre 2026", "17 novembre", "mars 2027", "31 mars 2027")
    assert point.citation is None and point.etat_date == "aucune"
    edition = rediger.rediger_edition([point], LUNDI)
    assert "31 mars 2027" not in edition and "17 novembre 2026" in edition
    # ACPR (titre seul) : même règle.
    acpr = Element("ACPR : publications", date(2026, 11, 18), "Recommandation 2026-R-01 du 3 novembre 2026",
                   "https://acpr.banque-france.fr/fr/x", "")
    p = trier._point(acpr, dict(BASE, ce_que_ca_change="Recommandation du 3 novembre 2026, applicable le 1er/01/2027 "
                                                      "ou le 01/01/2027."),
                     trier.TexteFourni(acpr.titre, integral=False), "q")
    assert p.ce_que_ca_change == ("Recommandation du 3 novembre 2026, applicable le 1er/01/2027 ou le "
                                  "(date : voir le texte).")
    for interdit in ("aucune date", "sauf celle qui figure dans le titre", "(date : voir le texte)"):
        assert interdit in trier.CONSIGNE_REDACTION


# JORFTEXT000055064545 (avis des seuils de l'usure, novembre 2026), réduit : pas d'article numéroté, un intitulé
# de tableau en capitales qui porte la date.
TITRE_USURE = ("Avis relatif aux nouvelles catégories du seuil de l'usure issues de l'arrêté du 7 août 2026 modifiant "
               "l'arrêté du 24 août 2006 fixant les catégories de prêts servant de base à l'application de l'article "
               "L. 314-6 du code de la consommation")
INTITULE_USURE = ("TAUX EFFECTIFS MOYENS PRATIQUES PAR LES ÉTABLISSEMENTS DE CRÉDIT AU COURS DU TROISIÈME TRIMESTRE DE "
                  "L'ANNÉE 2026 POUR LES DIVERSES CATÉGORIES DE CRÉDITS ET SEUILS DE L'USURE CORRESPONDANTS "
                  "APPLICABLES À COMPTER DU 20 NOVEMBRE 2026")
TABLEAU_USURE = ("Catégories | Taux effectif pratiqué par les établissements de crédit et les sociétés de financement "
                 "au cours des trois mois précédant le 1er octobre 2026 | Seuil de l'usure applicable à compter du "
                 "20 novembre 2026\nPrêts d'un montant inférieur ou égal à 3 000 euros (1) | 17,7 % | 23,6 %")


def _usure(corps: str, **champs) -> trier.Point:
    return _point_de(_element(TITRE_USURE), TITRE_USURE + "\n\n" + corps,
                     ce_que_ca_change="Les seuils changent à compter du 20 novembre 2026.", **champs)


@pytest.mark.parametrize("champs", [
    dict(echeance="2026-11-20", nature_date="debut_regle_lecteur",
         passage_echeance="Seuil de l'usure applicable à compter du 20 novembre 2026"),
    dict(echeance="2026-11-20", nature_date="date_limite", passage_echeance="à compter du 20 novembre 2026"),
    dict(),  # le modèle ne propose aucune date : le bloc vient du code
])
def test_avis_de_l_usure_le_bloc_cite_la_ligne_d_intitule_du_tableau(champs):
    point = _usure(f"{INTITULE_USURE}\n{TABLEAU_USURE}", **champs)
    assert point.citation == Citation(None, INTITULE_USURE) and point.echeance == date(2026, 11, 20)
    assert _bloc_date(point) == f"**À partir du** : « {INTITULE_USURE} »"
    assert point.ce_que_ca_change == "Les seuils changent à compter du à la date citée ci-dessous."
    edition = rediger.rediger_edition([point], LUNDI)
    assert "20 novembre 2026" not in edition and edition.count("20 NOVEMBRE 2026") == 1


@pytest.mark.parametrize("corps", [
    TABLEAU_USURE,                                                              # ligne absente
    f"{INTITULE_USURE} (1)\n{TABLEAU_USURE}",                                   # ligne non conforme : suite
    f"{INTITULE_USURE.replace(' 20 NOVEMBRE 2026', '')}\n{TABLEAU_USURE}",      # sans date
    f"{INTITULE_USURE.removesuffix(' 2026')}\n{TABLEAU_USURE}",                 # sans année
    f"{INTITULE_USURE.replace('CORRESPONDANTS ', '')}\n{TABLEAU_USURE}",        # autre gabarit
    f"{INTITULE_USURE}\n{TABLEAU_USURE}\n{INTITULE_USURE.replace('20 NOV', '21 NOV')}",  # deux lignes différentes
])
def test_avis_de_l_usure_ligne_absente_ou_non_conforme_renvoi(corps):
    point = _usure(corps, echeance="2026-11-20", nature_date="debut_regle_lecteur",
                   passage_echeance="à compter du 20 novembre 2026")
    assert point.citation == Citation() and point.echeance is None
    assert _bloc_date(point) == "**À partir du** : à lire dans le texte."
    assert point.ce_que_ca_change == "Les seuils changent à compter du (date : voir le texte)."
    assert "20 novembre 2026" not in rediger.rediger_edition([point], LUNDI)


def test_famille_de_l_usure_reconnue_sur_l_intitule_de_l_avis():
    corps = f"{INTITULE_USURE}\n{TABLEAU_USURE}"
    for titre in ("Avis relatif à l'application des articles L. 314-6 du code de la consommation et L. 313-5-1 du "
                  "code monétaire et financier concernant l'usure", TITRE_USURE):
        assert _point_de(_element(titre), f"{titre}\n\n{corps}").citation == Citation(None, INTITULE_USURE)
    for titre in ("Arrêté du 7 août 2026 fixant les catégories de prêts relatifs à l'usure",
                  "Avis à garder sur le seuil de l'usure", "Avis relatif à l'usufruit des contrats"):
        assert _point_de(_element(titre), f"{titre}\n\n{corps}").citation is None
    # Avis dont seul le titre a été lu : rien n'est affirmé sur sa date.
    titre_seul = trier._point(_element(TITRE_USURE), dict(BASE), trier.TexteFourni(TITRE_USURE, integral=False), "q")
    assert titre_seul.citation is None and titre_seul.etat_date == "a_verifier"
    # Deux fois la même ligne (deux tableaux) : citée une fois ; mois sans accent, « 1ER ».
    assert citations.intitule_usure(f"{INTITULE_USURE}\n{TABLEAU_USURE}\n{INTITULE_USURE}") == Citation(None, INTITULE_USURE)
    ligne = "SEUILS DE L’USURE CORRESPONDANTS APPLICABLES À COMPTER DU 1ER FEVRIER 2027"
    assert citations.intitule_usure(ligne + "\nx") == Citation(None, ligne)


def test_texte_sans_article_corps_entier_cite_ou_renvoi():
    titre = "Arrêté du 23 octobre 2026 portant nomination à la commission d'immatriculation"
    corps = ("Par arrêté du ministre de l'économie en date du 23 octobre 2026, sont nommés, à compter du "
             "17 novembre 2026, membres de la commission :\n1° M. Exemple, membre titulaire ;\n2° Mme Exemple.")
    entier = " ".join(corps.split())
    champs = dict(echeance="2026-11-17", nature_date="debut_regle_lecteur",
                  passage_echeance="à compter du 17 novembre 2026")
    element = _element(titre)
    point = _point_de(element, "\n\n".join([titre, "Notice :\nPublics concernés : tous.", corps]), **champs)
    assert point.citation == Citation(None, entier)
    assert _bloc_date(point) == f"**À partir du** : « {entier} »"
    long = corps + "\n" + "x" * (citations.LONGUEUR_MAX - len(entier))
    for texte, tronque in [("\n\n".join([titre, long]), False),                       # plus de 600 caractères
                           ("\n\n".join([titre, corps, "[Texte tronqué]"]), True),    # texte coupé
                           ("\n\n".join(["Autre titre", corps]), False),              # titre non reconnu en tête
                           (corps, False),                                             # pas de titre du tout
                           ("\n\n".join([titre, "Notice :\nNommés à compter du 17 novembre 2026.", "Corps."]), False)]:
        refuse = _point_de(element, texte, tronque=tronque, **champs)
        assert refuse.citation == Citation(), texte[:40]
        assert _bloc_date(refuse) == "**À partir du** : à lire dans le texte."
    # Articles rendus sur une ligne (intitulé non isolé) : ce n'est pas un texte sans article, rien n'est cité.
    une_ligne = "\n\n".join([titre, "Article 1 Sont nommés, à compter du 17 novembre 2026, les membres."])
    assert _point_de(element, une_ligne, **champs).citation == Citation()
    limite = corps + "\n" + "x" * (citations.LONGUEUR_MAX - len(entier) - 1)
    assert len(" ".join(limite.split())) == citations.LONGUEUR_MAX
    assert _point_de(element, "\n\n".join([titre, limite]), **champs).citation.texte == " ".join(limite.split())


def test_etiquette_choisie_par_le_code_d_apres_l_article_cite():
    # Cas réel (JORFTEXT000055150370, article 7) : le modèle dit « date_limite », l'article est une entrée en vigueur.
    texte = _texte("Article 7\nLe présent décret entre en vigueur le 1er janvier 2027.",
                   "Article 8\nLa fiche est remise avant le 31 mars 2027.")
    for nature in ("date_limite", "debut_regle_lecteur", "date_d_effet_ou_vigueur"):
        point = _point(texte, echeance="2027-01-01", nature_date=nature,
                       passage_echeance="entre en vigueur le 1er janvier 2027")
        assert _bloc_date(point) == ("**Entrée en vigueur** (article 7) : « Le présent décret entre en vigueur le "
                                     "1er janvier 2027. »")
        assert point.etat_date == "date_d_effet_ou_vigueur" and point.echeance is None
    # L'article cité ne parle ni d'effet ni de vigueur : l'étiquette de la nature reste.
    point = _point(texte, echeance="2027-03-31", nature_date="date_limite", passage_echeance="avant le 31 mars 2027")
    assert _bloc_date(point).startswith("**Échéance** (article 8)") and point.echeance == date(2027, 3, 31)
