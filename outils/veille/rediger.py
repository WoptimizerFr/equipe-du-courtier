"""Mise en page de l'édition du lundi, sans appel d'API.

L'édition `veille/L.md` (L = lundi de publication) couvre la semaine de L-7 à L-1, du lundi au
dimanche. L'adresse et la date de chaque point viennent de son Element, jamais du modèle.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from .legifrance import URL_TEXTE_JORF
from .modele import date_fr
from .trier import A_VERIFIER, AUCUNE_DATE, DATE_A_VERIFIER, Ecarte, EnBref, Point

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
TITRE_EN_BREF = "En bref"
# Semaine sans point principal (décision du contrôleur, 09/12/2026, révisable par Laurent).
OUVERTURE_SANS_POINT = "aucun texte retenu cette semaine ne change les obligations du courtier."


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


def _libelle_source(point: Point | EnBref | Ecarte) -> str:
    if point.element.url.startswith(URL_TEXTE_JORF):
        return f"Journal officiel du {date_fr(point.element.date)}"
    organisme = point.element.source.split(" : ")[0]  # « ACPR : publications » -> « ACPR »
    return f"{organisme}, publication du {date_fr(point.element.date)}"


def _lien(point: Point | EnBref | Ecarte) -> str:
    return f"[{_md(point.element.titre)}]({_adresse(point.element.url)}), {_libelle_source(point)}"


def _ligne_date(point: Point) -> list[str]:
    """Le bloc date : seulement une date limite ou le début d'une règle pour le lecteur, ou ce qui est vrai."""
    etat = point.etat_date or ("date_limite" if point.echeance else "a_verifier")
    if etat == "sans_bloc":
        return []
    if etat == "date_limite" and point.echeance:
        return [f"**Échéance.** {date_fr(point.echeance)}", ""]
    if etat == "debut_regle_lecteur" and point.echeance:
        return [f"**À partir du** {date_fr(point.echeance)}", ""]
    if etat == "aucune":
        return [f"**Échéance.** {AUCUNE_DATE}", ""]
    return [f"**Échéance.** {A_VERIFIER}", ""]


def _bloc(numero: int, point: Point) -> list[str]:
    e = point.element
    lignes = [
        f"## {numero}. {_modele(point.ce_qui_sort)}",
        "",
        f"**Ce que ça change.** {_modele(point.ce_que_ca_change)}",
        "",
        f"**À faire.** {_modele(point.a_faire)}",
        "",
        *_ligne_date(point),
        f"**Source.** {_lien(point)}.",
    ]
    if not e.url.startswith(URL_TEXTE_JORF):
        lignes += ["", NOTE_ACPR]
    elif point.texte_tronque:
        lignes += ["", NOTE_TEXTE_LONG]
    return lignes + [""]


def _rang(point: Point) -> int:
    """Ordre de l'édition : le texte impose quelque chose, puis une date compte, puis le reste."""
    if point.impose:
        return 0
    return 1 if point.echeance else 2


def _ligne_en_bref(ligne: EnBref) -> str:
    return f"- **{_md(ligne.libelle)}.** {_modele(ligne.resume)} Source : {_lien(ligne)}."


def rediger_edition(points: list[Point], lundi: date, en_bref: list[EnBref] = ()) -> str | None:
    """L'édition en Markdown, ou None si rien ne concerne les courtiers cette semaine (pas de mail).

    Points où le texte impose quelque chose, puis points datés, puis les autres ; la rubrique « En bref »
    (lignes écrites par le code) à la fin. Sans point principal, une phrase d'ouverture fixe le dit.
    """
    en_bref = list(en_bref)
    if not points and not en_bref:
        return None
    if points:
        nombre = f"{len(points)} point{'s' if len(points) > 1 else ''}"
        bref = f", et {len(en_bref)} texte{'s' if len(en_bref) > 1 else ''} en bref" if en_bref else ""
        ouverture = (f"Édition du lundi {date_fr(lundi)} : {nombre} pour les courtiers en assurance et les "
                     f"intermédiaires en crédit{bref}. Chaque point renvoie à sa source.")
    else:
        ouverture = f"Édition du lundi {date_fr(lundi)} : {OUVERTURE_SANS_POINT}"
    lignes = [f"# {objet(lundi)}", "", ouverture, ""]
    for numero, point in enumerate(sorted(points, key=_rang), start=1):
        lignes += _bloc(numero, point)
    if en_bref:
        lignes += [f"## {TITRE_EN_BREF}", ""] + [_ligne_en_bref(ligne) for ligne in en_bref] + [""]
    lignes += ["---", "", f"*{MENTION}*", "", SIGNATURE, ""]
    return "\n".join(lignes)


def notes_relecture(ecartes_code: list[Ecarte], ecartes_lecture: list[Ecarte], points: list[Point] = ()) -> str:
    """Pour le corps de la demande de modification : les textes absents de l'édition, à revoir, et les
    dates écrites par Claude que le programme n'a pas retrouvées dans le texte."""
    lignes = ["## Écartés par le code", "",
              "Arrêtés de gel des avoirs : écartés avant le tri, sans appel à Claude, et absents de "
              "l'édition.", ""]
    lignes += [f"- {_lien(e)}." for e in ecartes_code] or ["Aucun."]
    lignes += ["", "## Écartés après lecture", "",
               "Textes lus en entier par Claude et jugés sans effet pour les intermédiaires : absents de "
               "l'édition. Ajoute à la main ceux qui comptent.", ""]
    lignes += [f"- {_lien(e)}. Raison : {_modele(e.raison)}" for e in ecartes_lecture] or ["Aucun."]
    lignes += ["", "## Dates non retrouvées dans le texte", "",
               f"Dates écrites par Claude que le programme n'a pas retrouvées dans le texte : l'édition les "
               f"remplace par « {DATE_A_VERIFIER} ». Vérifie-les sur la source et corrige l'édition.", ""]
    lignes += [f"- {_lien(p)} : {_modele(', '.join(p.dates_non_retrouvees))}." for p in points
               if p.dates_non_retrouvees] or ["Aucune."]
    return "\n".join(lignes) + "\n"
