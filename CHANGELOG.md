# Journal des versions

Ce qui change pour le courtier, version par version. Après chaque version, réimportez l'équipe dans votre assistant : il ne la met pas à jour de lui-même, sauf si vous l'avez installée par la marketplace dans Claude (en essai, voir 0.0.3-pilote).

## [Non publiée]

- Chaque recrue lit d'abord les règles communes et la mention légale, quelle que soit l'installation.
- « Bonjour » ou « exemple » en début de conversation ouvrent l'accueil, qui propose les essais.
- Les suites se proposent toujours en clair, sans nom de recrue ; la recrue gestion passe la main pour les sinistres, les contrats collectifs, les renouvellements et les activités des clients pros.
- Contrats collectifs : rapprochement réaliste avec les listes des assureurs (matricule ajouté dans votre tableur), le numéro de sécurité sociale n'est jamais recopié ; droit de refus du salarié précisé.
- Qui rappeler : le modèle de fichier clients a deux colonnes de plus (consentement au téléphone, opposition à la prospection) et chaque piste indique le canal permis. Pas d'appel à froid par défaut.
- Réclamations : la conformité et la gestion calculent le délai d'accusé de réception de la même façon (date prudente).
- Si vous demandez à l'équipe de garder vos clients ou vos relances, elle vous le dit franchement : elle n'a pas de mémoire, et vous indique une fois le CRM qui le fait.
- Commissions : un contrat récent n'est plus compté comme un oubli, un contrat absent est « à vérifier » la première fois et « à réclamer » quand le bordereau suivant ne l'a pas rattrapé. Les frais de dossier se comparent à ceux prévus, le virement au bordereau, et un bordereau adressé à un autre cabinet est écarté. Le modèle de portefeuille a deux colonnes facultatives de plus.
- Commissions : vous êtes libre de laisser ou de retirer les noms de vos clients dans les bordereaux et le portefeuille à comparer.
- Textes de fin d'année 2026 relus sur Légifrance le 01/01/2027 :
  - sinistres : une seule franchise pour des catastrophes naturelles rapprochées, avec ses quatre conditions ;
  - conformité : frais annuels d'inscription à l'ORIAS, 35 € au lieu de 25 € ;
  - santé et contrats collectifs : deux nouveaux forfaits à la charge du contrat responsable, dont les dates dépendent de décrets à paraître ;
  - questionnaires des entreprises d'assurance : plus aucune question sur un don d'organes, de cellules ou de gamètes ;
  - prévoyance des cadres : l'accord national de 2017 est lu en entier, avec la définition des cadres et des assimilés.
- Si aucune recrue ne couvre votre demande, l'équipe vous le dit, vous aide quand même et vous indique une fois où proposer la tâche.

## [0.0.4-pilote] - 2026-12-20

- Version d'essai de la mise à jour automatique dans Claude : rien ne change dans le travail des recrues. Si vous avez ajouté la marketplace, cette version arrive sans que vous ayez rien à faire.

## [0.0.3-pilote] - 2026-12-20

- Mise à jour automatique dans Claude, en essai : ajoutez la marketplace `WoptimizerFr/equipe-du-courtier` au lieu d'importer le fichier, et chaque nouvelle version arrive seule. Les autres installations se remplacent toujours à la main.
- Rappel de version : chaque recrue connaît sa version et sa date. Au-delà de 30 jours, elle propose une fois par conversation de vérifier s'il en existe une plus récente.

## [0.0.2-pilote] - 2026-12-13

Première pré-version, pour l'essai avec les cabinets pilotes.

- Dix recrues et l'accueil : conformité, garanties et devis, gestion, sinistres, commissions, activités, collectifs, renouvellement, opportunités, communication.
- Essai sans rien configurer : collez un document du jour, ou tapez « exemple ».
- Règle « passer la main » : vous n'avez jamais à nommer une recrue, la suite vous est proposée en clair.
- Formulaires de signalement : « Une recrue s'est trompée » et « Une idée ».
