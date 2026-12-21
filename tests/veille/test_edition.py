"""Tests du tri, de l'édition et de l'envoi de la veille. Aucun appel réseau : client Claude,
requêteurs Légifrance et Brevo factices, collecte injectée."""

import dataclasses
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "outils"))

from veille import __main__ as principal  # noqa: E402
from veille import envoyer, legifrance, rediger, trier  # noqa: E402
from veille.modele import Element, ErreurSource  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
URL_JO = "https://www.legifrance.gouv.fr/jorf/id/"
URL_ACPR = "https://acpr.banque-france.fr/fr/publications-et-statistiques/publications/"
CLE_BREVO = "cle-brevo-de-test-0000"
EXPEDITEUR = "veille@exemple.invalid"


def jo(numero: int, jour: date, titre: str, extrait: str = "") -> Element:
    return Element(source="Légifrance : Journal officiel", date=jour, titre=titre,
                   url=f"{URL_JO}JORFTEXT{numero:012d}", extrait=extrait)


def acpr(jour: date, titre: str) -> Element:
    return Element(source="ACPR : publications", date=jour, titre=titre,
                   url=f"{URL_ACPR}{jour.isoformat()}-publication", extrait="Recommandation (Assurance)")


def point(element: Element, echeance: date | None = None) -> trier.Point:
    return trier.Point(element=element, ce_qui_sort="Un arrêté modifie les frais d'inscription au registre",
                       ce_que_ca_change="Les frais changent pour les intermédiaires.",
                       a_faire="Prévoir le nouveau montant au renouvellement.", echeance=echeance)


# --- Faux client Claude --------------------------------------------------------

REDACTION_PAR_DEFAUT = {
    "pour_les_intermediaires": True, "publics_vises": "", "raison": "vise les intermédiaires",
    "ce_qui_sort": "Un arrêté modifie les frais d'inscription au registre.",
    "ce_que_ca_change": "Les frais d'inscription changent.",
    "statut_a_faire": "incertain", "passage_a_faire": "", "a_faire": "",
    "echeance": None, "nature_date": None, "passage_echeance": "",
}


class FauxClient:
    """Imite client.messages.create. Tri : garde les éléments dont le titre contient « garder » (ou selon
    `garder`). Rédaction : renvoie `redaction` (ou des champs par défaut). Chaque sortie a exactement les
    champs exigés par le schéma demandé."""

    def __init__(self, redaction=None, usage=(1000, 200), oublier=None, garder=None):
        self.appels: list[dict] = []
        self.redaction = redaction
        self.garder = garder or (lambda titre: "garder" in titre)
        self.usage = usage
        self.oublier = oublier  # numéro d'élément que le tri « oublie »
        self.messages = self

    def create(self, **demande):
        self.appels.append(demande)
        message = demande["messages"][0]["content"]
        if demande["model"] == trier.MODELE_TRI:
            decisions = []
            for numero, titre in re.findall(r"^\[(\d+)\].*?Titre : (.*)$", message, re.MULTILINE):
                if self.oublier is not None and int(numero) == self.oublier:
                    continue
                garde = self.garder(titre)
                decisions.append({"numero": int(numero), "garder": garde,
                                  "raison": "concerne les courtiers" if garde else "hors sujet"})
            sortie = {"decisions": decisions}
        else:
            sortie = self.redaction or dict(REDACTION_PAR_DEFAUT)
        schema = demande["output_config"]["format"]["schema"]
        assert set(sortie) == set(schema["required"]), "sortie factice hors du schéma demandé"
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=json.dumps(sortie, ensure_ascii=False))],
            stop_reason="end_turn",
            model=demande["model"],
            usage=SimpleNamespace(input_tokens=self.usage[0], output_tokens=self.usage[1],
                                  cache_creation_input_tokens=0, cache_read_input_tokens=0),
        )


class Interdit:
    """Client ou requêteur qui échoue au moindre usage."""

    def __init__(self):
        self.messages = self

    def create(self, **demande):
        raise AssertionError("appel Claude interdit")

    def __call__(self, *a, **k):
        raise AssertionError("appel réseau interdit")


TEXTE_ARRETE = "Article 1er : les frais d'inscription sont portés à 40 euros à compter du 1er mars 2027."


class FauxLegifrance:
    """Requêteur PISTE : jeton et /consult/jorf ; rien d'autre n'est permis."""

    def __init__(self, articles=None, statut=200, fixtures=None, notice="<p>Publics concernés : intermédiaires.</p>"):
        self.appels: list[tuple[str, str, dict | None]] = []
        self.statut = statut
        self.articles = articles
        self.notice = notice  # vide pour une décision de l'ACPR (jamais de notice au Journal officiel)
        self.fixtures = fixtures or {}  # identifiant JORFTEXT -> réponse /consult/jorf (JSON brut)

    def __call__(self, methode, url, entetes, corps=None):
        self.appels.append((methode, url, json.loads(corps) if corps and url.endswith("/consult/jorf") else None))
        if "oauth" in url:
            return 200, (FIXTURES / "legifrance_jeton.json").read_text(encoding="utf-8")
        if url.endswith("/consult/jorf"):
            ident = json.loads(corps)["textCid"]
            if ident in self.fixtures:
                return self.statut, self.fixtures[ident]
            articles = self.articles if self.articles is not None else [
                {"id": "JORFARTI000000000001", "num": "1er", "content": f"<p>{TEXTE_ARRETE}</p>"}]
            return self.statut, json.dumps({"id": ident, "title": "Arrêté du 26 novembre 2026",
                                            "notice": self.notice,
                                            "articles": articles, "sections": []})
        raise AssertionError(f"adresse non prévue : {url}")


@pytest.fixture(autouse=True)
def dossier_par_defaut(tmp_path, monkeypatch):
    """Aucun test ne peut écrire dans le vrai veille/ du dépôt, même si une option est cassée."""
    defaut = tmp_path / "veille-par-defaut"
    monkeypatch.setattr(principal, "DOSSIER_EDITIONS", defaut)
    return defaut


@pytest.fixture
def identifiants_piste(monkeypatch):
    monkeypatch.setenv("PISTE_CLIENT_ID", "id-de-test")
    monkeypatch.setenv("PISTE_CLIENT_SECRET", "secret-de-test")


@pytest.fixture
def env_brevo(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", CLE_BREVO)
    monkeypatch.setenv("BREVO_LISTE_PILOTES", "12")
    monkeypatch.setenv("BREVO_LISTE_PUBLIC", "34")
    monkeypatch.setenv("VEILLE_EXPEDITEUR_EMAIL", EXPEDITEUR)
    monkeypatch.setenv("VEILLE_EXPEDITEUR_NOM", "La veille du courtier")


# --- Les six tests du plan -----------------------------------------------------

def test_semaine_vide_pas_d_edition():
    assert rediger.rediger_edition([], date(2027, 1, 11)) is None


def test_chaque_point_a_sa_source():
    points = [point(jo(55201875, date(2027, 1, 5), "Arrêté du 4 janvier 2027"), echeance=date(2027, 3, 1)),
              point(acpr(date(2027, 1, 8), "Recommandation sur le devoir de conseil"))]
    edition = rediger.rediger_edition(points, date(2027, 1, 11))
    blocs = edition.split("\n## ")[1:]
    assert len(blocs) == 2
    for p, bloc in zip(points, blocs):
        assert p.element.url in bloc
        assert rediger.date_fr(p.element.date) in bloc
    assert "5 janvier 2027" in blocs[0] and "ACPR, publication du 8 janvier 2027" in blocs[1]
    # La date du Point n'est jamais écrite par le code (tour 4) : citation de l'article, ou renvoi au texte.
    assert "**Échéance** : à lire dans le texte." in blocs[0] and "1er mars 2027" not in blocs[0]


def test_plafond_de_cout(tmp_path, monkeypatch, identifiants_piste, capsys):
    monkeypatch.setattr(principal, "PLAFOND_JETONS", 200_000)
    client = FauxClient(usage=(10_000, 60_000))  # 10 000 + 5 × 60 000 = 310 000 > 200 000
    elements = [jo(1, date(2026, 11, 3), "Décret à garder")]
    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-08"], aujourdhui=date(2026, 11, 9),
                          client=client, requeter=FauxLegifrance(), collecter=lambda du, au, sans: elements,
                          dossier=tmp_path)
    assert code == 1
    assert "plafond" in capsys.readouterr().err.lower()
    assert list(tmp_path.iterdir()) == []


def test_avant_date_de_debut_ne_fait_rien(tmp_path, capsys):
    def collecte_interdite(*a):
        raise AssertionError("collecte interdite")

    code = principal.main(["--semaine-precedente", "--a-partir-du", "2027-01-11"],
                          aujourdhui=date(2026, 12, 14), client=Interdit(), requeter=Interdit(),
                          collecter=collecte_interdite, dossier=tmp_path)
    assert code == 0
    assert list(tmp_path.iterdir()) == []
    assert len([ligne for ligne in capsys.readouterr().err.splitlines() if ligne.strip()]) == 1


def _git(depot: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@exemple.invalid", "-c", "commit.gpgsign=false",
         *args], cwd=depot, check=True, capture_output=True, text=True,
    ).stdout


def test_edition_modifiee_pas_renvoyee(tmp_path):
    (tmp_path / "veille").mkdir()
    _git(tmp_path, "init", "-q")
    (tmp_path / "veille" / "2027-01-11.md").write_text("# Première version\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "édition du 11/01")
    # On corrige l'édition déjà publiée, et on ajoute la suivante et un autre fichier.
    (tmp_path / "veille" / "2027-01-11.md").write_text("# Version corrigée\n", encoding="utf-8")
    (tmp_path / "veille" / "2027-01-18.md").write_text("# Nouvelle\n", encoding="utf-8")
    (tmp_path / "LISEZMOI.md").write_text("x\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "correction et nouvelle édition")
    # Même commande que la tâche GitHub publier-veille.yml.
    ajoutes = _git(tmp_path, "diff", "--diff-filter=A", "--name-only", "HEAD^", "HEAD").splitlines()
    assert envoyer.editions_nouvelles(ajoutes) == [Path("veille/2027-01-18.md")]
    # Et si l'on donnait aussi le fichier modifié, seuls les noms d'édition valides passent.
    assert envoyer.editions_nouvelles(
        ["veille/2027-01-18.md", "veille/brouillon.md", "docs/veille/2027-01-25.md", "veille/2027-02-30.md"]
    ) == [Path("veille/2027-01-18.md")]


def test_liste_pilotes_ou_public(tmp_path, env_brevo, monkeypatch):
    monkeypatch.setattr(envoyer, "requeter", Interdit())
    chemin = tmp_path / "veille" / "2027-01-11.md"
    chemin.parent.mkdir()
    chemin.write_text(rediger.rediger_edition([point(jo(1, date(2027, 1, 5), "Arrêté"))], date(2027, 1, 11)),
                      encoding="utf-8")
    for liste, numero in (("pilotes", 12), ("public", 34)):
        charge = envoyer.charge_utile(chemin, liste)
        assert charge["recipients"] == {"listIds": [numero]}
        assert charge["sender"] == {"name": "La veille du courtier", "email": EXPEDITEUR}
        assert charge["subject"] == "La veille du courtier – semaine du 4 au 10 janvier 2027"
        assert charge["name"] == f"veille-2027-01-11-{liste}"
        assert 'href="{{ unsubscribe }}"' in charge["htmlContent"]
        identifiant = envoyer.envoyer_edition(chemin, liste, test=True, requeter=Interdit())
        assert identifiant.startswith("test")


# --- Tri en deux temps ---------------------------------------------------------

def test_tri_en_deux_temps(identifiants_piste):
    garde = jo(11, date(2026, 12, 3), "Arrêté à garder sur les frais ORIAS")
    ecarte = jo(12, date(2026, 12, 3), "Décret relatif à une appellation d'origine")
    publication = acpr(date(2026, 12, 2), "Recommandation à garder")
    client, piste = FauxClient(), FauxLegifrance()
    resultat = trier.trier([garde, ecarte, publication], client=client, requeter=piste,
                           compteur=trier.Compteur(10_000_000))
    assert [p.element for p in resultat.points] == [garde, publication]
    # Premier temps : un seul appel de tri, sur titre et extrait, avec Sonnet.
    tri = [a for a in client.appels if a["model"] == trier.MODELE_TRI]
    assert len(tri) == 1 and "appellation d'origine" in tri[0]["messages"][0]["content"]
    assert tri[0]["output_config"]["format"]["type"] == "json_schema"
    # Second temps : Opus rédige ; le texte intégral du JO lui est donné, pas pour l'ACPR.
    redaction = [a for a in client.appels if a["model"] == trier.MODELE_REDACTION]
    assert len(redaction) == 2
    assert TEXTE_ARRETE in redaction[0]["messages"][0]["content"]
    assert TEXTE_ARRETE not in redaction[1]["messages"][0]["content"]
    assert "Recommandation à garder" in redaction[1]["messages"][0]["content"]
    # Seul le texte retenu du JO est lu ; aucune page de l'ACPR, rien pour le texte écarté.
    consultes = [a[2]["textCid"] for a in piste.appels if a[2]]
    assert consultes == ["JORFTEXT000000000011"]
    assert not any("acpr" in a[1] for a in piste.appels)
    assert "seulement ce que dit le texte fourni" in redaction[0]["system"]
    assert trier.A_VERIFIER in redaction[0]["system"]


def test_echeance_sans_passage_du_texte_est_ecartee(identifiants_piste):
    inventee = _redaction("2027-06-30", "au plus tard le 30 juin 2027")
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(redaction=inventee),
                      requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000)).points
    assert p.echeance is None  # le passage cité n'est pas dans le texte fourni
    citee = _redaction("2027-03-01", "à compter du 1er mars 2027")
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(redaction=citee),
                      requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000)).points
    assert p.echeance == date(2027, 3, 1)


def test_tri_incomplet_leve_erreur(identifiants_piste):
    with pytest.raises(trier.ErreurTri, match="2"):
        trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder"), jo(12, date(2026, 12, 3), "Autre")],
                    client=FauxClient(oublier=2), requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))


def test_reponse_refusee_ou_coupee_leve_erreur(identifiants_piste):
    class Coupe(FauxClient):
        def create(self, **demande):
            reponse = super().create(**demande)
            reponse.stop_reason = "max_tokens"
            return reponse

    with pytest.raises(trier.ErreurTri, match="max_tokens"):
        trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=Coupe(),
                    requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))


def test_plafond_verifie_avant_l_appel():
    client = FauxClient()
    with pytest.raises(trier.ErreurPlafond):
        trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=client, requeter=Interdit(),
                    compteur=trier.Compteur(1_000))
    assert client.appels == []


def test_sans_element_aucun_appel():
    assert trier.trier([], client=Interdit(), requeter=Interdit()) == trier.Tri()


def test_texte_long_tronque_et_signale(identifiants_piste):
    long = [{"num": str(i), "content": "<p>" + "x" * 1000 + "</p>"} for i in range(100)]
    client = FauxClient()
    trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=client,
                requeter=FauxLegifrance(articles=long), compteur=trier.Compteur(10_000_000))
    message = [a for a in client.appels if a["model"] == trier.MODELE_REDACTION][0]["messages"][0]["content"]
    assert len(message) < trier.TEXTE_MAX + 2_000
    assert "tronqué" in message


def test_texte_tronque_signale_au_lecteur(identifiants_piste):
    long = [{"num": str(i), "content": "<p>" + "x" * 1000 + "</p>"} for i in range(100)]
    [tronque] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(),
                            requeter=FauxLegifrance(articles=long), compteur=trier.Compteur(10_000_000)).points
    [entier] = trier.trier([jo(12, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(),
                           requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000)).points
    assert tronque.texte_tronque and not entier.texte_tronque
    edition = rediger.rediger_edition([tronque, entier], date(2026, 12, 7))
    blocs = edition.split("\n## ")[1:]
    assert rediger.NOTE_TEXTE_LONG in blocs[0] and rediger.NOTE_TEXTE_LONG not in blocs[1]
    assert rediger.NOTE_TEXTE_LONG == "Texte long : résumé fait sur le début du texte, à lire en entier."


# --- Légifrance : texte intégral d'un texte du JO --------------------------------

def test_textes_jorf_reunit_articles_et_sections(identifiants_piste):
    articles = [{"num": "1er", "content": "<p>Premier&nbsp;article.</p>"}]
    piste = FauxLegifrance(articles=articles)

    def avec_sections(methode, url, entetes, corps=None):
        statut, texte = piste(methode, url, entetes, corps)
        if url.endswith("/consult/jorf"):
            donnees = json.loads(texte)
            donnees["sections"] = [{"title": "Chapitre II", "articles": [{"num": "2", "content": "<p>Second.</p>"}],
                                    "sections": [{"title": "Section 1", "articles": [
                                        {"num": "3", "content": "Troisième<br/>ligne."}]}]}]
            texte = json.dumps(donnees)
        return statut, texte

    textes = legifrance.textes_jorf(["JORFTEXT000000000011", "JORFTEXT000000000012"], requeter=avec_sections)
    texte = textes["JORFTEXT000000000011"]
    assert texte.index("Premier article.") < texte.index("Chapitre II") < texte.index("Second.") < texte.index("Troisième")
    assert "<p>" not in texte and "&nbsp;" not in texte
    assert "Publics concernés" in texte
    assert sum("oauth" in a[1] for a in piste.appels) == 1  # un seul jeton pour tous les textes
    assert piste.appels[1][1] == "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/consult/jorf"


@pytest.mark.parametrize("statut", [401, 404, 500])
def test_textes_jorf_statut_non_2xx_leve_erreur(identifiants_piste, statut):
    with pytest.raises(legifrance.ErreurLegifrance):
        legifrance.textes_jorf(["JORFTEXT000000000011"], requeter=FauxLegifrance(statut=statut))


def test_textes_jorf_forme_inconnue_ou_vide_leve_erreur(identifiants_piste):
    with pytest.raises(legifrance.ErreurLegifrance, match="aucun article"):
        legifrance.textes_jorf(["JORFTEXT000000000011"], requeter=FauxLegifrance(articles=[]))
    with pytest.raises(legifrance.ErreurLegifrance, match="aucun article"):
        legifrance.textes_jorf(["JORFTEXT000000000011"], requeter=FauxLegifrance(articles=[{"num": "1"}]))

    def autre_forme(methode, url, entetes, corps=None):
        if "oauth" in url:
            return 200, (FIXTURES / "legifrance_jeton.json").read_text(encoding="utf-8")
        return 200, '{"message": "autre chose"}'

    with pytest.raises(legifrance.ErreurLegifrance):
        legifrance.textes_jorf(["JORFTEXT000000000011"], requeter=autre_forme)
    with pytest.raises(legifrance.ErreurLegifrance, match="invalide"):
        legifrance.textes_jorf(["../consult/autre"], requeter=FauxLegifrance())


# --- Ligne de commande -----------------------------------------------------------

def test_du_pas_un_lundi_ou_au_pas_un_dimanche(tmp_path, capsys):
    for du, au in (("2026-11-03", "2026-11-08"), ("2026-11-02", "2026-11-07"), ("2026-11-09", "2026-11-08")):
        code = principal.main(["--du", du, "--au", au], aujourdhui=date(2026, 12, 9), client=Interdit(),
                              requeter=Interdit(), collecter=Interdit(), dossier=tmp_path)
        assert code == 1
    erreurs = capsys.readouterr().err
    assert "lundi" in erreurs and "dimanche" in erreurs


def test_une_edition_par_semaine(tmp_path, identifiants_piste, capsys):
    elements = [jo(11, date(2026, 11, 13), "Arrêté à garder (semaine 2)"),
                jo(12, date(2026, 11, 4), "Décret à garder (semaine 1)"),
                jo(13, date(2026, 11, 18), "Avis hors sujet (semaine 3)")]
    collectes = []

    def collecter(du, au, sans_acpr):
        collectes.append((du, au, sans_acpr))
        return elements

    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-22"], aujourdhui=date(2026, 12, 9),
                          client=FauxClient(), requeter=FauxLegifrance(), collecter=collecter, dossier=tmp_path)
    assert code == 0
    assert collectes == [(date(2026, 11, 2), date(2026, 11, 22), False)]  # une seule collecte
    assert sorted(p.name for p in tmp_path.iterdir()) == ["2026-11-09.md", "2026-11-16.md"]
    semaine1 = (tmp_path / "2026-11-09.md").read_text(encoding="utf-8")
    assert "semaine du 2 au 8 novembre 2026" in semaine1
    assert "JORFTEXT000000000012" in semaine1 and "JORFTEXT000000000011" not in semaine1
    assert capsys.readouterr().out.split() == [str(tmp_path / "2026-11-09.md"), str(tmp_path / "2026-11-16.md")]


def test_semaine_precedente_calcule_le_lundi(tmp_path):
    collectes = []

    def collecter(du, au, sans_acpr):
        collectes.append((du, au))
        return []

    assert principal.main(["--semaine-precedente"], aujourdhui=date(2027, 1, 13), client=Interdit(),
                          requeter=Interdit(), collecter=collecter, dossier=tmp_path) == 0
    assert collectes == [(date(2027, 1, 4), date(2027, 1, 10))]
    assert list(tmp_path.iterdir()) == []  # rien de collecté : pas d'édition


def test_a_partir_du_le_jour_meme_lance(tmp_path):
    collectes = []
    principal.main(["--semaine-precedente", "--a-partir-du", "2027-01-11"], aujourdhui=date(2027, 1, 11),
                   client=Interdit(), requeter=Interdit(),
                   collecter=lambda du, au, sans: collectes.append((du, au)) or [], dossier=tmp_path)
    assert collectes == [(date(2027, 1, 4), date(2027, 1, 10))]


def test_edition_existante_refusee_avant_tout_appel(tmp_path, capsys):
    (tmp_path / "2027-01-11.md").write_text("déjà là\n", encoding="utf-8")
    code = principal.main(["--semaine-precedente"], aujourdhui=date(2027, 1, 11), client=Interdit(),
                          requeter=Interdit(), collecter=Interdit(), dossier=tmp_path)
    assert code == 1
    assert "2027-01-11.md" in capsys.readouterr().err
    assert (tmp_path / "2027-01-11.md").read_text(encoding="utf-8") == "déjà là\n"


def test_sans_acpr(tmp_path, monkeypatch, identifiants_piste):
    def acpr_interdite(*a, **k):
        raise AssertionError("ACPR lue malgré --sans-acpr")

    monkeypatch.setattr(principal, "publications_acpr", acpr_interdite)
    monkeypatch.setattr(principal, "nouveautes_legifrance", lambda du, au, requeter=None: [])
    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-08", "--sans-acpr"],
                          aujourdhui=date(2026, 12, 9), client=Interdit(), requeter=Interdit(), dossier=tmp_path)
    assert code == 0


def test_fenetre_acpr_non_couverte_fait_echouer(tmp_path, monkeypatch, capsys):
    def non_couverte(du, au, html=None):
        raise ErreurSource("ACPR : la fenêtre 2026-11-02 à 2026-11-08 n'est pas couverte")

    monkeypatch.setattr(principal, "publications_acpr", non_couverte)
    monkeypatch.setattr(principal, "nouveautes_legifrance",
                        lambda du, au, requeter=None: [jo(1, date(2026, 11, 3), "Arrêté à garder")])
    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-08"], aujourdhui=date(2026, 12, 9),
                          client=Interdit(), requeter=Interdit(), dossier=tmp_path)
    assert code == 1
    assert "n'est pas couverte" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


# --- Rédaction ---------------------------------------------------------------------

def test_objet_et_dates_en_francais():
    assert rediger.objet(date(2027, 1, 11)) == "La veille du courtier – semaine du 4 au 10 janvier 2027"
    assert rediger.objet(date(2026, 12, 7)) == "La veille du courtier – semaine du 30 novembre au 6 décembre 2026"
    assert rediger.objet(date(2027, 1, 4)) == "La veille du courtier – semaine du 28 décembre 2026 au 3 janvier 2027"
    assert rediger.objet(date(2027, 2, 8)) == "La veille du courtier – semaine du 1er au 7 février 2027"


def test_edition_finit_par_la_mention_et_la_signature():
    edition = rediger.rediger_edition([point(jo(1, date(2027, 1, 5), "Arrêté"))], date(2027, 1, 11))
    fin = edition.rsplit("\n---\n", 1)[1]
    assert "ne fournit pas de conseil juridique" in fin
    assert rediger.SIGNATURE in fin
    assert edition.startswith("# La veille du courtier – semaine du 4 au 10 janvier 2027\n")


# --- Envoi Brevo ---------------------------------------------------------------------

class FauxBrevo:
    def __init__(self, campagnes=(), statut_creation=201, statut_envoi=204, corps_erreur="", taille_page=100,
                 total=None):
        self.appels: list[tuple[str, str, dict, bytes | None]] = []
        self.campagnes = list(campagnes)
        self.taille_page = taille_page  # Brevo peut rendre moins que « limit »
        self.total = total
        self.statut_creation = statut_creation
        self.statut_envoi = statut_envoi
        self.corps_erreur = corps_erreur

    def __call__(self, methode, url, entetes, corps=None):
        self.appels.append((methode, url, entetes, corps))
        if methode == "GET":
            debut = int(re.search(r"offset=(\d+)", url).group(1))
            lot = self.campagnes[debut:debut + self.taille_page]
            total = len(self.campagnes) if self.total is None else self.total
            return 200, json.dumps({"campaigns": lot, "count": total})
        if url.endswith("/sendNow"):
            return self.statut_envoi, self.corps_erreur
        return self.statut_creation, json.dumps({"id": 42}) if self.statut_creation == 201 else self.corps_erreur


@pytest.fixture
def edition(tmp_path):
    chemin = tmp_path / "veille" / "2027-01-11.md"
    chemin.parent.mkdir()
    chemin.write_text(rediger.rediger_edition([point(jo(55201875, date(2027, 1, 5), "Arrêté <b>du</b> 4 janvier"))],
                                              date(2027, 1, 11)), encoding="utf-8")
    return chemin


def test_envoi_cree_puis_envoie(edition, env_brevo):
    brevo = FauxBrevo(campagnes=[{"id": i, "name": f"autre-{i}"} for i in range(150)])
    assert envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo) == "42"
    methodes = [(a[0], a[1].split("?")[0]) for a in brevo.appels]
    assert methodes == [("GET", envoyer.URL_CAMPAGNES), ("GET", envoyer.URL_CAMPAGNES),
                        ("POST", envoyer.URL_CAMPAGNES), ("POST", f"{envoyer.URL_CAMPAGNES}/42/sendNow")]
    assert all(a[2]["api-key"] == CLE_BREVO for a in brevo.appels)
    corps = json.loads(brevo.appels[2][3])
    assert corps["recipients"] == {"listIds": [12]} and corps["name"] == "veille-2027-01-11-pilotes"
    assert f'href="{URL_JO}JORFTEXT000055201875"' in corps["htmlContent"]


def test_garde_anti_doublon(edition, env_brevo):
    brevo = FauxBrevo(campagnes=[{"id": 7, "name": "veille-2027-01-11-pilotes"}])
    with pytest.raises(envoyer.ErreurEnvoi, match="veille-2027-01-11-pilotes"):
        envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo)
    assert all(a[0] == "GET" for a in brevo.appels)  # rien de créé, rien d'envoyé
    # La même édition reste envoyable à l'autre liste (nom de campagne différent).
    assert envoyer.envoyer_edition(edition, "public", test=False, requeter=FauxBrevo(
        campagnes=[{"id": 7, "name": "veille-2027-01-11-pilotes"}])) == "42"


@pytest.mark.parametrize("variable", ["BREVO_API_KEY", "BREVO_LISTE_PILOTES", "VEILLE_EXPEDITEUR_EMAIL",
                                      "VEILLE_EXPEDITEUR_NOM"])
def test_variable_brevo_manquante(edition, env_brevo, monkeypatch, variable):
    monkeypatch.delenv(variable)
    brevo = FauxBrevo()
    with pytest.raises(envoyer.ErreurEnvoi, match=variable):
        envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo)
    assert brevo.appels == []


def test_liste_inconnue_ou_numero_invalide(edition, env_brevo, monkeypatch):
    with pytest.raises(envoyer.ErreurEnvoi, match="pilotes"):
        envoyer.envoyer_edition(edition, "tous", test=True)
    monkeypatch.setenv("BREVO_LISTE_PUBLIC", "liste-publique")
    with pytest.raises(envoyer.ErreurEnvoi, match="BREVO_LISTE_PUBLIC"):
        envoyer.envoyer_edition(edition, "public", test=True)


def test_ni_cle_ni_adresse_dans_les_erreurs_et_journaux(edition, env_brevo, capsys):
    bavard = json.dumps({"code": "invalid_parameter",
                         "message": f"sender {EXPEDITEUR} invalide, cle {CLE_BREVO}, contact a.b@exemple.invalid"})
    for brevo in (FauxBrevo(statut_creation=400, corps_erreur=bavard), FauxBrevo(statut_envoi=400, corps_erreur=bavard)):
        with pytest.raises(envoyer.ErreurEnvoi) as err:
            envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo)
        message = str(err.value)
        assert CLE_BREVO not in message and EXPEDITEUR not in message and "a.b@exemple.invalid" not in message
        assert "invalid_parameter" in message
    sortie = capsys.readouterr()
    assert CLE_BREVO not in sortie.out + sortie.err and "@" not in sortie.out + sortie.err


def test_envoi_qui_echoue_apres_creation_le_dit(edition, env_brevo):
    with pytest.raises(envoyer.ErreurEnvoi, match="42") as err:
        envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=FauxBrevo(statut_envoi=400))
    assert "doublon" in str(err.value)


def test_edition_hors_lundi_refusee(tmp_path, env_brevo):
    chemin = tmp_path / "2027-01-12.md"
    chemin.write_text("# Édition\n", encoding="utf-8")
    with pytest.raises(envoyer.ErreurEnvoi, match="lundi"):
        envoyer.envoyer_edition(chemin, "pilotes", test=True)


def test_markdown_en_html():
    html = envoyer.markdown_en_html(
        "# Titre\n\nTexte avec <script>x</script> et **gras**, [lien](https://exemple.invalid/a?b=1&c=2), "
        "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055201875.\n\n- un\n- deux\n\n---\n\n"
        "Accolades {{ contact.EMAIL }} et crochet échappé \\[x\\]."
    )
    assert "<h1>Titre</h1>" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<strong>gras</strong>" in html
    assert '<a href="https://exemple.invalid/a?b=1&amp;c=2">lien</a>' in html
    assert ('<a href="https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055201875">'
            "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055201875</a>.") in html
    assert "<ul><li>un</li><li>deux</li></ul>" in html and "<hr>" in html
    assert "{{" not in html and "[x]" in html


def test_main_envoyer_lit_les_fichiers_ajoutes(tmp_path, env_brevo, monkeypatch, capsys):
    (tmp_path / "veille").mkdir()
    (tmp_path / "veille" / "2027-01-11.md").write_text(
        rediger.rediger_edition([point(jo(1, date(2027, 1, 5), "Arrêté"))], date(2027, 1, 11)), encoding="utf-8")
    ajoutes = tmp_path / "ajoutes.txt"
    ajoutes.write_text("veille/2027-01-11.md\nLISEZMOI.md\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(envoyer, "requeter", FauxBrevo())
    assert envoyer.main(["--liste", "pilotes", "--ajoutes", str(ajoutes)]) == 0
    sortie = capsys.readouterr()
    assert "veille-2027-01-11-pilotes" in sortie.err and "42" in sortie.err
    assert CLE_BREVO not in sortie.err + sortie.out and "@" not in sortie.err + sortie.out


# --- Tâches GitHub ------------------------------------------------------------------

def _workflow(nom: str) -> dict:
    donnees = yaml.safe_load((RACINE / ".github" / "workflows" / nom).read_text(encoding="utf-8"))
    donnees["on"] = donnees.pop(True, donnees.get("on"))  # YAML 1.1 lit « on » comme vrai
    return donnees


def test_workflow_veille():
    wf = _workflow("veille.yml")
    assert wf["on"]["schedule"] == [{"cron": "0 5 * * 1"}]
    assert set(wf["on"]["workflow_dispatch"]["inputs"]) == {"du", "au"}
    texte = (RACINE / ".github" / "workflows" / "veille.yml").read_text(encoding="utf-8")
    assert "--semaine-precedente --a-partir-du 2027-01-04" in texte
    assert "vars.VEILLE_RELECTEUR" in texte and "ORIAS" in texte
    assert "c'est l'objet du mail" not in texte and "ne change que le corps du mail" in texte
    # Une semaine déjà proposée est repérée avant la rédaction : aucune dépense Claude à la relance.
    assert texte.index("--lister") < texte.index("git ls-remote") \
        < texte.index('python -m outils.veille "${args[@]}" --notes "$RUNNER_TEMP/notes" > "$sortie"')
    # Les textes écartés vont au corps de la demande de chaque édition, jamais dans l'édition.
    assert 'cat "$RUNNER_TEMP/notes/$nom.md" >> "$corps"' in texte and '--body-file "$corps"' in texte
    assert "textes écartés listés plus bas" in texte and "« En bref »" in texte
    for secret in ("PISTE_CLIENT_ID", "PISTE_CLIENT_SECRET", "ANTHROPIC_API_KEY"):
        assert f"${{{{ secrets.{secret} }}}}" in texte
    assert wf.get("permissions") == {}
    [job] = wf["jobs"].values()
    assert job["permissions"] == {"contents": "write", "pull-requests": "write", "issues": "write"}


def test_workflow_veille_ticket_pour_les_ecartes_d_une_semaine_sans_edition(tmp_path):
    [job] = _workflow("veille.yml")["jobs"].values()
    noms = [e.get("name", "") for e in job["steps"]]
    signaler = noms.index("Signaler les textes écartés des semaines sans édition")
    proposer = noms.index("Proposer chaque édition en demande de modification")
    # Après les demandes de modification, sans continue-on-error : un ticket raté rend le lancement rouge,
    # les demandes déjà proposées restent.
    assert noms.index("Rédiger les éditions") < proposer < signaler == len(noms) - 1
    assert "continue-on-error" not in job["steps"][signaler]
    assert job["steps"][signaler]["env"]["RELECTEUR"] == "${{ vars.VEILLE_RELECTEUR }}"
    script = job["steps"][signaler]["run"]
    # gh factice : note chaque appel. Semaine du 16/11 avec édition, semaine du 23/11 sans édition.
    (tmp_path / "bin").mkdir()
    gh = tmp_path / "bin" / "gh"
    gh.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$RUNNER_TEMP/gh.txt"\n', encoding="utf-8")
    gh.chmod(0o755)
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "2026-11-16.md").write_text("## Écartés par le code\n", encoding="utf-8")
    (tmp_path / "notes" / "2026-11-23.md").write_text("## Écartés après lecture\n", encoding="utf-8")
    (tmp_path / "editions.txt").write_text("/depot/veille/2026-11-16.md\n", encoding="utf-8")
    env = {"PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin", "RUNNER_TEMP": str(tmp_path), "RELECTEUR": ""}
    sortie = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
    assert sortie.returncode == 0, sortie.stderr
    attendu = ["issue", "create", "--title", "Veille du 2026-11-23 : textes écartés à relire",
               "--body-file", str(tmp_path / "notes" / "2026-11-23.md")]
    assert (tmp_path / "gh.txt").read_text(encoding="utf-8").splitlines() == attendu
    # Relecteur réglé : le ticket lui est assigné, comme les demandes de modification.
    (tmp_path / "gh.txt").unlink()
    sortie = subprocess.run(["bash", "-c", script], env=dict(env, RELECTEUR="relectrice"), capture_output=True,
                            text=True)
    assert sortie.returncode == 0, sortie.stderr
    assert (tmp_path / "gh.txt").read_text(encoding="utf-8").splitlines() == attendu + ["--assignee", "relectrice"]
    # gh en échec : l'étape échoue (lancement rouge).
    gh.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    assert subprocess.run(["bash", "-c", script], env=env, capture_output=True).returncode != 0
    gh.write_text('#!/bin/sh\nprintf "%s\\n" "$@" >> "$RUNNER_TEMP/gh.txt"\n', encoding="utf-8")
    # Aucune note (relance d'une semaine déjà proposée) : rien.
    vide = tmp_path / "vide"
    vide.mkdir()
    (vide / "editions.txt").write_text("", encoding="utf-8")
    assert subprocess.run(["bash", "-c", script], env=dict(env, RUNNER_TEMP=str(vide))).returncode == 0
    assert not (vide / "gh.txt").exists()


def test_workflow_publier_veille():
    wf = _workflow("publier-veille.yml")
    assert wf["on"]["push"]["branches"] == ["construction"]
    texte = (RACINE / ".github" / "workflows" / "publier-veille.yml").read_text(encoding="utf-8")
    assert "git diff --diff-filter=A --name-only HEAD^ HEAD" in texte
    assert "vars.VEILLE_LISTE" in texte and "${{ secrets.BREVO_API_KEY }}" in texte
    [job] = wf["jobs"].values()
    assert job["permissions"] == {"contents": "read"}
    checkout = next(e for e in job["steps"] if str(e.get("uses", "")).startswith("actions/checkout"))
    assert checkout["with"]["fetch-depth"] == 2
    assert "Rebase and merge" in texte and "squash" in texte


def _etape_modifiees() -> str:
    [job] = _workflow("publier-veille.yml")["jobs"].values()
    return next(e for e in job["steps"] if e.get("id") == "modifiees")["run"]


def test_publier_veille_signale_une_edition_modifiee_sans_ajout(tmp_path):
    script = _etape_modifiees()
    edition = tmp_path / "veille" / "2027-01-11.md"
    edition.parent.mkdir()
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "base")
    # Édition ajoutée par le dernier commit (fusion ou squash) : pas d'alerte, elle part normalement.
    edition.write_text("# Édition\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "ajout")
    sortie = subprocess.run(["bash", "-c", script], cwd=tmp_path, capture_output=True, text=True)
    assert sortie.returncode == 0 and "::warning::" not in sortie.stdout
    # Dernier commit qui ne fait que corriger l'édition (« Rebase and merge » d'une demande à 2 commits) : alerte.
    edition.write_text("# Édition corrigée\n", encoding="utf-8")
    _git(tmp_path, "commit", "-q", "-am", "correction")
    sortie = subprocess.run(["bash", "-c", script], cwd=tmp_path, capture_output=True, text=True)
    assert sortie.returncode == 0
    assert "::warning::" in sortie.stdout and "veille/2027-01-11.md" in sortie.stdout
    assert "pas envoyée" in sortie.stdout


def test_adresse_avec_parentheses_reste_un_lien():
    element = Element(source="ACPR : publications", date=date(2027, 1, 6), titre="Recommandation (Assurance)",
                      url=f"{URL_ACPR}recommandation-(2027) v2", extrait="")
    html = envoyer.markdown_en_html(rediger.rediger_edition([point(element)], date(2027, 1, 11)))
    assert f'href="{URL_ACPR}recommandation-%282027%29%20v2"' in html


def test_option_dossier(tmp_path, identifiants_piste, dossier_par_defaut):
    ailleurs = tmp_path / "rejeu"
    elements = [jo(1, date(2026, 11, 3), "Arrêté à garder")]
    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-08", "--sans-acpr", "--dossier", str(ailleurs)],
                          aujourdhui=date(2026, 12, 9), client=FauxClient(),
                          requeter=FauxLegifrance(), collecter=lambda du, au, sans: elements)
    assert code == 0
    assert [p.name for p in ailleurs.iterdir()] == ["2026-11-09.md"]
    assert not dossier_par_defaut.exists()


# --- Relecture, tour 1 -------------------------------------------------------------

TEXTE_DELAIS = (
    "Article 1er : le présent arrêté entre en vigueur le lendemain de sa publication. "
    "Article 2 : les intermédiaires déclarent leurs données au plus tard le 30/06/2027. "
    "Article 3 : le barème de l'annexe s'applique à compter du 11 mars 2027. "
    "Article 4 : un rapport est remis le 2027-09-15. "
    "Article 5 : les contrats sont adaptés avant le 1 octobre 2027."
)


def _redaction(echeance=None, passage="", a_faire="Déclarer tes données.", *, nature="auto", statut="incertain",
               passage_a_faire="", pour=True, publics="", raison="vise les intermédiaires"):
    """Sortie de rédaction complète (schéma SCHEMA_REDACTION). Une date a par défaut la nature « date_limite »."""
    return {"pour_les_intermediaires": pour, "publics_vises": publics, "raison": raison,
            "ce_qui_sort": "Un arrêté sort.", "ce_que_ca_change": "Les règles changent.",
            "statut_a_faire": statut, "passage_a_faire": passage_a_faire, "a_faire": a_faire,
            "echeance": echeance, "nature_date": ("date_limite" if echeance else None) if nature == "auto" else nature,
            "passage_echeance": passage}


@pytest.mark.parametrize("echeance, passage, attendue", [
    ("2027-06-30", "de", None),  # passage présent dans le texte, mais il n'écrit pas la date
    ("2026-12-04", "le lendemain de sa publication", None),  # date calculée par le modèle
    ("2027-03-01", "à compter du 11 mars 2027", None),  # « 1 mars 2027 » n'est qu'un morceau de « 11 mars 2027 »
    ("2027-06-30", "au plus tard le 30/06/2027", date(2027, 6, 30)),
    ("2027-03-11", "à compter du 11 mars 2027", date(2027, 3, 11)),
    ("2027-09-15", "un rapport est remis le 2027-09-15", date(2027, 9, 15)),
    ("2027-10-01", "avant le 1 octobre 2027", date(2027, 10, 1)),
])
def test_echeance_gardee_seulement_si_le_passage_ecrit_la_date(identifiants_piste, echeance, passage, attendue):
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")],
                      client=FauxClient(redaction=_redaction(echeance, passage)),
                      requeter=FauxLegifrance(articles=[{"num": "1er", "content": f"<p>{TEXTE_DELAIS}</p>"}]),
                      compteur=trier.Compteur(10_000_000)).points
    # 10c : l'article cité parle aussi d'entrée en vigueur, mais la phrase qui porte la date n'a aucune forme
    # verbale d'entrée en vigueur : l'étiquette reste celle de la nature, la date sert au classement.
    assert p.echeance == attendue
    assert (p.etat_date, p.citation and p.citation.article) == (
        ("date_limite", "1er") if attendue else ("a_verifier", None))


def test_consigne_redaction_sans_calcul_de_date_ni_adresse():
    consigne = trier.CONSIGNE_REDACTION
    assert "délai qu'il fixe" not in consigne
    assert "ne calcule jamais" in consigne.casefold()
    assert "adresse web" in consigne


def test_acpr_a_faire_et_echeance_imposes_par_le_code():
    publication = acpr(date(2027, 1, 8), "Recommandation à garder du 8 janvier 2027")
    client = FauxClient(redaction=_redaction("2027-01-08", "du 8 janvier 2027", a_faire="Mets à jour tes documents."))
    [p] = trier.trier([publication], client=client, requeter=Interdit(), compteur=trier.Compteur(10_000_000)).points
    assert p.a_faire == trier.A_VERIFIER and p.echeance is None
    assert p.ce_que_ca_change == "Les règles changent."


def test_nul_isole_ne_bloque_pas_la_conversion():
    import threading

    resultat = {}
    fil = threading.Thread(daemon=True, target=lambda: resultat.update(
        html=envoyer.markdown_en_html("a\x00b et un faux repère \x001\x00 ici")))
    fil.start()
    fil.join(5)
    assert not fil.is_alive(), "markdown_en_html ne rend pas la main sur un caractère NUL"
    assert "html" in resultat, "markdown_en_html a levé une erreur"
    assert "\x00" not in resultat["html"] and "<p>ab et un faux repère 1 ici</p>" in resultat["html"]


def test_erreur_api_claude_arrete_proprement(tmp_path, monkeypatch, identifiants_piste, capsys):
    import anthropic

    cle = "cle-anthropic-de-test-0000"
    monkeypatch.setenv("ANTHROPIC_API_KEY", cle)

    class Panne(FauxClient):
        def create(self, **demande):
            raise anthropic.APIConnectionError(message=f"connexion perdue ({cle})", request=None)

    code = principal.main(["--du", "2026-11-02", "--au", "2026-11-08", "--sans-acpr"], aujourdhui=date(2026, 12, 9),
                          client=Panne(), requeter=FauxLegifrance(),
                          collecter=lambda du, au, sans: [jo(1, date(2026, 11, 3), "Arrêté à garder")],
                          dossier=tmp_path)
    assert code == 1
    erreurs = capsys.readouterr().err
    assert "arrêtée." in erreurs and "APIConnectionError" in erreurs
    assert cle not in erreurs and "Traceback" not in erreurs
    assert list(tmp_path.iterdir()) == []


def test_garde_anti_doublon_suit_le_total_annonce(edition, env_brevo):
    campagnes = [{"id": i, "name": f"autre-{i}"} for i in range(110)] + [{"id": 999, "name": "veille-2027-01-11-pilotes"}]
    brevo = FauxBrevo(campagnes=campagnes, taille_page=50)  # pages de 50 alors que limit=100
    with pytest.raises(envoyer.ErreurEnvoi, match="existe déjà"):
        envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo)
    assert [a[0] for a in brevo.appels] == ["GET", "GET", "GET"]


def test_liste_des_campagnes_incomplete_refusee(edition, env_brevo):
    brevo = FauxBrevo(campagnes=[{"id": i, "name": f"autre-{i}"} for i in range(10)], total=20)
    with pytest.raises(envoyer.ErreurEnvoi, match="incomplète"):
        envoyer.envoyer_edition(edition, "pilotes", test=False, requeter=brevo)
    assert all(a[0] == "GET" for a in brevo.appels)


def test_lister_les_lundis_sans_rien_faire(tmp_path, capsys):
    rien = dict(client=Interdit(), requeter=Interdit(), collecter=Interdit(), dossier=tmp_path)
    assert principal.main(["--semaine-precedente", "--lister"], aujourdhui=date(2027, 1, 13), **rien) == 0
    assert capsys.readouterr().out.split() == ["2027-01-11"]
    assert principal.main(["--du", "2026-11-02", "--au", "2026-11-22", "--lister"],
                          aujourdhui=date(2026, 12, 9), **rien) == 0
    assert capsys.readouterr().out.split() == ["2026-11-09", "2026-11-16", "2026-11-23"]
    assert principal.main(["--semaine-precedente", "--a-partir-du", "2027-01-11", "--lister"],
                          aujourdhui=date(2026, 12, 14), **rien) == 0
    assert capsys.readouterr().out.split() == []
    assert list(tmp_path.iterdir()) == []


def test_adresses_ecrites_par_le_modele_neutralisees():
    p = trier.Point(element=jo(1, date(2027, 1, 5), "Arrêté"), ce_qui_sort="Un arrêté sort, voir www.exemple.invalid",
                    ce_que_ca_change="Détails sur https://exemple.invalid/piege.", a_faire="Lis http://autre.invalid",
                    echeance=None)
    edition = rediger.rediger_edition([p], date(2027, 1, 11))
    assert "exemple.invalid" not in edition and "autre.invalid" not in edition
    assert edition.count(trier.ADRESSE_RETIREE) == 3
    html = envoyer.markdown_en_html(edition)
    assert re.findall(r'href="([^"]+)"', html) == [f"{URL_JO}JORFTEXT000000000001"]


# --- Corrections du tri après le rejeu de 5 semaines (tâche 10b) ---------------------

TEXTE_REGLES = (
    "Article 1er : les seuils de l'usure applicables à compter du 20 novembre 2026 figurent au tableau. "
    "Article 2 : les intermédiaires en crédit remettent la fiche d'information avant le 31 mars 2027."
)
LUNDI_10B = date(2026, 11, 23)


def _trier_un(redaction, element=None, articles=None):
    element = element or jo(11, date(2026, 11, 19), "Avis à garder sur le seuil de l'usure")
    articles = articles or [{"num": "1er", "content": f"<p>{TEXTE_REGLES}</p>"}]
    return trier.trier([element], client=FauxClient(redaction=redaction), requeter=FauxLegifrance(articles=articles),
                       compteur=trier.Compteur(10_000_000))


def _fixture(nom: str) -> dict:
    return json.loads((FIXTURES / nom).read_text(encoding="utf-8"))


def _element_jo(brut: dict, jour: date) -> Element:
    return Element(source="Légifrance : Journal officiel", date=jour, titre=brut["title"],
                   url=f"{URL_JO}{brut['id']}", extrait="")


def _en_bref(edition: str) -> str:
    return edition.split("## En bref", 1)[1].split("\n---", 1)[0]


@pytest.mark.parametrize("nature, echeance, passage, libelle", [
    ("date_limite", "2027-03-31", "avant le 31 mars 2027", "Échéance"),
    ("debut_regle_lecteur", "2026-11-20", "applicables à compter du 20 novembre 2026", "À partir du"),
    ("date_d_effet_ou_vigueur", "2026-11-25", "entre en vigueur le 25 novembre 2026", "Entrée en vigueur"),
])
def test_c1_bloc_date_selon_la_nature_de_la_date(identifiants_piste, nature, echeance, passage, libelle):
    contenus = {"1": "Les seuils de l'usure applicables à compter du 20 novembre 2026 figurent au tableau.",
                "2": "Les intermédiaires en crédit remettent la fiche d'information avant le 31 mars 2027.",
                "3": "Le présent arrêté entre en vigueur le 25 novembre 2026."}
    articles = [{"num": numero, "content": f"<p>{contenu}</p>"} for numero, contenu in contenus.items()]
    [p] = _trier_un(_redaction(echeance, passage, nature=nature), articles=articles).points
    edition = rediger.rediger_edition([p], LUNDI_10B)
    # Tour 4 : le code n'écrit plus la date, il cite l'article entier qui porte le passage.
    numero = {"date_limite": "2", "debut_regle_lecteur": "1", "date_d_effet_ou_vigueur": "3"}[nature]
    assert f"**{libelle}** (article {numero}) : « {contenus[numero]} »" in edition
    assert p.ce_que_ca_change == "Les règles changent." and "Prend effet" not in edition
    assert sum(edition.count(f"**{l}**") for l in rediger.LIBELLES_DATE.values()) == 1
    if nature == "date_d_effet_ou_vigueur":
        [refusee] = _trier_un(_redaction("2026-11-21", passage, nature=nature), articles=articles).points
        assert refusee.ce_que_ca_change == "Les règles changent."
        assert "**Entrée en vigueur** : à lire dans le texte." in rediger.rediger_edition([refusee], LUNDI_10B)
        assert "« date_d_effet_ou_vigueur » : seulement la date d'effet ou d'entrée en vigueur" \
            in trier.CONSIGNE_REDACTION and "N'écris aucune date dans ce_qui_sort" in trier.CONSIGNE_REDACTION
    assert trier.SCHEMA_REDACTION["properties"]["nature_date"]["anyOf"][0]["enum"] == list(trier.NATURES_DATE)


def test_article_d_entree_en_vigueur_cherche_seulement_si_le_passage_parle_d_effet_ou_de_vigueur(identifiants_piste):
    texte = ("Article 1 Les établissements de crédit transmettent leur rapport annuel à l'Autorité avant le "
             "30 juin 2027. Article 2 Le présent arrêté entre en vigueur le lendemain de sa publication.")
    redaction = dict(_redaction("2027-06-30", "avant le 30 juin 2027", nature="date_d_effet_ou_vigueur"),
                     ce_que_ca_change="Le texte entre en vigueur le lendemain de sa publication")
    [p] = _trier_un(redaction, articles=[{"num": "1", "content": f"<p>{texte}</p>"}]).points
    assert p.ce_que_ca_change == "Le texte entre en vigueur le lendemain de sa publication"
    assert p.citation == trier.Citation() and p.echeance is None
    assert "**Entrée en vigueur** : à lire dans le texte." in rediger.rediger_edition([p], LUNDI_10B)


def test_dates_ecrites_par_le_modele_retirees_du_texte_redige(tmp_path, identifiants_piste, capsys):
    redaction = _redaction(
        statut="le_texte_impose", passage_a_faire="remettent la fiche d'information avant le 31 mars 2027",
        a_faire="Remets la fiche avant le 31/03/2027, puis relance le 15/04/2027.")
    redaction.update(ce_qui_sort="Avis publié le 19 novembre 2026",
                     ce_que_ca_change="Les seuils s'appliquent dès le 20 novembre 2026, puis à compter du "
                                      "1er mars 2027.")
    [p] = _trier_un(redaction).points
    # Tour 5 : écrite ou non dans le texte, aucune date du modèle ne reste (le titre n'en porte pas ici).
    voir = "(date : voir le texte)"
    assert p.ce_qui_sort == f"Avis publié le {voir}"
    assert p.ce_que_ca_change == f"Les seuils s'appliquent dès le {voir}, puis à compter du {voir}."
    assert p.a_faire == f"Remets la fiche avant le {voir}, puis relance le {voir}."
    retirees = "19 novembre 2026, 20 novembre 2026, 1er mars 2027, 31/03/2027, 15/04/2027"
    assert ", ".join(p.dates_retirees) == retirees
    edition = rediger.rediger_edition([p], LUNDI_10B)
    redige = [ligne for ligne in edition.splitlines() if ligne.startswith(("## 1.", "**Ce que", "**À faire"))]
    assert len(redige) == 3 and not any(trier.RE_DATE_ECRITE.search(ligne) for ligne in redige)
    assert edition.count(voir) == 5
    notes = rediger.notes_relecture([], [], [p])
    assert notes.split("## Dates retirées du texte rédigé", 1)[1].strip().splitlines()[-1] == (
        f"- {rediger._lien(p)} : {retirees}.")
    sans = rediger.notes_relecture([], [], [_trier_un(_redaction()).points[0]])
    assert sans.split("## Dates retirées du texte rédigé", 1)[1].strip().endswith("\n\nAucune.")
    # De bout en bout : la note de la semaine liste les dates retirées, l'édition n'en porte aucune.
    code = principal.main(["--du", "2026-11-16", "--au", "2026-11-22", "--sans-acpr", "--notes", str(tmp_path / "n")],
                          aujourdhui=date(2026, 12, 9), client=FauxClient(redaction=redaction),
                          requeter=FauxLegifrance(articles=[{"num": "1er", "content": f"<p>{TEXTE_REGLES}</p>"}]),
                          collecter=lambda du, au, sans: [jo(11, date(2026, 11, 19), "Avis à garder sur l'usure")],
                          dossier=tmp_path / "editions")
    assert code == 0
    assert retirees in (tmp_path / "n" / "2026-11-23.md").read_text(encoding="utf-8")
    publiee = (tmp_path / "editions" / "2026-11-23.md").read_text(encoding="utf-8")
    assert "1er mars 2027" not in publiee and "31/03/2027" not in publiee


TITRE_DATES = "Arrêté du 12 novembre 2026 relatif à l'article L. 312-1 du code de la consommation"
VOIR = "(date : voir le texte)"


@pytest.mark.parametrize("champ, attendu", [
    # Date du titre officiel, sous toute forme complète : gardée. Ce qui n'est pas une date : gardé.
    ("l'arrêté du 12 novembre 2026", None), ("l'arrêté n° 2026-9 du 12 novembre 2026", None),
    ("le 12 novembre 2026", f"le {VOIR}"), ("le 12/11/2026", f"le {VOIR}"), ("le 2026-11-12", f"le {VOIR}"),
    ("article L. 312-1 du code", None), ("article L. 312-12 juin", None), ("dans les 15 sept jours", None),
    ("l'article L. 312-12-1 du code", None), ("les 2/3 des contrats", None),
    # Sondes du relecteur (dates.py, dates3.py) : toute autre date est remplacée, la ponctuation reste.
    ("dès le 1er mars 2027", f"dès le {VOIR}"), ("dès le 1 mars 2027", f"dès le {VOIR}"),
    ("dès le 01/03/2027", f"dès le {VOIR}"), ("dès le 2027-03-01", f"dès le {VOIR}"), ("le 01.03.2027", f"le {VOIR}"),
    ("le 30 juin 2027", f"le {VOIR}"), ("au 1er juillet", f"au {VOIR}"), ("en mars 2027", f"en {VOIR}"),
    ("à partir de juillet 2028", f"à partir de {VOIR}"), ("le 1er juil. 2028", f"le {VOIR}"),
    ("le 1er janv. 2028", f"le {VOIR}"), ("le 1er Mars 2029", f"le {VOIR}"), ("le 31 février 2027", f"le {VOIR}"),
    ("le 29/02/2027", f"le {VOIR}"), ("relance le 15/04/2027.", f"relance le {VOIR}."),
    ("décret n° 2026-1234 du 5 mars 2026", f"décret n° 2026-1234 du {VOIR}"),
    ("le 1er juil 2028", f"le {VOIR}"), ("le 01-03-2027", f"le {VOIR}"), ("le 1/3/27", f"le {VOIR}"),
    ("le 30/06/27", f"le {VOIR}"), ("le 1er sept 2028", f"le {VOIR}"), ("le 1er déc 2027", f"le {VOIR}"),
    ("le 1er dec 2027", f"le {VOIR}"), ("le 30/02/27", f"le {VOIR}"),
    # La date du titre sans son année, ou son seul mois : une autre mention, remplacée.
    ("le 12 novembre", f"le {VOIR}"), ("en novembre 2026", f"en {VOIR}"),
])
def test_formes_de_date_retirees_sauf_celle_du_titre(champ, attendu):
    controle, retirees = trier._sans_dates(champ, trier._dates_du_titre(TITRE_DATES), VOIR)
    assert controle == (attendu or champ)
    assert bool(retirees) == (attendu is not None)
    assert trier.DATE_VOIR_TEXTE == VOIR


def test_adresse_retiree_avant_le_controle_des_dates(identifiants_piste):
    # Une date d'adresse n'est ni remplacée dans l'adresse, ni signalée au relecteur.
    assert trier._sans_dates("voir https://www.legifrance.gouv.fr/jorf/2026-11-19/x pour", set(), VOIR) == (
        "voir adresse retirée pour", [])
    redaction = dict(_redaction(), ce_que_ca_change="Détails sur https://www.legifrance.gouv.fr/jorf/2026-11-19/x.")
    [p] = _trier_un(redaction).points
    assert p.ce_que_ca_change == "Détails sur adresse retirée." and p.dates_retirees == ()
    assert "voir le texte)/x" not in rediger.rediger_edition([p], LUNDI_10B)
    assert rediger.notes_relecture([], [], [p]).rstrip().endswith("Aucune.")


DECRET_LENDEMAIN = ("Décret n° 2026-1100 du 17 novembre 2026 relatif à l'information des emprunteurs\n\nArticle 1 Les "
                    "intermédiaires en crédit remettent la fiche à l'emprunteur. Article 2 Le présent décret entre en "
                    "vigueur le lendemain de sa publication au Journal officiel de la République française.")
POINT_BASE = {"pour_les_intermediaires": True, "publics_vises": "", "raison": "r", "ce_qui_sort": "Décret",
              "statut_a_faire": "incertain", "passage_a_faire": "", "a_faire": "", "echeance": None,
              "nature_date": None, "passage_echeance": ""}


def _point(texte: str, **champs) -> trier.Point:
    element = Element("Légifrance : Journal officiel", date(2026, 11, 19), "Décret n° 2026-1100",
                      f"{URL_JO}JORFTEXT000000000001", "")
    return trier._point(element, dict(POINT_BASE, **champs), trier.TexteFourni(texte, integral=True), "q")


def test_date_de_publication_plus_exemptee():
    # Texte en vigueur « le lendemain de sa publication », publié le 19 : « dès le 19 novembre » est faux.
    p = _point(DECRET_LENDEMAIN, ce_que_ca_change="La règle s'applique dès le 19 novembre 2026.")
    assert p.ce_que_ca_change == "La règle s'applique dès le (date : voir le texte)."
    assert p.dates_retirees == ("19 novembre 2026",)
    assert "sauf la date du titre officiel qui désigne l'acte" in trier.CONSIGNE_REDACTION


@pytest.mark.parametrize("article, passage, cite", [
    # Sondes du relecteur (point2.py, tour 3) : « à cet effet », « contrats en vigueur au » et les formes
    # plurielles n'ouvrent pas la porte ; l'article n'est alors ni cité ni nommé.
    ("Les établissements transmettent à cet effet leur rapport avant le 30 juin 2027.",
     "transmettent à cet effet leur rapport avant le 30 juin 2027", False),
    ("Les contrats en vigueur au 31 décembre 2027 sont déclarés.", "Les contrats en vigueur au 31 décembre 2027", False),
    ("Les articles 1 et 2 entrent en vigueur le 1er juillet 2027.", "entrent en vigueur le 1er juillet 2027", False),
    # Passage d'effet : l'article est cité en entier, condition comprise (tour 4), sans phrase du code.
    ("Le présent arrêté entre en vigueur le 1er juillet 2027, après l'avis prévu à l'art. 5, sauf pour les contrats "
     "en cours.", "entre en vigueur le 1er juillet 2027", True),
    ("La date d'effet du présent arrêté est fixée au 1er juillet 2027.",
     "La date d'effet du présent arrêté est fixée au 1er juillet 2027", True),
])
def test_entree_en_vigueur_citee_seulement_si_le_passage_parle_d_effet_ou_de_vigueur(article, passage, cite):
    p = _point(f"Arrêté du 1er décembre 2026\n\nArticle 3\n{article}",
               ce_que_ca_change="Les règles changent pour les banques",
               echeance=trier._date_ecrite(trier.RE_DATE_ECRITE.search(passage))[1].isoformat(),
               nature_date="date_d_effet_ou_vigueur", passage_echeance=passage)
    assert p.ce_que_ca_change == "Les règles changent pour les banques"
    assert p.echeance is None and p.etat_date == "date_d_effet_ou_vigueur"
    assert p.citation == (trier.Citation("3", article) if cite else trier.Citation())


def test_c2_textes_fixes_quand_rien_n_est_ecrit_ou_que_c_est_refuse(identifiants_piste, monkeypatch):
    [rien] = _trier_un(_redaction(a_faire="", statut="rien_pour_les_intermediaires")).points
    assert rien.a_faire == "Le texte n'impose rien aux intermédiaires."
    [incertain] = _trier_un(_redaction(a_faire="", statut="incertain")).points
    assert incertain.a_faire == "À vérifier dans le texte"
    # Texte lu en entier, aucune date proposée, passage vide : c'est dit, pas « à vérifier ».
    assert "**Échéance.** Pas de date fixe dans le texte." in rediger.rediger_edition([incertain], LUNDI_10B)
    # Date refusée par le contrôle (passage absent du texte) : à vérifier.
    [refusee] = _trier_un(_redaction("2027-06-30", "au plus tard le 30 juin 2027", a_faire="")).points
    assert refusee.echeance is None
    assert "**Échéance.** À vérifier dans le texte" in rediger.rediger_edition([refusee], LUNDI_10B)
    # Texte tronqué : la suite non lue peut porter une date ou une obligation, rien n'est affirmé.
    monkeypatch.setattr(trier, "TEXTE_MAX", 50)
    [tronque] = _trier_un(_redaction(a_faire="", statut="rien_pour_les_intermediaires")).points
    assert tronque.a_faire == trier.A_VERIFIER
    assert "**Échéance.** À vérifier dans le texte" in rediger.rediger_edition([tronque], LUNDI_10B)


def test_c3_a_faire_garde_seulement_si_le_passage_qui_l_impose_est_recopie(identifiants_piste):
    invente = _redaction(statut="le_texte_impose", a_faire="Vérifie les contrats de ton portefeuille.",
                         passage_a_faire="les intermédiaires vérifient leur portefeuille")
    [p] = _trier_un(invente).points
    assert p.a_faire == trier.A_VERIFIER and not p.impose
    cite = _redaction(statut="le_texte_impose", a_faire="Remets la fiche d'information avant le 31 mars 2027.",
                      passage_a_faire="les  intermédiaires en crédit remettent la fiche d’information")
    [p] = _trier_un(cite).points  # espaces et apostrophe typographique : mêmes formes que passage_echeance
    assert p.a_faire == "Remets la fiche d'information avant le (date : voir le texte)." and p.impose
    [p] = _trier_un(_redaction(statut="le_texte_impose", a_faire="Agis.", passage_a_faire="les")).points
    assert p.a_faire == trier.A_VERIFIER  # un mot isolé ne porte pas une obligation
    assert "reformule ce passage dans a_faire sans rien y ajouter" in trier.CONSIGNE_REDACTION


def test_c4_pas_de_voies_de_recours_des_personnes_visees_dans_a_faire():
    consigne = trier.CONSIGNE_REDACTION
    assert "Ne mets jamais dans a_faire les voies de recours" in consigne and "mesure individuelle" in consigne


def test_c5_gel_des_avoirs_ecarte_par_le_code_sans_appel(identifiants_piste):
    brut = _fixture("legifrance_gel.json")
    gel = _element_jo(brut, date(2026, 11, 28))
    gel_562_3 = jo(55063915, date(2026, 11, 4), "Arrêté du 3 novembre 2026 portant application des articles "
                   "L. 562-3 et suivants du code monétaire et financier")
    # Code de l'environnement, L. 562-1 et suivants : plans de prévention des risques naturels, pas un gel.
    pprn = jo(77, date(2026, 11, 4), "Arrêté du 2 novembre 2026 portant application de l'article L. 562-1 du code "
              "de l'environnement")
    assert not trier.est_gel(pprn)
    seuls = trier.trier([gel, gel_562_3], client=Interdit(), requeter=Interdit())
    assert seuls == trier.Tri(ecartes_code=[trier.Ecarte(gel, "arrêté de gel des avoirs"),
                                            trier.Ecarte(gel_562_3, "arrêté de gel des avoirs")])
    # Mêlé à un autre texte : jamais montré au tri, jamais lu, absent de l'édition, listé pour le relecteur.
    autre = jo(11, date(2026, 11, 27), "Arrêté à garder")
    client = FauxClient(garder=lambda titre: True)
    piste = FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)})
    tri = trier.trier([gel, autre], client=client, requeter=piste, compteur=trier.Compteur(10_000_000))
    assert all("562" not in a["messages"][0]["content"] for a in client.appels)
    assert [a[2]["textCid"] for a in piste.appels if a[2]] == ["JORFTEXT000000000011"]
    edition = rediger.rediger_edition(tri.points, date(2026, 11, 30), en_bref=tri.en_bref)
    assert gel.url not in edition and "gel" not in edition.casefold()
    notes = rediger.notes_relecture(tri.ecartes_code, tri.ecartes_lecture)
    section = notes.split("## Écartés par le code", 1)[1].split("## Écartés après lecture", 1)[0]
    assert f"[{brut['title']}]({gel.url})" in section


def test_c6_tableau_rendu_une_ligne_par_rangee(identifiants_piste):
    tableau = ('<table border="1"><tr><th><br/>Catégories</th><th>Taux</th><th>Seuil</th></tr>'
               '<tr><td align="left">Prêts-<br/>relais</td><td>4,87 %</td><td>6,49 %</td></tr></table>')
    textes = legifrance.textes_jorf(["JORFTEXT000000000011"],
                                    requeter=FauxLegifrance(articles=[{"num": "1", "content": tableau}]))
    assert "Catégories | Taux | Seuil\nPrêts- relais | 4,87 % | 6,49 %" in textes["JORFTEXT000000000011"]


def test_c6_catastrophe_naturelle_en_bref_avec_les_departements_du_texte_integral(identifiants_piste, monkeypatch):
    monkeypatch.setattr(trier, "TEXTE_MAX", 2_500)  # le Var et les Bouches-du-Rhône sont au-delà de la coupe
    brut = _fixture("legifrance_catnat.json")
    element = _element_jo(brut, date(2026, 11, 15))
    client = FauxClient(garder=lambda titre: True)
    tri = trier.trier([element], client=client, requeter=FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)}),
                      compteur=trier.Compteur(10_000_000))
    assert tri.points == [] and [a["model"] for a in client.appels] == [trier.MODELE_TRI]  # aucune rédaction
    [ligne] = tri.en_bref
    assert ligne.resume == ("Départements des communes reconnues : Aude, Hérault, Pyrénées-Orientales, Var, "
                            "Bouches-du-Rhône.")  # annexe II (Ain, Gard : non reconnues) exclue
    bref = _en_bref(rediger.rediger_edition([], date(2026, 11, 16), en_bref=tri.en_bref))
    assert f"({element.url}), Journal officiel du 15 novembre 2026" in bref and "Arrêté du 13 novembre 2026" in bref
    assert "À faire" not in bref and "Échéance" not in bref and "déclar" not in bref.casefold()


def test_c6_departements_illisibles_renvoient_a_l_annexe(identifiants_piste):
    brut = _fixture("legifrance_catnat.json")
    annexe = brut["sections"][0]["articles"][0]
    fusionnee = annexe["content"].replace('<td align="center"><br/>Var</td><td align="center"><br/>Fréjus</td>',
                                          '<td align="center" colspan="2"><br/>Var : Fréjus</td>', 1)
    assert fusionnee != annexe["content"]
    annexe["content"] = fusionnee
    tri = trier.trier([_element_jo(brut, date(2026, 11, 15))], client=FauxClient(garder=lambda titre: True),
                      requeter=FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)}),
                      compteur=trier.Compteur(10_000_000))
    assert [b.resume for b in tri.en_bref] == ["Départements : voir l'annexe du texte."]
    assert trier.departements_annexe("Article 1er\nAucun tableau.") is None


def test_c6_annexe_coupee_jamais_montree_complete():
    entete = "Département | Commune | Phénomène naturel"
    debut = ["ANNEXE I", "Communes reconnues en état de catastrophe naturelle", entete,
             "Aude | Narbonne | Inondations"]
    non_reconnues = ["Annexe", "ANNEXE II", "Communes non reconnues en état de catastrophe naturelle", entete,
                     "Ain | Fareins | Inondations"]
    suite = ["Annexe", "ANNEXE I (suite)", entete, "Var | Fréjus | Inondations"]
    assert trier.departements_annexe("\n".join(debut + non_reconnues)) == ["Aude"]
    assert trier.departements_annexe("\n".join(debut + non_reconnues + suite)) is None
    assert trier.departements_annexe("\n".join(debut + suite)) is None
    # Suite sans en-tête répété : toujours « voir l'annexe ».
    sans_entete = ["ANNEXE I (suite)", "Var | Fréjus | Inondations"]
    assert trier.departements_annexe("\n".join(debut + non_reconnues + sans_entete)) is None
    assert "n'écris aucun périmètre (communes, départements, personnes, contrats)" in trier.CONSIGNE_REDACTION


def test_c7_decision_acpr_en_bref_par_le_code(identifiants_piste):
    brut = _fixture("legifrance_decision_acpr.json")
    element = _element_jo(brut, date(2026, 11, 5))
    client = FauxClient(garder=lambda titre: True)
    tri = trier.trier([element], client=client, requeter=FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)}),
                      compteur=trier.Compteur(10_000_000))
    assert tri.points == [] and [a["model"] for a in client.appels] == [trier.MODELE_TRI]
    [ligne] = tri.en_bref
    assert ligne.libelle == "Décision de l'ACPR"
    assert ligne.resume == ("Transfert de Mutuelle Exemple Provence vers Exemple Méditerranée mutuelle. "
                            "Date d'effet : 31 décembre 2026.")
    bref = _en_bref(rediger.rediger_edition([], date(2026, 11, 9), en_bref=tri.en_bref))
    assert element.url in bref and "À faire" not in bref and "Échéance" not in bref
    # Phrase d'effet sans date : le lecteur est renvoyé au texte (relecture 10b, tour 3).
    brut["articles"][2]["content"] = "<p><br/>La présente décision entre en vigueur dès sa notification.</p>"
    tri = trier.trier([element], client=FauxClient(garder=lambda titre: True),
                      requeter=FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)}),
                      compteur=trier.Compteur(10_000_000))
    assert tri.en_bref[0].resume == ("Transfert de Mutuelle Exemple Provence vers Exemple Méditerranée mutuelle. "
                                     "Date d'effet : à lire dans le texte.")
    # Condition dans la phrase d'effet : aucune date écrite.
    brut["articles"][2]["content"] = ("<p><br/>Sous réserve de l'approbation de l'autorité belge, la présente décision "
                                      "prend effet à compter du 1er janvier 2027.</p>")
    tri = trier.trier([element], client=FauxClient(garder=lambda titre: True),
                      requeter=FauxLegifrance(fixtures={brut["id"]: json.dumps(brut)}),
                      compteur=trier.Compteur(10_000_000))
    assert tri.en_bref[0].resume == ("Transfert de Mutuelle Exemple Provence vers Exemple Méditerranée mutuelle. "
                                     "Date d'effet : à vérifier dans le texte.")


SIEGE = "dont le siège social est situé à Lyon (69000), 3, rue de l'Exemple"
TITRE_DECISION = ("Décision n° 2026-C-91 du 27 novembre 2026 portant agrément d'une mutuelle et approbation du "
                  "transfert du portefeuille d'opérations d'une mutuelle par voie de fusion-absorption")
A_LIRE_C91 = ("Décision n° 2026-C-91 de l'ACPR (agrément d'une mutuelle et approbation du transfert du portefeuille "
              "d'opérations d'une mutuelle par voie de fusion-absorption) : opérations à lire dans le texte.")


def _article(numero: int, phrase: str) -> dict:
    return {"num": str(numero), "content": f"<p><br/>{phrase}</p>"}


def _transfert(cedant: str, beneficiaire: str, debut: str = "Est approuvé", vers: str = "à") -> str:
    return (f"{debut} le transfert par voie de fusion-absorption du portefeuille d'opérations, avec les droits et "
            f"obligations qui s'y rattachent, de la mutuelle {cedant} (SIREN : 000 000 011), {SIEGE}, {vers} la "
            f"mutuelle {beneficiaire} (SIREN : 000 000 010), {SIEGE}.")


AGREMENT_SANTE = (f"La mutuelle Exemple Santé (SIREN : 000 000 010), {SIEGE}, est agréée pour pratiquer en France les "
                  "opérations relevant des branches suivantes :<br/>1 - Accidents ;<br/>2 - Maladie.")
CADUCITE = f"Est constatée la caducité de l'agrément accordé à la mutuelle Exemple Ancienne, {SIEGE}."
EFFET = "La présente décision prendra effet à compter du 31 décembre 2026."


def _ligne_decision(*phrases: str) -> str:
    """La ligne « En bref » d'une décision ; échoue si Claude est appelé pour autre chose que le tri."""
    client = FauxClient(garder=lambda titre: True)
    tri = trier.trier([jo(91, date(2026, 11, 29), TITRE_DECISION)], client=client,
                      requeter=FauxLegifrance(articles=[_article(n, p) for n, p in enumerate(phrases, 1)], notice=""),
                      compteur=trier.Compteur(10_000_000))
    assert [a["model"] for a in client.appels] == [trier.MODELE_TRI] and tri.points == []
    [ligne] = tri.en_bref
    return ligne.resume


def test_c7_roles_fixes_par_la_phrase_sans_modele():
    assert not hasattr(trier, "CONSIGNE_DECISION") and not hasattr(trier, "SCHEMA_DECISION")


@pytest.mark.parametrize("vers", ["à", "au profit de"])
def test_c7_cedant_et_beneficiaire_lus_a_leur_place(identifiants_piste, vers):
    assert _ligne_decision(_transfert("Exemple Ancienne", "Exemple Santé", vers=vers), EFFET) == \
        "Transfert de Exemple Ancienne vers Exemple Santé. Date d'effet : 31 décembre 2026."


def test_c7_plusieurs_operations_toutes_lues(identifiants_piste):
    assert _ligne_decision(AGREMENT_SANTE, _transfert("Exemple Ancienne", "Exemple Santé"),
                           _transfert("Exemple Tierce", "Exemple Santé", debut="Est également approuvé"),
                           CADUCITE, EFFET) == (
        "Agrément de Exemple Santé ; transfert de Exemple Ancienne vers Exemple Santé ; transfert de Exemple "
        "Tierce vers Exemple Santé. Date d'effet : 31 décembre 2026.")


@pytest.mark.parametrize("phrases", [
    # Liste « Sont approuvés… » (forme de C-57) : jamais lue, même à côté d'un transfert lisible.
    ("Sont approuvés, les transferts d'une partie des portefeuilles de contrats, avec les droits et obligations "
     f"qui s'y rattachent, de :<br/>- la société Exemple A (SIREN : 1), {SIEGE}, à la société Exemple B "
     f"(SIREN : 2), {SIEGE} ;<br/>- la société Exemple C (SIREN : 3), {SIEGE}, à la société Exemple D (SIREN : 4), "
     f"{SIEGE}.", _transfert("Exemple Ancienne", "Exemple Santé"), EFFET),
    # Deuxième transfert illisible (sigle entre parenthèses) : le nombre d'opérations lues ne colle pas.
    (_transfert("Exemple Ancienne", "Exemple Santé"),
     _transfert("Exemple Tierce (ET)", "Exemple Santé", debut="Est également approuvé"), EFFET),
    # Agrément illisible (forme de C-58) à côté d'un transfert lisible.
    (AGREMENT_SANTE.replace("Exemple Santé (SIREN", "Exemple Santé (ES) (SIREN"),
     _transfert("Exemple Ancienne", "Exemple Santé"), EFFET),
    # Deux dates d'effet différentes.
    (_transfert("Exemple Ancienne", "Exemple Santé"), EFFET, "Le transfert prend effet le 1er janvier 2027."),
])
def test_c7_lecture_incomplete_donne_la_ligne_fixe_sans_nom_ni_date(identifiants_piste, phrases):
    ligne = _ligne_decision(*phrases)
    assert ligne == A_LIRE_C91
    assert "Exemple" not in ligne and "2026-12-31" not in ligne and "décembre" not in ligne


def test_c7_caducite_ou_retrait_jamais_lus_comme_un_agrement(identifiants_piste):
    # La caducité accompagne le transfert : seul le transfert est lu.
    assert _ligne_decision(_transfert("Exemple Ancienne", "Exemple Santé"), CADUCITE) == \
        "Transfert de Exemple Ancienne vers Exemple Santé."
    # Retrait seul : aucune opération lue, ligne fixe (jamais « Agrément de … »).
    assert _ligne_decision(f"Est prononcé le retrait de l'agrément de la mutuelle Exemple Retirée, {SIEGE}.") \
        == A_LIRE_C91
    # Nom agréé écrit seulement dans une phrase de caducité : refusé.
    assert _ligne_decision(f"La mutuelle Exemple Retirée (SIREN : 5), {SIEGE}, est agréée pour pratiquer les "
                           "opérations dont la caducité est constatée par la présente décision.") == A_LIRE_C91


def test_c7_date_d_effet_seulement_dans_une_phrase_d_effet(identifiants_piste):
    transfert = _transfert("Exemple Ancienne", "Exemple Santé")
    # Phrase hors gabarit (« est applicable ») : liste blanche, ligne fixe.
    assert _ligne_decision(transfert, "La présente décision est applicable à compter du 31 décembre 2026.") == \
        A_LIRE_C91
    assert _ligne_decision(transfert, "Le transfert prend effet le 1er janvier 2027.") == \
        "Transfert de Exemple Ancienne vers Exemple Santé. Date d'effet : 1er janvier 2027."
    # Rappel de la date d'un transfert unique (forme de VP-50 et C-47) : pas une opération de plus.
    rappel = ("Le transfert d'une partie du portefeuille de contrats, avec les droits et obligations qui s'y "
              "rattachent, est approuvé à la date d'effet du 31 décembre 2026.")
    assert _ligne_decision(transfert, rappel) == \
        "Transfert de Exemple Ancienne vers Exemple Santé. Date d'effet : 31 décembre 2026."
    # Le même rappel avec deux transferts : à quel transfert se rapporte-t-il ? Ligne fixe.
    assert _ligne_decision(transfert, _transfert("Exemple Tierce", "Exemple Santé", debut="Est également approuvé"),
                           rappel) == A_LIRE_C91


def test_c8_texte_qui_ne_vise_pas_les_intermediaires_va_au_relecteur(identifiants_piste):
    hors = _redaction(a_faire="", pour=False, publics="Publics concernés : établissements de crédit.",
                      raison="vise les seuls établissements de crédit")
    element = jo(12, date(2026, 11, 19), "Arrêté à garder sur la détention de produits dérivés")
    tri = _trier_un(hors, element=element)
    assert tri.points == []
    [ecarte] = tri.ecartes_lecture
    assert ecarte.raison == "vise les seuls établissements de crédit (publics concernés : établissements de crédit)"
    notes = rediger.notes_relecture(tri.ecartes_code, tri.ecartes_lecture)
    section = notes.split("## Écartés après lecture", 1)[1]
    assert f"({element.url})" in section and "Raison : vise les seuls établissements de crédit" in section
    # ACPR (titre seul) : rien ne permet d'en juger, la publication reste dans l'édition.
    garde = trier.trier([acpr(date(2026, 11, 18), "Recommandation à garder")], client=FauxClient(redaction=hors),
                        requeter=Interdit(), compteur=trier.Compteur(10_000_000))
    assert len(garde.points) == 1 and garde.ecartes_lecture == []
    assert "En cas de doute réel, garde l'élément" in trier.CONSIGNE_TRI


def test_c9_ordre_impose_puis_date_puis_le_reste_et_en_bref_a_la_fin():
    simple = point(jo(1, date(2026, 11, 17), "Arrêté simple"))
    datee = point(jo(2, date(2026, 11, 18), "Arrêté daté"), echeance=date(2027, 3, 1))
    impose = dataclasses.replace(point(jo(3, date(2026, 11, 19), "Arrêté qui impose")), impose=True)
    bref = trier.EnBref(jo(4, date(2026, 11, 16), "Arrêté de catastrophe naturelle"), "Catastrophe naturelle",
                        "Départements des communes reconnues : Aude.")
    edition = rediger.rediger_edition([simple, datee, impose], LUNDI_10B, en_bref=[bref])
    positions = [edition.index(x.element.url) for x in (impose, datee, simple, bref)]
    assert positions == sorted(positions)
    assert edition.index("## 1. ") < positions[0] < edition.index("## 2. ") < positions[1] < edition.index("## 3. ")
    assert edition.index("## 3. ") < edition.index("## En bref") < positions[3]


def test_semaine_avec_seulement_des_lignes_en_bref(tmp_path, identifiants_piste, capsys):
    bref = trier.EnBref(jo(4, date(2026, 11, 16), "Arrêté de catastrophe naturelle"), "Catastrophe naturelle",
                        "Départements des communes reconnues : Aude.")
    edition = rediger.rediger_edition([], LUNDI_10B, en_bref=[bref])
    assert ("Édition du lundi 23 novembre 2026 : aucun texte retenu cette semaine ne change les obligations du "
            "courtier.\n") in edition and "autres textes" not in edition
    assert "## En bref" in edition and "## 1." not in edition and edition.rstrip().endswith(rediger.SIGNATURE)
    assert rediger.rediger_edition([], LUNDI_10B, en_bref=[]) is None
    # De bout en bout : un gel (écarté) et un arrêté de catastrophe naturelle (en bref) dans la semaine.
    gel, catnat = _fixture("legifrance_gel.json"), _fixture("legifrance_catnat.json")
    elements = [_element_jo(gel, date(2026, 11, 12)), _element_jo(catnat, date(2026, 11, 15))]
    notes = tmp_path / "notes"
    code = principal.main(["--du", "2026-11-09", "--au", "2026-11-15", "--sans-acpr", "--notes", str(notes)],
                          aujourdhui=date(2026, 12, 9), client=FauxClient(garder=lambda titre: True),
                          requeter=FauxLegifrance(fixtures={catnat["id"]: json.dumps(catnat)}),
                          collecter=lambda du, au, sans: elements, dossier=tmp_path / "editions")
    assert code == 0
    sortie = capsys.readouterr()
    assert sortie.out.split() == [str(tmp_path / "editions" / "2026-11-16.md")]  # les notes ne sont pas imprimées
    ecrite = (tmp_path / "editions" / "2026-11-16.md").read_text(encoding="utf-8")
    assert rediger.OUVERTURE_SANS_POINT in ecrite and "Aude, Hérault" in ecrite and "562" not in ecrite
    note = (notes / "2026-11-16.md").read_text(encoding="utf-8")
    assert gel["title"] in note and "## Écartés après lecture" in note
    assert "écarté (arrêté de gel des avoirs)" in sortie.err


@pytest.mark.parametrize("sous", ["editions", "editions/notes", "veille-par-defaut/notes"])
def test_notes_jamais_dans_le_dossier_des_editions(tmp_path, capsys, sous):
    code = principal.main(["--du", "2026-11-09", "--au", "2026-11-15", "--notes", str(tmp_path / sous)],
                          aujourdhui=date(2026, 12, 9), client=Interdit(), requeter=Interdit(),
                          collecter=lambda *a: (_ for _ in ()).throw(AssertionError("collecte interdite")),
                          dossier=tmp_path / "editions")
    assert code == 1 and "--notes" in capsys.readouterr().err


def test_notes_ecrites_meme_sans_edition(tmp_path, identifiants_piste, capsys):
    gel = _fixture("legifrance_gel.json")
    hors = _redaction(a_faire="", pour=False, raison="vise les seuls établissements de crédit")
    elements = [_element_jo(gel, date(2026, 11, 12)), jo(12, date(2026, 11, 13), "Arrêté à garder sur les dérivés"),
                jo(13, date(2026, 11, 20), "Avis hors sujet")]
    code = principal.main(["--du", "2026-11-09", "--au", "2026-11-22", "--sans-acpr",
                           "--notes", str(tmp_path / "notes")],
                          aujourdhui=date(2026, 12, 9), client=FauxClient(redaction=hors), requeter=FauxLegifrance(),
                          collecter=lambda du, au, sans: elements, dossier=tmp_path / "editions")
    assert code == 0 and capsys.readouterr().out == ""  # aucune édition
    assert not (tmp_path / "editions").exists()
    note = (tmp_path / "notes" / "2026-11-16.md").read_text(encoding="utf-8")
    assert f"[{gel['title']}]" in note and "Raison : vise les seuls établissements de crédit" in note
    # Semaine sans édition ni texte écarté : pas de note, donc pas de ticket.
    assert [p.name for p in (tmp_path / "notes").iterdir()] == ["2026-11-16.md"]


def test_schemas_conformes_aux_sorties_structurees():
    """Sorties structurées : chaque objet ferme ses champs et les exige tous."""
    def objets(schema):
        if isinstance(schema, dict):
            if schema.get("type") == "object":
                yield schema
            for valeur in schema.values():
                yield from objets(valeur)
        elif isinstance(schema, list):
            for valeur in schema:
                yield from objets(valeur)

    for schema in (trier.SCHEMA_TRI, trier.SCHEMA_REDACTION):
        for objet in objets(schema):
            assert objet["additionalProperties"] is False
            assert set(objet["required"]) == set(objet["properties"])
