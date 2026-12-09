"""Décisions de l'ACPR publiées au Journal officiel (transfert de portefeuille, agrément) lues par le code.

Aucun modèle. Lecture par liste blanche : la décision est découpée en articles (« Article N »), et chaque
phrase de chaque article doit correspondre, d'un bout à l'autre, à un gabarit connu :
- un transfert : un seul cédant et un seul bénéficiaire, chacun suivi de son siège ;
- un agrément : une seule entreprise, suivie de son siège ;
- le constat de caducité de l'agrément d'un cédant de la décision, non repris dans la ligne ;
- le rappel de la date d'effet d'un transfert unique, sans aucun nom ;
- une phrase d'effet (« La présente décision prend effet… », « Le transfert prendra effet… ») ;
- la phrase de publication au Journal officiel (avec ou sans le délai d'observation des créanciers).
Les segments libres (objet du transfert, immatriculation, adresse, branches, moment de l'effet) ne
contiennent aucune marque d'une autre partie ni d'une autre opération (siège, SIREN, « à la », « et à »,
« au profit », « ainsi qu », « société », « mutuelle », « agréé », « transfert »…). Un nom lu ne contient
aucun lien entre parties (« à », « et », « la société »…).

Une seule phrase hors gabarit, un texte avant le premier article, une partie de trop : la décision n'est pas
lue, et la ligne renvoie au texte sans nom ni date. Mieux vaut une ligne qui renvoie au texte qu'une ligne
qui en oublie la moitié.

Date d'effet : écrite seulement si chaque phrase d'effet est de la forme simple « … prend effet le
<date> », qu'elles donnent toutes la même date et que le sujet d'une d'elles couvre toute la ligne (la
décision ; ou, pour une opération unique, « l'opération » ou « le transfert » qui la désigne). Une phrase d'effet qui dit autre chose (condition, portée,
plusieurs dates, immatriculation au registre du commerce) donne « Date d'effet : à vérifier dans le
texte. » ; une phrase d'effet sans date, « Date d'effet : à lire dans le texte. ».
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from .modele import MOIS, date_fr

LIBELLE = "Décision de l'ACPR"
A_LIRE_DANS_LE_TEXTE = "opérations à lire dans le texte"
EFFET_A_VERIFIER = "à vérifier dans le texte"  # phrase d'effet à condition, à portée ou à plusieurs dates
EFFET_A_LIRE = "à lire dans le texte"  # phrase d'effet sans date

_DATE = r"(?:1er|\d{1,2}) (?:" + "|".join(MOIS) + r") \d{4}"
RE_DATE = re.compile(r"(?<!\d)(?P<j>1er|\d{1,2}) (?P<m>" + "|".join(MOIS) + r") (?P<a>\d{4})(?!\d)")

# Points admis à l'intérieur d'un segment libre ; tout autre point finit la phrase. Abréviations d'adresse,
# renvoi à un article (« R. 321-1 »), numéro de liste (« - 1. Accidents », « : 1. Accidents (…). 2. Maladie »).
_POINT_ADMIS = (r"\b(?:bd|av|ul|St|Ste|bât|imm)\."
                r"|\b[LRDA]\.(?= ?\d)"
                r"|(?<=[:;-] )\d{1,2}\.(?= )|(?<=\. )\d{1,2}\.(?= )"
                r"|\)\.(?= \d{1,2}\. )")
# Marques d'une autre partie (décision du contrôleur, 09/12/2026) et d'une autre opération.
_PARTIE = (r"(?i:\bsièges?\b|\bsiren\b|\blei\b|\bregistres?\b|\bau profit\b|\bainsi qu|\bsociétés?\b"
           r"|\bmutuelles?\b|\bcaisses?\b|\binstitutions?\b|\bentreprises?\b|\bdénommée\b|\bunions?\b"
           r"|\bsuccursales?\b|\bpuis\b)|\bet à\b")
_OPERATION = r"(?i:\bagré|\bapprouv|\btransf[eé]r|\bretir|\bretraits?\b|\bcaducit|\beffets?\b|\bvigueur\b)"


def _libre(interdits: str, ponctuation: str = ".;") -> str:
    """Un caractère d'un segment libre : jamais le début d'une marque interdite, jamais une fin de phrase."""
    return rf"(?:(?!{interdits})(?:{_POINT_ADMIS}|[^{ponctuation}]))"


# Une date ou un moment dans une adresse, une liste de branches ou l'objet d'un transfert : une date d'effet
# cachée (« agréée pour pratiquer … à compter du 1er janvier 2024 : … », 2023-C-43).
_MOMENT_CACHE = rf"{_DATE}|\d{{1,2}}/\d{{1,2}}/\d{{4}}|(?i:\bà compter\b|\bà partir\b|\bdès\b)"
_INTERDITS = rf"{_PARTIE}|\bà la\b|{_OPERATION}|{_MOMENT_CACHE}"
# Une adresse ne contient ni « , à … » (une autre partie sans article : « , à Beta, à la société Gamma »), ni
# « pour pratiquer » (début des branches d'une caducité), ni renvoi à un article.
_ADRESSE = (r"(?:situé )?à la même adresse"
            + "|" + _libre(rf"{_INTERDITS}|, à |\bpour pratiquer\b|(?i:\barticles?\b)") + "+")
_BRANCHES = _libre(_INTERDITS, ".") + "+"
_OBJET = _libre(_INTERDITS) + "+?"
_OBJET_SANS_NOM = r"(?:(?!" + _INTERDITS + r")[^A-ZÀ-Ý.;,])+?"
_MOMENT = _libre(rf"{_PARTIE}|{_OPERATION}") + "+?"  # « à la date de… » est permis ici

_NOM = r"[A-ZÀ-Ý0-9][^,();.]*?"
_IMMATRICULATION = r"(?: \((?:SIREN|LEI|REGISTRE) : [A-Za-z0-9 .\-/]+\))?"
_SIEGE = r"dont le siège (?:social )?est "
_ARTICLE_PARTIE = (r"(?:la société d'assurance mutuelle |la société d'assurance |la société |la mutuelle |la |l')?"
                   r"(?:dénommée )?")
_FIN = r"(?=\s|$)"

RE_TRANSFERT = re.compile(
    rf"Est (?:également )?approuvé le transfert {_OBJET},? avec les droits et obligations qui s'y rattachent, de "
    rf"{_ARTICLE_PARTIE}(?P<cedant>{_NOM}){_IMMATRICULATION}, {_SIEGE}(?:{_ADRESSE}), (?:à|au profit de) "
    rf"{_ARTICLE_PARTIE}(?P<beneficiaire>{_NOM}){_IMMATRICULATION}, {_SIEGE}(?:{_ADRESSE})\.{_FIN}")
RE_AGREMENT = re.compile(
    r"(?:La |L')(?:société d'assurance mutuelle |société d'assurance |société |mutuelle |entreprise )?(?:dénommée )?"
    rf"(?P<nom>{_NOM}){_IMMATRICULATION}, {_SIEGE}(?:{_ADRESSE}), est agréée? pour pratiquer "
    rf"{_BRANCHES} ?[.;]{_FIN}")
RE_CADUCITE = re.compile(
    r"Est constatée la caducité (?:totale )?(?:de l'agrément accordé|des agréments accordés"
    r"|de l'ensemble des agréments(?: accordés)?) (?:à|de) "
    rf"{_ARTICLE_PARTIE}(?P<nom>{_NOM}){_IMMATRICULATION}(?:,? {_SIEGE}(?:{_ADRESSE}))?"
    rf"(?:,? pour pratiquer {_BRANCHES})? ?[.;]{_FIN}")
RE_RAPPEL = re.compile(
    rf"Le transfert {_OBJET_SANS_NOM},? avec les droits et obligations qui s'y rattachent,? est approuvé à la "
    rf"date d'effet du (?P<date>{_DATE})\.{_FIN}")
_RCS = (r"à compter de l'immatriculation de la société au [Rr]egistre du commerce et des sociétés"
        r"(?: auprès du greffe du tribunal (?:de commerce|des activités économiques) de [A-ZÀ-Ý][\w' -]*?)?"
        r"(?: dont l'avis sera inséré au Bulletin officiel des annonces civiles et commerciales?)?"
        r"(?: en application de l'article R\. ?\d+(?:-\d+)* du code de commerce)?")
_PUBLIEE = r"[Ll]a présente décision sera publiée au Journal officiel de la République française"
# Le sujet dit ce que la date concerne : la décision entière, l'opération, le transfert ou la caducité.
_SUJET_EFFET = (r"(?:(?P<decision>[Ll]a présente décision|[Ll]a décision|[Cc]ette décision|" + _PUBLIEE + " et)"
                r"|(?P<operation>[Ll]'opération)|(?P<transfert>[Ll]e transfert(?: de portefeuille)?)"
                r"|(?P<caducite>[Ll]a caducité))")
_VERBE_EFFET = r"(?:prend|prendra) effet|(?:entre|entrera) en vigueur"
RE_EFFET = re.compile(
    rf"(?P<avant>{_MOMENT}, )?{_SUJET_EFFET} (?:{_VERBE_EFFET}) (?P<moment>{_RCS}|{_MOMENT})\.{_FIN}")
SUJETS = ("decision", "operation", "transfert", "caducite")
RE_PUBLICATION = re.compile(
    r"(?:En l'absence d'observations des créanciers dans le délai prévu au (?:premier|deuxième|troisième) alinéa "
    r"de l'article (?:(?:[LR]\. ?)?\d+(?:-\d+)* du [Cc]ode (?:des assurances|de la mutualité|de la sécurité sociale)"
    rf"|\d+(?:-[IVX]+)? de l'ordonnance n° \d{{4}}-\d+ du {_DATE}), )?{_PUBLIEE}\.{_FIN}")
# Le moment d'effet d'une phrase simple : une date, rien d'autre.
RE_MOMENT_SIMPLE = re.compile(rf"(?:à compter du|à partir du|à la date du|au|le) {_DATE}")
# Mots d'une condition ou d'un événement à venir (décision du contrôleur, 09/12/2026).
RE_CONDITION = re.compile(r"sous réserve|condition|subordonn|\bsauf\b|à défaut|à compter de l'immatriculation",
                          re.IGNORECASE)
# Un nom lu ne contient jamais un lien vers une autre partie (mots en minuscules de la phrase).
RE_LIEN_DANS_UN_NOM = re.compile(r" (?:à|au|aux|et|ou|ainsi|dont|par|pour|avec) |\b(?:la|le|les|l'|une?|des|du|de) ?"
                                 r"(?:société|mutuelle|caisse|institution|entreprise)s?\b")
RE_ARTICLE = re.compile(r"(?:^| )Article \d+(?:er)?(?= |$) ?")
RE_TITRE_DECISION = re.compile(r"^Décision n[°º] ?(?P<numero>\S+) du .+? portant (?P<objet>.+)$")

GABARITS = (("transfert", RE_TRANSFERT), ("agrement", RE_AGREMENT), ("caducite", RE_CADUCITE),
            ("rappel", RE_RAPPEL), ("effet", RE_EFFET), ("publication", RE_PUBLICATION))


@dataclass(frozen=True)
class Decision:
    """Ce que le code a lu sûrement dans une décision."""

    operations: tuple[tuple[str, str, str], ...]  # (« transfert », cédant, bénéficiaire) ou (« agrement », "", nom)
    date_effet: date | None = None
    effet: str | None = None  # EFFET_A_VERIFIER ou EFFET_A_LIRE quand la date ne s'écrit pas


def _aplatir(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'").replace(" ", " ").replace(" ", " ")).strip()


def articles(texte: str) -> list[str] | None:
    """Les articles de la décision rendue par legifrance.textes_jorf (titre, ligne vide, articles), chacun
    sur une ligne et sans son numéro ; None si du texte précède le premier article ou si un article est vide."""
    corps = _aplatir(texte.split("\n\n", 1)[1]) if "\n\n" in texte else ""
    morceaux = RE_ARTICLE.split(corps)
    if len(morceaux) < 2 or morceaux[0].strip() or not all(m.strip() for m in morceaux[1:]):
        return None
    return [m.strip() for m in morceaux[1:]]


def phrases(article: str) -> list[tuple[str, re.Match]] | None:
    """Découpe un article en phrases qui suivent chacune un gabarit, d'un bout à l'autre ; None sinon."""
    lues = []
    position = 0
    while position < len(article):
        for nature, gabarit in GABARITS:
            trouve = gabarit.match(article, position)
            if trouve:
                break
        else:
            return None
        lues.append((nature, trouve))
        position = trouve.end()
        while position < len(article) and article[position] == " ":
            position += 1
    return lues


def _jour(trouve: re.Match) -> date | None:
    try:
        return date(int(trouve.group("a")), MOIS.index(trouve.group("m")) + 1,
                    1 if trouve.group("j") == "1er" else int(trouve.group("j")))
    except ValueError:
        return None


def lire(texte: str) -> Decision | None:
    """Les opérations et la date d'effet de la décision, ou None si une seule phrase n'est pas sûrement lue."""
    lus = articles(texte)
    if lus is None:
        return None
    operations: list[tuple[str, str, str]] = []
    rappels = 0
    simples: list[tuple[str, date]] = []  # (sujet de la phrase, date) des phrases d'effet qui ne disent qu'une date
    autres: list[str] = []  # phrases d'effet qui ne se réduisent pas à une date
    caducs: list[str] = []  # entreprises dont l'agrément devient caduc : non écrites, mais contrôlées
    for article in lus:
        decoupe = phrases(article)
        if decoupe is None:
            return None
        for nature, trouve in decoupe:
            if nature == "transfert":
                operations.append(("transfert", trouve.group("cedant").strip(), trouve.group("beneficiaire").strip()))
            elif nature == "agrement":
                operations.append(("agrement", "", trouve.group("nom").strip()))
            elif nature == "rappel":
                rappels += 1
                jour = _jour(RE_DATE.search(trouve.group("date")))
                if jour is None:
                    return None
                simples.append(("transfert", jour))
            elif nature == "effet":
                jour = _jour(RE_DATE.search(trouve.group("moment"))) if RE_MOMENT_SIMPLE.fullmatch(
                    trouve.group("moment")) and not trouve.group("avant") else None
                if jour is not None:
                    simples.append((next(sujet for sujet in SUJETS if trouve.group(sujet)), jour))
                else:
                    autres.append(trouve.group(0))
            elif nature == "caducite":
                caducs.append(trouve.group("nom").strip())
    transferts = sum(1 for nature, _, _ in operations if nature == "transfert")
    if not operations or (rappels and transferts != 1):
        return None
    noms = [nom for _, cedant, beneficiaire in operations for nom in (cedant, beneficiaire) if nom] + caducs
    if any(RE_LIEN_DANS_UN_NOM.search(nom) for nom in noms):
        return None
    # Une caducité n'est admise que pour un cédant de la décision (suite d'un transfert total).
    cedants = {cedant.casefold() for nature, cedant, _ in operations if nature == "transfert"}
    if any(nom.casefold() not in cedants for nom in caducs):
        return None
    if len({jour for _, jour in simples}) > 1:
        return None
    if autres:
        a_verifier = any(RE_CONDITION.search(phrase) or RE_DATE.search(phrase) for phrase in autres)
        return Decision(tuple(operations), effet=EFFET_A_VERIFIER if a_verifier or simples else EFFET_A_LIRE)
    # La date vaut pour toute la ligne : avec plusieurs opérations, seule une phrase sur la décision la donne ;
    # avec une seule, « L'opération » la désigne, « Le transfert » aussi si c'en est un. Jamais « La caducité ».
    seule = operations[0][0] if len(operations) == 1 else None
    designent = {"decision"} | ({"operation"} if seule else set()) | ({"transfert"} if seule == "transfert" else set())
    retenues = {jour for sujet, jour in simples if sujet in designent}
    if retenues:
        return Decision(tuple(operations), date_effet=next(iter(retenues)))
    return Decision(tuple(operations), effet=EFFET_A_VERIFIER if simples else None)


def ligne_a_lire(titre: str) -> str:
    """Ligne fixe, sans nom ni date : la décision ne se lit pas sûrement par le code."""
    trouve = RE_TITRE_DECISION.match(_aplatir(titre))
    if not trouve:
        return f"Décision de l'ACPR : {A_LIRE_DANS_LE_TEXTE}."
    objet = trouve.group("objet").rstrip(" .")
    return f"Décision n° {trouve.group('numero')} de l'ACPR ({objet}) : {A_LIRE_DANS_LE_TEXTE}."


def resume(titre: str, texte: str) -> str:
    """La ligne « En bref » d'une décision : opérations lues et date d'effet, ou ligne fixe."""
    lue = lire(texte)
    if lue is None:
        return ligne_a_lire(titre)
    morceaux = [f"transfert de {cedant} vers {beneficiaire}" if nature == "transfert"
                else f"agrément de {beneficiaire}" for nature, cedant, beneficiaire in lue.operations]
    ligne = " ; ".join(morceaux)
    ligne = ligne[0].upper() + ligne[1:] + "."
    if lue.date_effet:
        ligne += f" Date d'effet : {date_fr(lue.date_effet)}."
    elif lue.effet:
        ligne += f" Date d'effet : {lue.effet}."
    return ligne
