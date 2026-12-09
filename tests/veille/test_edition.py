"""Tests du tri, de l'édition et de l'envoi de la veille. Aucun appel réseau : client Claude,
requêteurs Légifrance et Brevo factices, collecte injectée."""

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

class FauxClient:
    """Imite client.messages.create. Tri : garde les éléments dont le titre contient « garder ».
    Rédaction : renvoie `redaction` (ou des champs par défaut) et note le texte reçu."""

    def __init__(self, redaction=None, usage=(1000, 200), oublier=None):
        self.appels: list[dict] = []
        self.redaction = redaction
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
                decisions.append({"numero": int(numero), "garder": "garder" in titre,
                                  "raison": "concerne les courtiers" if "garder" in titre else "hors sujet"})
            sortie = {"decisions": decisions}
        else:
            sortie = self.redaction or {
                "ce_qui_sort": "Un arrêté modifie les frais d'inscription au registre.",
                "ce_que_ca_change": "Les frais d'inscription changent.",
                "a_faire": "Prévoir le nouveau montant.",
                "echeance": None,
                "passage_echeance": "",
            }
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

    def __init__(self, articles=None, statut=200):
        self.appels: list[tuple[str, str, dict | None]] = []
        self.statut = statut
        self.articles = articles

    def __call__(self, methode, url, entetes, corps=None):
        self.appels.append((methode, url, json.loads(corps) if corps and url.endswith("/consult/jorf") else None))
        if "oauth" in url:
            return 200, (FIXTURES / "legifrance_jeton.json").read_text(encoding="utf-8")
        if url.endswith("/consult/jorf"):
            ident = json.loads(corps)["textCid"]
            articles = self.articles if self.articles is not None else [
                {"id": "JORFARTI000000000001", "num": "1er", "content": f"<p>{TEXTE_ARRETE}</p>"}]
            return self.statut, json.dumps({"id": ident, "title": "Arrêté du 26 novembre 2026",
                                            "notice": "<p>Publics concernés : intermédiaires.</p>",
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
    assert "1er mars 2027" in blocs[0]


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
    points = trier.trier([garde, ecarte, publication], client=client, requeter=piste,
                         compteur=trier.Compteur(10_000_000))
    assert [p.element for p in points] == [garde, publication]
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


def test_a_verifier_quand_le_texte_ne_dit_rien(identifiants_piste):
    client = FauxClient(redaction={"ce_qui_sort": "Un arrêté sort.", "ce_que_ca_change": "Peu de chose.",
                                   "a_faire": "", "echeance": None, "passage_echeance": ""})
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=client,
                      requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))
    assert p.a_faire == trier.A_VERIFIER and p.echeance is None
    edition = rediger.rediger_edition([p], date(2026, 12, 7))
    assert edition.count(trier.A_VERIFIER) == 2  # à faire et échéance


def test_echeance_sans_passage_du_texte_est_ecartee(identifiants_piste):
    inventee = {"ce_qui_sort": "Un arrêté sort.", "ce_que_ca_change": "Les frais changent.",
                "a_faire": "Payer.", "echeance": "2027-06-30", "passage_echeance": "au plus tard le 30 juin 2027"}
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(redaction=inventee),
                      requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))
    assert p.echeance is None  # le passage cité n'est pas dans le texte fourni
    citee = dict(inventee, echeance="2027-03-01", passage_echeance="à compter du 1er mars 2027")
    [p] = trier.trier([jo(11, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(redaction=citee),
                      requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))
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
    assert trier.trier([], client=Interdit(), requeter=Interdit()) == []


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
                            requeter=FauxLegifrance(articles=long), compteur=trier.Compteur(10_000_000))
    [entier] = trier.trier([jo(12, date(2026, 12, 3), "Arrêté à garder")], client=FauxClient(),
                           requeter=FauxLegifrance(), compteur=trier.Compteur(10_000_000))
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
    assert "--semaine-precedente --a-partir-du 2027-01-11" in texte
    assert "vars.VEILLE_RELECTEUR" in texte and "ORIAS" in texte
    assert "c'est l'objet du mail" not in texte and "ne change que le corps du mail" in texte
    # Une semaine déjà proposée est repérée avant la rédaction : aucune dépense Claude à la relance.
    assert texte.index("--lister") < texte.index("git ls-remote") \
        < texte.index('python -m outils.veille "${args[@]}" > "$sortie"')
    for secret in ("PISTE_CLIENT_ID", "PISTE_CLIENT_SECRET", "ANTHROPIC_API_KEY"):
        assert f"${{{{ secrets.{secret} }}}}" in texte
    assert wf.get("permissions") == {}
    [job] = wf["jobs"].values()
    assert job["permissions"] == {"contents": "write", "pull-requests": "write"}


def test_workflow_publier_veille():
    wf = _workflow("publier-veille.yml")
    assert wf["on"]["push"]["branches"] == ["main"]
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


def _redaction(echeance, passage, a_faire="Déclarer tes données."):
    return {"ce_qui_sort": "Un arrêté sort.", "ce_que_ca_change": "Les règles changent.", "a_faire": a_faire,
            "echeance": echeance, "passage_echeance": passage}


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
                      compteur=trier.Compteur(10_000_000))
    assert p.echeance == attendue


def test_consigne_redaction_sans_calcul_de_date_ni_adresse():
    consigne = trier.CONSIGNE_REDACTION
    assert "délai qu'il fixe" not in consigne
    assert "ne calcule jamais" in consigne.casefold()
    assert "adresse web" in consigne


def test_acpr_a_faire_et_echeance_imposes_par_le_code():
    publication = acpr(date(2027, 1, 8), "Recommandation à garder du 8 janvier 2027")
    client = FauxClient(redaction=_redaction("2027-01-08", "du 8 janvier 2027", a_faire="Mets à jour tes documents."))
    [p] = trier.trier([publication], client=client, requeter=Interdit(), compteur=trier.Compteur(10_000_000))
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
    assert edition.count(rediger.ADRESSE_RETIREE) == 3
    html = envoyer.markdown_en_html(edition)
    assert re.findall(r'href="([^"]+)"', html) == [f"{URL_JO}JORFTEXT000000000001"]
