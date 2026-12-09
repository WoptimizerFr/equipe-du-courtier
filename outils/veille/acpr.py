"""Lecteur de la page « Publications » de l'ACPR (acpr.banque-france.fr).

Pas de flux RSS public : on lit la liste des publications de la page en français,
UNE fois par semaine, avec un robot identifiable (voir modele.USER_AGENT). Conditions
de réutilisation : docs/essais/acpr-reutilisation.md.

Si la page ne ressemble plus à ce qu'on attend (le site a changé), on lève
ErreurStructure : jamais une liste vide, qui se lirait « rien de nouveau cette semaine ».
"""

from __future__ import annotations

import html
import re
from datetime import date
from urllib.parse import urljoin

from .modele import Element, ErreurSource, requeter

URL_PUBLICATIONS = "https://acpr.banque-france.fr/fr/publications-acpr"
SOURCE = "ACPR : publications"
EXTRAIT_MAX = 300
PAGES_MAX = 5  # la page 1 montre ~12 publications (plusieurs mois) ; au-delà de 5 pages, la fenêtre est suspecte

MOIS = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12,
    "decembre": 12,
}

RE_CARTE = re.compile(r'<a\b[^>]*\bclass="[^"]*\bcard\b[^"]*"[^>]*>.*?</a>', re.DOTALL)
RE_HREF = re.compile(r'\bhref\s*=\s*"([^"]+)"')
RE_TITRE = re.compile(r"<h3\b[^>]*>(.*?)</h3>", re.DOTALL)
RE_DATE = re.compile(r"<small>(.*?)</small>", re.DOTALL)
RE_CATEGORIE = re.compile(r'<span\b[^>]*\bcategory-btn-grid\b[^>]*>(.*?)</span>', re.DOTALL)
RE_THEME = re.compile(r'<span\b[^>]*\bthematic-pill\b[^>]*>(.*?)</span>', re.DOTALL)
RE_JOUR = re.compile(r"^(\d{1,2})\s+([^\W\d_]+)\s+(\d{4})$")


class ErreurStructure(ErreurSource):
    """La page de l'ACPR n'a plus la forme attendue : le lecteur est à revoir."""


def _texte(fragment: str) -> str:
    sans_balises = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(sans_balises)).strip()


def _date(texte: str) -> date:
    m = RE_JOUR.match(_texte(texte).lower())
    mois = MOIS.get(m.group(2)) if m else None
    if not m or not mois:
        raise ErreurStructure(f"Page ACPR : date de publication illisible ({_texte(texte)!r}).")
    try:
        return date(int(m.group(3)), mois, int(m.group(1)))
    except ValueError as err:
        raise ErreurStructure(f"Page ACPR : date de publication invalide ({_texte(texte)!r}).") from err


def _extraire(page: str) -> list[Element]:
    elements = []
    for carte in RE_CARTE.findall(page):
        lien, titre, jour = RE_HREF.search(carte), RE_TITRE.search(carte), RE_DATE.search(carte)
        titre_texte = _texte(titre.group(1)) if titre else ""
        if not (lien and titre_texte):
            continue  # un bloc « card » qui n'est pas une publication (bandeau, contact...)
        if not jour:
            raise ErreurStructure(f"Page ACPR : publication sans date lisible ({titre_texte[:60]!r}).")
        categories = [_texte(c) for c in RE_CATEGORIE.findall(carte)]
        themes = [_texte(t) for t in RE_THEME.findall(carte)]
        extrait = " ".join(categories)
        if themes:
            extrait += f" ({', '.join(themes)})"
        elements.append(Element(
            source=SOURCE,
            date=_date(jour.group(1)),
            titre=titre_texte,
            url=urljoin(URL_PUBLICATIONS, html.unescape(lien.group(1))),
            extrait=extrait.strip()[:EXTRAIT_MAX],
        ))
    return elements


def _lire_page(numero: int) -> str:
    url = URL_PUBLICATIONS if numero == 0 else f"{URL_PUBLICATIONS}?page={numero}"
    statut, page = requeter("GET", url, {"Accept": "text/html", "Accept-Language": "fr"})
    if not 200 <= statut < 300:
        raise ErreurSource(f"ACPR : la page des publications répond {statut} ({url}).")
    return page


def publications_acpr(du: date, au: date, html: str | None = None) -> list[Element]:  # noqa: A002
    """Publications de l'ACPR datées de `du` à `au` inclus, de la plus récente à la plus ancienne.

    `html` : page déjà lue (tests, rejeu) ; seule cette page est analysée. Sans lui, une requête
    est faite, et la page suivante (`?page=N`) seulement si la fenêtre n'est pas couverte.
    Si la fenêtre débute avant la plus ancienne publication lue et qu'il n'y a plus de page à lire,
    ErreurSource : on ne rend jamais une liste qui aurait perdu des publications sans le dire.
    """
    tous: list[Element] = []
    numero = 0
    page = html if html is not None else _lire_page(0)
    while True:
        trouves = _extraire(page)
        if not trouves:
            if numero == 0:
                raise ErreurStructure(
                    "Page ACPR : aucune publication reconnue. Le site a probablement changé ; "
                    "revoir outils/veille/acpr.py."
                )
            break  # fin de la liste
        tous.extend(trouves)
        if min(e.date for e in tous) <= du:
            break  # la fenêtre est couverte
        numero += 1
        if html is not None or numero >= PAGES_MAX:
            raise ErreurSource(
                f"ACPR : la fenêtre {du.isoformat()} à {au.isoformat()} n'est pas couverte par "
                f"{'la page fournie' if html is not None else f'les {PAGES_MAX} premières pages'} "
                f"(plus ancienne publication lue : {min(e.date for e in tous).isoformat()})."
            )
        page = _lire_page(numero)
    gardes = {e.url: e for e in tous if du <= e.date <= au}
    return sorted(gardes.values(), key=lambda e: e.date, reverse=True)
