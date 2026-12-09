"""Décisions de fin de boucle 10b (tâche 10c) : une date n'atteint l'édition que dans une citation exacte,
ou comme désignation de l'acte ; aucune phrase écrite par le code ne porte d'affirmation de droit."""

import json
from datetime import date
from pathlib import Path

import pytest

from outils.veille import rediger, trier
from outils.veille.citations import Citation
from outils.veille.modele import Element

URL_JO = "https://www.legifrance.gouv.fr/jorf/id/"
LUNDI = date(2026, 11, 23)
VOIR = "(date : voir le texte)"
BASE = {"pour_les_intermediaires": True, "publics_vises": "", "raison": "r", "statut_a_faire": "incertain",
        "passage_a_faire": "", "a_faire": "", "ce_qui_sort": "Décret", "ce_que_ca_change": "Les règles changent.",
        "echeance": None, "nature_date": None, "passage_echeance": ""}
T = "Décret n° 2026-1234 du 17 novembre 2026 relatif à l'information des souscripteurs"
TEXTE = (T + "\n\nArticle 1\nL'intermédiaire remet à l'assuré, avant la conclusion du contrat, la fiche d'information."
         "\n\nArticle 3\nLe rapport annuel prévu à l'article 1er est remis à l'autorité avant le 30 avril 2027."
         "\n\nArticle 7\nLe présent décret entre en vigueur le 1er janvier 2027.")
PASSAGE_VIGUEUR = "Le présent décret entre en vigueur le 1er janvier 2027"


def _point(texte: str, titre: str, **champs) -> trier.Point:
    element = Element("Légifrance : Journal officiel", date(2026, 11, 20), titre, f"{URL_JO}JORFTEXT000099999999", "")
    return trier._point(element, dict(BASE, **champs), trier.TexteFourni(texte, integral=True), "q")


def _ligne_date(point: trier.Point) -> str:
    edition = rediger.rediger_edition([point], LUNDI)
    [ligne] = [l for l in edition.splitlines() if l.startswith(("**Échéance", "**À partir du", "**Entrée en vigueur"))]
    return ligne


# 1. Date remplacée : une seule formule, sans affirmation (sonde A) ---------------------------------------------

def test_1_une_date_d_un_autre_sens_n_est_jamais_rattachee_a_la_date_citee():
    p = _point(TEXTE, T, ce_qui_sort="Fiche d'information obligatoire",
               ce_que_ca_change="Tu remets la fiche avant la conclusion du contrat. Le rapport annuel est remis "
                                "avant le 30 avril 2027.",
               echeance="2027-01-01", nature_date="date_d_effet_ou_vigueur", passage_echeance=PASSAGE_VIGUEUR)
    assert p.citation.article == "7"  # le point a bien une citation
    assert p.ce_que_ca_change.endswith(f"avant le {VOIR}.")
    edition = rediger.rediger_edition([p], LUNDI)
    assert "citée ci-dessous" not in edition and "30 avril 2027" not in edition
    assert not hasattr(trier, "DATE_CITEE")


# 2. Étiquette « Entrée en vigueur » : la phrase qui porte la date, formes verbales seulement -------------------

TEXTE_D = (T + "\n\nArticle 1\nL'intermédiaire remet la fiche d'information."
           "\n\nArticle 6\nLes contrats en cours à la date d'entrée en vigueur du présent décret sont mis en "
           "conformité au plus tard le 1er juillet 2028."
           "\n\nArticle 7\nLe présent décret entre en vigueur le lendemain de sa publication.")
TEXTE_D2 = (T + "\n\nArticle 1\nL'intermédiaire remet la fiche d'information."
            "\n\nArticle 6\nLes intermédiaires disposent jusqu'au 1er juillet 2028 pour se conformer aux "
            "obligations prévues à l'article 1er, qui prend effet à l'égard des contrats conclus à compter de "
            "cette date.\n\nArticle 7\nLe présent décret entre en vigueur le lendemain de sa publication.")


@pytest.mark.parametrize("texte, passage", [
    (TEXTE_D, "sont mis en conformité au plus tard le 1er juillet 2028"),            # sonde D : nom « entrée en vigueur »
    (TEXTE_D2, "disposent jusqu'au 1er juillet 2028 pour se conformer"),             # sonde D2 : « prend effet » ailleurs
])
def test_2_une_echeance_dans_un_article_qui_parle_de_vigueur_reste_une_echeance(texte, passage):
    p = _point(texte, T, ce_qui_sort="Mise en conformité", ce_que_ca_change="Tu dois te conformer.",
               echeance="2028-07-01", nature_date="date_limite", passage_echeance=passage)
    assert p.etat_date == "date_limite" and p.echeance == date(2028, 7, 1)  # classement par date conservé
    assert _ligne_date(p).startswith("**Échéance** (article 6)")


@pytest.mark.parametrize("passage", [
    "Le présent décret entre en vigueur le 1er janvier 2027", "Les mesures entreront en vigueur le 1er janvier 2027",
    "Ces règles entrent en vigueur le 1er janvier 2027", "Il prend effet le 1er janvier 2027",
    "Il prendra effet le 1er janvier 2027", "Ces règles prennent effet le 1er janvier 2027",
    "Ces règles prendront effet le 1er janvier 2027", "Il entrera en vigueur le 1er janvier 2027"])
def test_2_formes_verbales_d_entree_en_vigueur(passage):
    texte = T + f"\n\nArticle 7\n{passage}."
    for nature in ("date_limite", "debut_regle_lecteur"):
        p = _point(texte, T, echeance="2027-01-01", nature_date=nature, passage_echeance=passage)
        assert p.etat_date == "date_d_effet_ou_vigueur" and p.echeance is None
        assert _ligne_date(p).startswith("**Entrée en vigueur** (article 7)")


def test_2_cas_reel_55150370_article_7_reste_une_entree_en_vigueur():
    texte = T + "\n\nArticle 7\nLe présent décret entre en vigueur le 1er janvier 2027.\n\nArticle 8\nLa fiche est " \
                "remise avant le 31 mars 2027."
    p = _point(texte, T, echeance="2027-01-01", nature_date="date_limite", passage_echeance=PASSAGE_VIGUEUR)
    assert _ligne_date(p) == "**Entrée en vigueur** (article 7) : « Le présent décret entre en vigueur le 1er janvier 2027. »"


# 3. Avis trimestriels de l'usure ----------------------------------------------------------------------------

AVIS = json.loads((Path(__file__).parent / "fixtures" / "avis_usure_trimestriels.json").read_text(encoding="utf-8"))
TITRE_55064545 = ("Avis relatif aux nouvelles catégories du seuil de l'usure issues de l'arrêté du 7 août 2026 "
                  "modifiant l'arrêté du 24 août 2006 fixant les catégories de prêts servant de base à "
                  "l'application de l'article L. 314-6 du code de la consommation")


@pytest.mark.parametrize("identifiant", sorted(AVIS))
def test_3_les_quatre_avis_trimestriels_reels_sont_reconnus(identifiant):
    titre = AVIS[identifiant].split("\n\n")[0]
    assert trier.RE_AVIS_USURE.search(trier._normaliser(titre))
    assert trier.RE_AVIS_USURE.search(trier._normaliser(TITRE_55064545))


@pytest.mark.parametrize("titre", ["Arrêté du 7 août 2026 fixant les catégories de prêts relatifs à l'usure",
                                   "Avis à garder sur le seuil de l'usure", "Avis relatif à l'usufruit des contrats"])
def test_3_autres_titres_non_reconnus(titre):
    assert not trier.RE_AVIS_USURE.search(trier._normaliser(titre))


@pytest.mark.parametrize("identifiant", ["JORFTEXT000053160376", "JORFTEXT000053724000", "JORFTEXT000054323743"])
def test_3_avis_decembre_mars_juin_citent_leur_ligne_d_intitule(identifiant):
    texte = AVIS[identifiant]
    titre, intitule = texte.split("\n\n")[0], texte.splitlines()[2]
    p = _point(texte, titre, ce_que_ca_change="Les seuils changent.")
    assert p.citation == Citation(None, intitule) and p.etat_date == "debut_regle_lecteur"
    assert _ligne_date(p) == f"**À partir du** : « {intitule} »"
    assert p.echeance is not None


def test_3_avis_de_septembre_phrase_en_minuscules_renvoie_au_texte():
    texte = AVIS["JORFTEXT000054903528"]
    p = _point(texte, texte.split("\n\n")[0], ce_que_ca_change="Les seuils changent.")
    assert p.citation == Citation() and p.echeance is None
    assert _ligne_date(p) == "**À partir du** : à lire dans le texte."


# 4. Date du titre : seulement comme désignation de l'acte ---------------------------------------------------------

def test_4_sonde_B_date_de_signature_reprise_comme_entree_en_vigueur():
    p = _point(TEXTE, T, ce_que_ca_change="Le décret entre en vigueur le 17 novembre 2026 : la fiche est due.",
               echeance="2027-01-01", nature_date="date_d_effet_ou_vigueur", passage_echeance=PASSAGE_VIGUEUR)
    assert p.ce_que_ca_change == f"Le décret entre en vigueur le {VOIR} : la fiche est due."
    assert p.dates_retirees == ("17 novembre 2026",)


def test_4_sonde_U1_date_d_un_autre_acte_cite_dans_le_titre():
    texte = TITRE_55064545 + "\n\nTaux."
    p = _point(texte, TITRE_55064545, ce_que_ca_change="Les nouvelles catégories s'appliquent depuis le 7 août 2026.")
    assert p.ce_que_ca_change == f"Les nouvelles catégories s'appliquent depuis le {VOIR}."


def test_4_sonde_U3_date_de_l_avis_reprise_comme_date_d_application():
    texte = AVIS["JORFTEXT000053724000"]
    titre = texte.split("\n\n")[0]
    p = _point(texte, titre, ce_que_ca_change="Les nouveaux seuils s'appliquent depuis le 26 mars 2026.")
    assert p.ce_que_ca_change == f"Les nouveaux seuils s'appliquent depuis le {VOIR}."


@pytest.mark.parametrize("titre, champ", [
    (T, "Le décret n° 2026-1234 du 17 novembre 2026 impose la fiche."),
    (T, "Le décret du 17 novembre 2026 impose la fiche."),
    (AVIS["JORFTEXT000053724000"].split("\n\n")[0], "Selon l'avis du 26 mars 2026, les seuils changent."),
    ("Arrêté du 12 novembre 2026 relatif à l'article L. 312-1 du code de la consommation",
     "L'arrêté du 12 novembre 2026 change la règle."),
])
def test_4_date_gardee_quand_elle_designe_l_acte(titre, champ):
    controle, retirees = trier._sans_dates(champ, trier._dates_du_titre(titre), VOIR)
    assert controle == champ and not retirees


def test_4_la_consigne_limite_la_date_du_titre_a_la_designation_de_l_acte():
    assert "sauf celle qui figure dans le titre officiel" not in trier.CONSIGNE_REDACTION
    assert "désigner l'acte" in trier.CONSIGNE_REDACTION and "date d'effet" in trier.CONSIGNE_REDACTION


# 10c, compléments du contrôleur ---------------------------------------------------------------------------------

@pytest.mark.parametrize("champ", [
    "Depuis le décret du 17 novembre 2026, tu dois remettre la fiche.",
    "Le décret est applicable à compter de l'arrêté du 17 novembre 2026.",
    "Dès l'arrêté du 17 novembre 2026, la fiche est due.", "Avant le décret du 17 novembre 2026.",
    "Jusqu'au décret du 17 novembre 2026.", "À partir du décret du 17 novembre 2026.",
    "Après l'avis du 17 novembre 2026."])
def test_designation_apres_une_preposition_de_temps_remplacee(champ):
    controle, retirees = trier._sans_dates(champ, trier._dates_du_titre(T), VOIR)
    assert VOIR in controle and "17 novembre 2026" not in controle and retirees == ["17 novembre 2026"]


def test_designation_en_sujet_gardee():
    champ = "Le décret n° 2026-1234 du 17 novembre 2026 modifie la fiche."
    assert trier._sans_dates(champ, trier._dates_du_titre(T), VOIR) == (champ, [])


def test_date_du_titre_qui_ne_designe_pas_un_acte_n_est_pas_gardee():
    titre = "Décret relatif aux fiches, applicable au 1er janvier 2027"
    assert trier._dates_du_titre(titre) == set()
    controle, retirees = trier._sans_dates("L'arrêté du 1er janvier 2027 change.", trier._dates_du_titre(titre), VOIR)
    assert controle == f"L'arrêté du {VOIR} change." and retirees == ["1er janvier 2027"]


@pytest.mark.parametrize("champ", [
    "Le décret est applicable à compter de l’arrêté du 17 novembre 2026.",
    "Jusqu’au décret du 17 novembre 2026.", "Dès l’avis du 17 novembre 2026, la fiche est due.",
    "Depuis l’arrêté du 17 novembre 2026.",
    "À compter d'un décret du 17 novembre 2026.", "À compter d’un décret du 17 novembre 2026.",
    "Depuis le nouveau décret du 17 novembre 2026.", "Depuis le tout nouveau décret du 17 novembre 2026.",
    "À compter de la date du décret du 17 novembre 2026.", "À partir de la date de l'arrêté du 17 novembre 2026.",
    "À partir de la date de l’arrêté du 17 novembre 2026."])
def test_designation_point_de_depart_formes_complementaires_remplacees(champ):
    controle, retirees = trier._sans_dates(champ, trier._dates_du_titre(T), VOIR)
    assert VOIR in controle and "17 novembre 2026" not in controle and retirees == ["17 novembre 2026"]


@pytest.mark.parametrize("champ", [
    "Le décret n° 2026-1234 du 17 novembre 2026 modifie la fiche.",
    "En application du décret du 17 novembre 2026, la fiche change.",
    "Avant que le décret du 17 novembre 2026 ne change la fiche, tu la remets.",
    "Selon l’avis du 17 novembre 2026, la fiche change."])
def test_designations_gardees_malgre_les_formes_complementaires(champ):
    titre = T + " et l'avis du 17 novembre 2026"
    assert trier._sans_dates(champ, trier._dates_du_titre(titre), VOIR) == (champ, [])
