"""Mise en page de l'édition du lundi, sans appel d'API.

L'édition `veille/L.md` (L = lundi de publication) couvre la semaine de L-7 à L-1, du lundi au
dimanche. L'adresse et la date de chaque point viennent de son Element, jamais du modèle.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from .legifrance import URL_TEXTE_JORF
from .modele import date_fr
from .trier import A_VERIFIER, Point

TITRE = "La veille du courtier"
MENTION = (
    "Cette veille est un outil d'aide : elle ne fournit pas de conseil juridique et ne remplace ni un "
    "juriste, ni le texte officiel. Tu restes seul responsable de tes décisions : vérifie chaque source "
    "avant d'agir."
)
SIGNATURE = "La veille du courtier, par L'équipe du courtier, logiciel libre sous licence MIT."
RE_A_ECHAPPER = re.compile(r"([\\`*_\[\]<>])")
# Seule l'adresse de l'Element est un lien : une adresse écrite par le modèle est retirée.
RE_ADRESSE_WEB = re.compile(r"(?i)\b(?:https?://|www\.)\S+")
ADRESSE_RETIREE = "adresse retirée"
NOTE_ACPR = "Résumé établi d'après le titre de la publication : lis-la avant d'agir."
NOTE_TEXTE_LONG = "Texte long : résumé fait sur le début du texte, à lire en entier."


def semaine_couverte(lundi: date) -> tuple[date, date]:
    """Du lundi au dimanche de la semaine qui précède le lundi de publication."""
    return lundi - timedelta(days=7), lundi - timedelta(days=1)


def periode_fr(lundi: date) -> str:
    """« du 4 au 10 janvier 2027 », « du 30 novembre au 6 décembre 2026 », « du 28 décembre 2026 au 3 janvier 2027 »."""
    du, au = semaine_couverte(lundi)
    if du.year != au.year:
        return f"du {date_fr(du)} au {date_fr(au)}"
    if du.month != au.month:
        return f"du {date_fr(du, annee=False)} au {date_fr(au)}"
    return f"du {'1er' if du.day == 1 else du.day} au {date_fr(au)}"


def objet(lundi: date) -> str:
    """Titre de l'édition et objet du mail."""
    return f"{TITRE} – semaine {periode_fr(lundi)}"


def _md(texte: str) -> str:
    """Texte sur une ligne, caractères Markdown neutralisés."""
    return RE_A_ECHAPPER.sub(r"\\\1", re.sub(r"\s+", " ", texte).strip())


def _sans_adresse(texte: str) -> str:
    """Retire les adresses web d'un champ écrit par le modèle (la ponctuation finale reste)."""
    def retirer(trouve: re.Match) -> str:
        adresse = trouve.group(0)
        fin = adresse.rstrip(".,;:!?)»")
        return ADRESSE_RETIREE + adresse[len(fin):]

    return RE_ADRESSE_WEB.sub(retirer, texte)


def _modele(texte: str) -> str:
    """Champ écrit par le modèle : sans adresse web, sur une ligne, Markdown neutralisé."""
    return _md(_sans_adresse(texte))


def _adresse(url: str) -> str:
    """Adresse utilisable dans un lien Markdown : espaces et parenthèses encodés."""
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def _libelle_source(point: Point) -> str:
    if point.element.url.startswith(URL_TEXTE_JORF):
        return f"Journal officiel du {date_fr(point.element.date)}"
    organisme = point.element.source.split(" : ")[0]  # « ACPR : publications » -> « ACPR »
    return f"{organisme}, publication du {date_fr(point.element.date)}"


def _bloc(numero: int, point: Point) -> list[str]:
    e = point.element
    lignes = [
        f"## {numero}. {_modele(point.ce_qui_sort)}",
        "",
        f"**Ce que ça change.** {_modele(point.ce_que_ca_change)}",
        "",
        f"**À faire.** {_modele(point.a_faire)}",
        "",
        f"**Échéance.** {date_fr(point.echeance) if point.echeance else A_VERIFIER}",
        "",
        f"**Source.** [{_md(e.titre)}]({_adresse(e.url)}), {_libelle_source(point)}.",
    ]
    if not e.url.startswith(URL_TEXTE_JORF):
        lignes += ["", NOTE_ACPR]
    elif point.texte_tronque:
        lignes += ["", NOTE_TEXTE_LONG]
    return lignes + [""]


def rediger_edition(points: list[Point], lundi: date) -> str | None:
    """L'édition en Markdown, ou None si rien ne concerne les courtiers cette semaine (pas de mail)."""
    if not points:
        return None
    nombre = f"{len(points)} point{'s' if len(points) > 1 else ''}"
    lignes = [
        f"# {objet(lundi)}",
        "",
        f"Édition du lundi {date_fr(lundi)} : {nombre} pour les courtiers en assurance et les intermédiaires "
        "en crédit. Chaque point renvoie à sa source.",
        "",
    ]
    for numero, point in enumerate(points, start=1):
        lignes += _bloc(numero, point)
    lignes += ["---", "", f"*{MENTION}*", "", SIGNATURE, ""]
    return "\n".join(lignes)
