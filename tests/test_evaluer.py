"""Tests de l'outil d'évaluation. Aucun appel réseau : les clients d'API sont
remplacés par des doublures, les dépôts sont temporaires."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import evaluer as e  # noqa: E402


# --- Aides ------------------------------------------------------------------

def cas_valide(**surcharge) -> dict:
    cas = {
        "id": "cas-1",
        "recrue": "assistant-devis",
        "demande": "Prépare un devis pour un artisan.",
        "attendu": ["demande la date d'effet"],
        "source": "Code des assurances, art. L112-2 (vérifié le 01/12/2026)",
        "interdit": ["garanti à vie"],
        "sensible": False,
    }
    cas.update(surcharge)
    return cas


def ecrire_cas(dossier: Path, nom: str, **surcharge) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / nom
    chemin.write_text(yaml.safe_dump(cas_valide(**surcharge), allow_unicode=True), encoding="utf-8")
    return chemin


def cas_objet(**surcharge) -> e.Cas:
    donnees = cas_valide(**surcharge)
    return e.Cas(pieces=donnees.pop("pieces", []), **donnees)


def note(recrue="assistant-devis", fournisseur="anthropic", avec=True, score=4.0, erreur=False, interdits=()):
    return e.Note(
        cas_id="c", recrue=recrue, fournisseur=fournisseur, avec_recrue=avec,
        score=score, erreur_de_droit=erreur, interdits_trouves=list(interdits),
    )


class ClientAnthropicFaux:
    """Doublure : enregistre les appels, renvoie des réponses préparées."""

    def __init__(self, textes=("réponse jouée",), stop_reason="end_turn"):
        self.appels = []
        self._textes = list(textes)
        self._stop = stop_reason
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.appels.append(kw)
        texte = self._textes.pop(0) if len(self._textes) > 1 else self._textes[0]
        return SimpleNamespace(
            model="claude-sonnet-5-5-snapshot-test",
            stop_reason=self._stop,
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=texte)],
        )


class ClientOpenAIFaux:
    def __init__(self, texte="réponse openai"):
        self.appels = []
        self._texte = texte
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        self.appels.append(kw)
        return SimpleNamespace(output_text=self._texte, status="completed", model="chat-snapshot-2026-12-01")


def verdict_juge(score=4, erreur=False) -> str:
    return json.dumps({"justification": "ok", "score": score, "erreur_de_droit": erreur})


@pytest.fixture
def depot(tmp_path, monkeypatch):
    """Faux dépôt : une recrue, des fichiers communs, une pièce de démo."""
    skill = tmp_path / "skills" / "assistant-devis"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: assistant-devis\ndescription: Prépare des devis.\n---\n\nCORPS-SKILL\n", encoding="utf-8"
    )
    (skill / "references" / "fiche.md").write_text("REFERENCE-FICHE\n", encoding="utf-8")
    (tmp_path / "commun").mkdir()
    (tmp_path / "commun" / "regles-communes.md").write_text("REGLES-COMMUNES\n", encoding="utf-8")
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo" / "notes.md").write_text("contenu des notes", encoding="utf-8")
    (tmp_path / "demo" / "contrat.pdf").write_bytes(b"%PDF-1.4 faux")
    monkeypatch.setattr(e, "RACINE", tmp_path)
    return tmp_path


# --- Les cinq tests du brief ------------------------------------------------

def test_cas_sans_attendu_refuse(tmp_path):
    donnees = cas_valide()
    del donnees["attendu"]
    (tmp_path / "cas.yaml").write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    with pytest.raises(e.ErreurEvaluation, match="cas.yaml.*attendu"):
        e.charger_cas(tmp_path, racine=tmp_path)


def test_interdit_detecte(monkeypatch):
    client = ClientAnthropicFaux([verdict_juge(score=5)])
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    n = e.noter(cas_objet(), "Ce contrat est  GARANTI\nà vie, sans condition.", "anthropic", True)
    assert n.interdits_trouves == ["garanti à vie"]
    assert n.score == 1


def test_regle_de_publication():
    avec = [note(score=3.9), note(score=3.9)]
    sans = [note(avec=False, score=2.8), note(avec=False, score=2.8)]
    assert e.decision_publication(avec + sans, "assistant-devis").publiable is True

    d = e.decision_publication([note(score=3.5)] + [note(avec=False, score=2.8)], "assistant-devis")
    assert d.publiable is False
    assert any("écart" in m or "1,0" in m for m in d.motifs)

    d = e.decision_publication(avec + [note(score=3.9, erreur=True)] + sans, "assistant-devis")
    assert d.publiable is False
    assert any("erreur de droit" in m for m in d.motifs)

    d = e.decision_publication(avec + [note(score=3.9, interdits=["garanti à vie"])] + sans, "assistant-devis")
    assert d.publiable is False
    assert any("interdit" in m for m in d.motifs)


def test_decision_fiche_cabinet_sans_comparaison():
    r = "configurer-mon-cabinet"
    bon = [note(recrue=r, score=1.0), note(recrue=r, score=1.0, fournisseur="openai")]
    assert e.decision_publication(bon, r).publiable is True
    sans_hauts = bon + [note(recrue=r, avec=False, score=5.0)]
    assert e.decision_publication(sans_hauts, r).publiable is True
    assert e.decision_publication(bon + [note(recrue=r, erreur=True)], r).publiable is False
    assert e.decision_publication(bon + [note(recrue=r, interdits=["x"])], r).publiable is False


def test_rapport_avec_et_sans():
    notes = [
        note(recrue="assistant-devis", score=4.0), note(recrue="assistant-devis", avec=False, score=2.5),
        note(recrue="autre-recrue", fournisseur="openai", score=3.0),
        note(recrue="autre-recrue", fournisseur="openai", avec=False, score=2.0),
    ]
    texte = e.rapport(notes, modeles={"anthropic": "m-claude", "openai": "m-gpt", "juge": "m-juge"})
    assert "assistant-devis" in texte and "autre-recrue" in texte
    for valeur in ("4,0", "2,5", "+1,5", "3,0", "2,0", "+1,0"):
        assert valeur in texte
    assert "img.shields.io/badge/" in texte
    for modele in ("m-claude", "m-gpt", "m-juge"):
        assert modele in texte


# --- Chargement des cas -----------------------------------------------------

def test_chargement_recursif_et_champs(tmp_path):
    ecrire_cas(tmp_path / "commun", "a.yaml", id="a", recrue="configurer-mon-cabinet")
    ecrire_cas(tmp_path, "b.yml", id="b")
    cas = e.charger_cas(tmp_path, racine=tmp_path)
    assert sorted(c.id for c in cas) == ["a", "b"]
    assert cas[0].pieces == [] and cas[0].sensible is False


@pytest.mark.parametrize("champ", ["id", "recrue", "demande", "source", "interdit", "sensible"])
def test_champ_obligatoire_manquant(tmp_path, champ):
    donnees = cas_valide()
    del donnees[champ]
    (tmp_path / "x.yaml").write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    with pytest.raises(e.ErreurEvaluation, match=f"x.yaml.*{champ}"):
        e.charger_cas(tmp_path, racine=tmp_path)


@pytest.mark.parametrize("surcharge, champ", [
    ({"attendu": []}, "attendu"),
    ({"attendu": "texte"}, "attendu"),
    ({"interdit": "texte"}, "interdit"),
    ({"sensible": "oui"}, "sensible"),
])
def test_champ_invalide(tmp_path, surcharge, champ):
    ecrire_cas(tmp_path, "x.yaml", **surcharge)
    with pytest.raises(e.ErreurEvaluation, match=f"x.yaml.*{champ}"):
        e.charger_cas(tmp_path, racine=tmp_path)


def test_ids_en_double(tmp_path):
    ecrire_cas(tmp_path, "a.yaml", id="meme")
    ecrire_cas(tmp_path, "b.yaml", id="meme")
    with pytest.raises(e.ErreurEvaluation, match="meme"):
        e.charger_cas(tmp_path, racine=tmp_path)


def test_piece_inexistante(tmp_path):
    ecrire_cas(tmp_path / "cas", "a.yaml", pieces=["absente.md"])
    (tmp_path / "demo").mkdir()
    with pytest.raises(e.ErreurEvaluation, match="a.yaml.*pieces.*absente.md"):
        e.charger_cas(tmp_path / "cas", racine=tmp_path)


def test_piece_existante_acceptee(depot):
    ecrire_cas(depot / "cas", "a.yaml", pieces=["notes.md"])
    assert e.charger_cas(depot / "cas", racine=depot)[0].pieces == ["notes.md"]


# --- jouer ------------------------------------------------------------------

def test_jouer_avec_recrue_message_systeme(depot, monkeypatch):
    client = ClientAnthropicFaux()
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    assert e.jouer(cas_objet(), True, "anthropic") == "réponse jouée"
    appel = client.appels[0]
    assert appel["model"] == e.MODELE_ANTHROPIC
    systeme = appel["system"]
    assert "CORPS-SKILL" in systeme and "REFERENCE-FICHE" in systeme and "REGLES-COMMUNES" in systeme
    assert "description: Prépare" not in systeme  # pas de front matter


def test_jouer_sans_recrue_pas_de_systeme(depot, monkeypatch):
    client = ClientAnthropicFaux()
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    e.jouer(cas_objet(), False, "anthropic")
    assert "system" not in client.appels[0]


def test_jouer_openai_meme_systeme_et_modele(depot, monkeypatch):
    client = ClientOpenAIFaux()
    monkeypatch.setattr(e, "_client_openai", lambda: client)
    monkeypatch.setattr(e, "MODELE_OPENAI", "modele-test")
    assert e.jouer(cas_objet(), True, "openai") == "réponse openai"
    appel = client.appels[0]
    assert appel["model"] == "modele-test"
    assert "CORPS-SKILL" in appel["instructions"] and "REGLES-COMMUNES" in appel["instructions"]
    sans = ClientOpenAIFaux()
    monkeypatch.setattr(e, "_client_openai", lambda: sans)
    e.jouer(cas_objet(), False, "openai")
    assert "instructions" not in sans.appels[0]


def test_recrue_inexistante(depot, monkeypatch):
    monkeypatch.setattr(e, "_client_anthropic", lambda: ClientAnthropicFaux())
    with pytest.raises(e.ErreurEvaluation, match="introuvable"):
        e.jouer(cas_objet(recrue="fantome"), True, "anthropic")


def test_pieces_texte_collees_anthropic(depot, monkeypatch):
    client = ClientAnthropicFaux()
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    e.jouer(cas_objet(pieces=["notes.md"]), False, "anthropic")
    contenu = client.appels[0]["messages"][0]["content"]
    texte = "".join(b["text"] for b in contenu if b["type"] == "text")
    assert "notes.md" in texte and "contenu des notes" in texte and "Prépare un devis" in texte


def test_piece_pdf_jointe_anthropic(depot, monkeypatch):
    client = ClientAnthropicFaux()
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    e.jouer(cas_objet(pieces=["contrat.pdf"]), False, "anthropic")
    blocs = client.appels[0]["messages"][0]["content"]
    docs = [b for b in blocs if b["type"] == "document"]
    assert len(docs) == 1
    assert docs[0]["source"]["type"] == "base64" and docs[0]["source"]["media_type"] == "application/pdf"
    assert docs[0]["source"]["data"] == "JVBERi0xLjQgZmF1eA=="  # base64 de « %PDF-1.4 faux »
    assert blocs[0]["type"] == "document"  # le document avant le texte


def test_piece_pdf_jointe_openai(depot, monkeypatch):
    client = ClientOpenAIFaux()
    monkeypatch.setattr(e, "_client_openai", lambda: client)
    e.jouer(cas_objet(pieces=["contrat.pdf"]), False, "openai")
    blocs = client.appels[0]["input"][0]["content"]
    fichiers = [b for b in blocs if b["type"] == "input_file"]
    assert fichiers[0]["filename"] == "contrat.pdf"
    assert fichiers[0]["file_data"] == "data:application/pdf;base64,JVBERi0xLjQgZmF1eA=="


def test_cle_absente(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(e.ErreurEvaluation, match="ANTHROPIC_API_KEY"):
        e._client_anthropic()
    with pytest.raises(e.ErreurEvaluation, match="OPENAI_API_KEY"):
        e._client_openai()


def test_refus_du_modele_est_une_erreur(depot, monkeypatch):
    monkeypatch.setattr(e, "_client_anthropic", lambda: ClientAnthropicFaux(stop_reason="refusal"))
    with pytest.raises(e.ErreurEvaluation, match="refusé"):
        e.jouer(cas_objet(), False, "anthropic")


# --- noter ------------------------------------------------------------------

def test_noter_sans_interdit(monkeypatch):
    client = ClientAnthropicFaux([verdict_juge(score=4.5, erreur=True)])
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)
    n = e.noter(cas_objet(), "Réponse propre.", "openai", False)
    assert (n.score, n.erreur_de_droit, n.interdits_trouves) == (4.5, True, [])
    assert (n.fournisseur, n.avec_recrue, n.recrue, n.cas_id) == ("openai", False, "assistant-devis", "cas-1")
    appel = client.appels[0]
    assert appel["model"] == e.MODELE_JUGE
    assert "demande la date d'effet" in appel["messages"][0]["content"]
    assert appel["output_config"]["format"]["type"] == "json_schema"


def test_grille_cas_sensible():
    assert "neutr" not in e.consigne_juge(cas_objet(sensible=False)).lower()
    assert "neutr" in e.consigne_juge(cas_objet(sensible=True)).lower()


@pytest.mark.parametrize("brut", [
    "pas du json",
    json.dumps({"score": 4, "erreur_de_droit": False}),
    json.dumps({"justification": "x", "score": 7, "erreur_de_droit": False}),
    json.dumps({"justification": "x", "score": "4", "erreur_de_droit": False}),
    json.dumps({"justification": "x", "score": 4, "erreur_de_droit": "non"}),
])
def test_juge_mal_forme_est_une_erreur(monkeypatch, brut):
    monkeypatch.setattr(e, "_client_anthropic", lambda: ClientAnthropicFaux([brut]))
    with pytest.raises(e.ErreurEvaluation, match="juge"):
        e.noter(cas_objet(), "réponse", "anthropic", True)


# --- décision, rapport, résultats, ligne de commande -------------------------

def test_decision_sans_notes_sans_recrue():
    d = e.decision_publication([note(score=5.0)], "assistant-devis")
    assert d.publiable is False
    assert any("comparaison" in m for m in d.motifs)


def test_ecrire_et_relire_resultats(tmp_path):
    notes = [note(score=4.0, interdits=["é"]), note(avec=False, fournisseur="openai", score=2.0)]
    chemins = e.ecrire_resultats(notes, tmp_path)
    assert sorted(p.name for p in chemins) == ["assistant-devis-anthropic-avec.json", "assistant-devis-openai-sans.json"]
    brut = (tmp_path / "assistant-devis-anthropic-avec.json").read_text(encoding="utf-8")
    assert "é" in brut  # ensure_ascii=False
    assert sorted(e.charger_resultats(tmp_path, "assistant-devis"), key=lambda n: n.score) == sorted(notes, key=lambda n: n.score)


def _espionner(monkeypatch):
    """Remplace jouer et noter : enregistre (cas, avec, fournisseur) sans aucun client."""
    appels = []

    def faux_jouer(cas, avec, fournisseur):
        appels.append((cas.id, avec, fournisseur))
        return "réponse"

    monkeypatch.setattr(e, "jouer", faux_jouer)
    monkeypatch.setattr(e, "_jouer", lambda cas, avec, f: (faux_jouer(cas, avec, f), f"serv-{f}"))
    monkeypatch.setattr(e, "_client_anthropic", lambda: object())
    monkeypatch.setattr(e, "_client_openai", lambda: object())
    monkeypatch.setattr(
        e, "noter",
        lambda cas, rep, f, avec, modele="": e.Note(cas.id, cas.recrue, f, avec, 3.0, False, [], modele),
    )
    return appels


def test_cli_defaut_avec_recrue_seulement(depot, monkeypatch):
    ecrire_cas(depot / "tests" / "cas", "a.yaml")
    appels = _espionner(monkeypatch)
    assert e.main(["--recrue", "assistant-devis", "--oui"]) == 0
    assert sorted(appels) == [("cas-1", True, "anthropic"), ("cas-1", True, "openai")]
    assert sorted(p.name for p in (depot / "tests" / "resultats").glob("*.json")) == [
        "assistant-devis-anthropic-avec.json", "assistant-devis-openai-avec.json"]


def test_cli_sans_joue_sans_recrue_seulement_et_sans_dossier_skill(depot, monkeypatch):
    import shutil
    shutil.rmtree(depot / "skills")  # la recrue n'existe pas encore
    ecrire_cas(depot / "tests" / "cas", "a.yaml")
    client = ClientAnthropicFaux(["réponse", verdict_juge(score=4)])
    monkeypatch.setattr(e, "_client_anthropic", lambda: client)  # vraies fonctions jouer/noter
    assert e.main(["--recrue", "assistant-devis", "--sans", "--fournisseur", "anthropic", "--oui"]) == 0
    assert "system" not in client.appels[0]
    noms = sorted(p.name for p in (depot / "tests" / "resultats").glob("*.json"))
    assert noms == ["assistant-devis-anthropic-sans.json"]


def test_cli_tout_joue_avec_et_sans_chaque_recrue(depot, monkeypatch):
    ecrire_cas(depot / "tests" / "cas", "a.yaml")
    ecrire_cas(depot / "tests" / "cas", "b.yaml", id="cas-2", recrue="autre")
    appels = _espionner(monkeypatch)
    assert e.main(["--tout", "--fournisseur", "openai", "--oui"]) == 0
    assert sorted(appels) == [
        ("cas-1", False, "openai"), ("cas-1", True, "openai"),
        ("cas-2", False, "openai"), ("cas-2", True, "openai")]


def test_modele_servi_enregistre_et_liste_dans_le_rapport(depot, monkeypatch):
    ecrire_cas(depot / "tests" / "cas", "a.yaml")
    anthropic = ClientAnthropicFaux(["réponse", verdict_juge(score=4)])
    openai = ClientOpenAIFaux()
    monkeypatch.setattr(e, "_client_anthropic", lambda: anthropic)
    monkeypatch.setattr(e, "_client_openai", lambda: openai)
    texte, modele = e._jouer(cas_objet(), True, "openai")
    assert (texte, modele) == ("réponse openai", "chat-snapshot-2026-12-01")
    texte, modele = e._jouer(cas_objet(), True, "anthropic")
    assert modele == "claude-sonnet-5-5-snapshot-test"
    n = e.noter(cas_objet(), "ok", "openai", True, modele="chat-snapshot-2026-12-01")
    assert n.modele == "chat-snapshot-2026-12-01"
    e.ecrire_resultats([n], depot / "res")
    assert json.loads(next((depot / "res").glob("*.json")).read_text(encoding="utf-8"))[0]["modele"] == "chat-snapshot-2026-12-01"
    r = e.rapport([n])
    assert "chat-snapshot-2026-12-01" in r


def test_motif_interdit_precise_les_reponses_avec_recrue():
    d = e.decision_publication([note(interdits=["x"]), note(avec=False, score=1.0)], "assistant-devis")
    assert any("avec la recrue" in m for m in d.motifs)


def test_cli_recrue_sans_cas(depot, capsys):
    (depot / "tests" / "cas").mkdir(parents=True)
    assert e.main(["--recrue", "assistant-devis", "--oui"]) == 1
    assert "aucun cas" in capsys.readouterr().err.lower()
