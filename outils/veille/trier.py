"""Tri de la veille par Claude, en deux temps.

1. Pertinence : titre et extrait de tous les éléments, par lots, avec claude-sonnet-5-5 en sortie
   structurée (garder ou écarter, raison d'une ligne). Chaque élément reçoit une décision, sinon erreur :
   un élément sans décision serait un oubli silencieux.
2. Rédaction : pour chaque élément gardé, claude-opus-5-5 écrit les champs du Point à partir du
   texte fourni et de lui seul. Journal officiel : texte intégral lu par l'API Légifrance (tronqué
   au-delà de TEXTE_MAX caractères, ce qui est signalé au modèle). ACPR : titre et extrait seulement,
   la veille ne lit qu'une page de l'ACPR par semaine et jamais les pages de publication.

Garde-fous : le modèle n'écrit que ce que dit le texte ; « À vérifier dans le texte » sinon ; une
échéance n'est gardée que si le passage cité figure dans le texte fourni ET y écrit la date (jamais une
date calculée à partir d'un délai) ; pour l'ACPR (titre seul), « À faire » et échéance sont imposés par le
code. Chaque appel est compté contre un plafond de coût (Compteur), vérifié avant l'appel (estimation)
et après (consommation réelle). Une erreur de l'API Claude devient une ErreurTri.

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
from .modele import MOIS, Element, Requeteur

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
3. echeance : une date au format AAAA-MM-JJ seulement si le texte l'écrit lui-même, avec le jour, le mois \
et l'année (entrée en vigueur, date limite). Recopie alors dans passage_echeance, mot pour mot, le court \
passage du texte qui contient cette date écrite. Ne calcule jamais de date : un délai sans date écrite \
(« le lendemain de sa publication », « dans un délai de six mois ») donne echeance null et \
passage_echeance vide ; reprends alors ce délai tel qu'il est écrit dans a_faire ou ce_que_ca_change.
4. Écris avec tes mots, au tutoiement, en phrases courtes. Ne recopie pas de longs passages.
5. Si le texte fourni est tronqué ou se limite à un titre, dis-le dans ce_que_ca_change au lieu de deviner.
6. N'écris aucune adresse web ni aucun lien : la source est ajoutée par le programme.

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
    texte_tronque: bool = False  # texte intégral coupé à TEXTE_MAX : l'édition le signale au lecteur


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


def _erreurs_api() -> tuple[type[BaseException], ...]:
    """Erreurs du SDK Anthropic (importé seulement s'il est installé : l'envoi Brevo n'en a pas besoin)."""
    try:
        import anthropic
    except ImportError:
        return ()
    return (anthropic.APIError,)


def _motif_api(erreur: BaseException) -> str:
    """Motif d'une erreur de l'API Claude pour le journal, sans la clé."""
    statut = getattr(erreur, "status_code", None)
    motif = type(erreur).__name__ + (f", HTTP {statut}" if statut else "") + f" : {erreur}"
    cle = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if cle:
        motif = motif.replace(cle, "[clé masquée]")
    return re.sub(r"\s+", " ", motif)[:300]


def _plafond_par_defaut() -> int:
    from .__main__ import PLAFOND_JETONS

    return PLAFOND_JETONS


def _appeler(client, compteur: Compteur, modele: str, effort: str, consigne: str, message: str,
             schema: dict, quoi: str) -> dict:
    """Un appel en sortie structurée, compté avant et après. Renvoie l'objet JSON lu."""
    compteur.reserver(len(consigne) + len(message) + len(json.dumps(schema)), MAX_TOKENS)
    try:
        reponse = client.messages.create(
            model=modele,
            max_tokens=MAX_TOKENS,
            system=consigne,
            messages=[{"role": "user", "content": message}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
    except _erreurs_api() as erreur:
        raise ErreurTri(f"{quoi} : appel à Claude impossible ({_motif_api(erreur)}).") from erreur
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


@dataclass(frozen=True)
class TexteFourni:
    """Ce que le modèle reçoit pour rédiger un point."""

    texte: str
    integral: bool  # texte intégral du JO ; faux pour l'ACPR (titre et catégorie seulement)
    tronque: bool = False


def _texte_fourni(element: Element, textes: dict[str, str]) -> TexteFourni:
    """Texte intégral (JO), coupé au-delà de TEXTE_MAX, ou titre et extrait (ACPR)."""
    trouve = RE_URL_JORF.match(element.url)
    if trouve:
        texte = textes[trouve.group(1)]
        if len(texte) <= TEXTE_MAX:
            return TexteFourni(texte, integral=True)
        return TexteFourni(texte[:TEXTE_MAX] + (
            f"\n\n[Texte tronqué : seuls les {TEXTE_MAX} premiers caractères sont fournis ; "
            "la suite n'est pas lue.]"
        ), integral=True, tronque=True)
    morceaux = [element.titre] + ([element.extrait] if element.extrait else [])
    return TexteFourni("\n".join(morceaux) + (
        "\n\n[Seuls le titre et la catégorie de la publication sont fournis : son contenu n'est pas lu.]"
    ), integral=False)


def _formes_ecrites(jour: date) -> list[str]:
    """Façons d'écrire la date en entier : 2027-03-01, 01/03/2027, 1/3/2027, 1er mars 2027, 1 mars 2027."""
    jours = ["1er", "1"] if jour.day == 1 else [str(jour.day)]
    return [jour.isoformat(), f"{jour.day:02d}/{jour.month:02d}/{jour.year}", f"{jour.day}/{jour.month}/{jour.year}"] \
        + [f"{j} {MOIS[jour.month - 1]} {jour.year}" for j in jours]


def _ecrit_la_date(passage: str, jour: date) -> bool:
    """Le passage (normalisé) écrit-il cette date en entier ? « 1 mars 2027 » ne compte pas dans « 11 mars 2027 »."""
    return any(re.search(rf"(?<!\d){re.escape(forme)}(?!\d)", passage) for forme in _formes_ecrites(jour))


def _echeance(brute, passage_cite: str, fourni: TexteFourni) -> date | None:
    """Échéance gardée seulement si le passage cité est dans le texte intégral et y écrit la date."""
    if not fourni.integral or not isinstance(brute, str):
        return None
    try:
        jour = date.fromisoformat(brute)
    except ValueError:
        return None
    passage = _normaliser(passage_cite)
    if not passage or passage not in _normaliser(fourni.texte) or not _ecrit_la_date(passage, jour):
        return None
    return jour


def _point(element: Element, donnees: dict, fourni: TexteFourni, quoi: str) -> Point:
    champs = {}
    for champ in ("ce_qui_sort", "ce_que_ca_change", "a_faire", "passage_echeance"):
        valeur = donnees.get(champ)
        if not isinstance(valeur, str):
            raise ErreurTri(f"{quoi} : champ « {champ} » absent ou invalide.")
        champs[champ] = _une_ligne(valeur)
    if not champs["ce_qui_sort"] or not champs["ce_que_ca_change"]:
        raise ErreurTri(f"{quoi} : « ce_qui_sort » ou « ce_que_ca_change » vide.")
    return Point(
        element=element,
        ce_qui_sort=champs["ce_qui_sort"].rstrip(" ."),
        ce_que_ca_change=champs["ce_que_ca_change"],
        # Sans texte intégral (ACPR : titre seul), rien ne permet de dire quoi faire : imposé par le code.
        a_faire=(champs["a_faire"] or A_VERIFIER) if fourni.integral else A_VERIFIER,
        echeance=_echeance(donnees.get("echeance"), champs["passage_echeance"], fourni),
        texte_tronque=fourni.tronque,
    )


def _rediger(client, compteur: Compteur, element: Element, fourni: TexteFourni) -> Point:
    """Second temps : les champs du Point, écrits par Opus d'après le texte fourni."""
    message = (
        f"Source : {element.source}\n"
        f"Publié le : {element.date.isoformat()}\n"
        f"Titre officiel : {_une_ligne(element.titre)}\n\n"
        f"Texte fourni :\n<texte>\n{fourni.texte}\n</texte>"
    )
    quoi = f"Rédaction du point « {_une_ligne(element.titre)[:80]} »"
    donnees = _appeler(client, compteur, MODELE_REDACTION, EFFORT_REDACTION, CONSIGNE_REDACTION,
                       message, SCHEMA_REDACTION, quoi)
    return _point(element, donnees, fourni, quoi)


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
