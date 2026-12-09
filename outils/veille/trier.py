"""Tri de la veille par Claude, en deux temps.

1. Pertinence : titre et extrait de tous les éléments, par lots, avec claude-sonnet-5-5 en sortie
   structurée (garder ou écarter, raison d'une ligne). Chaque élément reçoit une décision, sinon erreur :
   un élément sans décision serait un oubli silencieux.
2. Rédaction : pour chaque élément gardé, claude-opus-5-5 écrit les champs du Point à partir du
   texte fourni et de lui seul. Journal officiel : texte intégral lu par l'API Légifrance (tronqué
   au-delà de TEXTE_MAX caractères, ce qui est signalé au modèle). ACPR : titre et extrait seulement,
   la veille ne lit qu'une page de l'ACPR par semaine et jamais les pages de publication.

Garde-fous : le modèle n'écrit que ce que dit le texte ; « À vérifier dans le texte » sinon ; une
échéance n'est gardée que si le passage cité figure dans le texte fourni. Chaque appel est compté
contre un plafond de coût (Compteur), vérifié avant l'appel (estimation) et après (consommation réelle).

Clé : variable d'environnement ANTHROPIC_API_KEY uniquement.
"""

from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date

from . import legifrance
from .modele import Element, Requeteur

MODELE_TRI = "claude-sonnet-5-5"
MODELE_REDACTION = "claude-opus-5-5"
EFFORT_TRI = "medium"
EFFORT_REDACTION = "medium"  # effort par défaut d'Opus 5.5 ; à relever après mesure de la consommation réelle
MAX_TOKENS = 16000  # par appel, réflexion comprise ; requêtes non diffusées en flux
LOT_TRI = 40  # éléments par appel de tri
TEXTE_MAX = 40_000  # caractères du texte intégral donnés au modèle

A_VERIFIER = "À vérifier dans le texte"

# Comptage du coût (voir PLAFOND_JETONS dans __main__.py). Chez les deux modèles, un jeton de sortie
# (réflexion comprise) coûte 5 jetons d'entrée : il compte pour 5.
POIDS_SORTIE = 5
CARACTERES_PAR_JETON = 2.5  # estimation prudente avant l'appel ; la consommation réelle est relevée après
MARGE_JETONS = 1000  # schéma de sortie et enveloppe du message, ajoutés à l'estimation

CONSIGNE_TRI = """\
Tu fais le tri de la veille réglementaire hebdomadaire de courtiers français : intermédiaires d'assurance \
(courtiers, agents généraux, mandataires) et intermédiaires en opérations de banque et en services de \
paiement (IOBSP, courtiers en crédit).

Pour chaque élément (source, date, titre, court extrait), décide s'il faut le garder dans l'édition de la semaine.

Garde ce qui peut changer le travail ou les obligations de ces intermédiaires, ou ce qu'ils doivent savoir \
pour conseiller leurs clients :
- distribution d'assurance ou de crédit : information et conseil du client, rémunération, conflits \
d'intérêts, démarchage et prospection, réclamations et médiation ;
- statut et inscription : registre des intermédiaires (ORIAS), capacité professionnelle, formation \
continue, garantie financière, responsabilité civile professionnelle ;
- lutte contre le blanchiment et le financement du terrorisme, protection des données, sanctions, \
recommandations et positions de l'ACPR ;
- produits qu'ils distribuent : assurance emprunteur, crédit immobilier et à la consommation, santé et \
prévoyance complémentaires, assurance vie, épargne retraite, assurances de dommages ;
- règles qui changent ces produits pour les clients (garanties, résiliation, fiscalité des contrats).

Écarte ce qui ne concerne pas ces métiers : nominations, appellations d'origine, régimes obligatoires de \
sécurité sociale sans effet sur les complémentaires, textes qui ne citent un code que dans leurs visas, \
textes sans effet pour les intermédiaires ni pour leurs clients.

En cas de doute réel, garde l'élément : la relecture humaine retire le bruit, alors qu'un oubli peut coûter \
une obligation manquée.

Réponds pour chaque élément, une seule fois, avec son numéro, « garder » (vrai ou faux) et une raison d'une ligne.
"""

CONSIGNE_REDACTION = f"""\
Tu rédiges un point de la veille hebdomadaire de courtiers français (intermédiaires d'assurance et \
intermédiaires en crédit), à partir du texte fourni et de lui seul.

Règles absolues :
1. Décris seulement ce que dit le texte fourni. N'ajoute aucune affirmation de droit tirée de tes \
connaissances générales : aucun article, aucune date, aucun seuil, aucune obligation ni sanction qui ne \
figure pas dans le texte fourni.
2. a_faire : ce que le texte demande ou permet aux intermédiaires ou à leurs clients, seulement si le texte \
le dit. Sinon écris exactement « {A_VERIFIER} ».
3. echeance : une date au format AAAA-MM-JJ seulement si le texte la donne (entrée en vigueur, date limite, \
délai qu'il fixe). Recopie alors dans passage_echeance, mot pour mot, le court passage du texte qui la \
donne. Sinon echeance vaut null et passage_echeance est vide.
4. Écris avec tes mots, au tutoiement, en phrases courtes. Ne recopie pas de longs passages.
5. Si le texte fourni est tronqué ou se limite à un titre, dis-le dans ce_que_ca_change au lieu de deviner.

Champs :
- ce_qui_sort : une phrase courte, sans point final : la nature du texte, son auteur s'il est indiqué, son objet.
- ce_que_ca_change : une à trois phrases sur ce que le texte change pour les courtiers ou leurs clients.
- a_faire : une ou deux phrases, ou « {A_VERIFIER} ».
"""

SCHEMA_TRI = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "numero": {"type": "integer"},
                    "garder": {"type": "boolean"},
                    "raison": {"type": "string"},
                },
                "required": ["numero", "garder", "raison"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["decisions"],
    "additionalProperties": False,
}

SCHEMA_REDACTION = {
    "type": "object",
    "properties": {
        "ce_qui_sort": {"type": "string"},
        "ce_que_ca_change": {"type": "string"},
        "a_faire": {"type": "string"},
        "echeance": {"anyOf": [{"type": "string", "format": "date"}, {"type": "null"}]},
        "passage_echeance": {"type": "string"},
    },
    "required": ["ce_qui_sort", "ce_que_ca_change", "a_faire", "echeance", "passage_echeance"],
    "additionalProperties": False,
}

RE_URL_JORF = re.compile(re.escape(legifrance.URL_TEXTE_JORF) + r"(JORFTEXT\d{12})$")


class ErreurTri(Exception):
    """Le tri ou la rédaction a échoué : rien n'est écrit."""


class ErreurPlafond(ErreurTri):
    """Le plafond de coût du lancement serait ou est dépassé."""


@dataclass(frozen=True)
class Point:
    """Un point de l'édition. La source (adresse, date) vient toujours de l'Element, jamais du modèle."""

    element: Element
    ce_qui_sort: str
    ce_que_ca_change: str
    a_faire: str
    echeance: date | None


class Compteur:
    """Jetons pondérés d'un lancement : entrée + POIDS_SORTIE × sortie, contre un plafond."""

    def __init__(self, plafond: int):
        self.plafond = plafond
        self.utilises = 0

    def reserver(self, caracteres_entree: int, max_tokens: int) -> None:
        """Avant un appel : refuse si le pire cas (entrée estimée + max_tokens en sortie) dépasse le plafond."""
        estimation = math.ceil(caracteres_entree / CARACTERES_PAR_JETON) + MARGE_JETONS + POIDS_SORTIE * max_tokens
        if self.utilises + estimation > self.plafond:
            raise ErreurPlafond(
                f"Plafond de coût : {self.utilises} jetons pondérés déjà utilisés, {estimation} au pire pour "
                f"l'appel suivant, plafond {self.plafond} (PLAFOND_JETONS, outils/veille/__main__.py). "
                "Appel non fait, rien n'est écrit."
            )

    def compter(self, usage) -> None:
        """Après un appel : ajoute la consommation réelle ; au-delà du plafond, erreur."""
        if usage is None:
            raise ErreurTri("Réponse de Claude sans consommation (usage) : coût impossible à compter.")
        try:
            entree = int(usage.input_tokens or 0) + int(getattr(usage, "cache_creation_input_tokens", 0) or 0) \
                + int(getattr(usage, "cache_read_input_tokens", 0) or 0)
            sortie = int(usage.output_tokens or 0)
        except (AttributeError, TypeError, ValueError) as err:
            raise ErreurTri("Consommation (usage) illisible : coût impossible à compter.") from err
        self.utilises += entree + POIDS_SORTIE * sortie
        if self.utilises > self.plafond:
            raise ErreurPlafond(
                f"Plafond de coût dépassé : {self.utilises} jetons pondérés pour un plafond de {self.plafond} "
                "(PLAFOND_JETONS, outils/veille/__main__.py). Rien n'est écrit."
            )


def _client():
    cle = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not cle:
        raise ErreurTri("Clé absente : définir la variable d'environnement ANTHROPIC_API_KEY.")
    import anthropic

    return anthropic.Anthropic(api_key=cle)


def _plafond_par_defaut() -> int:
    from .__main__ import PLAFOND_JETONS

    return PLAFOND_JETONS


def _appeler(client, compteur: Compteur, modele: str, effort: str, consigne: str, message: str,
             schema: dict, quoi: str) -> dict:
    """Un appel en sortie structurée, compté avant et après. Renvoie l'objet JSON lu."""
    compteur.reserver(len(consigne) + len(message) + len(json.dumps(schema)), MAX_TOKENS)
    reponse = client.messages.create(
        model=modele,
        max_tokens=MAX_TOKENS,
        system=consigne,
        messages=[{"role": "user", "content": message}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    compteur.compter(getattr(reponse, "usage", None))
    if reponse.stop_reason == "refusal":
        raise ErreurTri(f"{quoi} : réponse refusée par le modèle (stop_reason « refusal »).")
    if reponse.stop_reason == "max_tokens":
        raise ErreurTri(f"{quoi} : réponse coupée par la limite de longueur (stop_reason « max_tokens »).")
    brut = "".join(b.text for b in reponse.content if getattr(b, "type", "") == "text")
    try:
        donnees = json.loads(brut)
    except ValueError as err:
        raise ErreurTri(f"{quoi} : réponse illisible (JSON invalide).") from err
    if not isinstance(donnees, dict):
        raise ErreurTri(f"{quoi} : un objet JSON est attendu.")
    return donnees


def _une_ligne(texte: str) -> str:
    return re.sub(r"\s+", " ", texte).strip()


def _gardes(client, compteur: Compteur, elements: list[Element]) -> list[Element]:
    """Premier temps : décision garder/écarter pour chaque élément, par lots."""
    gardes: list[Element] = []
    for debut in range(0, len(elements), LOT_TRI):
        lot = elements[debut:debut + LOT_TRI]
        lignes = [
            f"[{n}] Source : {e.source} | Date : {e.date.isoformat()} | Titre : {_une_ligne(e.titre)}"
            + (f" | Extrait : {_une_ligne(e.extrait)}" if e.extrait else "")
            for n, e in enumerate(lot, start=1)
        ]
        quoi = f"Tri des éléments {debut + 1} à {debut + len(lot)}"
        donnees = _appeler(client, compteur, MODELE_TRI, EFFORT_TRI, CONSIGNE_TRI,
                           "Éléments de la semaine :\n" + "\n".join(lignes), SCHEMA_TRI, quoi)
        decisions = donnees.get("decisions")
        if not isinstance(decisions, list):
            raise ErreurTri(f"{quoi} : champ « decisions » absent.")
        garder: dict[int, bool] = {}
        for decision in decisions:
            numero = decision.get("numero") if isinstance(decision, dict) else None
            choix = decision.get("garder") if isinstance(decision, dict) else None
            if isinstance(numero, bool) or not isinstance(numero, int) or not 1 <= numero <= len(lot):
                raise ErreurTri(f"{quoi} : numéro d'élément inconnu ({numero!r}).")
            if numero in garder or not isinstance(choix, bool):
                raise ErreurTri(f"{quoi} : décision en double ou illisible pour l'élément {numero}.")
            garder[numero] = choix
        manquants = [n for n in range(1, len(lot) + 1) if n not in garder]
        if manquants:
            raise ErreurTri(f"{quoi} : pas de décision pour les éléments {', '.join(map(str, manquants))}.")
        gardes += [e for n, e in enumerate(lot, start=1) if garder[n]]
    return gardes


def _normaliser(texte: str) -> str:
    texte = texte.replace("’", "'").replace("‘", "'").replace(" ", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", texte).strip().casefold()


def _texte_fourni(element: Element, textes: dict[str, str]) -> str:
    """Ce que le modèle reçoit pour rédiger : texte intégral (JO) ou titre et extrait (ACPR)."""
    trouve = RE_URL_JORF.match(element.url)
    if trouve:
        texte = textes[trouve.group(1)]
        if len(texte) > TEXTE_MAX:
            texte = texte[:TEXTE_MAX] + (
                f"\n\n[Texte tronqué : seuls les {TEXTE_MAX} premiers caractères sont fournis ; "
                "la suite n'est pas lue.]"
            )
        return texte
    morceaux = [element.titre] + ([element.extrait] if element.extrait else [])
    return "\n".join(morceaux) + (
        "\n\n[Seuls le titre et la catégorie de la publication sont fournis : son contenu n'est pas lu.]"
    )


def _point(element: Element, donnees: dict, texte: str, quoi: str) -> Point:
    champs = {}
    for champ in ("ce_qui_sort", "ce_que_ca_change", "a_faire", "passage_echeance"):
        valeur = donnees.get(champ)
        if not isinstance(valeur, str):
            raise ErreurTri(f"{quoi} : champ « {champ} » absent ou invalide.")
        champs[champ] = _une_ligne(valeur)
    if not champs["ce_qui_sort"] or not champs["ce_que_ca_change"]:
        raise ErreurTri(f"{quoi} : « ce_qui_sort » ou « ce_que_ca_change » vide.")
    echeance = None
    brute = donnees.get("echeance")
    if brute is not None:
        try:
            echeance = date.fromisoformat(brute) if isinstance(brute, str) else None
        except ValueError:
            echeance = None
        # Une date n'est gardée que si le passage qui la donne est bien dans le texte fourni.
        passage = _normaliser(champs["passage_echeance"])
        if not passage or passage not in _normaliser(texte):
            echeance = None
    return Point(
        element=element,
        ce_qui_sort=champs["ce_qui_sort"].rstrip(" ."),
        ce_que_ca_change=champs["ce_que_ca_change"],
        a_faire=champs["a_faire"] or A_VERIFIER,
        echeance=echeance,
    )


def _rediger(client, compteur: Compteur, element: Element, texte: str) -> Point:
    """Second temps : les champs du Point, écrits par Opus d'après le texte fourni."""
    message = (
        f"Source : {element.source}\n"
        f"Publié le : {element.date.isoformat()}\n"
        f"Titre officiel : {_une_ligne(element.titre)}\n\n"
        f"Texte fourni :\n<texte>\n{texte}\n</texte>"
    )
    quoi = f"Rédaction du point « {_une_ligne(element.titre)[:80]} »"
    donnees = _appeler(client, compteur, MODELE_REDACTION, EFFORT_REDACTION, CONSIGNE_REDACTION,
                       message, SCHEMA_REDACTION, quoi)
    return _point(element, donnees, texte, quoi)


def trier(elements: list[Element], *, client=None, requeter: Requeteur | None = None,
          compteur: Compteur | None = None) -> list[Point]:
    """Ne garde que ce qui concerne les courtiers en assurance ou en crédit, et rédige chaque point.

    `client` : client Anthropic (ou factice) ; `requeter` : requêteur Légifrance ; `compteur` : plafond
    de coût du lancement (PLAFOND_JETONS de __main__.py par défaut). Toute erreur lève : jamais de
    liste partielle. Les points suivent l'ordre des éléments.
    """
    if not elements:
        return []
    compteur = compteur or Compteur(_plafond_par_defaut())
    client = client or _client()
    gardes = _gardes(client, compteur, elements)
    for element in gardes:
        if element.url.startswith(legifrance.URL_TEXTE_JORF) and not RE_URL_JORF.match(element.url):
            raise ErreurTri(f"Adresse Légifrance non reconnue : {element.url}")
    identifiants = [m.group(1) for m in (RE_URL_JORF.match(e.url) for e in gardes) if m]
    textes = legifrance.textes_jorf(identifiants, requeter=requeter)
    return [_rediger(client, compteur, e, _texte_fourni(e, textes)) for e in gardes]
