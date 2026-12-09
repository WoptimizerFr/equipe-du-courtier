"""Veille du lundi : collecte, tri par Claude, écriture des éditions `veille/AAAA-MM-JJ.md`.

Usage (depuis la racine du dépôt) :
  python -m outils.veille --semaine-precedente [--a-partir-du AAAA-MM-JJ]
  python -m outils.veille --du AAAA-MM-JJ --au AAAA-MM-JJ [--sans-acpr] [--dossier CHEMIN]
  ajouter --notes CHEMIN pour écrire, par édition, les textes écartés à montrer au relecteur
  ajouter --lister pour afficher les lundis des éditions visées, sans rien collecter ni écrire

Le lundi L est le jour de publication : l'édition `veille/L.md` couvre la semaine de L-7 à L-1.
`--semaine-precedente` prend pour L le lundi de la semaine en cours. Avec `--du` (un lundi) et `--au`
(un dimanche), la collecte est faite une fois sur toute la période, puis une édition par semaine.
Un rejeu s'écrit hors de veille/ (--dossier) : toute édition ajoutée à veille/ sur main part par mail.

Rien n'est envoyé ici : les éditions sont proposées par une demande de modification (veille.yml) et
envoyées après fusion (publier-veille.yml). Avec --notes, chaque édition a son fichier de notes du même
nom (gels des avoirs écartés par le code, textes écartés après lecture), ajouté par veille.yml au corps de
la demande de modification ; une semaine sans édition mais avec des textes écartés a aussi ses notes, dont
veille.yml fait un ticket. Les notes ne sont jamais écrites sous veille/ ni imprimées sur la sortie
standard.
Les éditions ne sont écrites qu'à la fin, si tout a réussi : pas d'édition partielle. Les chemins écrits
sont imprimés sur la sortie standard, une ligne chacun ;
le journal va sur la sortie d'erreur, sans clé ni adresse.

Variables d'environnement : PISTE_CLIENT_ID, PISTE_CLIENT_SECRET, ANTHROPIC_API_KEY.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

from .acpr import publications_acpr
from .legifrance import nouveautes_legifrance
from .modele import Element, ErreurSource, Requeteur
from .rediger import notes_relecture, rediger_edition, semaine_couverte
from .trier import Compteur, ErreurTri, Tri, trier

RACINE = Path(__file__).resolve().parent.parent.parent
DOSSIER_EDITIONS = RACINE / "veille"
PARIS = ZoneInfo("Europe/Paris")

# Plafond de coût d'un lancement : environ 2 €, en jetons pondérés par leur prix.
# Prix lus le 09/12/2026 dans la skill claude-api d'Anthropic (table « Current Models », cache du 03/11/2026) :
#   claude-sonnet-5-5 (tri)       : 2 $ le million de jetons en entrée, 10 $ en sortie ;
#   claude-opus-5-5   (rédaction) : 4 $ en entrée, 20 $ en sortie.
# Chez les deux, un jeton de sortie (réflexion comprise) vaut 5 jetons d'entrée : il compte pour 5
# (trier.POIDS_SORTIE), et tout jeton est compté au prix d'Opus, le plus cher. Donc :
#   500 000 jetons pondérés × 4 $ / 1 000 000 = 2,00 $ au plus, soit au plus 2 € tant qu'un euro vaut
#   au moins un dollar.
# Avant chaque appel, le pire cas (entrée estimée + 16 000 jetons de sortie × 5) doit tenir sous le
# plafond ; après, la consommation réelle (usage) est ajoutée. Dépassement : erreur, rien n'est écrit.
# Ordre de grandeur d'une semaine : tri ≈ 15 000, rédaction ≈ 30 000 par texte du JO retenu ;
# 5 textes ≈ 165 000 (0,66 $). Un rejeu de plusieurs semaines peut dépasser : le lancer semaine par semaine.
PLAFOND_JETONS = 500_000

Collecteur = Callable[[date, date, bool], list[Element]]


class ErreurVeille(Exception):
    """Arguments invalides ou édition impossible : message pour l'utilisateur."""


def _journal(message: str) -> None:
    print(f"Veille : {message}", file=sys.stderr)


def _jour(texte: str, option: str) -> date:
    try:
        return date.fromisoformat(texte)
    except ValueError as err:
        raise ErreurVeille(f"{option} : date invalide « {texte} » (format AAAA-MM-JJ).") from err


def _lundis(du: date, au: date) -> list[date]:
    """Lundis de publication des semaines complètes de `du` (un lundi) à `au` (un dimanche)."""
    if du.weekday() != 0:
        raise ErreurVeille(f"--du doit être un lundi (le {du.isoformat()} n'en est pas un).")
    if au.weekday() != 6:
        raise ErreurVeille(f"--au doit être un dimanche (le {au.isoformat()} n'en est pas un).")
    if au < du:
        raise ErreurVeille(f"--au ({au.isoformat()}) est avant --du ({du.isoformat()}).")
    return [du + timedelta(days=7 * (n + 1)) for n in range((au - du).days // 7 + 1)]


def _collecter(du: date, au: date, sans_acpr: bool, requeter: Requeteur | None) -> list[Element]:
    """Une collecte sur toute la période : ACPR (sauf --sans-acpr), puis Légifrance."""
    elements: list[Element] = []
    if sans_acpr:
        _journal("ACPR non lue (--sans-acpr) : ses publications sont à relever à la main.")
    else:
        elements += publications_acpr(du, au)
    elements += nouveautes_legifrance(du, au, requeter=requeter)
    return sorted(elements, key=lambda e: (e.date, e.titre), reverse=True)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m outils.veille",
                                     description="Rédige les éditions de la veille du lundi (sans rien envoyer).")
    periode = parser.add_mutually_exclusive_group(required=True)
    periode.add_argument("--semaine-precedente", action="store_true",
                         help="la semaine qui précède le lundi de la semaine en cours (heure de Paris)")
    periode.add_argument("--du", help="premier jour, un lundi (AAAA-MM-JJ), avec --au")
    parser.add_argument("--au", help="dernier jour, un dimanche (AAAA-MM-JJ), avec --du")
    parser.add_argument("--a-partir-du", help="avant cette date (AAAA-MM-JJ), ne rien faire")
    parser.add_argument("--sans-acpr", action="store_true",
                        help="ne pas lire l'ACPR (rejeu d'une période que sa page ne couvre plus)")
    parser.add_argument("--lister", action="store_true",
                        help="afficher les lundis des éditions visées (une ligne chacun), sans rien collecter ni écrire")
    parser.add_argument("--dossier", type=Path,
                        help="dossier où écrire les éditions (défaut : veille/ ; un rejeu s'écrit ailleurs)")
    parser.add_argument("--notes", type=Path,
                        help="dossier où écrire, pour chaque édition, les textes écartés (corps de la demande "
                             "de modification) ; jamais dans veille/")
    return parser


def main(argv: list[str] | None = None, *, aujourdhui: date | None = None, client=None,
         requeter: Requeteur | None = None, collecter: Collecteur | None = None,
         dossier: Path | None = None) -> int:
    """Paramètres nommés : points d'injection des tests (date du jour, client Claude, requêteur, collecte)."""
    args = _parser().parse_args(argv)
    aujourdhui = aujourdhui or datetime.now(PARIS).date()
    dossier = Path(dossier or args.dossier or DOSSIER_EDITIONS)
    collecter = collecter or (lambda du, au, sans: _collecter(du, au, sans, requeter))
    try:
        if args.notes and any(args.notes.resolve().is_relative_to(interdit.resolve())
                              for interdit in (dossier, DOSSIER_EDITIONS)):
            # Même nom de fichier que l'édition (écrasée), ou fichier sous veille/ (parti par mail après fusion).
            raise ErreurVeille("--notes doit être hors du dossier des éditions et hors de veille/.")
        if args.a_partir_du:
            debut = _jour(args.a_partir_du, "--a-partir-du")
            if aujourdhui < debut:
                _journal(f"rien à faire avant le {debut.isoformat()} (aujourd'hui : {aujourdhui.isoformat()}).")
                return 0
        if args.semaine_precedente:
            if args.au:
                raise ErreurVeille("--au ne va qu'avec --du.")
            lundis = [aujourdhui - timedelta(days=aujourdhui.weekday())]
        else:
            if not args.au:
                raise ErreurVeille("--du demande aussi --au.")
            lundis = _lundis(_jour(args.du, "--du"), _jour(args.au, "--au"))
        if args.lister:  # utilisé par veille.yml pour repérer une semaine déjà proposée, sans dépense
            for lundi in lundis:
                print(lundi.isoformat())
            return 0
        du, au = semaine_couverte(lundis[0])[0], semaine_couverte(lundis[-1])[1]
        existantes = [dossier / f"{lundi.isoformat()}.md" for lundi in lundis
                      if (dossier / f"{lundi.isoformat()}.md").exists()]
        if existantes:
            raise ErreurVeille("édition déjà écrite, rien n'est refait : "
                               + ", ".join(str(p) for p in existantes) + ". La supprimer pour la refaire.")

        _journal(f"collecte du {du.isoformat()} au {au.isoformat()}.")
        elements = collecter(du, au, args.sans_acpr)
        _journal(f"{len(elements)} élément(s) collecté(s).")
        compteur = Compteur(PLAFOND_JETONS)
        tri = trier(elements, client=client, requeter=requeter, compteur=compteur)
        _journal(f"{len(tri.points)} point(s), {len(tri.en_bref)} ligne(s) en bref, "
                 f"{len(tri.ecartes_code)} écarté(s) par le code, {len(tri.ecartes_lecture)} écarté(s) après "
                 f"lecture ; {compteur.utilises} jetons pondérés sur {PLAFOND_JETONS}.")

        a_ecrire: list[tuple[Path, str]] = []
        notes: list[tuple[Path, str]] = []
        for lundi in lundis:
            debut_semaine, fin_semaine = semaine_couverte(lundi)
            semaine: Tri = tri.de(debut_semaine, fin_semaine)
            for ecarte in semaine.ecartes_code + semaine.ecartes_lecture:
                _journal(f"écarté ({ecarte.raison}) : {ecarte.element.titre[:120]}")
            edition = rediger_edition(semaine.points, lundi, en_bref=semaine.en_bref)
            if edition is None:
                _journal(f"semaine du {debut_semaine.isoformat()} : rien pour les courtiers, pas d'édition.")
            else:
                a_ecrire.append((dossier / f"{lundi.isoformat()}.md", edition))
            # Avec une édition : corps de la demande de modification. Sans édition mais avec des textes
            # écartés : veille.yml en fait un ticket, pour qu'ils ne restent pas dans le seul journal.
            if args.notes and (edition is not None or semaine.ecartes_code or semaine.ecartes_lecture):
                notes.append((args.notes / f"{lundi.isoformat()}.md",
                              notes_relecture(semaine.ecartes_code, semaine.ecartes_lecture, semaine.points)))
    except (ErreurVeille, ErreurSource, ErreurTri) as erreur:
        _journal(f"arrêtée. {erreur}")
        return 1

    if a_ecrire:
        dossier.mkdir(parents=True, exist_ok=True)
    for chemin, edition in a_ecrire:
        chemin.write_text(edition, encoding="utf-8")
        print(chemin)
    if notes:
        args.notes.mkdir(parents=True, exist_ok=True)
    for chemin, texte in notes:  # sortie standard réservée aux éditions (lue par veille.yml)
        chemin.write_text(texte, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
