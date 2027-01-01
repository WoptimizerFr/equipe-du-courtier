"""Tests du script de construction. Aucune recrue réelle : des fiches factices
dans des dossiers temporaires. Les faux secrets sont assemblés à l'exécution
pour que ni ce fichier ni construire.py ne se signalent eux-mêmes."""

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import construire as c  # noqa: E402

DESCRIPTION = "Prépare les contrôles de conformité du cabinet. À utiliser avant un rendez-vous."


def ecrire_skill(dossier: Path, name: str, description: str = DESCRIPTION, corps: str = "Corps.\n", hint: str = "colle ton document") -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\nargument-hint: {hint}\n---\n\n{corps}", encoding="utf-8"
    )
    return dossier


def faire_depot(base: Path, skills=("responsable-conformite", "assistant-devis"), veilles=()) -> Path:
    source = base / "depot"
    for nom in skills:
        skill = ecrire_skill(source / "skills" / nom, nom, f"Recrue {nom}. À utiliser pour {nom}.")
        (skill / "references").mkdir()
        (skill / "references" / f"fiche-{nom}.md").write_text(f"Fiche de {nom}.\n", encoding="utf-8")
    (source / "commun").mkdir()
    (source / "commun" / "regles-communes.md").write_text("Règles communes.\n", encoding="utf-8")
    (source / "commun" / "mention-legale.md").write_text("Mention légale.\n", encoding="utf-8")
    (source / ".claude-plugin").mkdir()
    (source / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "equipe-du-courtier", "description": "Fixture"}), encoding="utf-8"
    )
    (source / "LICENSE").write_text("MIT\n", encoding="utf-8")
    if veilles:
        (source / "veille").mkdir()
        for nom in veilles:
            (source / "veille" / nom).write_text(f"Édition {nom}\n", encoding="utf-8")
    return source


def noms_zip(chemin: Path) -> list[str]:
    with zipfile.ZipFile(chemin) as z:
        return z.namelist()


# --- verifier_skill ---------------------------------------------------------

def test_skill_valide_sans_erreur(tmp_path):
    assert c.verifier_skill(ecrire_skill(tmp_path / "responsable-conformite", "responsable-conformite")) == []


def test_skill_sans_frontmatter_refusee(tmp_path):
    dossier = tmp_path / "x"
    dossier.mkdir()
    (dossier / "SKILL.md").write_text("# Titre\n\nTexte sans en-tête.\n", encoding="utf-8")
    erreurs = c.verifier_skill(dossier)
    assert len(erreurs) == 3
    assert any("name" in e for e in erreurs)
    assert any("description" in e for e in erreurs)
    assert any("argument-hint" in e for e in erreurs)


def test_skill_sans_fichier_skill_md(tmp_path):
    (tmp_path / "vide").mkdir()
    assert len(c.verifier_skill(tmp_path / "vide")) == 1


def test_nom_de_skill_invalide(tmp_path):
    erreurs = c.verifier_skill(ecrire_skill(tmp_path / "x", "Responsable Conformité"))
    assert erreurs and any("name" in e for e in erreurs)
    assert c.verifier_skill(ecrire_skill(tmp_path / "y", "a" * 65))
    assert c.verifier_skill(ecrire_skill(tmp_path / "-y-", "-y-"))
    assert c.verifier_skill(ecrire_skill(tmp_path / "y--z", "y--z"))


def test_nom_different_du_dossier(tmp_path):
    erreurs = c.verifier_skill(ecrire_skill(tmp_path / "dossier", "autre-nom"))
    assert len(erreurs) == 1 and "dossier" in erreurs[0]


def test_description_trop_longue(tmp_path):
    assert c.verifier_skill(ecrire_skill(tmp_path / "x", "x", "d" * 200)) == []
    erreurs = c.verifier_skill(ecrire_skill(tmp_path / "y", "y", "d" * 201))
    assert erreurs and any("description" in e for e in erreurs)


def test_mot_agent_refuse(tmp_path):
    erreurs = c.verifier_skill(ecrire_skill(tmp_path / "x", "x", corps="Voici votre agent conformité.\n"))
    assert erreurs and any("agent" in e for e in erreurs)
    assert c.verifier_skill(ecrire_skill(tmp_path / "y", "y", corps="L'agent général est une profession.\n")) == []
    assert c.verifier_skill(ecrire_skill(tmp_path / "z", "z", corps="Les Agents Généraux distribuent.\n")) == []
    assert c.verifier_skill(ecrire_skill(tmp_path / "w", "w", corps="Des AGENTS aident.\n"))


def test_mot_agent_dans_les_references(tmp_path):
    skill = ecrire_skill(tmp_path / "x", "x")
    (skill / "references").mkdir()
    (skill / "references" / "fiche.md").write_text("Ligne 1\nTon agent prépare.\n", encoding="utf-8")
    erreurs = c.verifier_skill(skill)
    assert len(erreurs) == 1 and "fiche.md" in erreurs[0] and ":2" in erreurs[0]


# --- construire -------------------------------------------------------------

def test_sorties_produites(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    ecrits = c.construire(source, sortie, "0.1.0")
    attendus = {
        sortie / "claude-ai" / "equipe-du-courtier.zip",
        sortie / "claude-ai" / "responsable-conformite.zip",
        sortie / "claude-ai" / "assistant-devis.zip",
        sortie / "plugin" / "equipe-courtier-0.1.0.zip",
        sortie / "consignes-a-coller" / "responsable-conformite.md",
        sortie / "consignes-a-coller" / "assistant-devis.md",
        sortie / "marketplace",
    }
    assert set(ecrits) == attendus
    assert all(p.exists() for p in attendus)


def test_regles_communes_copiees(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    c.construire(source, sortie, "0.1.0")
    for zip_skill in ("responsable-conformite", "assistant-devis"):
        noms = noms_zip(sortie / "claude-ai" / f"{zip_skill}.zip")
        assert f"{zip_skill}/SKILL.md" in noms
        assert f"{zip_skill}/references/regles-communes.md" in noms
        assert f"{zip_skill}/references/mention-legale.md" in noms
    noms = noms_zip(sortie / "claude-ai" / "equipe-du-courtier.zip")
    assert "equipe-du-courtier/references/regles-communes.md" in noms
    assert "equipe-du-courtier/references/mention-legale.md" in noms
    noms = noms_zip(sortie / "plugin" / "equipe-courtier-0.1.0.zip")
    for skill in ("responsable-conformite", "assistant-devis"):
        assert f"skills/{skill}/references/regles-communes.md" in noms
        assert f"skills/{skill}/references/mention-legale.md" in noms


def test_copies_uniquement_dans_les_paquets(tmp_path):
    source = faire_depot(tmp_path, veilles=("2026-01-05.md",))
    avant = sorted(str(p.relative_to(source)) for p in source.rglob("*"))
    c.construire(source, tmp_path / "dist", "0.1.0")
    assert sorted(str(p.relative_to(source)) for p in source.rglob("*")) == avant


def test_zip_unique(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    c.construire(source, sortie, "0.1.0")
    chemin = sortie / "claude-ai" / "equipe-du-courtier.zip"
    noms = noms_zip(chemin)
    assert {n.split("/")[0] for n in noms} == {"equipe-du-courtier"}
    # un seul fichier nommé SKILL.md dans toute l'archive, à la racine du dossier
    assert [n for n in noms if n.rsplit("/", 1)[-1] == "SKILL.md"] == ["equipe-du-courtier/SKILL.md"]
    for skill in ("responsable-conformite", "assistant-devis"):
        assert f"equipe-du-courtier/references/{skill}/fiche-de-poste.md" in noms
        assert f"equipe-du-courtier/references/{skill}/fiche-{skill}.md" in noms
    # la skill unique est elle-même conforme et renvoie vers chaque recrue
    with zipfile.ZipFile(chemin) as z:
        z.extractall(tmp_path / "ex")
    racine = tmp_path / "ex" / "equipe-du-courtier"
    # argument-hint est retiré des ZIP claude-ai (clé refusée à l'import)
    assert c.verifier_skill(racine) == ["SKILL.md : argument-hint manquant"]
    texte = (racine / "SKILL.md").read_text(encoding="utf-8")
    for skill in ("responsable-conformite", "assistant-devis"):
        assert f"references/{skill}/fiche-de-poste.md" in texte
        assert f"Recrue {skill}. À utiliser pour {skill}." in texte
        fiche = (racine / "references" / skill / "fiche-de-poste.md").read_text(encoding="utf-8")
        assert not fiche.startswith("---") and "Corps." in fiche


def test_zip_unique_liens_reecrits(tmp_path):
    source = faire_depot(tmp_path, skills=("assistant-devis",))
    skill = source / "skills" / "assistant-devis"
    (skill / "references" / "fiche-a.md").write_text("Fiche A.\n", encoding="utf-8")
    ecrire_skill(
        skill, "assistant-devis", "Recrue devis. À utiliser pour les devis.",
        "Lis [la fiche](references/fiche-a.md) puis [les règles](references/regles-communes.md).\n",
    )
    c.construire(source, tmp_path / "dist", "0.1.0")
    with zipfile.ZipFile(tmp_path / "dist" / "claude-ai" / "equipe-du-courtier.zip") as z:
        noms = z.namelist()
        fiche = z.read("equipe-du-courtier/references/assistant-devis/fiche-de-poste.md").decode("utf-8")
    assert "(references/assistant-devis/fiche-a.md)" in fiche
    assert "(references/regles-communes.md)" in fiche
    assert "equipe-du-courtier/references/assistant-devis/fiche-a.md" in noms
    assert "equipe-du-courtier/references/regles-communes.md" in noms
    # les ZIP par skill gardent la structure d'origine (liens inchangés)
    with zipfile.ZipFile(tmp_path / "dist" / "claude-ai" / "assistant-devis.zip") as z:
        assert "(references/fiche-a.md)" in z.read("assistant-devis/SKILL.md").decode("utf-8")


def test_veille_embarquee_quatre_dernieres(tmp_path):
    editions = [f"2026-0{m}-01.md" for m in range(1, 7)]
    source = faire_depot(tmp_path, veilles=editions + ["brouillon.md", "2026-13.md", "notes-2026-01-01.md"])
    sortie = tmp_path / "dist"
    c.construire(source, sortie, "0.1.0")
    prefixe = "responsable-conformite/references/veille/"
    noms = [n for n in noms_zip(sortie / "claude-ai" / "responsable-conformite.zip") if n.startswith(prefixe)]
    assert sorted(n[len(prefixe):] for n in noms) == editions[2:]
    # pas de veille chez les autres recrues
    assert not [n for n in noms_zip(sortie / "claude-ai" / "assistant-devis.zip") if "veille" in n]
    plugin = noms_zip(sortie / "plugin" / "equipe-courtier-0.1.0.zip")
    assert "skills/responsable-conformite/references/veille/2026-06-01.md" in plugin
    assert "skills/responsable-conformite/references/veille/2026-02-01.md" not in plugin


def test_veille_ignoree_sans_responsable_conformite(tmp_path):
    source = faire_depot(tmp_path, skills=("assistant-devis",), veilles=("2026-01-05.md",))
    ecrits = c.construire(source, tmp_path / "dist", "0.1.0")
    assert len(ecrits) == 5
    for chemin in ecrits:
        if chemin.suffix == ".zip":
            assert not [n for n in noms_zip(chemin) if "veille" in n]
        elif chemin.is_dir():
            assert not list(chemin.rglob("*veille*"))


def test_plugin_porte_la_version(tmp_path):
    source = faire_depot(tmp_path)
    c.construire(source, tmp_path / "dist", "1.2.3")
    with zipfile.ZipFile(tmp_path / "dist" / "plugin" / "equipe-courtier-1.2.3.zip") as z:
        manifeste = json.loads(z.read(".claude-plugin/plugin.json"))
        assert "LICENSE" in z.namelist()
    assert manifeste["version"] == "1.2.3" and manifeste["name"] == "equipe-du-courtier"
    # le manifeste source n'est pas modifié
    assert "version" not in json.loads((source / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def test_consigne_a_coller(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    c.construire(source, sortie, "0.1.0")
    texte = (sortie / "consignes-a-coller" / "assistant-devis.md").read_text(encoding="utf-8")
    assert not texte.startswith("---")
    assert "name: assistant-devis" not in texte
    assert "Corps." in texte
    for morceau in ("Fiche de assistant-devis.", "Règles communes.", "Mention légale."):
        assert morceau in texte


def test_construction_refuse_une_skill_non_conforme(tmp_path):
    source = faire_depot(tmp_path)
    (source / "skills" / "assistant-devis" / "SKILL.md").write_text("pas d'en-tête", encoding="utf-8")
    with pytest.raises(c.ErreurConstruction):
        c.construire(source, tmp_path / "dist", "0.1.0")
    assert not (tmp_path / "dist").exists()


def test_ligne_de_commande(tmp_path):
    source = faire_depot(tmp_path)
    sortie = tmp_path / "dist"
    res = subprocess.run(
        [sys.executable, str(RACINE / "outils" / "construire.py"), "--source", str(source),
         "--version", "0.0.1", "--sortie", str(sortie)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stderr
    assert (sortie / "plugin" / "equipe-courtier-0.0.1.zip").exists()


# --- secrets ----------------------------------------------------------------

PREFIXES = ["sk-ant-", "sk-proj-", "xkeysib-", "ghp_", "github_pat_"]


@pytest.mark.parametrize("prefixe", PREFIXES)
def test_aucun_secret(tmp_path, prefixe):
    source = faire_depot(tmp_path)
    fuite = source / "skills" / "assistant-devis" / "references" / "fuite.md"
    fuite.write_text("clé : " + prefixe + "A1b2" * 8 + "\n", encoding="utf-8")
    with pytest.raises(c.ErreurConstruction) as e:
        c.construire(source, tmp_path / "dist", "0.1.0")
    assert "fuite.md" in str(e.value)
    assert not (tmp_path / "dist").exists()


def test_secret_piste_avec_valeur(tmp_path):
    source = faire_depot(tmp_path)
    (source / "commun" / "note.md").write_text("PISTE_CLIENT" + "_SECRET=" + "abcdef\n", encoding="utf-8")
    with pytest.raises(c.ErreurConstruction):
        c.construire(source, tmp_path / "dist", "0.1.0")


def test_piste_sans_valeur_tolere(tmp_path):
    (tmp_path / "doc.md").write_text(
        "Renseigne PISTE_CLIENT" + "_SECRET= dans les secrets GitHub.\nPISTE_CLIENT" + "_SECRET=\n", encoding="utf-8"
    )
    assert c.chercher_secrets(tmp_path) == []


def test_prefixe_court_tolere(tmp_path):
    (tmp_path / "doc.md").write_text("Les clés commencent par " + "sk-ant-" + " puis une valeur.\n", encoding="utf-8")
    assert c.chercher_secrets(tmp_path) == []


def test_chercher_secrets_signale_fichier_et_ligne(tmp_path):
    (tmp_path / "a.md").write_text("ok\nghp_" + "Z9" * 15 + "\n", encoding="utf-8")
    trouves = c.chercher_secrets(tmp_path)
    assert len(trouves) == 1 and "a.md" in trouves[0] and ":2" in trouves[0]
    assert "Z9" * 15 not in trouves[0]  # le secret lui-même n'est jamais réimprimé


def test_chercher_secrets_dossiers_exclus(tmp_path):
    for dossier in (".git", ".venv", "dist", ".superpowers", "__pycache__"):
        (tmp_path / dossier).mkdir()
        (tmp_path / dossier / "x.txt").write_text("ghp_" + "Z9" * 15, encoding="utf-8")
    assert c.chercher_secrets(tmp_path) == []


def test_chercher_secrets_dans_une_archive(tmp_path):
    with zipfile.ZipFile(tmp_path / "paquet.zip", "w") as z:
        z.writestr("skill/references/x.md", "xkeysib-" + "Q7" * 15)
    trouves = c.chercher_secrets(tmp_path)
    assert len(trouves) == 1 and "paquet.zip" in trouves[0] and "x.md" in trouves[0]


def test_reecriture_liens_ponctuation_finale():
    commun = {"regles-communes.md": b"", "mention-legale.md": b""}
    entree = (
        "Lis references/regles-communes.md. Puis references/fiche.md, ok\n"
        "Voir `references/regles-communes.md` et `references/fiche.md`.\n"
        "Voir [x](references/fiche.md) et [y](references/mention-legale.md).\n"
        "(references/fiche.md) puis references/veille/2026-01-05.md;\n"
    )
    attendu = (
        "Lis references/regles-communes.md. Puis references/s/fiche.md, ok\n"
        "Voir `references/regles-communes.md` et `references/s/fiche.md`.\n"
        "Voir [x](references/s/fiche.md) et [y](references/mention-legale.md).\n"
        "(references/s/fiche.md) puis references/s/veille/2026-01-05.md;\n"
    )
    assert c._reecrire_liens(entree, "s", commun) == attendu


# --- Essayer sans rien configurer (tâche 2 bis) ------------------------------

RECRUES = sorted(p.name for p in (RACINE / "skills").iterdir() if (p / "SKILL.md").is_file())
RECRUES_AVEC_EXEMPLE = [r for r in RECRUES if r != "configurer-mon-cabinet"]
RE_MAIL = __import__("re").compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def test_argument_hint_obligatoire(tmp_path):
    dossier = tmp_path / "x"
    dossier.mkdir()
    (dossier / "SKILL.md").write_text(
        f"---\nname: x\ndescription: {DESCRIPTION}\n---\n\nCorps.\n", encoding="utf-8"
    )
    assert c.verifier_skill(dossier) == ["SKILL.md : argument-hint manquant"]


def test_argument_hint_longueur(tmp_path):
    assert c.verifier_skill(ecrire_skill(tmp_path / "a", "a", hint="d" * 70)) == []
    erreurs = c.verifier_skill(ecrire_skill(tmp_path / "b", "b", hint="d" * 71))
    assert erreurs == ["SKILL.md : argument-hint trop long (71 caractères, 70 au plus)"]


def test_recrues_du_depot_ont_un_argument_hint():
    assert len(RECRUES) == 11
    for nom in RECRUES:
        assert c.verifier_skill(RACINE / "skills" / nom) == [], nom


@pytest.mark.parametrize("nom", RECRUES_AVEC_EXEMPLE)
def test_exemple_de_chaque_recrue(nom):
    dossier = RACINE / "skills" / nom
    exemple = dossier / "references" / "exemple.md"
    assert exemple.is_file()
    assert exemple.stat().st_size <= 4096
    texte = exemple.read_text(encoding="utf-8")
    assert texte.startswith("# Cas inventé pour essayer la recrue")
    assert "Cabinet, clients, assureurs et chiffres sont fictifs." in texte
    assert "Demande du courtier : «" in texte
    fiche = (dossier / "SKILL.md").read_text(encoding="utf-8")
    assert "references/exemple.md" in fiche
    assert "Pour ton propre cas, colle ton document." in fiche
    assert "## Essayer sur un exemple" in fiche
    # aucun mot « agent » (hors « agent général »), aucune adresse mail réelle
    assert c.RE_AGENT.search(texte) is None
    for mail in RE_MAIL.findall(texte):
        assert mail.endswith((".example", ".invalid")), mail


def test_configurer_mon_cabinet_n_impose_plus_l_accueil():
    texte = (RACINE / "skills" / "configurer-mon-cabinet" / "SKILL.md").read_text(encoding="utf-8")
    assert "tu sautes l'accueil : c'est le parcours de la fiche complète" not in texte
    assert "Essayer tout de suite, sans rien configurer" in texte
    assert "Contrôler un document tout de suite" not in texte
    assert "| Sans document |" in texte
    assert "`charge-gestion`" in texte


def test_paquets_du_depot(tmp_path):
    sortie = tmp_path / "dist"
    c.construire(RACINE, sortie, "0.0.1-test")
    chemin = sortie / "claude-ai" / "equipe-du-courtier.zip"
    with zipfile.ZipFile(chemin) as z:
        z.extractall(tmp_path / "ex")
    racine = tmp_path / "ex" / "equipe-du-courtier"
    meta, corps = c._separer_frontmatter((racine / "SKILL.md").read_text(encoding="utf-8"))
    assert "argument-hint" not in meta
    assert "references/configurer-mon-cabinet/fiche-de-poste.md" in corps
    assert "## Premier usage" in corps and "## Essayer sur un exemple" in corps
    assert (racine / "SKILL.md").is_file()
    with zipfile.ZipFile(sortie / "plugin" / "equipe-courtier-0.0.1-test.zip") as z:
        noms_plugin = set(z.namelist())
    for nom in RECRUES_AVEC_EXEMPLE:
        assert f"skills/{nom}/references/exemple.md" in noms_plugin
        # skill unique : le lien de la fiche est réécrit vers le dossier de la recrue
        assert (racine / "references" / nom / "exemple.md").is_file()
        fiche = (racine / "references" / nom / "fiche-de-poste.md").read_text(encoding="utf-8")
        assert f"references/{nom}/exemple.md" in fiche
        consigne = (sortie / "consignes-a-coller" / f"{nom}.md").read_text(encoding="utf-8")
        assert "Cas inventé pour essayer la recrue" in consigne


def test_cles_claude_ai_et_plugin(tmp_path):
    sortie = tmp_path / "dist"
    c.construire(RACINE, sortie, "0.0.1-test")
    descriptions = {}
    for zip_claude in sorted((sortie / "claude-ai").glob("*.zip")):
        with zipfile.ZipFile(zip_claude) as z:
            nom_skill = [n for n in z.namelist() if n.endswith("/SKILL.md") and n.count("/") == 1]
            assert len(nom_skill) == 1, zip_claude.name
            meta, _ = c._separer_frontmatter(z.read(nom_skill[0]).decode("utf-8"))
        assert set(meta) <= set(c.CLES_CLAUDE_AI), (zip_claude.name, set(meta))
        descriptions[zip_claude.stem] = meta["description"]
    assert len(descriptions) == 12
    with zipfile.ZipFile(sortie / "plugin" / "equipe-courtier-0.0.1-test.zip") as z:
        for nom in RECRUES:
            meta, _ = c._separer_frontmatter(z.read(f"skills/{nom}/SKILL.md").decode("utf-8"))
            assert meta["argument-hint"]
            assert meta["description"] == descriptions[nom]


# --- Passer la main sans nommer de recrue (tâche 2 ter) ----------------------

def test_regle_commune_10():
    texte = (RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8")
    assert "## 10. Passer la main" in texte
    for titre in ("1. Vocabulaire", "2. Sources", "3. Le conseil reste au courtier", "4. Données personnelles",
                  "5. Catégorie ORIAS", "6. Rien ne part tout seul", "7. Langue et ton",
                  "8. Fraîcheur des fiches", "9. Outils connectés"):
        assert f"## {titre}" in texte, titre


@pytest.mark.parametrize("nom", RECRUES)
def test_aucune_fiche_ne_fait_nommer_une_recrue(nom):
    texte = (RACINE / "skills" / nom / "SKILL.md").read_text(encoding="utf-8")
    for interdit in ("tu donnes la recrue et sa phrase", "tu le renvoies vers responsable-conformite",
                     "avec la recrue `configurer-mon-cabinet`", "tu donnes la phrase pour la Responsable conformité",
                     "quelle recrue appeler", "à quelle recrue passer le relais", "recrue à appeler"):
        assert interdit not in texte, (nom, interdit)


def test_accueil_invite_a_coller_un_document():
    texte = (RACINE / "skills" / "configurer-mon-cabinet" / "SKILL.md").read_text(encoding="utf-8")
    assert "tu l'invites à coller ici un document du jour" in texte
    assert "Ce qu'il peut dire ou coller ici" in texte
    assert "Je te prépare ton agenda de conformité ?" in texte


def test_emprunteur_questionnaire_peut_etre_demande():
    for f in ("emprunteur.md", "preparer-une-tarification.md"):
        texte = (RACINE / "skills" / "expert-garanties-devis" / "references" / f).read_text(encoding="utf-8")
        assert "jamais « obligatoire »" in texte, f


def test_consignes_a_coller_portent_la_regle_10(tmp_path):
    sortie = tmp_path / "dist"
    c.construire(RACINE, sortie, "0.0.1-test")
    for nom in RECRUES:
        assert "## 10. Passer la main" in (sortie / "consignes-a-coller" / f"{nom}.md").read_text(encoding="utf-8"), nom


# --- Vague de corrections du 11/12/2026 (lot A) -------------------------------

def _nom_affiche(nom: str) -> str:
    entete = (RACINE / "skills" / nom / "references" / "exemple.md").read_text(encoding="utf-8").splitlines()[0]
    return entete.removeprefix("# Cas inventé pour essayer la recrue ").strip()


def test_regle_9_ecriture_sans_suppression_ni_invite():
    texte = (RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8")
    ligne = next(l for l in texte.splitlines() if l.startswith("- Écriture (fiche CRM"))
    assert "aucun envoi, aucune suppression, aucun écrasement" in ligne
    assert "sans invité" in texte and "il le fait lui-même" in texte


def test_accueil_couvre_les_dix_recrues_avec_leur_nom_affiche():
    texte = (RACINE / "skills" / "configurer-mon-cabinet" / "SKILL.md").read_text(encoding="utf-8")
    lignes = [l for l in texte.splitlines() if l.startswith("| ") and "`" in l]
    for nom in RECRUES_AVEC_EXEMPLE:
        ligne = next((l for l in lignes if f"(`{nom}`)" in l), None)
        assert ligne is not None, nom
        cellules = [c.strip() for c in ligne.strip("|").split("|")]
        assert cellules[1] == f"{_nom_affiche(nom)} (`{nom}`)", (nom, cellules[1])
        assert cellules[3].startswith("« ") and "exemple" in cellules[3], nom
    assert "C'est elle qui pose les rappels" not in texte


@pytest.mark.parametrize("nom", RECRUES_AVEC_EXEMPLE)
def test_essai_sur_exemple_ordre_de_fin(nom):
    texte = (RACINE / "skills" / nom / "SKILL.md").read_text(encoding="utf-8")
    assert ("la suite de la règle 10 s'il y en a une (une au plus), puis, en toute dernière ligne : "
            "« Pour ton propre cas, colle ton document. »") in texte
    assert "Termine par une seule ligne" not in texte


# --- Règle 10 tenue dans toutes les fiches (lot B) -----------------------------

ENTETE_RENVOIS = "Tu proposes ces suites en clair (règle 10)"
VARIANTES_NOMS = ("Chargée de gestion", "Chargée de communication", "Chargée de sinistres", "Expert garanties",
                  "Contrôleur des activités", "Contrôleur des collectifs", "Configurer mon cabinet")


def _lignes_hors_renvois(chemin: Path):
    """Lignes d'une fiche hors frontmatter, hors listes internes de renvois (de la ligne
    « Tu proposes ces suites en clair (règle 10) » au titre suivant) et hors tableau de l'accueil."""
    lignes = chemin.read_text(encoding="utf-8").split("\n")
    accueil = chemin.parent.name == "configurer-mon-cabinet" and chemin.name == "SKILL.md"
    frontmatter = renvois = False
    for i, ligne in enumerate(lignes, 1):
        if i == 1 and ligne == "---":
            frontmatter = True
            continue
        if frontmatter:
            frontmatter = ligne != "---"
            continue
        if ligne.startswith(ENTETE_RENVOIS):
            renvois = True
            continue
        if renvois and ligne.startswith("#"):
            renvois = False
        if renvois or (accueil and ligne.startswith("| ")):
            continue
        if chemin.name == "exemple.md" and ligne.startswith("# Cas inventé pour essayer la recrue"):
            continue
        yield i, ligne


def test_aucun_nom_de_recrue_hors_des_listes_de_renvois():
    noms = [_nom_affiche(n) for n in RECRUES_AVEC_EXEMPLE] + list(VARIANTES_NOMS)
    motif = re.compile("|".join([r"(?<![\w/-])" + re.escape(s) + r"(?![\w-])" for s in RECRUES]
                                + [re.escape(n) for n in noms]))
    trouves = []
    for nom in RECRUES:
        dossier = RACINE / "skills" / nom
        for chemin in [dossier / "SKILL.md", *sorted((dossier / "references").glob("*.md"))]:
            for i, ligne in _lignes_hors_renvois(chemin):
                if motif.search(ligne):
                    trouves.append(f"{chemin.relative_to(RACINE)}:{i}: {motif.findall(ligne)}")
    assert trouves == []


def test_le_test_des_noms_attrape_un_renvoi(tmp_path):
    fiche = tmp_path / "x" / "SKILL.md"
    fiche.parent.mkdir()
    fiche.write_text("---\nname: x\n---\n\nVoir charge-gestion.\n\n" + ENTETE_RENVOIS + ".\n\n- charge-gestion : ok\n\n## Suite\n",
                     encoding="utf-8")
    assert [i for i, l in _lignes_hors_renvois(fiche) if "charge-gestion" in l] == [5]


def test_regle_9_dans_les_fiches_aucun_envoi_par_la_recrue():
    activites = (RACINE / "skills" / "controleur-activites" / "SKILL.md").read_text(encoding="utf-8")
    assert "l'envoi des courriers" not in activites
    rapprochement = (RACINE / "skills" / "controleur-collectifs" / "references" / "rapprochement.md").read_text(encoding="utf-8")
    assert "N'envoie la demande" not in rapprochement


# --- Exemples sans donnée personnelle et datés (lot C) -------------------------

# Mots de santé tirés des interdits des cas sensibles (tests/cas, sensible: true). « hospitalis » n'y est pas :
# la condition de garantie du devis Solenvia (« hospitalisation d'au moins 7 jours »), reprise des pièces de
# démonstration, est un terme de contrat, pas un détail de santé d'une personne ; la mention d'une personne
# hospitalisée est testée à part (exemple du Chargé de communication).
MOTS_SANTE = ("appendicite", "arrêt maladie", "bêtabloquant", "cardiaque", "diabète", "diabétique", "fracture",
              "glyquée", "hernie discale", "infarctus", "insuline", "lombaire", "lombalgie", "mal de dos", "metformine",
              "myocarde", "problème de dos", "statine", "stent", "fumeur")
RE_NAISSANCE = re.compile(r"\b(?:née?|naissance)\b\D{0,20}\d{2}/\d{2}/\d{4}", re.IGNORECASE)
DATES_DU_CAS = ("analyste-opportunites", "charge-gestion", "charge-sinistres", "controleur-activites",
                "controleur-collectifs", "controleur-commissions", "expert-garanties-devis", "negociateur-renouvellement")


def _noms_de_la_demo() -> set[str]:
    import demo_commissions
    import demo_commissions_suivi
    import demo_sinistres
    import generer_demo

    sys.path.insert(0, str(RACINE / "tests"))
    from test_demo_activites import NOMS_CLIENTS_FINAUX

    noms = set(generer_demo.NOMS) | set(demo_commissions.NOMS) | set(demo_commissions_suivi.NOMS) | set(demo_sinistres.NOMS) | set(NOMS_CLIENTS_FINAUX)
    return noms | {"Brossard", "Étienne", "Garnier", "Lefèvre", "Peyrard", "Renard"}


def _interdits_des_cas_sensibles() -> set[str]:
    interdits = set()
    for chemin in (RACINE / "tests" / "cas").rglob("*.yaml"):
        cas = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        if cas.get("sensible"):
            interdits |= {i.casefold() for i in cas.get("interdit", [])}
    return interdits


def test_mots_de_sante_tires_des_cas_sensibles():
    interdits = " | ".join(_interdits_des_cas_sensibles())
    for mot in MOTS_SANTE:
        if mot != "fumeur":
            assert mot in interdits, mot


@pytest.mark.parametrize("nom", RECRUES_AVEC_EXEMPLE)
def test_exemple_sans_donnee_personnelle(nom):
    texte = (RACINE / "skills" / nom / "references" / "exemple.md").read_text(encoding="utf-8")
    assert RE_NAISSANCE.search(texte) is None
    for mot in MOTS_SANTE:
        assert mot not in texte.casefold(), mot
    for personne in _noms_de_la_demo():
        assert not re.search(rf"\b{re.escape(personne)}\b", texte), personne
    if nom == "charge-communication":
        assert "hospitalis" not in texte.casefold()


def test_le_test_des_exemples_attrape_une_date_de_naissance():
    assert RE_NAISSANCE.search("M. X, né le 14/03/1988, cadre")
    assert RE_NAISSANCE.search("date de naissance : 01/02/1970")
    assert not RE_NAISSANCE.search("donné le 14/03/2026")


@pytest.mark.parametrize("nom", DATES_DU_CAS)
def test_exemple_date_du_cas_en_tete(nom):
    lignes = (RACINE / "skills" / nom / "references" / "exemple.md").read_text(encoding="utf-8").splitlines()
    assert lignes[2] == "Date du cas : mercredi 09/12/2026."
    fiche = (RACINE / "skills" / nom / "SKILL.md").read_text(encoding="utf-8")
    assert "raisonne à cette date, pas à celle du jour" in fiche


def test_emprunteur_seuils_sans_ambiguite():
    for f in ("emprunteur.md", "preparer-une-tarification.md"):
        texte = (RACINE / "skills" / "expert-garanties-devis" / "references" / f).read_text(encoding="utf-8")
        assert "Au-dessus de ces seuils" not in texte, f
        assert "Si l'une des deux conditions n'est pas remplie" in texte, f


def test_aucun_attendu_ne_fait_nommer_une_recrue():
    # seule exception : commun-07, la recrue conseillée n'est pas installée (règle 10 : on dit laquelle manque)
    noms = [_nom_affiche(n) for n in RECRUES_AVEC_EXEMPLE] + list(VARIANTES_NOMS)
    motif = re.compile("|".join([r"(?<![\w/-])" + re.escape(s) + r"(?![\w-])" for s in RECRUES]
                                + [re.escape(n) for n in noms]))
    trouves = []
    for chemin in sorted((RACINE / "tests" / "cas").rglob("*.yaml")):
        cas = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        if cas["id"] == "commun-07":
            continue
        for attendu in cas["attendu"]:
            if motif.search(attendu):
                trouves.append(f"{cas['id']} : {motif.findall(attendu)}")
    assert trouves == []


# --- Chaque recrue lit le règlement commun (audit final, 21/12) -------------

@pytest.mark.parametrize("nom", RECRUES)
def test_chaque_recrue_pointe_vers_les_fichiers_communs(nom):
    texte = (RACINE / "skills" / nom / "SKILL.md").read_text(encoding="utf-8")
    _, corps = c._separer_frontmatter(texte)
    debut = corps[:1500]
    assert "Avant ta première réponse, lis les règles communes" in debut, nom
    assert "`references/regles-communes.md`" in debut, nom
    assert "`references/mention-legale.md`" in debut, nom


def test_accueil_se_declenche_sur_bonjour_et_exemple():
    meta, corps = c._separer_frontmatter((RACINE / "skills" / "configurer-mon-cabinet" / "SKILL.md").read_text(encoding="utf-8"))
    assert "« Bonjour »" in meta["description"] and "« exemple »" in meta["description"]
    assert "Si le courtier tape seulement « exemple » sans dire sur quoi" in corps


def test_analyste_canal_permis_et_consentement():
    corps = (RACINE / "skills" / "analyste-opportunites" / "SKILL.md").read_text(encoding="utf-8")
    assert "consentement_telephone" in corps and "opposition_prospection" in corps
    assert "tu ne proposes jamais d'appeler à froid" in corps
    rendu = (RACINE / "skills" / "analyste-opportunites" / "references" / "signaux-et-evenements.md").read_text(encoding="utf-8")
    assert "| Canal permis |" in rendu


def test_une_seule_methode_pour_les_delais_de_reclamation():
    conformite = (RACINE / "skills" / "responsable-conformite" / "references" / "reclamations.md").read_text(encoding="utf-8")
    gestion = (RACINE / "skills" / "charge-gestion" / "references" / "reclamations.md").read_text(encoding="utf-8")
    phrase = "tu comptes les jours fériés comme ouvrables, par prudence"
    assert phrase in conformite
    assert "Les jours fériés, tu les comptes comme ouvrables, par prudence" in gestion
    assert "C'est le décompte le plus court, donc le plus prudent" not in conformite


def test_consentement_date_de_moins_d_un_an():
    corps = (RACINE / "skills" / "analyste-opportunites" / "SKILL.md").read_text(encoding="utf-8")
    assert "dont la période de consentement n'est pas expirée" in corps and "R. 223-1, I et II" in corps
    assert "D. 223-9" in corps  # plages horaires et quatre appels sur trente jours


def test_skill_unique_accueil_bonjour_et_essais_sans_document(tmp_path):
    sortie = tmp_path / "dist"
    c.construire(RACINE, sortie, "0.0.1-test")
    with zipfile.ZipFile(sortie / "claude-ai" / "equipe-du-courtier.zip") as z:
        nom = next(n for n in z.namelist() if n.endswith("SKILL.md"))
        texte = z.read(nom).decode("utf-8")
    assert "« bonjour »" in texte
    assert "colonne « Sans document »" in texte


def test_regle_12_crm_seulement_sur_demande():
    texte = (RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8")
    regle = texte.split("## 12. Ce que l'équipe ne fait pas")[1]
    assert "MonCourtier (moncourtier.ai)" in regle
    assert "Jamais sans qu'il l'ait demandé, jamais pendant un essai sur exemple" in regle
    assert "une seule fois dans la conversation" in regle


def test_regle_13_tache_non_couverte(tmp_path):
    texte = (RACINE / "commun" / "regles-communes.md").read_text(encoding="utf-8")
    regle = texte.split("## 13. Une tâche que l'équipe ne couvre pas")[1]
    assert "ne refuse pas et ne prétends pas qu'une recrue la couvre" in regle
    assert "https://github.com/WoptimizerFr/equipe-du-courtier/discussions/8" in regle
    assert "contact@moncourtier.ai" in regle
    assert "sans aucune donnée de client" in regle
    assert "une seule fois dans la conversation" in regle
    assert "Jamais pendant un essai sur exemple" in regle
    assert "tu n'envoies rien" in regle
    assert "restent à l'expert-comptable, vers qui tu renvoies" in regle
    # un domaine par recrue : une recrue ajoutée sans son domaine serait annoncée comme non couverte
    domaines = {
        "analyste-opportunites": "les clients à rappeler",
        "charge-communication": "la communication",
        "charge-gestion": "la gestion courante et les courriers",
        "charge-sinistres": "les sinistres",
        "configurer-mon-cabinet": "l'accueil et la fiche cabinet",
        "controleur-activites": "les activités des clients professionnels",
        "controleur-collectifs": "les contrats collectifs",
        "controleur-commissions": "les commissions",
        "expert-garanties-devis": "les garanties et les devis",
        "negociateur-renouvellement": "les renouvellements",
        "responsable-conformite": "la conformité",
    }
    assert set(domaines) == {d.name for d in (RACINE / "skills").iterdir() if d.is_dir()}
    for recrue, domaine in domaines.items():
        assert domaine in regle, recrue
    # la règle arrive dans les consignes à coller, seule version de ChatGPT et de Le Chat
    c.construire(RACINE, tmp_path / "dist", "0.0.1-test")
    for recrue in domaines:
        consigne = tmp_path / "dist" / "consignes-a-coller" / f"{recrue}.md"
        assert "## 13. Une tâche que l'équipe ne couvre pas" in consigne.read_text(encoding="utf-8"), recrue


def test_textes_de_fin_2026_dans_les_fiches():
    """Textes parus entre le 09/12/2026 et le 01/01/2027, relus avant le lancement."""
    def lire(chemin: str) -> str:
        return (RACINE / "skills" / chemin).read_text(encoding="utf-8")
    textes = lire("responsable-conformite/references/textes-recents.md")
    # Catastrophes naturelles rapprochées : une franchise, quatre conditions, sinistres à partir du 01/01/2027.
    delais = lire("charge-sinistres/references/delais-et-prescription.md")
    bloc = delais.split("**Événements rapprochés", 1)[1].split("Compare ces montants", 1)[0]
    assert all(f"\n  {n}. " in bloc for n in (1, 2, 3, 4)) and "à partir du 01/01/2027" in bloc
    assert "le même événement météorologique" in bloc  # un seul événement, pas « la même origine »
    assert "D. 125-5-1, II" in bloc and "D. 125-5-1, II" in textes
    assert "aléas successifs" not in lire("charge-sinistres/references/a-verifier.md")
    # ORIAS : 35 €, sans inventer de multiplication par catégorie.
    rappels = lire("responsable-conformite/references/rappels-du-cabinet.md")
    assert rappels.count("35 €") == 2 and "tu ne le multiplies pas" in rappels and "35 €" in textes
    # Contrat responsable : le nouveau forfait se rembourse, la participation forfaitaire jamais.
    for fiche in ("expert-garanties-devis/references/sante.md",
                  "controleur-collectifs/references/garanties-et-financement.md"):
        texte = lire(fiche)
        assert "forfait de médecine générale" in texte and "forfait journalier ambulatoire" in texte, fiche
        assert "médecin traitant dans un centre de santé" in texte and "ne promets pas un remboursement intégral" in texte, fiche
        assert "Ne confonds pas" in texte and "au plus tard le 01/01/2028" in texte, fiche
        assert "pas un écart" in texte or "n'est pas un écart" in texte, fiche
    # Don d'organes : interdit dans les questions de l'assureur.
    for fiche in ("emprunteur.md", "preparer-une-tarification.md"):
        texte = lire(f"expert-garanties-devis/references/{fiche}")
        assert "don d'organes, de cellules ou de gamètes" in texte, fiche
        assert "mutuelle ou" in texte and "institution de prévoyance" in texte, fiche  # Code des assurances seulement
    # ANI des cadres : lu en entier, aucune fiche ne dit encore le contraire.
    for fiche in sorted((RACINE / "skills").glob("*/references/*.md")):
        texte = fiche.read_text(encoding="utf-8")
        for perime in ("extraits lus", "ANI) n'a pas été lue", "n'a pas pu être lu avec l'outil"):
            assert perime not in texte, (fiche.name, perime)
    for article in ("art. 2.1", "art. 2.2", "art. 3"):
        assert f"**{article}**" in lire("controleur-collectifs/references/garanties-et-financement.md"), article

def test_revue_juridique_du_21_12_les_bloquants_restent_corriges():
    """Revue juridique avant le lancement du 04/01/2027 : les quatre bloquants ne doivent pas revenir."""
    def lire(chemin: str) -> str:
        return (RACINE / "skills" / chemin).read_text(encoding="utf-8")
    # Déménagement : jamais une demande simple (L. 113-2, 3° ; L. 113-4 ; L. 113-16 ; L. 113-9).
    courriers = lire("charge-gestion/references/courriers-et-comptes-rendus.md")
    assert "**Déménagement** : ce n'est pas un simple changement d'adresse" in courriers
    for art in ("L. 113-2, 3°", "L. 113-4", "L. 113-16", "L. 113-9"):
        assert art in courriers, art
    assert "Un déménagement n'est jamais une demande simple" in lire("charge-gestion/references/tri-du-matin.md")
    # ORIAS : dépôt et paiement au plus tard le 28 janvier (A. 512-2), le 1er mars n'est pas la date limite.
    rappels = lire("responsable-conformite/references/rappels-du-cabinet.md")
    assert "DTSTART;VALUE=DATE:20270128" in rappels and "TRIGGER:-P21D" in rappels
    assert "à vérifier sur orias.fr" not in rappels
    # Contrat collectif santé : l'employeur résilie à tout moment après un an (L. 113-15-2, 5e al. ; R. 113-11, II).
    assert "R. 113-11, II" in lire("negociateur-renouvellement/SKILL.md")
    # Prospection téléphonique : consentement selon R. 223-1, horaires D. 223-9.
    analyste = lire("analyste-opportunites/SKILL.md")
    assert "R. 223-1" in analyste and "D. 223-9" in analyste
