"""Tri de la veille par Claude, en deux temps.

1. Pertinence : titre et extrait de tous les éléments, par lots, avec claude-sonnet-5-5 en sortie
   structurée (garder ou écarter, raison d'une ligne). Chaque élément reçoit une décision, sinon erreur :
   un élément sans décision serait un oubli silencieux.
2. Rédaction : pour chaque élément gardé, claude-opus-5-5 écrit les champs du Point à partir du
   texte fourni et de lui seul. Journal officiel : texte intégral lu par l'API Légifrance (tronqué
   au-delà de TEXTE_MAX caractères, ce qui est signalé au modèle). ACPR : titre et extrait seulement,
   la veille ne lit qu'une page de l'ACPR par semaine et jamais les pages de publication.

Familles traitées par le code (rejeu de 5 semaines, décembre 2026) :
- arrêtés de gel des avoirs (« portant application des articles L. 562-… ») : écartés AVANT le tri, sans
  appel à Claude, et listés pour le relecteur dans la demande de modification ;
- arrêtés de reconnaissance de catastrophe naturelle : une ligne « En bref » écrite par le code, avec les
  départements des communes reconnues lus dans le texte intégral (jamais dans l'entrée tronquée du modèle) ;
- décisions de l'ACPR de transfert de portefeuille ou d'agrément : une ligne « En bref » (cédant,
  bénéficiaire, date d'effet si le texte l'écrit) quand le code la lit sûrement, sinon une ligne fixe qui
  renvoie au texte, sans nom ni date. Aucun appel à Claude pour ces décisions.

Garde-fous de la rédaction : le modèle n'écrit que ce que dit le texte ; « À faire » n'est gardé que si le
passage qui l'impose est recopié du texte fourni ; une date n'est gardée que si le passage cité figure dans
le texte fourni ET y écrit la date (jamais une date calculée à partir d'un délai), et seulement si c'est une
date limite ou le début d'une règle qui s'applique au courtier ; un texte qui ne vise pas les intermédiaires
sort de l'édition et va au relecteur ; pour l'ACPR (titre seul), « À faire » et échéance sont imposés par
le code. Chaque appel est compté contre un plafond de coût (Compteur), vérifié avant l'appel (estimation)
et après (consommation réelle). Une erreur de l'API Claude devient une ErreurTri.

Clé : variable d'environnement ANTHROPIC_API_KEY uniquement.
"""

from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass, field
from datetime import date

from . import legifrance
from .modele import MOIS, Element, Requeteur, date_fr

MODELE_TRI = "claude-sonnet-5-5"
MODELE_REDACTION = "claude-opus-5-5"
EFFORT_TRI = "medium"
EFFORT_REDACTION = "medium"  # effort par défaut d'Opus 5.5 ; à relever après mesure de la consommation réelle
MAX_TOKENS = 16000  # par appel, réflexion comprise ; requêtes non diffusées en flux
LOT_TRI = 40  # éléments par appel de tri
TEXTE_MAX = 40_000  # caractères du texte intégral donnés au modèle

A_VERIFIER = "À vérifier dans le texte"
RIEN_POUR_LES_INTERMEDIAIRES = "Le texte n'impose rien aux intermédiaires."
AUCUNE_DATE = "Pas de date fixe dans le texte."
DEPARTEMENTS_VOIR_ANNEXE = "voir l'annexe du texte"
A_LIRE_DANS_LE_TEXTE = "opérations à lire dans le texte"
DATE_A_VERIFIER = "[date à vérifier dans le texte]"  # date écrite par le modèle, absente du texte
MOTS_MIN_PASSAGE = 3  # un passage plus court ne peut pas porter une obligation

# Familles reconnues sur le titre officiel (normalisé par _normaliser : minuscules, espaces simples).
# Gels : articles L. 562-… du code monétaire et financier (les L. 562-… du code de l'environnement sont les
# plans de prévention des risques naturels, liés aux catastrophes naturelles).
RE_GEL = re.compile(r"portant application (?:des articles|de l'article) l\. ?562-\d.*? du code monétaire et financier")
RE_CAT_NAT = re.compile(r"portant reconnaissance de l'état de catastrophe naturelle")
RE_DECISION_ACPR = re.compile(
    r"^décision n[°º] ?\d{4}-(?:c|vp)-\d+\b.*?\bportant (?:approbation du transfert|agrément)")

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
2. pour_les_intermediaires : vrai si le texte crée, change ou précise une règle qui s'applique aux \
intermédiaires d'assurance ou en crédit, ou aux contrats et crédits qu'ils présentent à leurs clients ; faux \
s'il ne vise que d'autres publics (banques, sociétés de gestion, administrations, organismes publics…). \
publics_vises : recopie la mention « Publics concernés » de la notice si le texte en a une, sinon laisse vide. \
raison : une ligne qui justifie ce choix d'après le texte.
3. statut_a_faire :
   - « le_texte_impose » : le texte lui-même demande ou permet quelque chose aux intermédiaires ou à leurs \
clients. Recopie alors dans passage_a_faire, mot pour mot, le court passage du texte qui le dit, et \
reformule ce passage dans a_faire sans rien y ajouter : ni vérification de portefeuille, ni criblage de \
clients, ni conseil de bon sens que le texte ne donne pas.
   - « rien_pour_les_intermediaires » : le texte ne demande ni ne permet rien aux intermédiaires ni à leurs clients.
   - « incertain » : le texte fourni ne permet pas de le dire.
   Dans ces deux derniers cas, laisse a_faire et passage_a_faire vides : le programme écrit « \
{RIEN_POUR_LES_INTERMEDIAIRES} » ou « {A_VERIFIER} ».
   Ne mets jamais dans a_faire les voies de recours ouvertes aux personnes visées par une mesure \
individuelle (gel des avoirs, sanction, agrément, décision nominative) : ce ne sont pas des actions des \
intermédiaires.
4. echeance : une date au format AAAA-MM-JJ seulement si le texte l'écrit lui-même, avec le jour, le mois \
et l'année. Recopie alors dans passage_echeance, mot pour mot, le court passage du texte qui contient cette \
date écrite, et donne sa nature dans nature_date :
   - « date_limite » : les intermédiaires ou leurs clients doivent agir avant cette date ;
   - « debut_regle_lecteur » : une règle qui s'applique aux intermédiaires change à cette date (par exemple \
des seuils qui s'appliquent, à compter de cette date, aux crédits qu'ils présentent) ;
   - « date_d_effet_ou_vigueur » : seulement la date d'effet ou d'entrée en vigueur d'un texte ou d'une \
décision qui vise d'autres publics ; passage_echeance contient alors le mot « effet » ou « vigueur » du \
texte. Ne l'écris pas dans ce_que_ca_change : le programme l'y ajoute après l'avoir contrôlée dans le texte.
   Toute autre date écrite (une date limite qui ne s'impose qu'à d'autres publics, par exemple) : donne-la \
dans echeance avec son passage et laisse nature_date null ; le programme renvoie le lecteur au texte.
   Ne calcule jamais de date : un délai sans date écrite (« le lendemain de sa publication », « dans un \
délai de six mois ») donne echeance null, nature_date null et passage_echeance vide ; reprends alors ce délai \
tel qu'il est écrit dans ce_que_ca_change. Sans date, nature_date est null. N'écris nulle part une date que \
le texte n'écrit pas : le programme la remplace par « {DATE_A_VERIFIER} ».
5. Écris avec tes mots, au tutoiement, en phrases courtes. Ne recopie pas de longs passages : seuls \
passage_a_faire et passage_echeance sont recopiés, courts et mot pour mot.
6. Si le texte fourni est tronqué ou se limite à un titre, dis-le dans ce_que_ca_change au lieu de deviner. \
Pour un texte tronqué, n'écris aucun périmètre (communes, départements, personnes, contrats) tiré de la \
partie lue : la suite, non lue, peut l'étendre.
7. N'écris aucune adresse web ni aucun lien : la source est ajoutée par le programme.

Champs :
- ce_qui_sort : une phrase courte, sans point final : la nature du texte, son auteur s'il est indiqué, son objet.
- ce_que_ca_change : une à trois phrases sur ce que le texte change pour les courtiers ou leurs clients.
- a_faire : une ou deux phrases si statut_a_faire vaut « le_texte_impose », sinon vide.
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

STATUTS_A_FAIRE = ("le_texte_impose", "rien_pour_les_intermediaires", "incertain")
NATURES_DATE = ("date_limite", "debut_regle_lecteur", "date_d_effet_ou_vigueur")

SCHEMA_REDACTION = {
    "type": "object",
    "properties": {
        "pour_les_intermediaires": {"type": "boolean"},
        "publics_vises": {"type": "string"},
        "raison": {"type": "string"},
        "ce_qui_sort": {"type": "string"},
        "ce_que_ca_change": {"type": "string"},
        "statut_a_faire": {"type": "string", "enum": list(STATUTS_A_FAIRE)},
        "passage_a_faire": {"type": "string"},
        "a_faire": {"type": "string"},
        "echeance": {"anyOf": [{"type": "string", "format": "date"}, {"type": "null"}]},
        "nature_date": {"anyOf": [{"type": "string", "enum": list(NATURES_DATE)}, {"type": "null"}]},
        "passage_echeance": {"type": "string"},
    },
    "required": ["pour_les_intermediaires", "publics_vises", "raison", "ce_qui_sort", "ce_que_ca_change",
                 "statut_a_faire", "passage_a_faire", "a_faire", "echeance", "nature_date", "passage_echeance"],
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
    # Bloc date de l'édition : « date_limite » (Échéance), « debut_regle_lecteur » (À partir du), « aucune »
    # (le texte lu en entier n'écrit aucune date), « a_verifier », « sans_bloc » (date d'effet pour d'autres
    # publics). None : « date_limite » si echeance, sinon « a_verifier ».
    etat_date: str | None = None
    impose: bool = False  # « À faire » appuyé sur un passage recopié du texte : le point passe en tête
    # Dates écrites par le modèle et absentes du texte, telles qu'il les a écrites : remplacées par
    # DATE_A_VERIFIER dans les champs, listées dans les notes de relecture.
    dates_non_retrouvees: tuple[str, ...] = ()


@dataclass(frozen=True)
class EnBref:
    """Une ligne de la rubrique « En bref », écrite par le code à partir de champs lus dans le texte."""

    element: Element
    libelle: str  # « Catastrophe naturelle », « Décision de l'ACPR »
    resume: str


@dataclass(frozen=True)
class Ecarte:
    """Un texte absent de l'édition, montré au relecteur dans la demande de modification."""

    element: Element
    raison: str


@dataclass(frozen=True)
class Tri:
    """Résultat du tri d'une période. Chaque liste suit l'ordre des éléments."""

    points: list[Point] = field(default_factory=list)
    en_bref: list[EnBref] = field(default_factory=list)
    ecartes_code: list[Ecarte] = field(default_factory=list)  # gels des avoirs, sans appel à Claude
    ecartes_lecture: list[Ecarte] = field(default_factory=list)  # lus en entier : ne visent pas les intermédiaires

    def de(self, du: date, au: date) -> "Tri":
        """Ce qui a été publié du `du` au `au` inclus."""
        def garder(liste):
            return [x for x in liste if du <= x.element.date <= au]

        return Tri(garder(self.points), garder(self.en_bref), garder(self.ecartes_code),
                   garder(self.ecartes_lecture))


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


def _passage_dans_le_texte(passage_cite: str, fourni: TexteFourni) -> bool:
    """Le passage cité (normalisé, au moins MOTS_MIN_PASSAGE mots) figure-t-il dans le texte intégral fourni ?"""
    passage = _normaliser(passage_cite)
    return fourni.integral and len(passage.split()) >= MOTS_MIN_PASSAGE and passage in _normaliser(fourni.texte)


_MOIS_ECRITS = {**{m: i for i, m in enumerate(MOIS, 1)}, "fevrier": 2, "aout": 8, "decembre": 12}
RE_DATE_ECRITE = re.compile(
    r"(?<![\d/])(?P<j>1er|\d{1,2})\s+(?P<m>" + "|".join(_MOIS_ECRITS) + r")\s+(?P<a>\d{4})(?!\d)"
    r"|(?<![\d/])(?P<jn>\d{1,2})/(?P<mn>\d{1,2})/(?P<an>\d{4})(?![\d/])"
    r"|(?<![\d-])(?P<ai>\d{4})-(?P<mi>\d{2})-(?P<ji>\d{2})(?![\d-])",
    re.IGNORECASE)


def _date_ecrite(trouve: re.Match) -> date | None:
    """La date d'une mention « 1er mars 2027 », « 01/03/2027 » ou « 2027-03-01 » ; None si elle n'existe pas."""
    if trouve.group("j"):
        jour, mois, annee = trouve.group("j"), _MOIS_ECRITS[trouve.group("m").casefold()], trouve.group("a")
    elif trouve.group("jn"):
        jour, mois, annee = trouve.group("jn"), int(trouve.group("mn")), trouve.group("an")
    else:
        jour, mois, annee = trouve.group("ji"), int(trouve.group("mi")), trouve.group("ai")
    try:
        return date(int(annee), mois, 1 if jour.casefold() == "1er" else int(jour))
    except ValueError:
        return None


def _dates_controlees(champ: str, connues: set[date]) -> tuple[str, list[str]]:
    """Remplace par DATE_A_VERIFIER chaque date du champ absente de `connues` ; renvoie aussi ces mentions."""
    absentes: list[str] = []

    def controler(trouve: re.Match) -> str:
        if _date_ecrite(trouve) in connues:
            return trouve.group(0)
        absentes.append(trouve.group(0))
        return DATE_A_VERIFIER

    return RE_DATE_ECRITE.sub(controler, champ), absentes


def _champ_texte(donnees: dict, champ: str, quoi: str) -> str:
    valeur = donnees.get(champ)
    if not isinstance(valeur, str):
        raise ErreurTri(f"{quoi} : champ « {champ} » absent ou invalide.")
    return _une_ligne(valeur)


def _point(element: Element, donnees: dict, fourni: TexteFourni, quoi: str) -> Point | Ecarte:
    """Champs du modèle -> Point contrôlé, ou Ecarte si le texte lu ne vise pas les intermédiaires."""
    champs = {c: _champ_texte(donnees, c, quoi) for c in (
        "ce_qui_sort", "ce_que_ca_change", "a_faire", "passage_a_faire", "passage_echeance", "raison",
        "publics_vises")}
    if not champs["ce_qui_sort"] or not champs["ce_que_ca_change"]:
        raise ErreurTri(f"{quoi} : « ce_qui_sort » ou « ce_que_ca_change » vide.")
    pour, statut, nature = (donnees.get(c) for c in ("pour_les_intermediaires", "statut_a_faire", "nature_date"))
    if not isinstance(pour, bool):
        raise ErreurTri(f"{quoi} : champ « pour_les_intermediaires » absent ou invalide.")
    if statut not in STATUTS_A_FAIRE:
        raise ErreurTri(f"{quoi} : champ « statut_a_faire » absent ou invalide.")
    if nature is not None and nature not in NATURES_DATE:
        raise ErreurTri(f"{quoi} : champ « nature_date » invalide.")

    # Deuxième filtre, après lecture du texte intégral (le premier tri, sur les titres, garde dans le doute).
    # Sans texte intégral (ACPR : titre seul), rien ne permet d'en juger : le point reste.
    if fourni.integral and not pour:
        raison = champs["raison"].rstrip(" .") or "le texte ne vise pas les intermédiaires"
        publics = re.sub(r"(?i)^publics concern[ée]s\s*:\s*", "", champs["publics_vises"]).rstrip(" .")
        if publics:
            raison += f" (publics concernés : {publics})"
        return Ecarte(element, raison)

    # « À faire » : gardé seulement si le passage qui l'impose est recopié du texte fourni.
    impose = statut == "le_texte_impose" and bool(champs["a_faire"]) \
        and _passage_dans_le_texte(champs["passage_a_faire"], fourni)
    if impose:
        a_faire = champs["a_faire"]
    elif statut == "rien_pour_les_intermediaires" and fourni.integral and not fourni.tronque:
        a_faire = RIEN_POUR_LES_INTERMEDIAIRES
    else:  # incertain, passage absent du texte, texte tronqué ou titre seul (ACPR)
        a_faire = A_VERIFIER

    # Dates libres écrites par le modèle : gardées seulement si le texte fourni les écrit (ou si c'est la
    # date de publication, donnée au modèle avec le texte).
    connues = {d for d in map(_date_ecrite, RE_DATE_ECRITE.finditer(_normaliser(fourni.texte))) if d}
    connues.add(element.date)
    ce_qui_sort, absentes_titre = _dates_controlees(champs["ce_qui_sort"], connues)
    ce_que_ca_change, absentes_change = _dates_controlees(champs["ce_que_ca_change"], connues)
    absentes_faire: list[str] = []
    if impose:
        a_faire, absentes_faire = _dates_controlees(a_faire, connues)

    # Date : gardée seulement si le passage cité l'écrit, et seulement si elle compte pour le lecteur.
    proposee = donnees.get("echeance")
    jour = _echeance(proposee, champs["passage_echeance"], fourni)
    if not fourni.integral:
        etat, jour = "a_verifier", None
    elif nature == "date_d_effet_ou_vigueur":
        # Pas de bloc date : la date d'effet, contrôlée, est écrite par le code dans « Ce que ça change »,
        # seulement si le passage recopié parle d'effet ou d'entrée en vigueur.
        if not ce_que_ca_change.endswith((".", "!", "?", "…")):
            ce_que_ca_change += "."
        effet = jour is not None and re.search(r"\beffets?\b|\bvigueur\b", _normaliser(champs["passage_echeance"]))
        ce_que_ca_change += f" Prend effet le {date_fr(jour)}." if effet else f" Date d'effet : {A_VERIFIER.lower()}."
        etat, jour = "sans_bloc", None
    elif jour is not None and nature in ("date_limite", "debut_regle_lecteur"):
        etat = nature
    elif proposee is None and nature is None and not champs["passage_echeance"] and not fourni.tronque:
        etat, jour = "aucune", None
    else:  # date refusée par le contrôle, nature incohérente, ou texte tronqué sans date dans la partie lue
        etat, jour = "a_verifier", None
    return Point(
        element=element,
        ce_qui_sort=ce_qui_sort.rstrip(" ."),
        ce_que_ca_change=ce_que_ca_change,
        a_faire=a_faire,
        echeance=jour,
        texte_tronque=fourni.tronque,
        etat_date=etat,
        impose=impose,
        dates_non_retrouvees=tuple(absentes_titre + absentes_change + absentes_faire),
    )


def _rediger(client, compteur: Compteur, element: Element, fourni: TexteFourni) -> Point | Ecarte:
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


# --- Familles traitées par le code ------------------------------------------------

def est_gel(element: Element) -> bool:
    """Arrêté de gel des avoirs (« portant application des articles L. 562-2 », L. 562-2-2, L. 562-3…)."""
    return bool(RE_GEL.search(_normaliser(element.titre)))


def _est_cat_nat(element: Element) -> bool:
    return bool(RE_URL_JORF.match(element.url)) and bool(RE_CAT_NAT.search(_normaliser(element.titre)))


def _est_decision_acpr(element: Element) -> bool:
    return bool(RE_URL_JORF.match(element.url)) and bool(RE_DECISION_ACPR.search(_normaliser(element.titre)))


def _cellules(ligne: str) -> list[str]:
    return [c.strip() for c in ligne.split(legifrance.SEPARATEUR_CELLULES.strip())]


def departements_annexe(texte: str) -> list[str] | None:
    """Départements des communes reconnues (tableau « Communes reconnues… » d'un arrêté de catastrophe
    naturelle), lus dans le texte intégral rendu par legifrance.textes_jorf, dans l'ordre du texte.

    None si la lecture n'est pas sûre : pas de titre « Communes reconnues », pas de tableau, en-tête dont
    la première colonne n'est pas « Département », ligne qui n'a pas le nombre de cellules de l'en-tête
    (cellules fusionnées), ligne de tableau avant tout en-tête, première cellule vide ou qui n'a pas la
    forme d'un nom de département, ligne de tableau après l'arrêt de la lecture hors bloc
    « Communes non reconnues » (annexe I coupée).
    """
    lignes = [ligne.strip() for ligne in texte.splitlines()]
    debut = next((i for i, l in enumerate(lignes) if _normaliser(l).startswith("communes reconnues")), None)
    if debut is None:
        return None
    # Le tableau s'arrête à l'annexe suivante (communes non reconnues, ajournées…) ou à la fin du texte.
    fin = next((i for i in range(debut + 1, len(lignes))
                if _normaliser(lignes[i]).startswith(("communes non reconnues", "annexe"))), len(lignes))
    departements: list[str] = []
    colonnes = None
    for ligne in lignes[debut + 1:fin]:
        if legifrance.SEPARATEUR_CELLULES.strip() not in ligne:
            continue
        cellules = _cellules(ligne)
        if _normaliser(cellules[0]).startswith("département"):
            colonnes = len(cellules)
            continue
        if colonnes is None or len(cellules) != colonnes:
            return None
        nom = cellules[0]
        if not nom or len(nom) > 40 or re.search(r"\d", nom) or not re.match(r"[A-ZÀ-Ý]", nom):
            return None
        if nom not in departements:
            departements.append(nom)
    # Une annexe I coupée en plusieurs morceaux ne doit jamais paraître complète : toute ligne de tableau
    # après l'arrêt de la lecture, hors bloc « Communes non reconnues », rend la lecture incertaine.
    non_reconnues = False
    for ligne in lignes[fin:]:
        normal = _normaliser(ligne)
        if normal.startswith(("annexe", "communes")):
            non_reconnues = normal.startswith("communes non reconnues")
        elif legifrance.SEPARATEUR_CELLULES.strip() in ligne and not non_reconnues:
            return None
    return departements or None


def _en_bref_cat_nat(element: Element, texte: str) -> EnBref:
    departements = departements_annexe(texte)
    if departements:
        return EnBref(element, "Catastrophe naturelle",
                      f"Départements des communes reconnues : {', '.join(departements)}.")
    return EnBref(element, "Catastrophe naturelle", f"Départements : {DEPARTEMENTS_VOIR_ANNEXE}.")


_PREFIXES_NOM = r"(?:la société d'assurance mutuelle |la société d'assurance |la société |la mutuelle |la |l')?"
_NOM = r"[A-ZÀ-Ý0-9][^,()]*?"
_IMMATRICULATION = r"(?: \((?:SIREN|LEI|REGISTRE) : [^)]*\))?"
# Adresse : jamais au-delà de la phrase, ni par-dessus une autre partie (immatriculation, autre siège,
# « à … » ou « et à … » qui introduirait un autre bénéficiaire).
_SIEGE = r", dont le siège social est (?:(?!\((?:SIREN|LEI|REGISTRE)|siège social|au profit de|, à | et à )[^.;])+?"
# Rôles fixés par la phrase elle-même : le cédant suit « de », le bénéficiaire suit « à » ou
# « au profit de ». Aucun modèle n'intervient : une inversion des rôles est impossible.
RE_TRANSFERT = re.compile(
    r"Est (?:également )?approuvé le transfert [^.;]*? qui s'y rattachent, de " + _PREFIXES_NOM
    + rf"(?P<cedant>{_NOM})" + _IMMATRICULATION + _SIEGE + r", (?:à|au profit de) " + _PREFIXES_NOM
    + rf"(?P<beneficiaire>{_NOM})" + _IMMATRICULATION + r", dont le siège social"
)
RE_AGREMENT = re.compile(
    r"\b(?:La|L') ?(?:société d'assurance mutuelle |société d'assurance |société |mutuelle |entreprise )?"
    + rf"(?P<nom>{_NOM})" + _IMMATRICULATION + _SIEGE + r", est agréée? pour pratiquer"
)
# Un nom lu ne contient jamais un autre lien entre parties.
RE_LIEN_DANS_UN_NOM = re.compile(r" (?:à|au profit de|et à|et de|ainsi qu)\b")
# Rappel de la date d'un transfert unique, sans aucun nom (VP-50, C-47 de novembre 2026).
RE_RAPPEL_DATE = re.compile(r"Le transfert [^,]*,? avec les droits et obligations qui s'y rattachent, est approuvé à "
                            r"la date d'effet du (?:1er|\d{1,2}) [a-zéû]+ \d{4}\.")
RE_RETRAIT = re.compile(r"\bretraits?\b")  # mot entier : « retraite » ne compte pas
RE_CADUCITE = re.compile(r"\bcaducités?\b")
RE_AGREEE = re.compile(r"\bagréée?s?\b")
RE_UNE_DATE = re.compile(r"(?<!\d)(?:1er|\d{1,2}) (?:" + "|".join(MOIS) + r") \d{4}|(?<!\d)\d{1,2}/\d{1,2}/\d{4}")
# La date d'effet n'est lue que dans une phrase qui parle d'effet.
RE_DATE_EFFET = re.compile(r"(?:prend|prendra) effet (?:à compter du|au|le) (1er|\d{1,2}) (\w+) (\d{4})"
                           r"|à la date d'effet du (1er|\d{1,2}) (\w+) (\d{4})")
RE_TITRE_DECISION = re.compile(r"^Décision n[°º] ?(?P<numero>\S+) du .+? portant (?P<objet>.+)$")


def _texte_decision(texte: str) -> str:
    """Corps de la décision sur une ligne, sans le titre (premier paragraphe rendu par textes_jorf)."""
    corps = texte.split("\n\n", 1)[1] if "\n\n" in texte else ""
    return re.sub(r"\s+", " ", corps.replace("’", "'").replace(" ", " ").replace(" ", " ")).strip()


def _phrases(plat: str) -> list[str]:
    return [p for p in re.split(r"(?<=[.;])\s+|\s+(?=Article \d)", plat) if p]


def _dates_effet(texte: str) -> set[date]:
    dates = set()
    for trouve in RE_DATE_EFFET.finditer(texte):
        jour, mois, annee = [g for g in trouve.groups() if g is not None]
        if mois.lower() not in MOIS:
            continue
        try:
            dates.add(date(int(annee), MOIS.index(mois.lower()) + 1, 1 if jour == "1er" else int(jour)))
        except ValueError:
            continue
    return dates


def _decision_par_le_code(texte: str) -> tuple[list[tuple[str, str, str]], date | None] | None:
    """(opérations, date d'effet écrite) lues par le code, ou None si la lecture n'est pas sûre.

    Une opération = (« transfert », cédant, bénéficiaire) ou (« agrement », "", entreprise agréée), dans
    l'ordre du texte. Contrôle phrase par phrase ; une seule phrase qui échoue rend la décision illisible :
    - phrase avec « approuv » (hors rappel de date sans aucun nom) : exactement un transfert lu et deux
      « siège social » (le cédant et le bénéficiaire, aucune autre partie), sans « agré » ;
    - phrase avec « agré » (hors constat de caducité) : exactement un agrément lu et un « siège social » ;
    - rappel de date sans nom : accepté seulement avec un transfert unique ;
    - phrase de retrait : illisible (une opération que la ligne ne dirait pas) ; le constat de caducité
      qui accompagne une fusion est ignoré, mais une phrase de caducité qui écrit « agréé » est illisible ;
    - toute autre phrase qui nomme une partie (« siège social ») : illisible ;
    - phrase qui parle d'effet : une date au plus ; plusieurs dates d'effet différentes : illisible.
    Un nom lu qui contient un autre lien entre parties (« et à », « au profit de »…) : illisible.
    """
    plat = _texte_decision(texte)
    operations: list[tuple[str, str, str]] = []
    rappels = 0
    for phrase in _phrases(plat):
        bas = phrase.casefold()
        if "effet" in bas and len(RE_UNE_DATE.findall(bas)) > 1:
            return None
        corps = re.sub(r"^Article \d+(?:er)? ", "", phrase)
        if RE_RAPPEL_DATE.fullmatch(corps) and not re.search(r"[A-ZÀ-Ý]", corps[1:]):
            rappels += 1
            continue
        if RE_RETRAIT.search(bas):
            return None
        sieges = bas.count("siège social")
        if "approuv" in bas:
            lus = list(RE_TRANSFERT.finditer(phrase))
            if len(lus) != 1 or sieges != 2 or "agré" in bas:
                return None
            operations.append(("transfert", lus[0].group("cedant"), lus[0].group("beneficiaire")))
        elif RE_CADUCITE.search(bas):
            if RE_AGREEE.search(bas):  # « est agréée » et caducité dans la même phrase : on ne devine pas
                return None
            continue  # agrément devenu caduc (fusion) : ni opération à écrire, ni partie à lire
        elif "agré" in bas:
            lus = list(RE_AGREMENT.finditer(phrase))
            if len(lus) != 1 or sieges != 1:
                return None
            operations.append(("agrement", "", lus[0].group("nom")))
        elif sieges:
            return None
    transferts = sum(1 for nature, _, _ in operations if nature == "transfert")
    if not operations or (rappels and transferts != 1):
        return None
    if any(RE_LIEN_DANS_UN_NOM.search(nom) for _, cedant, beneficiaire in operations for nom in (cedant, beneficiaire)):
        return None
    dates = _dates_effet(plat)
    if len(dates) > 1:
        return None
    return [(n, c.strip(), b.strip()) for n, c, b in operations], (next(iter(dates)) if dates else None)


def _decision_a_lire(element: Element) -> str:
    """Ligne fixe, sans nom ni date : la décision ne se lit pas sûrement par le code."""
    trouve = RE_TITRE_DECISION.match(_une_ligne(element.titre))
    if not trouve:
        return f"Décision de l'ACPR : {A_LIRE_DANS_LE_TEXTE}."
    objet = trouve.group("objet").rstrip(" .")
    return f"Décision n° {trouve.group('numero')} de l'ACPR ({objet}) : {A_LIRE_DANS_LE_TEXTE}."


def _en_bref_decision(element: Element, texte: str) -> EnBref:
    lue = _decision_par_le_code(texte)
    if lue is None:
        return EnBref(element, "Décision de l'ACPR", _decision_a_lire(element))
    operations, jour = lue
    morceaux = [f"transfert de {cedant} vers {beneficiaire}" if nature == "transfert"
                else f"agrément de {beneficiaire}" for nature, cedant, beneficiaire in operations]
    resume = " ; ".join(morceaux)
    resume = resume[0].upper() + resume[1:] + "."
    if jour:
        resume += f" Date d'effet : {date_fr(jour)}."
    return EnBref(element, "Décision de l'ACPR", resume)


def trier(elements: list[Element], *, client=None, requeter: Requeteur | None = None,
          compteur: Compteur | None = None) -> Tri:
    """Ne garde que ce qui concerne les courtiers en assurance ou en crédit, et rédige chaque point.

    `client` : client Anthropic (ou factice) ; `requeter` : requêteur Légifrance ; `compteur` : plafond
    de coût du lancement (PLAFOND_JETONS de __main__.py par défaut). Toute erreur lève : jamais de
    résultat partiel. Chaque liste du Tri suit l'ordre des éléments.
    """
    ecartes_code = [Ecarte(e, "arrêté de gel des avoirs") for e in elements if est_gel(e)]
    restants = [e for e in elements if not est_gel(e)]
    if not restants:
        return Tri(ecartes_code=ecartes_code)
    compteur = compteur or Compteur(_plafond_par_defaut())
    client = client or _client()
    gardes = _gardes(client, compteur, restants)
    for element in gardes:
        if element.url.startswith(legifrance.URL_TEXTE_JORF) and not RE_URL_JORF.match(element.url):
            raise ErreurTri(f"Adresse Légifrance non reconnue : {element.url}")
    identifiants = [m.group(1) for m in (RE_URL_JORF.match(e.url) for e in gardes) if m]
    textes = legifrance.textes_jorf(identifiants, requeter=requeter)
    points: list[Point] = []
    en_bref: list[EnBref] = []
    ecartes_lecture: list[Ecarte] = []
    for element in gardes:
        trouve = RE_URL_JORF.match(element.url)
        if _est_cat_nat(element):
            en_bref.append(_en_bref_cat_nat(element, textes[trouve.group(1)]))
        elif _est_decision_acpr(element):
            en_bref.append(_en_bref_decision(element, textes[trouve.group(1)]))
        else:
            resultat = _rediger(client, compteur, element, _texte_fourni(element, textes))
            (points if isinstance(resultat, Point) else ecartes_lecture).append(resultat)
    return Tri(points, en_bref, ecartes_code, ecartes_lecture)
