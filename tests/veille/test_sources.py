"""Tests des lecteurs de sources de la veille. Aucun appel réseau : réponses enregistrées
dans tests/veille/fixtures/ et requêteurs factices."""

import json
import sys
from datetime import date
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "outils"))

from veille import acpr, legifrance  # noqa: E402
from veille.acpr import ErreurStructure  # noqa: E402
from veille.legifrance import ErreurLegifrance  # noqa: E402
from veille.modele import Element, ErreurSource  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def lire(nom: str) -> str:
    return (FIXTURES / nom).read_text(encoding="utf-8")


@pytest.fixture
def identifiants(monkeypatch):
    monkeypatch.setenv("PISTE_CLIENT_ID", "id-de-test")
    monkeypatch.setenv("PISTE_CLIENT_SECRET", "secret-de-test")


class Faux:
    """Requêteur factice : enregistre les appels, répond selon la route."""

    def __init__(self, statut_jeton=200, statut_recherche=200, recherche="legifrance_recherche_jorf.json"):
        self.appels: list[tuple[str, str, dict, bytes | None]] = []
        self.statut_jeton = statut_jeton
        self.statut_recherche = statut_recherche
        self.recherche = recherche

    def __call__(self, methode, url, entetes, corps=None):
        self.appels.append((methode, url, entetes, corps))
        if "oauth" in url:
            return self.statut_jeton, lire("legifrance_jeton.json")
        corps_json = json.loads(corps)
        valeur = corps_json["recherche"]["champs"][0]["criteres"][0]["valeur"]
        # Un mot-clé (« intermédiaire d'assurance ») et un code (« code des assurances ») ont des
        # hits ; les codes ne reçoivent que des natures compatibles avec leur filtre NATURE.
        if valeur == "intermédiaire d'assurance":
            return self.statut_recherche, lire(self.recherche)
        if valeur == "code des assurances":
            return self.statut_recherche, lire("legifrance_recherche_code.json")
        return self.statut_recherche, lire("legifrance_recherche_vide.json")


# --- ACPR -------------------------------------------------------------------

def test_acpr_extrait_date_titre_url():
    elements = acpr.publications_acpr(date(2026, 8, 1), date(2026, 12, 31), html=lire("acpr_publications.html"))
    assert len(elements) >= 1
    premier = elements[0]
    assert isinstance(premier, Element)
    assert premier.date == date(2026, 12, 8)
    assert premier.titre.startswith("N° 187 : Les assureurs santé")
    assert premier.url.startswith("https://acpr.banque-france.fr/fr/publications-et-statistiques/publications/")
    assert all(e.url.startswith("https://acpr.banque-france.fr/") and e.titre and e.date for e in elements)
    assert "&#039;" not in "".join(e.titre for e in elements)


def test_page_acpr_sans_publication_reconnue_leve_erreur():
    with pytest.raises(ErreurStructure):
        acpr.publications_acpr(date(2026, 12, 1), date(2026, 12, 8), html="<html><body><p>Nouveau site</p></body></html>")
    with pytest.raises(ErreurStructure):
        acpr.publications_acpr(date(2026, 12, 1), date(2026, 12, 8), html="")


def test_acpr_date_illisible_leve_erreur():
    page = lire("acpr_publications.html").replace("8 Décembre 2026", "bientôt")
    with pytest.raises(ErreurStructure):
        acpr.publications_acpr(date(2026, 8, 1), date(2026, 12, 31), html=page)


def test_acpr_filtre_dates_inclusif_aux_deux_bornes():
    page = lire("acpr_publications.html")
    # 8/12, 7/12 et 2/12 existent dans la page ; bornes exactement sur 2/12 et 8/12.
    elements = acpr.publications_acpr(date(2026, 12, 2), date(2026, 12, 8), html=page)
    assert [e.date for e in elements] == [date(2026, 12, 8), date(2026, 12, 7), date(2026, 12, 2)]
    # Fenêtre sans publication : liste vide légitime, la page, elle, est reconnue.
    assert acpr.publications_acpr(date(2026, 12, 3), date(2026, 12, 4), html=page) == []


def test_acpr_html_donne_aucun_appel_reseau(monkeypatch):
    def interdit(*a, **k):
        raise AssertionError("appel réseau interdit")

    monkeypatch.setattr(acpr, "requeter", interdit)
    acpr.publications_acpr(date(2026, 12, 1), date(2026, 12, 8), html=lire("acpr_publications.html"))


def test_acpr_sans_html_fait_une_requete_avec_robot_identifiable(monkeypatch):
    appels = []

    def faux(methode, url, entetes, corps=None):
        appels.append((methode, url, entetes))
        return 200, lire("acpr_publications.html")

    monkeypatch.setattr(acpr, "requeter", faux)
    elements = acpr.publications_acpr(date(2026, 12, 1), date(2026, 12, 8))
    assert len(appels) == 1
    methode, url, entetes = appels[0]
    assert (methode, url) == ("GET", "https://acpr.banque-france.fr/fr/publications-acpr")
    assert len(elements) == 3


def test_acpr_statut_non_2xx_leve_erreur(monkeypatch):
    monkeypatch.setattr(acpr, "requeter", lambda *a, **k: (503, "indisponible"))
    with pytest.raises(ErreurSource):
        acpr.publications_acpr(date(2026, 12, 1), date(2026, 12, 8))


def test_robot_sans_donnee_personnelle():
    from veille.modele import USER_AGENT

    assert USER_AGENT.startswith("equipe-du-courtier-veille/")
    assert "@" not in USER_AGENT and "http" not in USER_AGENT


# --- Légifrance -------------------------------------------------------------

def test_legifrance_identifiants_absents_leve_erreur_avant_tout_appel(monkeypatch):
    monkeypatch.delenv("PISTE_CLIENT_ID", raising=False)
    monkeypatch.delenv("PISTE_CLIENT_SECRET", raising=False)
    faux = Faux()
    with pytest.raises(ErreurLegifrance) as err:
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    assert "PISTE_CLIENT_ID" in str(err.value) and "PISTE_CLIENT_SECRET" in str(err.value)
    assert faux.appels == []


def test_legifrance_un_seul_identifiant_manquant(monkeypatch):
    monkeypatch.setenv("PISTE_CLIENT_ID", "id-de-test")
    monkeypatch.setenv("PISTE_CLIENT_SECRET", "")
    with pytest.raises(ErreurLegifrance, match="PISTE_CLIENT_SECRET"):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=Faux())


@pytest.mark.parametrize("statut", [401, 403])
def test_legifrance_jeton_refuse_leve_erreur(identifiants, statut):
    faux = Faux(statut_jeton=statut)
    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    assert all("oauth" in a[1] for a in faux.appels)  # aucune recherche tentée


@pytest.mark.parametrize("statut", [401, 403, 429, 500, 503])
def test_legifrance_recherche_refusee_leve_erreur(identifiants, statut):
    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=Faux(statut_recherche=statut))


def test_legifrance_reponse_de_forme_inconnue_leve_erreur(identifiants):
    def inconnu(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        return 200, '{"message": "autre chose"}'

    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=inconnu)

    def pas_du_json(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        return 200, "<html>maintenance</html>"

    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=pas_du_json)


def test_legifrance_jeton_sans_access_token_leve_erreur(identifiants):
    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(
            date(2026, 12, 1), date(2026, 12, 8), requeter=lambda *a, **k: (200, '{"token_type": "Bearer"}')
        )


def test_legifrance_resultats_urls_absolues_et_source(identifiants):
    elements = legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=Faux())
    assert [e.date for e in elements] == [date(2026, 12, 8), date(2026, 12, 3)]
    # Le même arrêté vient du mot-clé et du code : un seul élément, étiqueté par la 1re lecture.
    assert [e.source for e in elements] == ["Légifrance : Journal officiel"] * 2
    assert elements[0].url == "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055201875"
    assert all(e.url.startswith("https://www.legifrance.gouv.fr/") for e in elements)
    assert "<mark>" not in "".join(e.extrait for e in elements)
    assert elements[0].titre.startswith("Arrêté du 26 novembre 2026")


def test_filtre_dates(identifiants):
    # Le texte du 26/11 est dans la réponse enregistrée : il doit sortir d'une fenêtre qui l'exclut.
    # Bornes inclusives : 3/12 et 8/12 sont gardés quand ils sont exactement `du` et `au`.
    elements = legifrance.nouveautes_legifrance(date(2026, 12, 3), date(2026, 12, 8), requeter=Faux())
    assert sorted(e.date for e in elements) == [date(2026, 12, 3), date(2026, 12, 8)]
    elements = legifrance.nouveautes_legifrance(date(2026, 11, 26), date(2026, 12, 3), requeter=Faux())
    assert sorted(e.date for e in elements) == [date(2026, 11, 26), date(2026, 11, 28), date(2026, 12, 3)]
    # Le texte venu seulement de la lecture d'un code porte l'étiquette de ce code.
    assert {e.source for e in elements if e.date == date(2026, 11, 28)} == {"Légifrance : Code des assurances"}
    assert legifrance.nouveautes_legifrance(date(2026, 12, 4), date(2026, 12, 7), requeter=Faux()) == []


def test_legifrance_requetes_conformes(identifiants):
    faux = Faux()
    legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    jeton = faux.appels[0]
    assert jeton[1] == "https://oauth.piste.gouv.fr/api/oauth/token"
    assert b"grant_type=client_credentials" in jeton[3] and b"client_id=id-de-test" in jeton[3]
    recherches = [a for a in faux.appels if "oauth" not in a[1]]
    assert all(a[1] == "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/search" for a in recherches)
    assert all(a[2]["Authorization"] == "Bearer jeton-de-test-sans-valeur" for a in recherches)
    corps = json.loads(recherches[0][3])
    assert corps["fond"] == "JORF"
    filtre = corps["recherche"]["filtres"][0]
    assert filtre == {"facette": "DATE_PUBLICATION", "dates": {"start": "2026-12-01", "end": "2026-12-08"}}
    # un seul jeton pour toute la lecture
    assert sum("oauth" in a[1] for a in faux.appels) == 1
    # les trois codes sont interrogés, par leur nom
    valeurs = {json.loads(a[3])["recherche"]["champs"][0]["criteres"][0]["valeur"] for a in recherches}
    assert {"code des assurances", "code monétaire et financier", "code de la consommation"} <= valeurs
    assert set(legifrance.CODES) == {"LEGITEXT000006073984", "LEGITEXT000006072026", "LEGITEXT000006069565"}


def test_legifrance_aucun_secret_dans_les_erreurs(identifiants):
    with pytest.raises(ErreurLegifrance) as err:
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=Faux(statut_jeton=401))
    assert "secret-de-test" not in str(err.value)


# --- Revue : ACPR (couverture de la fenêtre, date manquante) -----------------

def test_acpr_carte_avec_titre_sans_date_leve_erreur():
    page = lire("acpr_publications.html").replace("<small> 8 Décembre 2026</small>", "")
    with pytest.raises(ErreurStructure, match="sans date"):
        acpr.publications_acpr(date(2026, 8, 1), date(2026, 12, 31), html=page)


def test_acpr_html_fenetre_non_couverte_leve_erreur():
    # La plus ancienne publication de la page fournie est du 30/07/2026.
    with pytest.raises(ErreurSource, match="n'est pas couverte"):
        acpr.publications_acpr(date(2026, 1, 1), date(2026, 12, 31), html=lire("acpr_publications.html"))


def test_acpr_fenetre_couverte_exactement_a_la_plus_ancienne_date():
    elements = acpr.publications_acpr(date(2026, 7, 30), date(2026, 12, 31), html=lire("acpr_publications.html"))
    assert len(elements) == 12


def test_acpr_suit_la_page_suivante_seulement_si_necessaire(monkeypatch):
    page1 = lire("acpr_publications.html")
    page2 = (page1.replace("8 Décembre 2026", "20 Juillet 2026").replace("7 Décembre 2026", "10 Juillet 2026")
             .replace("2 Décembre 2026", "1 Juillet 2026").replace("-187-", "-170-"))
    urls = []

    def faux(methode, url, entetes, corps=None):
        urls.append(url)
        return 200, page1 if "page=" not in url else page2

    monkeypatch.setattr(acpr, "requeter", faux)
    # Fenêtre couverte par la page 1 : une seule requête.
    acpr.publications_acpr(date(2026, 10, 1), date(2026, 12, 8))
    assert urls == ["https://acpr.banque-france.fr/fr/publications-acpr"]
    # Fenêtre plus ancienne : page suivante lue, éléments réunis.
    urls.clear()
    elements = acpr.publications_acpr(date(2026, 7, 1), date(2026, 12, 8))
    assert urls == ["https://acpr.banque-france.fr/fr/publications-acpr",
                    "https://acpr.banque-france.fr/fr/publications-acpr?page=1"]
    assert date(2026, 7, 1) in {e.date for e in elements}


def test_acpr_fenetre_jamais_couverte_leve_erreur_apres_quelques_pages(monkeypatch):
    page = lire("acpr_publications.html")
    monkeypatch.setattr(acpr, "requeter", lambda *a, **k: (200, page))
    with pytest.raises(ErreurSource, match="n'est pas couverte"):
        acpr.publications_acpr(date(2020, 1, 1), date(2026, 12, 8))


# --- Revue : Légifrance (pagination, natures, apostrophes, semaine calme) -----

def _resultat(i: int, jour: str = "2026-12-03") -> dict:
    return {"titles": [{"id": f"JORFTEXT0000552{i:05d}", "title": f"Arrêté n° {i}", "nature": "ARRETE"}],
            "nature": "ARRETE", "datePublication": f"{jour}T00:00:00.000+0100"}


def requeteur_pagine(total: int, nb_par_page: int = 50):
    """Les recherches « code des assurances » renvoient `total` textes par pages de `nb_par_page`."""
    appels = []

    def faux(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        recherche = json.loads(corps)["recherche"]
        appels.append(recherche)
        if recherche["champs"][0]["criteres"][0]["valeur"] != "code des assurances":
            return 200, json.dumps({"totalResultNumber": 0, "results": []})
        debut = (recherche["pageNumber"] - 1) * nb_par_page
        lot = [_resultat(i) for i in range(debut, min(debut + nb_par_page, total))]
        return 200, json.dumps({"totalResultNumber": total, "results": lot})

    faux.appels = appels
    return faux


def test_legifrance_pagination_reunit_les_pages(identifiants):
    faux = requeteur_pagine(51)
    elements = legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    assert len(elements) == 51
    pages = [r["pageNumber"] for r in faux.appels
             if r["champs"][0]["criteres"][0]["valeur"] == "code des assurances"]
    assert pages == [1, 2]
    assert all(r["pageSize"] == 50 for r in faux.appels)


def test_legifrance_plus_de_500_textes_leve_erreur(identifiants):
    with pytest.raises(ErreurLegifrance, match="réduire la période"):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=requeteur_pagine(501))


def test_legifrance_page_vide_avant_la_fin_leve_erreur(identifiants):
    # Le serveur annonce 60 textes mais n'en sert que 50, puis une page vide.
    def faux(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        page = json.loads(corps)["recherche"]["pageNumber"]
        lot = [_resultat(i) for i in range(50)] if page == 1 else []
        return 200, json.dumps({"totalResultNumber": 60, "results": lot})

    with pytest.raises(ErreurLegifrance, match="page 2 vide"):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)


def test_legifrance_les_lectures_de_codes_filtrent_les_natures(identifiants):
    faux = Faux()
    legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    corps = [json.loads(a[3]) for a in faux.appels if "oauth" not in a[1]]
    codes = [c for c in corps if c["recherche"]["champs"][0]["criteres"][0]["valeur"].startswith("code ")]
    mots = [c for c in corps if c not in codes]
    assert len(codes) == 3 and mots
    for c in codes:
        # DECISION : décisions publiées au JO qui citent le code (agréments, transferts de portefeuille
        # prononcés par l'ACPR), vues au premier vrai appel du 09/12/2026 ; AVIS et DELIBERATION en ramenaient 0.
        assert {"facette": "NATURE", "valeurs": ["LOI", "ORDONNANCE", "DECRET", "ARRETE", "DECISION"]} \
            in c["recherche"]["filtres"]
    assert all(len(c["recherche"]["filtres"]) == 1 for c in mots)  # mots-clés : toutes natures


def test_legifrance_apostrophe_droite_et_typographique_cherchees(identifiants):
    faux = Faux()
    legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=faux)
    valeurs = {json.loads(a[3])["recherche"]["champs"][0]["criteres"][0]["valeur"]
               for a in faux.appels if "oauth" not in a[1]}
    for mot in legifrance.MOTS_CLES:
        if "'" in mot:
            assert mot in valeurs and mot.replace("'", "\u2019") in valeurs
        else:
            assert mot in valeurs


def test_legifrance_semaine_calme_et_reponse_sans_results(identifiants):
    def calme(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        return 200, '{"results": []}'  # liste vide, compteur absent : 0 texte

    assert legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=calme) == []

    def sans_results(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, lire("legifrance_jeton.json")
        return 200, '{"totalResultNumber": 0}'

    with pytest.raises(ErreurLegifrance):
        legifrance.nouveautes_legifrance(date(2026, 12, 1), date(2026, 12, 8), requeter=sans_results)
