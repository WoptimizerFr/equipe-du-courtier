#!/usr/bin/env python3
"""Construit les paquets de « L'équipe du courtier » à partir des sources du dépôt.

Sorties (dans le dossier de sortie) :
  claude-ai/equipe-du-courtier.zip   une seule skill qui renvoie vers la fiche de chaque recrue
  claude-ai/<skill>.zip              un ZIP par skill
  plugin/equipe-courtier-<version>.zip   l'archive du plugin Claude Code
  consignes-a-coller/<skill>.md      la version texte de chaque recrue
  marketplace/                       le plugin décompressé, poussé sur la branche « versions »
                                     que lit la marketplace Claude (mise à jour automatique)

Chaque paquet porte references/version.md (numéro, date, page des versions), lu par la
règle 11 du règlement commun pour proposer une mise à jour.

Les copies (commun/*.md, dernières éditions de veille/) se font uniquement dans
les paquets produits, jamais dans l'arbre source.

Usage : python outils/construire.py --version <x.y.z> [--sortie dist] [--date AAAA-MM-JJ]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import yaml

NOM_PLUGIN = "equipe-du-courtier"
NOM_SKILL_UNIQUE = "equipe-du-courtier"
SKILL_VEILLE = "responsable-conformite"
NB_EDITIONS_VEILLE = 4
DEPOT = "WoptimizerFr/equipe-du-courtier"
PAGE_VERSIONS = f"https://github.com/{DEPOT}/releases"
BRANCHE_VERSIONS = "versions"
FICHIER_VERSION = "version.md"

NOM_MAX = 64
DESCRIPTION_MAX = 200  # limite claude.ai (la spécification Agent Skills admet 1024)
CLES_CLAUDE_AI = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")  # seules clés admises à l'import claude.ai
ARGUMENT_HINT_MAX = 70  # indication de saisie affichée par claude.ai après le nom de la skill

DOSSIERS_IGNORES = {".git", ".venv", "dist", ".superpowers", "__pycache__"}
FICHIERS_IGNORES = {".DS_Store"}

RE_NOM = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RE_AGENT = re.compile(r"\bagents?\b(?!\s+(?:général|généraux))", re.IGNORECASE)
RE_LIEN_REF = re.compile(r"(?<![\w/.\-])references/([\w./\-]*[\w/\-])")
RE_EDITION = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
RE_SECRET_CLE = re.compile(r"(?:sk-ant-|sk-proj-|xkeysib-|ghp_|github_pat_)[A-Za-z0-9_\-]{20,}")
RE_SECRET_PISTE = re.compile(r"PISTE_CLIENT_SECRET[ \t]*=[\"']?[^\s\"']")

DATE_ZIP = (2026, 1, 1, 0, 0, 0)  # date fixe : archives reproductibles


class ErreurConstruction(Exception):
    """La construction est refusée (skill non conforme, secret détecté...)."""


# --- Vérifications ----------------------------------------------------------

def _separer_frontmatter(texte: str) -> tuple[dict | None, str]:
    """Renvoie (métadonnées ou None si absentes/illisibles, corps)."""
    m = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", texte, re.DOTALL)
    if not m:
        return None, texte
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None, texte[m.end():]
    return (meta if isinstance(meta, dict) else None), texte[m.end():]


def _mots_agent(chemin: Path, libelle: str) -> list[str]:
    erreurs = []
    for n, ligne in enumerate(chemin.read_text(encoding="utf-8").splitlines(), start=1):
        if RE_AGENT.search(ligne):
            erreurs.append(f"{libelle}:{n} : le mot « agent » est interdit pour une recrue (« agent général » reste permis)")
    return erreurs


def verifier_skill(dossier: Path) -> list[str]:
    """Liste d'erreurs, vide si la skill est conforme."""
    dossier = Path(dossier)
    fichier = dossier / "SKILL.md"
    if not fichier.is_file():
        return [f"{dossier.name} : SKILL.md absent"]
    erreurs: list[str] = []
    texte = fichier.read_text(encoding="utf-8")
    meta, _ = _separer_frontmatter(texte)
    meta = meta or {}

    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        erreurs.append("SKILL.md : name manquant")
    elif len(name) > NOM_MAX or not RE_NOM.fullmatch(name):
        erreurs.append(
            f"SKILL.md : name invalide « {name} » (minuscules, chiffres et tirets seulement, "
            f"{NOM_MAX} caractères au plus, ni tiret au début ou à la fin ni double tiret)"
        )
    elif name != dossier.name:
        erreurs.append(f"SKILL.md : name « {name} » différent du nom du dossier « {dossier.name} »")

    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        erreurs.append("SKILL.md : description manquante")
    elif len(description) > DESCRIPTION_MAX:
        erreurs.append(f"SKILL.md : description trop longue ({len(description)} caractères, {DESCRIPTION_MAX} au plus)")

    hint = meta.get("argument-hint")
    if not isinstance(hint, str) or not hint.strip():
        erreurs.append("SKILL.md : argument-hint manquant")
    elif len(hint) > ARGUMENT_HINT_MAX:
        erreurs.append(f"SKILL.md : argument-hint trop long ({len(hint)} caractères, {ARGUMENT_HINT_MAX} au plus)")

    erreurs += _mots_agent(fichier, "SKILL.md")
    for ref in sorted((dossier / "references").glob("*.md")):
        erreurs += _mots_agent(ref, f"references/{ref.name}")
    return erreurs


def _parcourir(racine: Path):
    for chemin in sorted(racine.rglob("*")):
        relatif = chemin.relative_to(racine)
        if any(p in DOSSIERS_IGNORES for p in relatif.parts[:-1]) or not chemin.is_file():
            continue
        if chemin.name in FICHIERS_IGNORES:
            continue
        yield chemin, relatif


def _lignes_suspectes(texte: str):
    for n, ligne in enumerate(texte.splitlines(), start=1):
        if RE_SECRET_CLE.search(ligne) or RE_SECRET_PISTE.search(ligne):
            yield n


def chercher_secrets(racine: Path) -> list[str]:
    """Fichiers et lignes suspects (« chemin:ligne »), archives ZIP comprises.

    Le secret lui-même n'est jamais réimprimé.
    """
    racine = Path(racine)
    trouves: list[str] = []
    for chemin, relatif in _parcourir(racine):
        if chemin.suffix == ".zip" and zipfile.is_zipfile(chemin):
            with zipfile.ZipFile(chemin) as z:
                for info in z.infolist():
                    if info.is_dir():
                        continue
                    texte = z.read(info).decode("utf-8", errors="replace")
                    trouves += [f"{relatif}!{info.filename}:{n}" for n in _lignes_suspectes(texte)]
            continue
        texte = chemin.read_bytes().decode("utf-8", errors="replace")
        trouves += [f"{relatif}:{n}" for n in _lignes_suspectes(texte)]
    return trouves


# --- Contenu des paquets ----------------------------------------------------

def _lister_skills(source: Path) -> list[Path]:
    racine = source / "skills"
    if not racine.is_dir():
        return []
    return sorted(d for d in racine.iterdir() if d.is_dir() and d.name not in DOSSIERS_IGNORES)


def _fichiers_commun(source: Path) -> dict[str, bytes]:
    commun = source / "commun"
    if not commun.is_dir():
        return {}
    return {f.name: f.read_bytes() for f in sorted(commun.glob("*.md"))}


def _editions_veille(source: Path) -> dict[str, bytes]:
    veille = source / "veille"
    if not veille.is_dir():
        return {}
    editions = sorted((f for f in veille.iterdir() if f.is_file() and RE_EDITION.match(f.name)), reverse=True)
    return {f.name: f.read_bytes() for f in editions[:NB_EDITIONS_VEILLE]}


def _contenu_source(dossier: Path) -> dict[str, bytes]:
    """Fichiers de la skill telle qu'écrite dans les sources, chemins relatifs."""
    return {rel.as_posix(): f.read_bytes() for f, rel in _parcourir(dossier)}


def _fichiers_skill(dossier: Path, commun: dict[str, bytes], veille: dict[str, bytes]) -> dict[str, bytes]:
    """Contenu complet d'une skill empaquetée : sources + copies commun + veille."""
    fichiers = _contenu_source(dossier)
    for nom, contenu in commun.items():
        fichiers[f"references/{nom}"] = contenu
    if dossier.name == SKILL_VEILLE:
        for nom, contenu in veille.items():
            fichiers[f"references/veille/{nom}"] = contenu
    return fichiers


def _pour_claude_ai(fichiers: dict[str, bytes]) -> dict[str, bytes]:
    """Copie des fichiers dont le frontmatter de SKILL.md ne garde que les clés admises par claude.ai."""
    meta, corps = _separer_frontmatter(fichiers["SKILL.md"].decode("utf-8"))
    gardees = {k: v for k, v in (meta or {}).items() if k in CLES_CLAUDE_AI}
    fm = yaml.safe_dump(gardees, allow_unicode=True, sort_keys=False, width=10_000)
    sortie = dict(fichiers)
    sortie["SKILL.md"] = f"---\n{fm}---\n{corps}".encode("utf-8")
    return sortie


def _ecrire_zip(chemin: Path, fichiers: dict[str, bytes]) -> Path:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for nom in sorted(fichiers):
            info = zipfile.ZipInfo(nom, DATE_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, fichiers[nom])
    return chemin


def _meta_skill(dossier: Path) -> tuple[str, str]:
    meta, _ = _separer_frontmatter((dossier / "SKILL.md").read_text(encoding="utf-8"))
    return meta["name"], " ".join(str(meta["description"]).split())


def _reecrire_liens(texte: str, skill: str, commun: dict[str, bytes]) -> str:
    """references/<f> devient references/<skill>/<f>, sauf pour les fichiers communs."""
    def remplacer(m: re.Match) -> str:
        return m.group(0) if m.group(1) in commun else f"references/{skill}/{m.group(1)}"
    return RE_LIEN_REF.sub(remplacer, texte)


def _skill_unique(skills: list[Path], commun: dict[str, bytes], contenus: dict[str, dict[str, bytes]]) -> dict[str, bytes]:
    """Une seule skill qui renvoie vers la fiche de chaque recrue."""
    lignes = [
        "| Recrue | Quand l'utiliser | Fiche |",
        "|---|---|---|",
    ]
    for dossier in skills:
        nom, description = _meta_skill(dossier)
        lignes.append(f"| `{nom}` | {description.replace('|', '/')} | `references/{nom}/fiche-de-poste.md` |")
    meta = {
        "name": NOM_SKILL_UNIQUE,
        "description": (
            "Équipe de recrues pour courtiers en assurance français : repère la recrue qui correspond "
            "à la demande du courtier puis suis sa fiche de poste."
        ),
        "argument-hint": "dis ce que tu veux faire, ou laisse vide pour commencer",
    }
    corps = (
        "# L'équipe du courtier\n\n"
        "Cette skill regroupe les recrues de l'équipe. Elle ne fait rien d'elle-même : elle t'oriente "
        "vers la fiche de poste de la recrue adaptée.\n\n"
        "## Avant de commencer\n\n"
        "Lis `references/regles-communes.md` et `references/mention-legale.md` : elles s'appliquent à "
        "toutes les recrues.\n\n"
        "## Premier usage\n\n"
        "Si la demande est vide, si c'est « bonjour », « salut », « par quoi on commence ? », « configure mon cabinet » ou "
        "« qu'est-ce que tu sais faire ? », suis l'accueil de "
        "`references/configurer-mon-cabinet/fiche-de-poste.md`.\n\n"
        "## Essayer sur un exemple\n\n"
        "Si le courtier tape « exemple » sans dire pour quelle recrue, propose-lui en une liste courte "
        "les essais sur un cas inventé de la colonne « Sans document » du tableau de l'accueil "
        "(`references/configurer-mon-cabinet/fiche-de-poste.md`), puis suis la fiche de poste de la recrue choisie.\n\n"
        "## Choisir la recrue\n\n"
        "Repère dans le tableau la recrue qui correspond à la demande, ouvre sa fiche de poste, puis suis-la. "
        "Si aucune recrue ne correspond, dis-le au courtier au lieu d'improviser.\n\n"
        + "\n".join(lignes)
        + "\n"
    )
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10_000)
    fichiers = {"SKILL.md": f"---\n{fm}---\n\n{corps}".encode("utf-8")}
    for nom, contenu in commun.items():
        fichiers[f"references/{nom}"] = contenu
    for dossier in skills:
        for rel, contenu in contenus[dossier.name].items():
            if rel.startswith("references/") and rel[len("references/"):] in commun:
                continue  # fichiers communs : posés une seule fois, à la racine
            if rel == "SKILL.md":
                _, corps = _separer_frontmatter(contenu.decode("utf-8"))
                cible, contenu = "fiche-de-poste.md", corps.lstrip().encode("utf-8")
            elif rel.startswith("references/"):
                cible = rel[len("references/"):]
            else:
                cible = rel
            if cible.endswith(".md"):
                contenu = _reecrire_liens(contenu.decode("utf-8"), dossier.name, commun).encode("utf-8")
            fichiers[f"references/{dossier.name}/{cible}"] = contenu
    return fichiers


def _consigne_a_coller(fichiers: dict[str, bytes], commun: dict[str, bytes]) -> str:
    _, corps = _separer_frontmatter(fichiers["SKILL.md"].decode("utf-8"))
    parties = [corps.strip()]
    refs = sorted(r for r in fichiers if r.startswith("references/") and r.endswith(".md"))
    refs.sort(key=lambda r: (r[len("references/"):] not in commun, r))  # fichiers communs d'abord
    for ref in refs:
        parties.append(f"---\n\n## Référence : {ref[len('references/'):]}\n\n{fichiers[ref].decode('utf-8').strip()}")
    return "\n\n".join(parties) + "\n"


def _version_md(version: str, date: dt.date, automatique: bool) -> bytes:
    """Fichier lu par la règle 11 du règlement commun."""
    if automatique:
        maj = "automatique : installée par la marketplace de Claude, l'équipe se met à jour seule."
    else:
        maj = ("manuelle : pour une nouvelle version, retélécharger le fichier sur la page des versions "
               "et remplacer l'ancien dans l'assistant.")
    return (
        "# Version de l'équipe\n\n"
        f"- Version : {version}\n"
        f"- Publiée le : {date:%d/%m/%Y}\n"
        f"- Mise à jour : {maj}\n"
        f"- Page des versions : {PAGE_VERSIONS}\n"
    ).encode("utf-8")


def _marketplace(plugin: dict[str, bytes], manifeste: bytes, version_auto: bytes) -> dict[str, bytes]:
    """Le plugin décompressé, avec son catalogue, pour la branche que lit la marketplace."""
    fichiers = {
        nom: (version_auto if nom.endswith(f"/references/{FICHIER_VERSION}") else contenu)
        for nom, contenu in plugin.items()
    }
    description = json.loads(manifeste)["description"]
    catalogue = {
        "name": "equipe-courtier",
        "description": description,
        "owner": {"name": "Laurent Scornet"},
        "plugins": [{"name": NOM_PLUGIN, "source": "./", "description": description}],
    }
    fichiers[".claude-plugin/marketplace.json"] = (json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fichiers["README.md"] = (
        "# L'équipe du courtier : versions publiées\n\n"
        "Cette branche contient seulement l'équipe construite, telle qu'elle s'installe. "
        "Elle est réécrite à chaque version.\n\n"
        f"Les sources, la documentation et les contributions sont sur la branche `construction` : https://github.com/{DEPOT}\n"
    ).encode("utf-8")
    return fichiers


def _ecrire_dossier(dossier: Path, fichiers: dict[str, bytes]) -> Path:
    shutil.rmtree(dossier, ignore_errors=True)
    for nom, contenu in fichiers.items():
        chemin = dossier / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(contenu)
    return dossier


def _manifeste_plugin(source: Path, version: str) -> bytes:
    chemin = source / ".claude-plugin" / "plugin.json"
    if not chemin.is_file():
        raise ErreurConstruction("Manifeste du plugin absent : .claude-plugin/plugin.json")
    manifeste = json.loads(chemin.read_text(encoding="utf-8"))
    manifeste["version"] = version
    return (json.dumps(manifeste, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


# --- Construction -----------------------------------------------------------

def construire(source: Path, sortie: Path, version: str, date: dt.date | None = None) -> list[Path]:
    """Écrit tous les paquets et renvoie la liste des fichiers produits (dossier marketplace compris)."""
    source, sortie = Path(source), Path(sortie)
    date = date or dt.date.today()
    skills = _lister_skills(source)

    erreurs = [f"{d.name} : {e}" for d in skills for e in verifier_skill(d)]
    if erreurs:
        raise ErreurConstruction("Skills non conformes :\n" + "\n".join(erreurs))
    suspects = chercher_secrets(source)
    if suspects:
        raise ErreurConstruction("Secrets suspects dans les sources :\n" + "\n".join(suspects))

    commun = _fichiers_commun(source)
    commun[FICHIER_VERSION] = _version_md(version, date, automatique=False)
    veille = _editions_veille(source)
    contenus = {d.name: _fichiers_skill(d, commun, veille) for d in skills}

    for sous_dossier in ("claude-ai", "plugin", "consignes-a-coller", "marketplace"):
        shutil.rmtree(sortie / sous_dossier, ignore_errors=True)

    ecrits: list[Path] = []
    unique = _skill_unique(skills, commun, {d.name: contenus[d.name] for d in skills})
    ecrits.append(_ecrire_zip(
        sortie / "claude-ai" / f"{NOM_SKILL_UNIQUE}.zip",
        {f"{NOM_SKILL_UNIQUE}/{rel}": c for rel, c in _pour_claude_ai(unique).items()},
    ))

    manifeste = _manifeste_plugin(source, version)
    plugin = {".claude-plugin/plugin.json": manifeste}
    licence = source / "LICENSE"
    if licence.is_file():
        plugin["LICENSE"] = licence.read_bytes()

    for d in skills:
        fichiers = contenus[d.name]
        ecrits.append(_ecrire_zip(sortie / "claude-ai" / f"{d.name}.zip", {f"{d.name}/{rel}": c for rel, c in _pour_claude_ai(fichiers).items()}))
        plugin.update({f"skills/{d.name}/{rel}": c for rel, c in fichiers.items()})
        consigne = sortie / "consignes-a-coller" / f"{d.name}.md"
        consigne.parent.mkdir(parents=True, exist_ok=True)
        consigne.write_text(_consigne_a_coller(fichiers, commun), encoding="utf-8")
        ecrits.append(consigne)

    ecrits.append(_ecrire_zip(sortie / "plugin" / f"equipe-courtier-{version}.zip", plugin))
    version_auto = _version_md(version, date, automatique=True)
    ecrits.append(_ecrire_dossier(sortie / "marketplace", _marketplace(plugin, manifeste, version_auto)))

    suspects = chercher_secrets(sortie)
    if suspects:
        raise ErreurConstruction("Secrets suspects dans les archives produites :\n" + "\n".join(suspects))
    return ecrits


def main(argv: list[str] | None = None) -> int:
    racine = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Construit les paquets de L'équipe du courtier.")
    parser.add_argument("--version", required=True, help="numéro de version, par exemple 0.1.0")
    parser.add_argument("--sortie", default="dist", type=Path, help="dossier de sortie (dist par défaut)")
    parser.add_argument("--source", default=racine, type=Path, help="racine des sources (le dépôt par défaut)")
    parser.add_argument("--date", type=dt.date.fromisoformat, default=None,
                        help="date de publication AAAA-MM-JJ (aujourd'hui par défaut)")
    args = parser.parse_args(argv)
    try:
        for chemin in construire(args.source, args.sortie, args.version, args.date):
            print(chemin)
    except ErreurConstruction as e:
        print(f"Construction refusée.\n{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
