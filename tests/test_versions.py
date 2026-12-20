"""Mises à jour : numéro et date de version dans chaque paquet, équipe construite pour
la marketplace Claude (branche « versions »), rappel par la date dans le règlement commun."""

import datetime as dt
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from test_construire import RACINE, c, faire_depot, noms_zip

DATE = dt.date(2027, 1, 19)


def lire_zip(chemin: Path, nom: str) -> str:
    with zipfile.ZipFile(chemin) as z:
        return z.read(nom).decode("utf-8")


@pytest.fixture
def dist(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    c.construire(source, sortie, "1.2.3", date=DATE)
    return source, sortie


def test_version_md_dans_tous_les_paquets(dist):
    _, sortie = dist
    for skill in ("responsable-conformite", "assistant-devis"):
        texte = lire_zip(sortie / "claude-ai" / f"{skill}.zip", f"{skill}/references/version.md")
        assert "1.2.3" in texte and "19/01/2027" in texte
        assert "manuelle" in texte and c.PAGE_VERSIONS in texte
        assert "## Référence : version.md" in (sortie / "consignes-a-coller" / f"{skill}.md").read_text(encoding="utf-8")
        assert f"skills/{skill}/references/version.md" in noms_zip(sortie / "plugin" / "equipe-courtier-1.2.3.zip")
    assert "equipe-du-courtier/references/version.md" in noms_zip(sortie / "claude-ai" / "equipe-du-courtier.zip")


def test_version_md_jamais_dans_les_sources(dist):
    source, _ = dist
    assert not list(source.rglob("version.md"))
    assert not (RACINE / "commun" / "version.md").exists()


def test_dossier_marketplace(dist):
    _, sortie = dist
    m = sortie / "marketplace"
    manifeste = json.loads((m / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifeste["version"] == "1.2.3" and manifeste["name"] == c.NOM_PLUGIN
    place = json.loads((m / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    assert place["plugins"] == [{"name": c.NOM_PLUGIN, "source": "./", "description": manifeste["description"]}]
    assert "version" not in place["plugins"][0]  # la version vient du seul plugin.json
    assert (m / "LICENSE").is_file() and (m / "README.md").is_file()
    texte = (m / "skills" / "assistant-devis" / "references" / "version.md").read_text(encoding="utf-8")
    assert "1.2.3" in texte and "automatique" in texte and "manuelle" not in texte


def test_marketplace_identique_au_plugin_hors_version_md(dist):
    _, sortie = dist
    m = sortie / "marketplace"
    with zipfile.ZipFile(sortie / "plugin" / "equipe-courtier-1.2.3.zip") as z:
        for nom in z.namelist():
            if nom.endswith("/version.md"):
                continue
            assert (m / nom).read_bytes() == z.read(nom), nom


def test_marketplace_reconstruite_sans_restes(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    (sortie / "marketplace" / "skills" / "ancienne").mkdir(parents=True)
    c.construire(source, sortie, "1.2.3", date=DATE)
    assert not (sortie / "marketplace" / "skills" / "ancienne").exists()


def test_ligne_de_commande_date(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    commande = [sys.executable, str(RACINE / "outils" / "construire.py"), "--source", str(source),
                "--version", "0.0.1", "--sortie", str(sortie)]
    res = subprocess.run(commande + ["--date", "2027-01-19"], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert "19/01/2027" in (sortie / "marketplace" / "skills" / "assistant-devis" / "references" / "version.md").read_text(encoding="utf-8")
    res = subprocess.run(commande + ["--date", "19/01/2027"], capture_output=True, text=True)
    assert res.returncode != 0


def test_marketplace_du_depot_pointe_vers_la_branche_versions():
    place = json.loads((RACINE / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    (plugin,) = place["plugins"]
    assert plugin["name"] == c.NOM_PLUGIN
    # « url » en HTTPS : une source « github » est clonée en SSH et échoue chez qui n'a pas de clé (essai du 20/12)
    assert plugin["source"] == {"source": "url", "url": f"https://github.com/{c.DEPOT}.git", "ref": c.BRANCHE_VERSIONS}


def test_regle_11_rappel_de_version():
    texte = (RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8")
    regle = texte[texte.index("## 11."):]
    for morceau in ("version.md", "30 jours", "une fois", "automatique", "aucune consigne", "exemple"):
        assert morceau in regle, morceau


def test_workflow_publie_la_branche_versions():
    texte = (RACINE / ".github" / "workflows" / "version.yml").read_text(encoding="utf-8")
    assert "--date" in texte
    assert "dist/marketplace" in texte
    assert "HEAD:versions" in texte or "origin versions" in texte
