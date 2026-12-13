"""Extrait du CHANGELOG la section d'une version, pour les notes de la version GitHub."""

from __future__ import annotations

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

INSTALLER = """
## Installer

- **Claude** : Personnaliser → Plugins → ajouter `equipe-courtier-{v}.zip`. Toute l'équipe s'installe d'un coup.
- **Claude, recrue par recrue** : décompresser `equipe-courtier-{v}-claude-recrue-par-recrue.zip`, puis Personnaliser → Skills → ajouter le fichier de la recrue.
- **ChatGPT, Le Chat** : décompresser `equipe-courtier-{v}-consignes-chatgpt-le-chat.zip`, créer un projet, y joindre les fichiers des recrues voulues et écrire « Suis les fichiers joints » dans ses instructions.

Déjà installée ? Réimportez le fichier : les assistants ne mettent pas l'équipe à jour d'eux-mêmes.
"""


def section(changelog: str, version: str) -> str:
    """Renvoie le texte sous « ## [version] », jusqu'à la section suivante."""
    lignes, dedans = [], False
    for ligne in changelog.splitlines():
        if ligne.startswith("## "):
            if dedans:
                break
            dedans = ligne.startswith(f"## [{version}]")
            continue
        if dedans:
            lignes.append(ligne)
    if not dedans and not lignes:
        raise SystemExit(f"Version {version} absente du CHANGELOG.md : ajoutez sa section avant de publier.")
    return "\n".join(lignes).strip()


def main() -> None:
    version = sys.argv[1]
    texte = section((RACINE / "CHANGELOG.md").read_text(encoding="utf-8"), version)
    print(texte + "\n" + INSTALLER.format(v=version))


if __name__ == "__main__":
    main()
