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
    assert _bloc_date(point) == f"**{LIBELLES[nature]}** (article 2) : « {entier} »"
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
    assert "cite l'article" in trier.CONSIGNE_REDACTION and "pas dans la notice" in trier.CONSIGNE_REDACTION
