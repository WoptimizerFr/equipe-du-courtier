"""Éléments de veille et accès réseau commun aux deux lecteurs."""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Callable

# Robot identifiable, sans donnée personnelle (ni nom, ni adresse de messagerie).
USER_AGENT = "equipe-du-courtier-veille/0.1"
DELAI_SECONDES = 30


@dataclass(frozen=True)
class Element:
    """Une nouveauté à trier pour l'édition du lundi."""

    source: str   # « Légifrance : Journal officiel », « ACPR : publications »...
    date: date    # publication (JO, ACPR) ou modification (code)
    titre: str
    url: str      # adresse publique absolue
    extrait: str  # court passage utile au tri, éventuellement vide


MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre")


def date_fr(jour: date, annee: bool = True) -> str:
    """« 1er mars 2027 », « 3 décembre 2026 »."""
    texte = f"{'1er' if jour.day == 1 else jour.day} {MOIS[jour.month - 1]}"
    return f"{texte} {jour.year}" if annee else texte


class ErreurSource(Exception):
    """Une source n'a pas pu être lue ou ne ressemble plus à ce qu'on attend.

    Jamais remplacée par une liste vide : une veille muette serait prise pour « rien à signaler ».
    """


# Une requête : (méthode, adresse, en-têtes, corps) -> (statut HTTP, texte de la réponse).
Requeteur = Callable[[str, str, dict[str, str], bytes | None], tuple[int, str]]


def requeter(methode: str, url: str, entetes: dict[str, str], corps: bytes | None = None) -> tuple[int, str]:
    """Requête HTTP réelle. Un statut d'erreur est renvoyé, pas levé ; seul l'échec réseau lève."""
    demande = urllib.request.Request(url, data=corps, method=methode)
    demande.add_header("User-Agent", USER_AGENT)
    for nom, valeur in entetes.items():
        demande.add_header(nom, valeur)
    try:
        with urllib.request.urlopen(demande, timeout=DELAI_SECONDES) as reponse:
            return reponse.status, reponse.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise ErreurSource(f"Réseau : {methode} {url} impossible ({err}).") from err
