"""Lecteur Légifrance par l'API PISTE (DILA), en production.

Authentification OAuth « client credentials » ; les identifiants se lisent UNIQUEMENT
dans les variables d'environnement PISTE_CLIENT_ID et PISTE_CLIENT_SECRET.

Points d'accès (API Légifrance « lf-engine-app », portail https://piste.gouv.fr, catalogue DILA) :
  - jeton : POST https://oauth.piste.gouv.fr/api/oauth/token
  - recherche : POST https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/search
    avec fond « JORF » (Journal officiel), facette DATE_PUBLICATION, tri PUBLICATION_DATE_DESC ;
  - texte intégral d'un texte du JO : POST https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/consult/jorf
    avec {"textCid": "JORFTEXT…"} (chemin et corps repris du client Légifrance du plugin berryer, la
    documentation PISTE étant derrière Cloudflare ; forme de la réponse à confirmer au premier vrai appel).

Deux lectures (la seconde est un PROXY à fort rappel, pas une liste d'articles modifiés : on
n'a pas trouvé d'API de modifications d'articles entre deux dates), toutes deux par /search sur le fond JORF :
  1. les textes du Journal officiel qui contiennent une expression de la liste MOTS_CLES ;
  2. les textes du Journal officiel qui citent l'un des trois codes suivis (CODES), au sens
     de leur nom exact : lois, ordonnances, décrets et arrêtés qui modifient ou appliquent ces codes.

Toute erreur (identifiants absents, jeton ou recherche refusés, réponse non reconnue) lève
ErreurLegifrance : jamais une liste vide, qui se lirait « rien de nouveau ».
"""

from __future__ import annotations

import html
import json
import os
import re
from datetime import date, datetime
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from .modele import Element, ErreurSource, Requeteur
from .modele import requeter as requeter_reel

URL_JETON = "https://oauth.piste.gouv.fr/api/oauth/token"
URL_RECHERCHE = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/search"
URL_CONSULT_JORF = "https://api.piste.gouv.fr/dila/legifrance/lf-engine-app/consult/jorf"
URL_TEXTE_JORF = "https://www.legifrance.gouv.fr/jorf/id/"

VARIABLE_ID = "PISTE_CLIENT_ID"
VARIABLE_SECRET = "PISTE_CLIENT_SECRET"

# Codes suivis : identifiant Légifrance -> nom exact (celui qu'emploient les textes).
CODES = {
    "LEGITEXT000006073984": "Code des assurances",
    "LEGITEXT000006072026": "Code monétaire et financier",
    "LEGITEXT000006069565": "Code de la consommation",
}

# Expressions cherchées dans le Journal officiel (recherche EXACTE : une expression entière,
# jamais « assurance » seule, qui ramène les textes d'assurance maladie et de sécurité sociale).
# Liste volontairement large : le tri fin est fait ensuite (tâche suivante), pas ici.
MOTS_CLES = (
    "intermédiaire d'assurance",       # statut de base du courtier et de l'agent (art. L. 511-1)
    "intermédiaires d'assurance",
    "intermédiaire en assurance",
    "courtier d'assurance",
    "courtier en assurance",
    "courtage d'assurance",
    "distribution d'assurance",       # directive DDA et ses transpositions
    "ORIAS",                          # registre unique des intermédiaires
    "intermédiaire en opérations de banque",   # IOBSP
    "IOBSP",
    "assurance emprunteur",
    "crédit immobilier",
    "crédit à la consommation",
    "démarchage téléphonique",        # prospection : loi du 24 juillet 2020 et suites
)

# Natures gardées pour les lectures des codes. DECISION : décisions publiées au JO qui citent le code
# (agrément d'une entreprise d'assurance, transfert de portefeuille prononcés par l'ACPR), vues au premier
# vrai appel du 09/12/2026 ; AVIS et DELIBERATION n'en ramenaient aucune. Écarte avis et nominations.
NATURES_CODES = ("LOI", "ORDONNANCE", "DECRET", "ARRETE", "DECISION")
SOURCE_JO = "Légifrance : Journal officiel"
TAILLE_PAGE = 50
PAGES_MAX = 10  # 500 textes par expression : au-delà, la fenêtre est trop large, on le dit
EXTRAIT_MAX = 300
PARIS = ZoneInfo("Europe/Paris")
RE_ID_JORF = re.compile(r"^(JORFTEXT\d{12})")
RE_ID_TEXTE = re.compile(r"^JORFTEXT\d{12}$")
PROFONDEUR_MAX = 20  # niveaux de sections imbriquées lus dans un texte du JO


class ErreurLegifrance(ErreurSource):
    """Légifrance (PISTE) n'a pas pu être lu."""


def _identifiants() -> tuple[str, str]:
    cle = os.environ.get(VARIABLE_ID, "").strip()
    secret = os.environ.get(VARIABLE_SECRET, "").strip()
    if not cle or not secret:
        manquantes = [n for n, v in ((VARIABLE_ID, cle), (VARIABLE_SECRET, secret)) if not v]
        raise ErreurLegifrance(
            "Identifiants PISTE absents : définir les variables d'environnement "
            f"{VARIABLE_ID} et {VARIABLE_SECRET} (manquante(s) : {', '.join(manquantes)}). "
            "Ils viennent de l'application PISTE de production créée sur piste.gouv.fr."
        )
    return cle, secret


def _json(statut: int, texte: str, quoi: str) -> dict:
    if statut in (401, 403):
        raise ErreurLegifrance(
            f"{quoi} : accès refusé (HTTP {statut}). Identifiants invalides, application PISTE "
            "non abonnée à l'API Légifrance, ou secret expiré."
        )
    if not 200 <= statut < 300:
        raise ErreurLegifrance(f"{quoi} : réponse HTTP {statut}.")
    try:
        donnees = json.loads(texte)
    except ValueError as err:
        raise ErreurLegifrance(f"{quoi} : réponse qui n'est pas du JSON.") from err
    if not isinstance(donnees, dict):
        raise ErreurLegifrance(f"{quoi} : forme de réponse non reconnue.")
    return donnees


def _jeton(requeter: Requeteur) -> str:
    cle, secret = _identifiants()
    corps = urlencode(
        {"grant_type": "client_credentials", "client_id": cle, "client_secret": secret, "scope": "openid"}
    ).encode("ascii")
    statut, texte = requeter("POST", URL_JETON, {"Content-Type": "application/x-www-form-urlencoded"}, corps)
    jeton = _json(statut, texte, "Jeton PISTE").get("access_token")
    if not isinstance(jeton, str) or not jeton:
        raise ErreurLegifrance("Jeton PISTE : pas de access_token dans la réponse.")
    return jeton


def _date(valeur) -> date | None:
    """Date d'une réponse Légifrance : millisecondes depuis 1970 ou texte ISO."""
    if isinstance(valeur, bool):
        return None
    if isinstance(valeur, (int, float)) or (isinstance(valeur, str) and valeur.isdigit()):
        return datetime.fromtimestamp(int(valeur) / 1000, PARIS).date()
    if isinstance(valeur, str):
        try:
            return date.fromisoformat(valeur[:10])
        except ValueError:
            return None
    return None


def _nettoyer(texte: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", texte)).strip()


def _extrait(resultat: dict) -> str:
    for section in resultat.get("sections") or []:
        for passage in (section or {}).get("extracts") or []:
            for valeur in (passage or {}).get("values") or []:
                if isinstance(valeur, str) and _nettoyer(valeur):
                    return _nettoyer(valeur)[:EXTRAIT_MAX]
    return ""


def _chercher(requeter: Requeteur, jeton: str, expression: str, du: date, au: date,
              natures: tuple[str, ...] = ()) -> list[dict]:
    """Tous les résultats JORF de l'expression sur la période (publication), pages réunies."""
    filtres = [{"facette": "DATE_PUBLICATION", "dates": {"start": du.isoformat(), "end": au.isoformat()}}]
    if natures:
        filtres.append({"facette": "NATURE", "valeurs": list(natures)})
    resultats: list[dict] = []
    for page in range(1, PAGES_MAX + 1):
        corps = {
            "fond": "JORF",
            "recherche": {
                "champs": [{
                    "typeChamp": "ALL",
                    "operateur": "ET",
                    "criteres": [{"typeRecherche": "EXACTE", "valeur": expression, "operateur": "ET"}],
                }],
                "operateur": "ET",
                "filtres": filtres,
                "pageNumber": page,
                "pageSize": TAILLE_PAGE,
                "sort": "PUBLICATION_DATE_DESC",
                "typePagination": "DEFAUT",
            },
        }
        statut, texte = requeter(
            "POST", URL_RECHERCHE,
            {"Authorization": f"Bearer {jeton}", "Content-Type": "application/json", "Accept": "application/json"},
            json.dumps(corps).encode("utf-8"),
        )
        reponse = _json(statut, texte, f"Recherche Légifrance « {expression} »")
        total = reponse.get("totalResultNumber")
        liste = reponse.get("results")
        if isinstance(liste, list) and not liste and total is None:
            total = 0  # semaine calme : « results » vide, compteur absent
        if not isinstance(liste, list) or not isinstance(total, int) or isinstance(total, bool):
            raise ErreurLegifrance(f"Recherche Légifrance « {expression} » : forme de réponse non reconnue.")
        resultats.extend(liste)
        if len(resultats) >= total:
            return resultats
        if not liste:
            raise ErreurLegifrance(
                f"Recherche Légifrance « {expression} » : page {page} vide alors que "
                f"{len(resultats)} textes sur {total} seulement ont été reçus."
            )
    raise ErreurLegifrance(
        f"Recherche Légifrance « {expression} » : plus de {PAGES_MAX * TAILLE_PAGE} textes sur "
        f"{du.isoformat()} à {au.isoformat()} ; réduire la période."
    )


def _variantes(expression: str) -> tuple[str, ...]:
    """Les textes du JO écrivent l'apostrophe droite ou typographique : on cherche les deux."""
    if "'" not in expression:
        return (expression,)
    return (expression, expression.replace("'", "\u2019"))


def _element(resultat, source: str, expression: str) -> Element:
    """Un résultat de recherche -> Element, ou ErreurLegifrance si sa forme est inconnue."""
    try:
        titre_brut = resultat["titles"][0]
        identifiant = RE_ID_JORF.match(titre_brut["id"]).group(1)
        titre = _nettoyer(titre_brut["title"])
        jour = _date(resultat.get("datePublication") or titre_brut.get("startDate"))
    except (KeyError, IndexError, TypeError, AttributeError) as err:
        raise ErreurLegifrance(f"Recherche Légifrance « {expression} » : résultat de forme non reconnue.") from err
    if jour is None or not titre:
        raise ErreurLegifrance(f"Recherche Légifrance « {expression} » : date ou titre manquant.")
    return Element(source=source, date=jour, titre=titre, url=URL_TEXTE_JORF + identifiant,
                   extrait=_extrait(resultat))


def nouveautes_legifrance(du: date, au: date, requeter: Requeteur | None = None) -> list[Element]:
    """Textes du Journal officiel publiés de `du` à `au` inclus qui touchent notre métier.

    Journal officiel par mots-clés, puis textes citant les trois codes suivis. Un texte n'est
    rendu qu'une fois. Plus récent d'abord.

    Attention : la lecture des codes est un PROXY à fort rappel (textes du JO qui citent le code,
    visas compris), pas une liste d'articles modifiés ; le tri fin vient ensuite.
    """
    appeler = requeter or requeter_reel
    jeton = _jeton(appeler)
    vus: dict[str, Element] = {}
    lectures = [(SOURCE_JO, variante, ()) for mot in MOTS_CLES for variante in _variantes(mot)]
    lectures += [(f"Légifrance : {nom}", nom.lower(), NATURES_CODES) for nom in CODES.values()]
    for source, expression, natures in lectures:
        for resultat in _chercher(appeler, jeton, expression, du, au, natures):
            element = _element(resultat, source, expression)
            if du <= element.date <= au:
                vus.setdefault(element.url, element)
    return sorted(vus.values(), key=lambda e: (e.date, e.titre), reverse=True)


# --- Texte intégral d'un texte du Journal officiel ----------------------------

RE_LIGNE_TABLEAU = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
RE_CELLULE = re.compile(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", re.IGNORECASE | re.DOTALL)
SEPARATEUR_CELLULES = " | "


def _cellule(fragment: str) -> str:
    """Une cellule de tableau sur une ligne (les entités sont décodées ensuite, avec le reste du texte)."""
    texte = re.sub(r"<br\s*/?>|</?(?:p|div)\b[^>]*>", " ", fragment, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", texte)).strip()


def _ligne_tableau(trouve: re.Match) -> str:
    return "\n" + SEPARATEUR_CELLULES.join(_cellule(c) for c in RE_CELLULE.findall(trouve.group(1))) + "\n"


def _texte_html(fragment: str) -> str:
    """HTML d'un article -> texte : paragraphes gardés, balises retirées, entités décodées.

    Un tableau est rendu ligne par ligne, cellules séparées par « | » : sans cela chaque cellule
    tombe sur sa propre ligne et rien ne relie une commune à son département, ou un seuil à sa catégorie.
    """
    texte = RE_LIGNE_TABLEAU.sub(_ligne_tableau, fragment)
    texte = re.sub(r"<br\s*/?>", "\n", texte, flags=re.IGNORECASE)
    texte = re.sub(r"</(?:p|div|li|tr|h\d)>", "\n", texte, flags=re.IGNORECASE)
    texte = html.unescape(re.sub(r"<[^>]+>", "", texte)).replace("\u00a0", " ")
    lignes = (re.sub(r"[ \t]+", " ", ligne).strip() for ligne in texte.splitlines())
    return "\n".join(ligne for ligne in lignes if ligne)


def _contenu_article(article) -> str:
    if not isinstance(article, dict):
        return ""
    for cle in ("content", "texteHtml", "texte"):
        valeur = article.get(cle)
        if isinstance(valeur, str) and _texte_html(valeur):
            return _texte_html(valeur)
    return ""


def _parcourir_texte(noeud: dict, quoi: str, profondeur: int = 0) -> tuple[list[str], int]:
    """(parties du texte dans l'ordre, nombre d'articles lus) : articles du nœud, puis ses sections."""
    if profondeur > PROFONDEUR_MAX:
        raise ErreurLegifrance(f"{quoi} : plus de {PROFONDEUR_MAX} niveaux de sections, forme non reconnue.")
    parties: list[str] = []
    lus = 0
    articles, sections = noeud.get("articles") or [], noeud.get("sections") or []
    if not isinstance(articles, list) or not isinstance(sections, list):
        raise ErreurLegifrance(f"{quoi} : forme de réponse non reconnue (articles ou sections).")
    for article in articles:
        contenu = _contenu_article(article)
        if contenu:
            numero = article.get("num")
            parties.append(f"Article {numero}\n{contenu}" if isinstance(numero, str) and numero else contenu)
            lus += 1
    for section in sections:
        if not isinstance(section, dict):
            raise ErreurLegifrance(f"{quoi} : section de forme non reconnue.")
        titre = section.get("title")
        sous_parties, sous_lus = _parcourir_texte(section, quoi, profondeur + 1)
        if sous_parties:
            if isinstance(titre, str) and _nettoyer(titre):
                parties.append(_nettoyer(titre))
            parties.extend(sous_parties)
            lus += sous_lus
    return parties, lus


def textes_jorf(identifiants: list[str], requeter: Requeteur | None = None) -> dict[str, str]:
    """Texte intégral de chaque texte du JO (identifiant JORFTEXT…), en texte brut : titre, notice, articles.

    Un seul jeton pour tous les textes. Statut non 2xx, réponse non reconnue ou texte sans article
    lisible : ErreurLegifrance, jamais un texte vide.
    """
    uniques = list(dict.fromkeys(identifiants))
    for identifiant in uniques:
        if not isinstance(identifiant, str) or not RE_ID_TEXTE.match(identifiant):
            raise ErreurLegifrance(f"Identifiant de texte du JO invalide : {identifiant!r}.")
    if not uniques:
        return {}
    appeler = requeter or requeter_reel
    jeton = _jeton(appeler)
    textes: dict[str, str] = {}
    for identifiant in uniques:
        quoi = f"Texte du JO {identifiant}"
        statut, brut = appeler(
            "POST", URL_CONSULT_JORF,
            {"Authorization": f"Bearer {jeton}", "Content-Type": "application/json", "Accept": "application/json"},
            json.dumps({"textCid": identifiant}).encode("utf-8"),
        )
        donnees = _json(statut, brut, quoi)
        if "articles" not in donnees and "sections" not in donnees:
            raise ErreurLegifrance(f"{quoi} : forme de réponse non reconnue (ni articles ni sections).")
        corps, lus = _parcourir_texte(donnees, quoi)
        if not lus:
            raise ErreurLegifrance(f"{quoi} : aucun article lisible dans la réponse (forme non reconnue).")
        entete = []
        titre = donnees.get("title")
        if isinstance(titre, str) and _nettoyer(titre):
            entete.append(_nettoyer(titre))
        notice = donnees.get("notice")
        if isinstance(notice, str) and _texte_html(notice):
            entete.append("Notice :\n" + _texte_html(notice))
        textes[identifiant] = "\n\n".join(entete + corps)
    return textes
