"""Citation de l'article du texte qui porte une date (relecture 10b, tour 4).

Le code ne paraphrase aucune date de la voie modèle : il cite l'article entier qui contient le passage
recopié par le modèle, tel quel, ou renvoie au texte. Une citation exacte de l'article ne peut pas omettre
une condition, une exception ou une limite territoriale écrite dans cet article.

Le texte est celui que rend legifrance.textes_jorf : des parties séparées par une ligne vide, un article
étant une partie dont la première ligne est son intitulé (« Article 3 », « Art. 3 »). Toute autre forme
(intitulé inconnu, passage dans la notice, dans une annexe ou dans plusieurs articles, numéro d'article
en double) donne un renvoi sans numéro.

Texte sans aucun article (avis, arrêté de nomination) : le corps entier, après le titre et la notice, est
cité s'il tient dans la même limite. Avis des seuils de l'usure : la ligne d'intitulé du tableau, en
capitales, qui porte la date d'application des seuils, est citée telle quelle (intitule_usure).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .modele import MOIS

LONGUEUR_MAX = 600  # caractères : au-delà, l'article n'est pas cité, le lecteur y est renvoyé
# Intitulé du tableau d'un avis des seuils de l'usure (forme réelle, JORFTEXT000055064545) : la ligne entière.
_MOIS_CAPITALES = "|".join(sorted({m.upper() for m in MOIS} | {"FEVRIER", "AOUT", "DECEMBRE"}))
RE_INTITULE_USURE = re.compile(r"[^a-zà-ÿ|]*\bSEUILS DE L'USURE CORRESPONDANTS APPLICABLES À COMPTER DU "
                               rf"(?:1ER|\d{{1,2}}) (?:{_MOIS_CAPITALES}) \d{{4}}")
RE_INTITULE = re.compile(r"(?:Article|Art\.) (?P<numero>\d+(?:er)?(?: (?:bis|ter|quater|quinquies))?)\.?")


@dataclass(frozen=True)
class Citation:
    """L'article qui porte la date. `article` : son numéro, ou None s'il n'est pas retrouvé sûrement ;
    `texte` : l'article entier sur une ligne, ou None s'il est trop long, coupé ou non retrouvé. Texte sans
    numéro : le corps entier d'un texte sans article, ou la ligne d'intitulé d'un avis de l'usure."""

    article: str | None = None
    texte: str | None = None


def normaliser(texte: str) -> str:
    """Pour comparer un passage au texte : apostrophes et espaces unifiés, minuscules."""
    texte = texte.replace("’", "'").replace("‘", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", texte).strip().casefold()


def intitule_usure(texte: str) -> Citation:
    """La ligne d'intitulé du tableau d'un avis des seuils de l'usure, citée telle quelle ; renvoi si aucune
    ligne ne suit entièrement le gabarit, ou si deux lignes conformes diffèrent."""
    lignes = {ligne.strip() for ligne in texte.splitlines()
              if RE_INTITULE_USURE.fullmatch(ligne.strip().replace("’", "'"))}
    return Citation(None, lignes.pop()) if len(lignes) == 1 else Citation()


def _corps_entier(parties: list[str], cherche: str, titre: str) -> Citation:
    """Texte sans article : tout ce qui suit le titre officiel et la notice, s'il porte le passage."""
    if not parties or normaliser(parties[0]) != normaliser(titre):
        return Citation()  # titre absent ou autre en tête : le début du corps n'est pas sûr
    corps = " ".join(" ".join(partie for partie in parties[1:] if not partie.startswith("Notice :")).split())
    return Citation(None, corps) if cherche in normaliser(corps) and len(corps) <= LONGUEUR_MAX else Citation()


def article_du_passage(texte: str, passage: str, tronque: bool = False, titre: str = "") -> Citation:
    """L'article de `texte` qui contient `passage` (comparaison normalisée).

    `tronque` : le texte a été coupé et se termine par une mention ajoutée par le code ; la dernière partie
    du texte lu peut être incomplète et n'est jamais citée. `titre` : titre officiel du texte, attendu en
    tête pour citer le corps entier d'un texte sans article.
    """
    cherche = normaliser(passage)
    parties = [partie.strip() for partie in texte.split("\n\n") if partie.strip()]
    if tronque:
        parties = parties[:-1]
    articles: list[tuple[str, str, bool]] = []  # (numéro, contenu sur une ligne, complet)
    for rang, partie in enumerate(parties):
        intitule, _, contenu = partie.strip().partition("\n")
        trouve = RE_INTITULE.fullmatch(intitule.strip())
        contenu = " ".join(contenu.split())
        if trouve and contenu:
            articles.append((trouve.group("numero"), contenu, not (tronque and rang == len(parties) - 1)))
    if not cherche:
        return Citation()
    if not articles and not any(RE_INTITULE.match(partie) for partie in parties):
        return Citation() if tronque else _corps_entier(parties, cherche, titre)
    porteurs = [article for article in articles if cherche in normaliser(article[1])]
    if len(porteurs) != 1:
        return Citation()
    numero, contenu, complet = porteurs[0]
    if sum(1 for autre, _, _ in articles if autre == numero) > 1:
        return Citation()
    return Citation(numero, contenu if complet and len(contenu) <= LONGUEUR_MAX else None)
