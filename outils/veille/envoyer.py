"""Envoi d'une édition de la veille par Brevo, après fusion de la demande de modification.

Appelé par la tâche GitHub publier-veille.yml à chaque push sur main :
  python -m outils.veille.envoyer --liste pilotes|public --ajoutes <fichier des chemins ajoutés>
Seules les éditions AJOUTÉES (`veille/AAAA-MM-JJ.md`) partent ; une édition corrigée après coup
n'est jamais renvoyée.

API Brevo v3 (https://developers.brevo.com, lue le 09/12/2026) :
  - GET  https://api.brevo.com/v3/emailCampaigns?limit=100&offset=N  (garde anti-doublon par nom)
  - POST https://api.brevo.com/v3/emailCampaigns                     (création, réponse 201 {"id": …})
  - POST https://api.brevo.com/v3/emailCampaigns/{id}/sendNow        (envoi immédiat, réponse 204)
Lien de désinscription : balise Brevo {{ unsubscribe }} dans un lien (aide Brevo, « unsubscribe page »).

Variables d'environnement : BREVO_API_KEY, BREVO_LISTE_PILOTES, BREVO_LISTE_PUBLIC,
VEILLE_EXPEDITEUR_EMAIL, VEILLE_EXPEDITEUR_NOM. Le journal n'affiche ni la clé ni aucune adresse.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Literal

from .modele import ErreurSource, Requeteur, requeter
from .rediger import objet

URL_CAMPAGNES = "https://api.brevo.com/v3/emailCampaigns"
LISTES = ("pilotes", "public")
VARIABLE_CLE = "BREVO_API_KEY"
VARIABLES_LISTE = {"pilotes": "BREVO_LISTE_PILOTES", "public": "BREVO_LISTE_PUBLIC"}
VARIABLE_EXPEDITEUR_EMAIL = "VEILLE_EXPEDITEUR_EMAIL"
VARIABLE_EXPEDITEUR_NOM = "VEILLE_EXPEDITEUR_NOM"
LIEN_DESINSCRIPTION = "{{ unsubscribe }}"
TAILLE_PAGE = 100
PAGES_MAX = 50  # pages lues au plus pour la garde anti-doublon

RE_EDITION = re.compile(r"^veille/(\d{4}-\d{2}-\d{2})\.md$")
RE_NOM_EDITION = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
RE_ADRESSE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
RE_ECHAPPE = re.compile(r"\\([\\`*_\[\]<>#.!-])")
RE_LIEN = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
RE_URL = re.compile(r"https?://[^\s<\x00]+")
RE_GRAS = re.compile(r"\*\*(.+?)\*\*")
RE_ITALIQUE = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
RE_TITRE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
RE_PUCE = re.compile(r"^[-*+]\s+(.*)$")
RE_NUMERO = re.compile(r"^\d+[.)]\s+(.*)$")
RE_FILET = re.compile(r"^(?:-{3,}|\*{3,}|_{3,})$")


class ErreurEnvoi(Exception):
    """L'édition n'a pas pu être envoyée (configuration, doublon, refus de Brevo)."""


def _journal(message: str) -> None:
    print(f"Envoi de la veille : {message}", file=sys.stderr)


def _requeteur_par_defaut() -> Requeteur:
    return requeter  # attribut du module : remplaçable dans les tests


# --- Éditions à envoyer ---------------------------------------------------------

def _jour_valide(texte: str) -> date | None:
    try:
        return date.fromisoformat(texte)
    except ValueError:
        return None


def editions_nouvelles(fichiers_ajoutes: list[str]) -> list[Path]:
    """Les éditions `veille/AAAA-MM-JJ.md` parmi les fichiers ajoutés (git diff --diff-filter=A).

    Un fichier modifié n'est pas dans cette liste : une édition corrigée après publication ne repart pas.
    """
    editions = []
    for nom in fichiers_ajoutes:
        trouve = RE_EDITION.match(nom.strip())
        if trouve and _jour_valide(trouve.group(1)):
            editions.append(Path(nom.strip()))
    return sorted(set(editions))


# --- Markdown -> HTML (sans dépendance) ----------------------------------------------

def _en_ligne(texte: str) -> str:
    """Une ligne de Markdown -> HTML échappé : liens, adresses nues, gras, italique, échappements."""
    reserves: list[str] = []

    def reserver(fragment: str) -> str:
        reserves.append(fragment)
        return f"\x00{len(reserves) - 1}\x00"

    texte = texte.replace("\x00", "")  # le NUL sert de repère interne : jamais dans le texte reçu
    texte = RE_ECHAPPE.sub(lambda m: reserver(html.escape(m.group(1))), texte)
    texte = html.escape(texte, quote=True)
    texte = RE_LIEN.sub(lambda m: reserver(f'<a href="{m.group(2)}">{m.group(1)}</a>'), texte)

    def lien_nu(m: re.Match) -> str:
        url = m.group(0)
        fin = len(url) - len(url.rstrip(".,;:!?)"))
        url, reste = (url[:-fin], url[-fin:]) if fin else (url, "")
        return reserver(f'<a href="{url}">{url}</a>') + reste

    texte = RE_URL.sub(lien_nu, texte)
    texte = RE_GRAS.sub(r"<strong>\1</strong>", texte)
    texte = RE_ITALIQUE.sub(r"<em>\1</em>", texte)
    # Les accolades déclencheraient le langage de modèles de Brevo : on les écrit en entités.
    texte = texte.replace("{", "&#123;").replace("}", "&#125;")
    while "\x00" in texte:
        texte = re.sub(r"\x00(\d+)\x00", lambda m: reserves[int(m.group(1))], texte)
    return texte


def markdown_en_html(texte: str) -> str:
    """Le Markdown des éditions (titres, paragraphes, listes, filets, liens, gras) en HTML échappé."""
    blocs: list[str] = []
    paragraphe: list[str] = []
    liste: tuple[str, list[str]] | None = None

    def fermer():
        nonlocal liste
        if paragraphe:
            blocs.append(f"<p>{' '.join(_en_ligne(l) for l in paragraphe)}</p>")
            paragraphe.clear()
        if liste:
            balise, items = liste
            blocs.append(f"<{balise}>" + "".join(f"<li>{_en_ligne(i)}</li>" for i in items) + f"</{balise}>")
            liste = None

    for brute in texte.splitlines():
        ligne = brute.strip()
        titre, puce, numero = RE_TITRE.match(ligne), RE_PUCE.match(ligne), RE_NUMERO.match(ligne)
        if not ligne:
            fermer()
        elif RE_FILET.match(ligne):
            fermer()
            blocs.append("<hr>")
        elif titre:
            fermer()
            niveau = len(titre.group(1))
            blocs.append(f"<h{niveau}>{_en_ligne(titre.group(2))}</h{niveau}>")
        elif puce or numero:
            balise = "ul" if puce else "ol"
            if paragraphe or (liste and liste[0] != balise):
                fermer()
            if not liste:
                liste = (balise, [])
            liste[1].append((puce or numero).group(1))
        else:
            if liste:
                fermer()
            paragraphe.append(ligne)
    fermer()
    return "\n".join(blocs)


# --- Brevo ---------------------------------------------------------------------------

def _lundi(chemin: Path) -> date:
    trouve = RE_NOM_EDITION.match(chemin.name)
    jour = _jour_valide(trouve.group(1)) if trouve else None
    if jour is None:
        raise ErreurEnvoi(f"{chemin} : nom d'édition attendu AAAA-MM-JJ.md.")
    if jour.weekday() != 0:
        raise ErreurEnvoi(f"{chemin} : une édition porte la date d'un lundi.")
    return jour


def nom_campagne(lundi: date, liste: str) -> str:
    return f"veille-{lundi.isoformat()}-{liste}"


def _variables(liste: str, avec_cle: bool) -> dict[str, str]:
    """Lit la configuration ; une variable absente ou invalide est nommée, avant tout appel."""
    if liste not in LISTES:
        raise ErreurEnvoi(f"Liste inconnue « {liste} » : pilotes ou public.")
    noms = [VARIABLES_LISTE[liste], VARIABLE_EXPEDITEUR_EMAIL, VARIABLE_EXPEDITEUR_NOM]
    if avec_cle:
        noms.insert(0, VARIABLE_CLE)
    valeurs = {nom: os.environ.get(nom, "").strip() for nom in noms}
    manquantes = [nom for nom, valeur in valeurs.items() if not valeur]
    if manquantes:
        raise ErreurEnvoi(f"Variable(s) d'environnement absente(s) : {', '.join(manquantes)}.")
    if not valeurs[VARIABLES_LISTE[liste]].isdigit():
        raise ErreurEnvoi(f"{VARIABLES_LISTE[liste]} doit être le numéro de la liste Brevo (des chiffres).")
    if not RE_ADRESSE.fullmatch(valeurs[VARIABLE_EXPEDITEUR_EMAIL]):
        raise ErreurEnvoi(f"{VARIABLE_EXPEDITEUR_EMAIL} n'est pas une adresse valide.")
    return valeurs


def _html(chemin: Path, sujet: str) -> str:
    corps = markdown_en_html(chemin.read_text(encoding="utf-8"))
    return (
        '<!DOCTYPE html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(sujet)}</title>\n</head>\n"
        '<body style="font-family: Arial, Helvetica, sans-serif; line-height: 1.5; color: #1f1f1f; '
        'max-width: 640px; margin: 0 auto; padding: 16px;">\n'
        f"{corps}\n"
        '<hr>\n<p style="font-size: 12px; color: #555555;">Tu reçois ce mail parce que ton adresse est '
        f'inscrite à La veille du courtier. <a href="{LIEN_DESINSCRIPTION}">Se désinscrire</a></p>\n'
        "</body>\n</html>\n"
    )


def charge_utile(chemin: Path, liste: Literal["pilotes", "public"]) -> dict:
    """Corps de la création de campagne : liste visée, expéditeur, objet, HTML avec lien de désinscription."""
    chemin = Path(chemin)
    lundi = _lundi(chemin)
    valeurs = _variables(liste, avec_cle=False)
    sujet = objet(lundi)
    return {
        "name": nom_campagne(lundi, liste),
        "subject": sujet,
        "sender": {"name": valeurs[VARIABLE_EXPEDITEUR_NOM], "email": valeurs[VARIABLE_EXPEDITEUR_EMAIL]},
        "htmlContent": _html(chemin, sujet),
        "recipients": {"listIds": [int(valeurs[VARIABLES_LISTE[liste]])]},
    }


def _sans_secret(texte: str, cle: str) -> str:
    """Retire la clé et toute adresse d'un message destiné au journal."""
    if cle:
        texte = texte.replace(cle, "[clé masquée]")
    return RE_ADRESSE.sub("[adresse masquée]", texte)


def _motif(statut: int, texte: str, cle: str) -> str:
    try:
        donnees = json.loads(texte) if texte else {}
    except ValueError:
        donnees = {}
    if isinstance(donnees, dict) and (donnees.get("code") or donnees.get("message")):
        motif = f"HTTP {statut}, {donnees.get('code', '')} : {donnees.get('message', '')}"
    else:
        motif = f"HTTP {statut}"
    return _sans_secret(motif, cle)[:300]


def _noms_existants(appeler: Requeteur, entetes: dict[str, str], cle: str) -> set[str]:
    """Noms de toutes les campagnes du compte, page après page jusqu'au total annoncé (count)."""
    noms: set[str] = set()
    lues = 0
    for _ in range(PAGES_MAX):
        url = f"{URL_CAMPAGNES}?limit={TAILLE_PAGE}&offset={lues}&sort=desc&excludeHtmlContent=true"
        statut, texte = appeler("GET", url, entetes, None)
        if not 200 <= statut < 300:
            raise ErreurEnvoi(f"Liste des campagnes Brevo refusée ({_motif(statut, texte, cle)}) : rien n'est envoyé.")
        try:
            donnees = json.loads(texte)
        except ValueError as err:
            raise ErreurEnvoi("Liste des campagnes Brevo : réponse qui n'est pas du JSON ; rien n'est envoyé.") from err
        campagnes = donnees.get("campaigns", []) if isinstance(donnees, dict) else None
        if not isinstance(campagnes, list) or not all(
                isinstance(c, dict) and isinstance(c.get("name"), str) for c in campagnes):
            raise ErreurEnvoi("Liste des campagnes Brevo : forme non reconnue ; rien n'est envoyé.")
        noms.update(c["name"] for c in campagnes)
        lues += len(campagnes)
        total = donnees.get("count")
        if total is None and not lues:
            return noms  # compte sans aucune campagne
        if isinstance(total, bool) or not isinstance(total, int) or total < 0:
            raise ErreurEnvoi("Liste des campagnes Brevo : total (count) absent ou illisible ; rien n'est envoyé.")
        if lues >= total:
            return noms
        if not campagnes:
            raise ErreurEnvoi(f"Liste des campagnes Brevo incomplète ({lues} lues sur {total} annoncées) : "
                              "garde anti-doublon impossible, rien n'est envoyé.")
    raise ErreurEnvoi(f"Liste des campagnes Brevo trop longue ({PAGES_MAX} pages lues) : garde anti-doublon "
                      "incomplète, rien n'est envoyé.")


def envoyer_edition(chemin: Path, liste: Literal["pilotes", "public"], test: bool,
                    requeter: Requeteur | None = None) -> str:
    """Crée la campagne Brevo de l'édition et l'envoie tout de suite ; renvoie son identifiant.

    `test` : aucune requête, renvoie « test-<nom de campagne> ». Garde anti-doublon : si une campagne du
    même nom (veille-<lundi>-<liste>) existe déjà dans Brevo, erreur et rien n'est envoyé.
    """
    chemin = Path(chemin)
    lundi = _lundi(chemin)
    valeurs = _variables(liste, avec_cle=not test)
    charge = charge_utile(chemin, liste)
    nom = charge["name"]
    if test:
        _journal(f"mode test, rien n'est envoyé : campagne {nom}, liste {liste}, objet « {charge['subject']} ».")
        return f"test-{nom}"

    cle = valeurs[VARIABLE_CLE]
    appeler = requeter or _requeteur_par_defaut()
    entetes = {"api-key": cle, "Accept": "application/json", "Content-Type": "application/json"}
    try:
        if nom in _noms_existants(appeler, entetes, cle):
            raise ErreurEnvoi(f"Une campagne « {nom} » existe déjà dans Brevo : l'édition du {lundi.isoformat()} "
                              f"n'est pas renvoyée à la liste {liste} (garde anti-doublon).")
        statut, texte = appeler("POST", URL_CAMPAGNES, entetes, json.dumps(charge).encode("utf-8"))
        if statut != 201:
            raise ErreurEnvoi(f"Création de la campagne {nom} refusée ({_motif(statut, texte, cle)}) : "
                              "rien n'est envoyé.")
        try:
            identifiant = json.loads(texte)["id"]
        except (ValueError, KeyError, TypeError) as err:
            raise ErreurEnvoi(f"Création de la campagne {nom} : identifiant absent de la réponse ; vérifier "
                              "dans Brevo, une relance sera refusée par la garde anti-doublon.") from err
        if isinstance(identifiant, bool) or not isinstance(identifiant, int):
            raise ErreurEnvoi(f"Création de la campagne {nom} : identifiant illisible ; vérifier dans Brevo.")
        statut, texte = appeler("POST", f"{URL_CAMPAGNES}/{identifiant}/sendNow", entetes, None)
        if not 200 <= statut < 300:
            raise ErreurEnvoi(
                f"Campagne {nom} (n° {identifiant}) créée mais pas envoyée ({_motif(statut, texte, cle)}). "
                "L'envoyer ou la supprimer dans Brevo : une relance de la tâche sera refusée par la garde "
                "anti-doublon."
            )
    except ErreurSource as err:  # réseau
        raise ErreurEnvoi(_sans_secret(f"Brevo injoignable : {err}", cle)) from err
    _journal(f"campagne {nom} (n° {identifiant}) envoyée à la liste {liste}.")
    return str(identifiant)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m outils.veille.envoyer",
                                     description="Envoie par Brevo les éditions de veille nouvellement ajoutées.")
    parser.add_argument("--liste", required=True, help="pilotes ou public")
    parser.add_argument("--ajoutes", required=True, type=Path,
                        help="fichier des chemins ajoutés (git diff --diff-filter=A --name-only HEAD^ HEAD)")
    parser.add_argument("--test", action="store_true", help="aucune requête : montre ce qui partirait")
    args = parser.parse_args(argv)
    try:
        if args.liste not in LISTES:
            raise ErreurEnvoi(f"Liste inconnue « {args.liste} » : pilotes ou public.")
        editions = editions_nouvelles(args.ajoutes.read_text(encoding="utf-8").splitlines())
        if not editions:
            _journal("aucune nouvelle édition dans ce push, rien n'est envoyé.")
            return 0
        for chemin in editions:
            envoyer_edition(chemin, args.liste, test=args.test)
    except (ErreurEnvoi, OSError) as erreur:
        _journal(f"arrêté. {erreur}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
