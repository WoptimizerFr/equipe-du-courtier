"""Citation de l'article du texte qui porte une date (relecture 10b, tour 4).

Le code ne paraphrase aucune date de la voie modèle : il cite l'article entier qui contient le passage
recopié par le modèle, tel quel, ou renvoie au texte. Une citation exacte de l'article ne peut pas omettre
une condition, une exception ou une limite territoriale écrite dans cet article.

Le texte est celui que rend legifrance.textes_jorf : des parties séparées par une ligne vide, un article
étant une partie dont la première ligne est son intitulé (« Article 3 », « Art. 3 »). Toute autre forme
(intitulé inconnu, passage dans la notice, dans une annexe ou dans plusieurs articles, numéro d'article
en double) donne un renvoi sans numéro.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

LONGUEUR_MAX = 600  # caractères : au-delà, l'article n'est pas cité, le lecteur y est renvoyé
RE_INTITULE = re.compile(r"(?:Article|Art\.) (?P<numero>\d+(?:er)?(?: (?:bis|ter|quater|quinquies))?)\.?")


@dataclass(frozen=True)
class Citation:
    """L'article qui porte la date. `article` : son numéro, ou None s'il n'est pas retrouvé sûrement ;
    `texte` : l'article entier sur une ligne, ou None s'il est trop long, coupé ou non retrouvé."""

    article: str | None = None
    texte: str | None = None


def normaliser(texte: str) -> str:
    """Pour comparer un passage au texte : apostrophes et espaces unifiés, minuscules."""
    texte = texte.replace("’", "'").replace("‘", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", texte).strip().casefold()


def article_du_passage(texte: str, passage: str, tronque: bool = False) -> Citation:
    """L'article de `texte` qui contient `passage` (comparaison normalisée).

    `tronque` : le texte a été coupé et se termine par une mention ajoutée par le code ; la dernière partie
    du texte lu peut être incomplète et n'est jamais citée.
    """
    cherche = normaliser(passage)
    parties = [partie for partie in texte.split("\n\n") if partie.strip()]
    if tronque:
        parties = parties[:-1]
    articles: list[tuple[str, str, bool]] = []  # (numéro, contenu sur une ligne, complet)
    for rang, partie in enumerate(parties):
        intitule, _, contenu = partie.strip().partition("\n")
        trouve = RE_INTITULE.fullmatch(intitule.strip())
        contenu = " ".join(contenu.split())
        if trouve and contenu:
            articles.append((trouve.group("numero"), contenu, not (tronque and rang == len(parties) - 1)))
    porteurs = [article for article in articles if cherche and cherche in normaliser(article[1])]
    if len(porteurs) != 1:
        return Citation()
    numero, contenu, complet = porteurs[0]
    if sum(1 for autre, _, _ in articles if autre == numero) > 1:
        return Citation()
    return Citation(numero, contenu if complet and len(contenu) <= LONGUEUR_MAX else None)
