"""Circuit de retours : formulaires de tickets, journal des versions, notes de version."""

import sys
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))
import notes_de_version as n  # noqa: E402

MODELES = RACINE / ".github" / "ISSUE_TEMPLATE"


def formulaires():
    return [p for p in sorted(MODELES.glob("*.yml")) if p.name != "config.yml"]


def test_tickets_libres_desactives():
    config = yaml.safe_load((MODELES / "config.yml").read_text(encoding="utf-8"))
    assert config["blank_issues_enabled"] is False
    assert any("#signaler" in lien["url"] for lien in config["contact_links"])


@pytest.mark.parametrize("chemin", formulaires(), ids=lambda p: p.name)
def test_formulaire_exige_absence_de_donnees_client(chemin):
    modele = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    assert "à trier" in modele["labels"]
    cases = [b for b in modele["body"] if b["type"] == "checkboxes"]
    assert any(o.get("required") and "aucune donnée" in o["label"] for c in cases for o in c["attributes"]["options"])
    avertissement = " ".join(b["attributes"]["value"] for b in modele["body"] if b["type"] == "markdown")
    assert "public" in avertissement and "aucune donnée de client" in avertissement


def test_formulaire_erreur_liste_toutes_les_recrues():
    modele = yaml.safe_load((MODELES / "erreur.yml").read_text(encoding="utf-8"))
    options = next(b for b in modele["body"] if b.get("id") == "recrue")["attributes"]["options"]
    recrues = sorted(p.name for p in (RACINE / "skills").iterdir() if (p / "SKILL.md").exists())
    assert len(options) == len(recrues) + 1  # + « Je ne sais pas »


def test_notes_de_version_prend_la_bonne_section():
    journal = "# Journal\n\n## [0.2.0] - 2027-02-01\n\n- B\n\n## [0.1.0] - 2027-01-19\n\n- A\n"
    assert n.section(journal, "0.1.0") == "- A"
    assert n.section(journal, "0.2.0") == "- B"


def test_notes_de_version_refuse_une_version_absente():
    with pytest.raises(SystemExit):
        n.section("# Journal\n\n## [0.1.0]\n\n- A\n", "0.3.0")


def test_journal_decrit_la_version_pilote():
    assert n.section((RACINE / "CHANGELOG.md").read_text(encoding="utf-8"), "0.0.2-pilote")
