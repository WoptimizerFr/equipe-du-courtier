<p align="center"><img src="docs/images/banniere.svg" alt="L'équipe du courtier : dix recrues IA illustrées en photo de groupe" width="100%"></p>

<p align="center">
<img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-4767ff">
<img alt="Version 0.1" src="https://img.shields.io/badge/version-0.1-d8ff74">
<img alt="Claude : testé" src="https://img.shields.io/badge/Claude-test%C3%A9-111a2e">
<img alt="ChatGPT et Le Chat : en essai" src="https://img.shields.io/badge/ChatGPT%20%26%20Le%20Chat-en%20essai-b6bdd0">
</p>

# L'équipe du courtier

Dix recrues IA pour les courtiers en assurance français, et une hôtesse d'accueil. Elles préparent le travail du cabinet : conformité, devis, commissions, sinistres, renouvellements, courriers. Vous parlez normalement à votre assistant IA, la bonne recrue prend la main. Elles préparent, vous décidez et vous signez.

Gratuit, open source (licence MIT), sans compte à créer. Pour l'essayer, installez l'équipe et tapez « exemple ».

> **Lancement public le 4 janvier 2027.** Version 0.1, en service chez nos premiers cabinets. Une recrue se trompe ? [Dites-le-nous](#signaler-un-problème).

## Ce que ça change dans une journée

- Vous collez trois devis emprunteur : vous obtenez le comparatif, page par page, et le devoir de conseil à relire.
- Vous collez vos mails du matin : la recrue trie les réclamations et leurs délais, repère la demande de changement de RIB suspecte, prépare les réponses.
- Vous collez un bordereau de commissions et votre portefeuille : elle chiffre ce que l'assureur ne vous a pas payé et prépare la réclamation.
- Vous demandez « est-ce conforme ? » sur un post, une DER ou un mail de démarchage : la réponse cite l'article et sa date de vérification.

Rien ne part tout seul : au mieux un brouillon, que vous relisez et envoyez.

## Les recrues

Vous n'avez jamais à choisir une recrue ni à connaître son nom. Dites ce que vous voulez faire : la bonne recrue répond, et vous propose la suite en clair (« Je te prépare le mail de relance aux assureurs ? »).

| Recrue | Ce que vous lui dites |
|---|---|
| Accueil (`configurer-mon-cabinet`) | « Par quoi on commence ? », « Qu'est-ce que tu sais faire ? » |
| Responsable conformité | « Est-ce conforme ? » : DER, devoir de conseil, réclamation, démarchage, publication, ACPR, LCB-FT, formation, renouvellement ORIAS |
| Expert garanties et devis | « Compare ces devis », « Explique ce contrat à mon client », « Qu'est-ce qui change dans ces nouvelles CG ? » |
| Chargé de gestion | « Trie mes mails du matin », relances, résiliations, Lemoine, impayés, comptes-rendus |
| Chargé des sinistres | « Suis ce sinistre » : pièces, échéancier, rapport d'expert lu face au contrat, contestation |
| Contrôleur des commissions | « Vérifie ce bordereau » : commissions non payées, mauvais taux, payées après résiliation |
| Contrôleur des activités | « Ce client pro est-il assuré pour ce qu'il fait ? » : activités réelles face aux activités déclarées |
| Contrôleur des collectifs | « Contrôle ce contrat collectif » : acte, catégories, dispenses, salariés non affiliés, portabilité |
| Négociateur renouvellement | « Prépare l'échéance de ce client pro » : hausse décomposée, trois scénarios, contre-proposition |
| Analyste opportunités | « Qui je rappelle cette semaine ? » à partir de votre fichier clients |
| Chargé de communication | Posts du mois, newsletter, réponse à un avis Google, fiche LinkedIn du cabinet |

## Le premier jour

Pas de questionnaire. L'accueil propose trois portes d'entrée :

1. **Essayer tout de suite**, sans rien configurer : collez un document du jour, ou tapez « exemple » pour jouer un cas fictif.
2. **Mon agenda de conformité, en 5 minutes** : attestation ORIAS sous les yeux, formation de l'équipe, puis les rappels de l'année dans votre agenda.
3. **La fiche cabinet complète**, une seule fois : catégories ORIAS, assureurs, clientèle, charte. Les recrues s'en servent ensuite à chaque demande.

## Installer

Les paquets prêts à installer seront publiés avec la version 0.1.0, au lancement.

| Assistant | Comment | Où en est-on |
|---|---|---|
| Claude (claude.ai, applications) | Personnaliser → Plugins → ajouter le fichier `plugin/equipe-courtier-<version>.zip`. Toute l'équipe s'installe d'un coup, en une dizaine de secondes. | Testé le 11/12/2026 |
| Claude, recrue par recrue | Personnaliser → Skills → ajouter un fichier de `claude-ai/` | Testé |
| ChatGPT, Le Chat | Créer un projet, y joindre les fichiers de `consignes-a-coller/` des recrues voulues, écrire « Suis les fichiers joints » dans ses instructions | En essai. OpenAI n'accepte pas pour l'instant les plugins composés uniquement d'instructions. |

L'exécution de code doit être activée dans Claude pour lire les PDF et produire les fichiers (agenda `.ics`, tableaux).

## Le règlement intérieur

Toute l'équipe le respecte, même quand vous insistez (texte complet : [`commun/regles-communes.md`](commun/regles-communes.md)).

- **Elles préparent, vous décidez.** Le conseil et la signature restent les vôtres.
- **Rien ne part tout seul.** Aucun mail envoyé, aucun appel, aucune signature.
- **Le droit est sourcé et daté.** Chaque règle citée porte son article et sa date de vérification. Sans source, la recrue écrit « à vérifier ».
- **Vos outils, avec votre accord.** Si votre messagerie, votre agenda ou votre CRM sont branchés à votre assistant, elles y lisent ; elles n'y écrivent qu'après votre « oui ».
- **Vous choisissez ce que vous collez.** Les fichiers de l'équipe ne contiennent aucune donnée de client. Avec une offre grand public, la recrue remplace les noms et les détails de santé par des mentions neutres dans ses réponses. Seule exception : les noms dans vos bordereaux de commissions et le portefeuille à comparer, que vous êtes libre de laisser ou de retirer. Ce que vous collez est traité par l'éditeur de votre assistant, selon votre contrat avec lui.
- **Chacun son métier.** Elles ne proposent que ce que vos catégories ORIAS autorisent, et aucun prix qui ne vienne d'un devis.

## La veille du lundi

Chaque lundi, les publications de l'ACPR et les textes parus sur Légifrance qui touchent le courtage, résumés en quelques lignes avec leurs liens. Chaque édition est rédigée automatiquement, proposée en demande de modification, et relue par un humain avant envoi (`.github/workflows/veille.yml`, `outils/veille/`). La première édition, le lundi 4 janvier 2027, est un test interne. Les inscriptions ouvriront ensuite sur [la page de l'équipe](https://moncourtier.ai/equipe-du-courtier/).

## Gratuit, et pour aller plus loin

L'équipe du courtier est gratuite et le restera. Elle ne connaît pas vos dossiers : vous les lui donnez à chaque demande, et elle n'a aucune mémoire d'une conversation à l'autre.

- **Un CRM qui garde vos clients, vos contrats et vos échéances** : [MonCourtier](https://moncourtier.ai) fait ce même travail directement sur votre portefeuille. C'est le CRM qui soutient le projet.
- **De nouveaux clients** : [Olead](https://olead.fr), la place de marché de demandes d'assurance du même éditeur (Woptimizer).

## Signaler un problème

Une recrue s'est trompée, ou il vous manque une tâche ? Dites-le-nous :

- **avec un compte GitHub** : [ouvrir un ticket](https://github.com/WoptimizerFr/equipe-du-courtier/issues/new/choose) ;
- **sans compte** : le formulaire de [la page de l'équipe](https://moncourtier.ai/equipe-du-courtier/#signaler) ;
- **pour échanger avec d'autres courtiers** : [le forum](https://github.com/WoptimizerFr/equipe-du-courtier/discussions).

Les tickets sont publics : **n'y mettez aucune donnée de client.** Les retours sont triés chaque lundi ; ce qui change est dans le [journal des versions](CHANGELOG.md).

## Pour contribuer

```
skills/<recrue>/SKILL.md        la fiche de poste de chaque recrue
skills/<recrue>/references/     les fiches métier et leurs sources datées
commun/                         règles communes et mention légale, ajoutées à chaque recrue
demo/                           cabinet et clients fictifs, pour essayer et tester
outils/construire.py            fabrique les paquets Claude, ChatGPT et Le Chat
outils/evaluer.py               joue les cas d'évaluation sur les modèles (appels facturés)
outils/veille/                  la veille du lundi
tests/                          contrôles automatiques
```

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python outils/construire.py --version 0.0.1 --sortie dist
```

Trois règles pour toute contribution (détail dans [`CONTRIBUTING.md`](CONTRIBUTING.md)) :

- **Aucune donnée réelle.** Ni client, ni cabinet, ni nom de personne réelle. La démo n'utilise que des noms inventés et des adresses en `.example`.
- **Toute règle de droit a sa source.** Article, lien officiel et date de vérification dans les fiches `references/` de la recrue.
- **On ne dit jamais « agent ».** Ce sont des recrues.

## Licence

MIT, voir [`LICENSE`](LICENSE). L'équipe est un outil d'aide au travail du courtier : elle ne fournit pas de conseil juridique et ne remplace ni un juriste, ni un responsable conformité, ni le texte officiel. Le courtier reste seul responsable de ses conseils et de ses documents ([`commun/mention-legale.md`](commun/mention-legale.md)).
