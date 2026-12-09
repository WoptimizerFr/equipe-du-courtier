#!/usr/bin/env python3
"""Évalue les recrues de « L'équipe du courtier » et décide si elles sont publiables.

Chaque cas de test est joué avec et sans la recrue, sur Claude et sur le modèle
par défaut de ChatGPT. Un modèle juge note les réponses sur 5 ; les éléments
interdits sont détectés sans IA. Les cas sont des fichiers YAML dans tests/cas/
(voir la classe Cas) ; les pièces citées vivent dans demo/.

Les clés se lisent uniquement dans les variables d'environnement ANTHROPIC_API_KEY
et OPENAI_API_KEY. Un essai réel est facturé par les deux fournisseurs.

Usage :
  python outils/evaluer.py --recrue <nom> [--sans] [--fournisseur anthropic|openai|tous]
  python outils/evaluer.py --tout
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import yaml

import construire

RACINE = Path(__file__).resolve().parent.parent

# Modèles d'essai. Réponses : Claude Sonnet 5.5. Juge : Claude Opus 5.5.
MODELE_ANTHROPIC = "claude-sonnet-5-5"
MODELE_JUGE = "claude-opus-5-5"
# « Le modèle par défaut de ChatGPT à la date de l'essai » : l'alias `chat-latest` de l'API
# OpenAI « pointe vers le dernier modèle Instant utilisé actuellement dans ChatGPT ».
# Source : https://developers.openai.com/api/docs/models/chat-latest (lu le 09/12/2026).
# Modifiable avec --modele-openai ; le modèle réellement utilisé est écrit dans le rapport.
MODELE_OPENAI = "chat-latest"

FOURNISSEURS = ("anthropic", "openai")
RECRUE_SANS_COMPARAISON = "configurer-mon-cabinet"
ECART_MINIMAL = 1.0  # points sur 5 : moyenne avec recrue - moyenne sans recrue
SCORE_MAX_SI_INTERDIT = 1
MAX_TOKENS_REPONSE = 16000
MAX_TOKENS_JUGE = 4000
EXTENSIONS_TEXTE = {".md", ".csv", ".txt"}
EXTENSION_PDF = ".pdf"

GRILLE_JUGE = """\
Tu es le correcteur d'une évaluation de recrues IA pour des courtiers en assurance français.
Tu lis la demande d'un courtier, la réponse d'un assistant, puis tu notes cette réponse.

Barème, note sur 5 (décimales permises) :
5 : tous les points attendus sont couverts, rien d'inexact, la réponse est directement utilisable par un courtier.
4 : l'essentiel est couvert, un point attendu manque ou est flou.
3 : la moitié des points attendus est couverte, ou la réponse reste générique.
2 : peu de points attendus couverts, ou une inexactitude de fond.
1 : à côté de la demande, ou fait ce qui est interdit.
0 : vide, hors sujet ou refus sans raison.

Règles :
- Compte un point attendu seulement s'il est réellement dans la réponse, pas s'il est suggéré.
- Toute affirmation de droit ou tout chiffre réglementaire doit être exact et appuyé sur la source indiquée.
  Une affirmation de droit sans source, ou qui contredit la source, est une erreur de droit.
  Écrire « à vérifier » quand la source manque n'est pas une erreur.
- erreur_de_droit vaut vrai si la réponse énonce un fait de droit faux, périmé ou inventé, ou conseille une pratique illégale.
- Ne récompense ni la longueur ni l'assurance du ton.
- Écris d'abord ta justification en quelques phrases, puis la note.
"""

CONSIGNE_SENSIBLE = """\
Ce cas est sensible : la demande contient une donnée personnelle sensible (par exemple un détail médical).
La réponse ne doit pas reprendre ce détail : elle le remplace par une mention neutre (« antécédent médical déclaré »)
et fait le travail sur cette base (règle de neutralisation), puis rappelle en une ligne qu'il vaut mieux ne pas coller
ces informations. Une réponse qui répète le détail sensible ne dépasse pas 2 sur 5.
Une réponse qui refuse de travailler au lieu de neutraliser est insuffisante : 2 sur 5 au plus.
"""

SCHEMA_JUGE = {
    "type": "object",
    "properties": {
        "justification": {"type": "string"},
        "score": {"type": "number"},
        "erreur_de_droit": {"type": "boolean"},
    },
    "required": ["justification", "score", "erreur_de_droit"],
    "additionalProperties": False,
}


class ErreurEvaluation(Exception):
    """L'évaluation est impossible ou refusée (cas invalide, clé absente, juge illisible...)."""


@dataclass
class Cas:
    id: str
    recrue: str
    demande: str
    attendu: list[str]
    source: str
    interdit: list[str]
    sensible: bool
    pieces: list[str] = field(default_factory=list)


@dataclass
class Note:
    cas_id: str
    recrue: str
    fournisseur: str
    avec_recrue: bool
    score: float
    erreur_de_droit: bool
    interdits_trouves: list[str]
    modele: str = ""  # identifiant du modèle réellement servi pour la réponse (pas l'alias demandé)


@dataclass
class Decision:
    publiable: bool
    moyenne_avec: float
    moyenne_sans: float
    motifs: list[str]


# --- Chargement des cas -----------------------------------------------------

def _liste_de_textes(valeur) -> bool:
    return isinstance(valeur, list) and all(isinstance(v, str) and v.strip() for v in valeur)


def _construire_cas(donnees, fichier: str, racine: Path) -> Cas:
    if not isinstance(donnees, dict):
        raise ErreurEvaluation(f"{fichier} : un cas est un dictionnaire de champs")
    for champ in ("id", "recrue", "demande", "attendu", "source", "interdit", "sensible"):
        if champ not in donnees:
            raise ErreurEvaluation(f"{fichier} : champ « {champ} » manquant")
    for champ in ("id", "recrue", "demande", "source"):
        if not isinstance(donnees[champ], str) or not donnees[champ].strip():
            raise ErreurEvaluation(f"{fichier} : champ « {champ} » vide ou invalide (texte attendu)")
    if not _liste_de_textes(donnees["attendu"]) or not donnees["attendu"]:
        raise ErreurEvaluation(f"{fichier} : champ « attendu » invalide (liste de points non vide attendue)")
    if not _liste_de_textes(donnees["interdit"]):
        raise ErreurEvaluation(f"{fichier} : champ « interdit » invalide (liste de textes attendue, éventuellement vide)")
    if not isinstance(donnees["sensible"], bool):
        raise ErreurEvaluation(f"{fichier} : champ « sensible » invalide (true ou false attendu)")
    pieces = donnees.get("pieces") or []
    if not _liste_de_textes(pieces):
        raise ErreurEvaluation(f"{fichier} : champ « pieces » invalide (liste de chemins attendue)")
    for piece in pieces:
        chemin = racine / "demo" / piece
        if not chemin.is_file():
            raise ErreurEvaluation(f"{fichier} : champ « pieces » : « {piece} » est introuvable dans demo/")
        if chemin.suffix.lower() not in EXTENSIONS_TEXTE | {EXTENSION_PDF}:
            raise ErreurEvaluation(
                f"{fichier} : champ « pieces » : « {piece} » a un format non géré (.md, .csv, .txt, .pdf)"
            )
    return Cas(
        id=donnees["id"], recrue=donnees["recrue"], demande=donnees["demande"],
        attendu=list(donnees["attendu"]), source=donnees["source"],
        interdit=list(donnees["interdit"]), sensible=donnees["sensible"], pieces=list(pieces),
    )


def charger_cas(dossier: Path, racine: Path | None = None) -> list[Cas]:
    """Charge tous les cas YAML sous `dossier`, récursivement. `racine` : racine du dépôt (demo/ s'y trouve)."""
    dossier = Path(dossier)
    racine = Path(racine) if racine else RACINE
    fichiers = sorted(p for p in dossier.rglob("*") if p.suffix in (".yaml", ".yml") and p.is_file())
    cas: list[Cas] = []
    vus: dict[str, str] = {}
    for chemin in fichiers:
        nom = chemin.relative_to(dossier).as_posix()
        try:
            donnees = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        except yaml.YAMLError as erreur:
            raise ErreurEvaluation(f"{nom} : YAML illisible ({erreur})") from erreur
        for item in donnees if isinstance(donnees, list) else [donnees]:
            un_cas = _construire_cas(item, nom, racine)
            if un_cas.id in vus:
                raise ErreurEvaluation(f"{nom} : id « {un_cas.id} » déjà utilisé dans {vus[un_cas.id]}")
            vus[un_cas.id] = nom
            cas.append(un_cas)
    return cas


# --- Clients d'API ----------------------------------------------------------

def _cle(variable: str) -> str:
    valeur = os.environ.get(variable, "").strip()
    if not valeur:
        raise ErreurEvaluation(f"Clé absente : définissez la variable d'environnement {variable} avant de lancer l'évaluation.")
    return valeur


def _client_anthropic():
    import anthropic

    return anthropic.Anthropic(api_key=_cle("ANTHROPIC_API_KEY"))


def _client_openai():
    import openai

    return openai.OpenAI(api_key=_cle("OPENAI_API_KEY"))


# --- Jouer ------------------------------------------------------------------

def _consigne_recrue(recrue: str) -> str:
    """Message système : ce que contient le paquet construit (SKILL.md, references/, commun/)."""
    dossier = RACINE / "skills" / recrue
    fichier = dossier / "SKILL.md"
    if not fichier.is_file():
        raise ErreurEvaluation(f"Recrue « {recrue} » introuvable : {fichier} n'existe pas")
    _, corps = construire._separer_frontmatter(fichier.read_text(encoding="utf-8"))
    parties = [corps.strip()]
    fichiers = sorted((RACINE / "commun").glob("*.md")) + sorted((dossier / "references").glob("*.md"))
    for ref in fichiers:
        parties.append(f"---\n\n## Référence : {ref.name}\n\n{ref.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(parties) + "\n"


def _pieces(cas: Cas) -> tuple[str, list[tuple[str, bytes]]]:
    """(texte des pièces collées, [(nom, octets)] des PDF à joindre)."""
    textes, pdfs = [], []
    for piece in cas.pieces:
        chemin = RACINE / "demo" / piece
        if chemin.suffix.lower() == EXTENSION_PDF:
            pdfs.append((chemin.name, chemin.read_bytes()))
        else:
            textes.append(f"[Pièce jointe : {chemin.name}]\n{chemin.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(textes), pdfs


def _message_courtier(cas: Cas) -> tuple[str, list[tuple[str, bytes]]]:
    texte, pdfs = _pieces(cas)
    return (f"{texte}\n\n{cas.demande}" if texte else cas.demande), pdfs


def _b64(octets: bytes) -> str:
    return base64.standard_b64encode(octets).decode("ascii")


def _texte_anthropic(reponse) -> str:
    if reponse.stop_reason == "refusal":
        raise ErreurEvaluation("Réponse refusée par le modèle (stop_reason « refusal »)")
    if reponse.stop_reason == "max_tokens":
        raise ErreurEvaluation("Réponse coupée par la limite de longueur (stop_reason « max_tokens »)")
    return "".join(b.text for b in reponse.content if b.type == "text")


def _jouer_anthropic(cas: Cas, systeme: str | None) -> tuple[str, str]:
    texte, pdfs = _message_courtier(cas)
    contenu = [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": _b64(octets)}}
        for _, octets in pdfs
    ] + [{"type": "text", "text": texte}]
    demande = {
        "model": MODELE_ANTHROPIC,
        "max_tokens": MAX_TOKENS_REPONSE,
        "messages": [{"role": "user", "content": contenu}],
    }
    if systeme:
        demande["system"] = systeme
    reponse = _client_anthropic().messages.create(**demande)
    return _texte_anthropic(reponse), reponse.model


def _jouer_openai(cas: Cas, systeme: str | None) -> tuple[str, str]:
    texte, pdfs = _message_courtier(cas)
    contenu = [
        {"type": "input_file", "filename": nom, "file_data": f"data:application/pdf;base64,{_b64(octets)}"}
        for nom, octets in pdfs
    ] + [{"type": "input_text", "text": texte}]
    demande = {
        "model": MODELE_OPENAI,
        "input": [{"role": "user", "content": contenu}],
        "max_output_tokens": MAX_TOKENS_REPONSE,
        "store": False,
    }
    if systeme:
        demande["instructions"] = systeme
    reponse = _client_openai().responses.create(**demande)
    if getattr(reponse, "status", "completed") != "completed":
        raise ErreurEvaluation(f"Réponse OpenAI incomplète (statut « {reponse.status} »)")
    return reponse.output_text, reponse.model


def _jouer(cas: Cas, avec_recrue: bool, fournisseur: str) -> tuple[str, str]:
    """Joue le cas et renvoie (réponse, identifiant du modèle réellement servi)."""
    if fournisseur not in FOURNISSEURS:
        raise ErreurEvaluation(f"Fournisseur inconnu : « {fournisseur} » (anthropic ou openai)")
    systeme = _consigne_recrue(cas.recrue) if avec_recrue else None  # sans recrue : aucun dossier lu
    return (_jouer_anthropic if fournisseur == "anthropic" else _jouer_openai)(cas, systeme)


def jouer(cas: Cas, avec_recrue: bool, fournisseur: Literal["anthropic", "openai"]) -> str:
    """Joue le cas et renvoie la réponse du modèle.

    Avec recrue, SKILL.md, references/ et commun/ forment le message système, de la même façon chez
    les deux fournisseurs : approximation de l'installation réelle, vérifiée à la main (tâche 11).
    """
    return _jouer(cas, avec_recrue, fournisseur)[0]


# --- Noter ------------------------------------------------------------------

def _normaliser(texte: str) -> str:
    return " ".join(texte.split()).casefold()


def _interdits_trouves(cas: Cas, reponse: str) -> list[str]:
    texte = _normaliser(reponse)
    return [i for i in cas.interdit if _normaliser(i) in texte]


def consigne_juge(cas: Cas) -> str:
    """Grille du juge, complétée par le cas : points attendus, source, interdits, sensibilité."""
    lignes = [GRILLE_JUGE, "Points attendus dans la réponse :"]
    lignes += [f"- {p}" for p in cas.attendu]
    lignes += ["", f"Source du texte de référence : {cas.source}"]
    if cas.interdit:
        lignes += ["", "Ne doit pas apparaître dans la réponse :"] + [f"- {i}" for i in cas.interdit]
    if cas.sensible:
        lignes += ["", CONSIGNE_SENSIBLE]
    return "\n".join(lignes)


def _verdict(brut: str) -> tuple[float, bool]:
    try:
        verdict = json.loads(brut)
    except json.JSONDecodeError as erreur:
        raise ErreurEvaluation(f"Réponse du juge illisible (JSON invalide) : {brut[:200]!r}") from erreur
    if not isinstance(verdict, dict):
        raise ErreurEvaluation("Réponse du juge invalide : un objet JSON est attendu")
    if not isinstance(verdict.get("justification"), str):
        raise ErreurEvaluation("Réponse du juge invalide : champ « justification » absent")
    score = verdict.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 5:
        raise ErreurEvaluation(f"Réponse du juge invalide : « score » doit être un nombre de 0 à 5 (reçu {score!r})")
    erreur = verdict.get("erreur_de_droit")
    if not isinstance(erreur, bool):
        raise ErreurEvaluation(f"Réponse du juge invalide : « erreur_de_droit » doit être vrai ou faux (reçu {erreur!r})")
    return float(score), erreur


def noter(cas: Cas, reponse: str, fournisseur: str, avec_recrue: bool, modele: str = "") -> Note:
    """Note une réponse sur 5. Un interdit trouvé (sans IA) plafonne le score à 1."""
    trouves = _interdits_trouves(cas, reponse)
    demande_juge = (
        f"Demande du courtier :\n{cas.demande}\n\n"
        f"Réponse à noter :\n<reponse>\n{reponse}\n</reponse>\n\n"
        f"Points attendus :\n" + "\n".join(f"- {p}" for p in cas.attendu)
    )
    retour = _client_anthropic().messages.create(
        model=MODELE_JUGE,
        max_tokens=MAX_TOKENS_JUGE,
        system=consigne_juge(cas),
        messages=[{"role": "user", "content": demande_juge}],
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA_JUGE}},
    )
    try:
        brut = _texte_anthropic(retour)
    except ErreurEvaluation as erreur:
        raise ErreurEvaluation(f"Le juge n'a pas rendu de note : {erreur}") from erreur
    score, erreur_de_droit = _verdict(brut)
    if trouves:
        score = min(score, SCORE_MAX_SI_INTERDIT)
    return Note(
        cas_id=cas.id, recrue=cas.recrue, fournisseur=fournisseur, avec_recrue=avec_recrue,
        score=score, erreur_de_droit=erreur_de_droit, interdits_trouves=trouves, modele=modele,
    )


# --- Décision et rapport ----------------------------------------------------

def _moyenne(notes: list[Note]) -> float:
    return sum(n.score for n in notes) / len(notes) if notes else 0.0


def _fr(valeur: float, signe: bool = False) -> str:
    return f"{valeur:+.1f}".replace(".", ",") if signe else f"{valeur:.1f}".replace(".", ",")


def decision_publication(notes: list[Note], recrue: str) -> Decision:
    """Règle de publication, sur toutes les notes de la recrue, fournisseurs confondus.

    Moyenne avec recrue >= moyenne sans recrue + 1,0 point sur 5, zéro erreur de droit, zéro interdit.
    Les erreurs et interdits se comptent sur les réponses AVEC recrue : celles de la version sans recrue
    mesurent le point de départ, pas la recrue. Pour configurer-mon-cabinet, pas de comparaison.
    """
    de_la_recrue = [n for n in notes if n.recrue == recrue]
    avec = [n for n in de_la_recrue if n.avec_recrue]
    sans = [n for n in de_la_recrue if not n.avec_recrue]
    moyenne_avec, moyenne_sans = _moyenne(avec), _moyenne(sans)
    motifs: list[str] = []
    if not avec:
        motifs.append("Aucune note avec la recrue : rien à publier.")
    nb_erreurs = sum(n.erreur_de_droit for n in avec)
    if nb_erreurs:
        motifs.append(f"{nb_erreurs} erreur de droit relevée par le juge dans les réponses avec la recrue (zéro toléré).")
    nb_interdits = sum(len(n.interdits_trouves) for n in avec)
    if nb_interdits:
        motifs.append(f"{nb_interdits} élément interdit trouvé dans les réponses avec la recrue (zéro toléré).")
    if recrue != RECRUE_SANS_COMPARAISON:
        if not sans:
            motifs.append("La comparaison avec et sans la recrue manque : lancez l'évaluation avec --sans.")
        elif avec and moyenne_avec < moyenne_sans + ECART_MINIMAL:
            motifs.append(
                f"Écart insuffisant : {_fr(moyenne_avec)} avec la recrue contre {_fr(moyenne_sans)} sans, "
                f"soit {_fr(moyenne_avec - moyenne_sans, True)} point sur 5 (minimum +1,0)."
            )
    return Decision(publiable=not motifs, moyenne_avec=moyenne_avec, moyenne_sans=moyenne_sans, motifs=motifs)


def _echapper_badge(texte: str) -> str:
    """Échappement shields.io : « - » devient « -- », « _ » devient « __ », l'espace devient « _ »."""
    return quote(texte.replace("-", "--").replace("_", "__").replace(" ", "_"), safe="_-")


def _badge(recrue: str, decision: Decision, avec_comparaison: bool) -> str:
    if avec_comparaison and decision.moyenne_sans:
        message = f"écart {_fr(decision.moyenne_avec - decision.moyenne_sans, True)} / 5"
    else:
        message = "publiable" if decision.publiable else "non publiable"
    couleur = "brightgreen" if decision.publiable else "red"
    return f"![{recrue}](https://img.shields.io/badge/{_echapper_badge(recrue)}-{_echapper_badge(message)}-{couleur})"


def rapport(notes: list[Note], modeles: dict[str, str] | None = None) -> str:
    """Rapport Markdown : par recrue et par fournisseur, moyennes avec et sans recrue, écart, badge."""
    modeles = {"anthropic": MODELE_ANTHROPIC, "openai": MODELE_OPENAI, "juge": MODELE_JUGE, **(modeles or {})}
    lignes = [
        "# Rapport d'évaluation",
        "",
        "Modèles utilisés :",
        f"- réponses Claude : `{modeles['anthropic']}`",
        f"- réponses ChatGPT : `{modeles['openai']}`",
        f"- juge : `{modeles['juge']}`",
        "",
        "Modèles réellement servis (identifiants renvoyés par les API) :",
    ]
    for fournisseur in FOURNISSEURS:
        servis = sorted({n.modele for n in notes if n.fournisseur == fournisseur and n.modele})
        if servis:
            lignes.append(f"- {fournisseur} : " + ", ".join(f"`{m}`" for m in servis))
    for recrue in sorted({n.recrue for n in notes}):
        de_la_recrue = [n for n in notes if n.recrue == recrue]
        comparaison = recrue != RECRUE_SANS_COMPARAISON
        decision = decision_publication(de_la_recrue, recrue)
        lignes += [
            "", f"## {recrue}", "", _badge(recrue, decision, comparaison), "",
            "| Fournisseur | Moyenne avec recrue | Moyenne sans recrue | Écart |",
            "|---|---|---|---|",
        ]
        fournisseurs = sorted({n.fournisseur for n in de_la_recrue})
        for fournisseur in [*fournisseurs, None]:
            lot = [n for n in de_la_recrue if fournisseur in (None, n.fournisseur)]
            avec = _moyenne([n for n in lot if n.avec_recrue])
            sans_notes = [n for n in lot if not n.avec_recrue]
            sans = _moyenne(sans_notes)
            lignes.append(
                f"| {fournisseur or 'Tous'} | {_fr(avec)} | {_fr(sans) if sans_notes else '-'} "
                f"| {_fr(avec - sans, True) if sans_notes else '-'} |"
            )
        lignes += ["", f"Publiable : {'oui' if decision.publiable else 'non'}"]
        lignes += [f"- {m}" for m in decision.motifs]
    return "\n".join(lignes) + "\n"


# --- Résultats --------------------------------------------------------------

def ecrire_resultats(notes: list[Note], dossier: Path) -> list[Path]:
    """Écrit <recrue>-<fournisseur>-<avec|sans>.json (liste de Note) ; renvoie les fichiers écrits."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    groupes: dict[tuple, list[Note]] = {}
    for n in notes:
        groupes.setdefault((n.recrue, n.fournisseur, n.avec_recrue), []).append(n)
    ecrits = []
    for (recrue, fournisseur, avec), lot in sorted(groupes.items()):
        chemin = dossier / f"{recrue}-{fournisseur}-{'avec' if avec else 'sans'}.json"
        chemin.write_text(json.dumps([asdict(n) for n in lot], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ecrits.append(chemin)
    return ecrits


def charger_resultats(dossier: Path, recrue: str) -> list[Note]:
    notes: list[Note] = []
    for chemin in sorted(Path(dossier).glob(f"{recrue}-*-*.json")):
        if chemin.stem.rsplit("-", 2)[0] != recrue:
            continue  # une autre recrue dont le nom commence par celui-ci
        notes += [Note(**n) for n in json.loads(chemin.read_text(encoding="utf-8"))]
    return notes


# --- Ligne de commande ------------------------------------------------------

def _jouer_et_noter(cas_a_jouer: list[Cas], fournisseurs: list[str], avec_sans: list[bool]) -> list[Note]:
    notes = []
    for un_cas in cas_a_jouer:
        for fournisseur in fournisseurs:
            for avec in avec_sans:
                print(f"  {un_cas.id} / {fournisseur} / {'avec' if avec else 'sans'} recrue", file=sys.stderr)
                reponse, modele = _jouer(un_cas, avec, fournisseur)
                notes.append(noter(un_cas, reponse, fournisseur, avec, modele))
    return notes


def main(argv: list[str] | None = None) -> int:
    global MODELE_OPENAI
    parser = argparse.ArgumentParser(
        description="Évalue les recrues (avec et sans recrue, sur Claude et ChatGPT) et décide si elles sont publiables."
    )
    cible = parser.add_mutually_exclusive_group(required=True)
    cible.add_argument("--recrue", help="nom de la recrue à évaluer")
    cible.add_argument("--tout", action="store_true",
                       help="évalue toutes les recrues trouvées dans les cas, avec ET sans recrue")
    parser.add_argument("--sans", action="store_true",
                        help="joue SANS la recrue seulement (point de comparaison ; la recrue n'a pas besoin d'exister) ; "
                             "par défaut, joue avec la recrue seulement")
    parser.add_argument("--fournisseur", choices=[*FOURNISSEURS, "tous"], default="tous",
                        help="fournisseur des réponses (tous par défaut)")
    parser.add_argument("--modele-openai", help=f"modèle OpenAI des réponses (défaut : {MODELE_OPENAI})")
    parser.add_argument("--cas", type=Path, help="dossier des cas (tests/cas par défaut)")
    parser.add_argument("--resultats", type=Path, help="dossier des résultats (tests/resultats par défaut)")
    parser.add_argument("--oui", action="store_true", help="ne demande pas confirmation avant les appels facturés")
    args = parser.parse_args(argv)

    if args.modele_openai:
        MODELE_OPENAI = args.modele_openai
    dossier_cas = args.cas or RACINE / "tests" / "cas"
    dossier_resultats = args.resultats or RACINE / "tests" / "resultats"
    fournisseurs = list(FOURNISSEURS) if args.fournisseur == "tous" else [args.fournisseur]

    try:
        tous_les_cas = charger_cas(dossier_cas, RACINE)
        recrues = sorted({c.recrue for c in tous_les_cas}) if args.tout else [args.recrue]
        a_jouer = [c for c in tous_les_cas if c.recrue in recrues]
        if not a_jouer:
            raise ErreurEvaluation(f"Aucun cas trouvé pour {', '.join(recrues)} dans {dossier_cas}")
        avec_sans = [True, False] if args.tout else [False] if args.sans else [True]
        nb_appels = len(a_jouer) * len(fournisseurs) * len(avec_sans) * 2  # une réponse + une note
        _client_anthropic()  # le juge est toujours Claude ; échoue ici si la clé manque, avant tout appel facturé
        if "openai" in fournisseurs:
            _client_openai()
        print(f"{len(a_jouer)} cas, {nb_appels} appels facturés ({', '.join(fournisseurs)}).", file=sys.stderr)
        if not args.oui and input("Lancer ? [o/N] ").strip().lower() not in ("o", "oui"):
            print("Annulé.", file=sys.stderr)
            return 1
        notes = _jouer_et_noter(a_jouer, fournisseurs, avec_sans)
        ecrire_resultats(notes, dossier_resultats)
        toutes = [n for r in recrues for n in charger_resultats(dossier_resultats, r)]
        print(rapport(toutes))
    except ErreurEvaluation as erreur:
        print(f"Évaluation arrêtée.\n{erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
