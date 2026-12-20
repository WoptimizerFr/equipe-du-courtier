# Contribuer à L'équipe du courtier

Merci de prendre le temps d'améliorer l'équipe. Courtier, développeur, assureur ou grossiste : voici comment aider.

## Signaler une erreur ou proposer une idée

- **Avec un compte GitHub** : ouvrez un ticket, « Une recrue s'est trompée » ou « Une idée ».
- **Sans compte GitHub** : utilisez le formulaire de la page de l'équipe, https://moncourtier.ai/equipe-du-courtier/#signaler.

**Aucune donnée de client, jamais.** Les tickets sont publics. Remplacez les noms, adresses, numéros de contrat et informations de santé par « Client A », « contrat n° X ». Un ticket qui en contient est supprimé.

Chaque lundi, les nouveaux tickets sont triés. Une erreur qui aurait pu partir chez un client est corrigée en priorité, dans la version suivante.

## Proposer une modification

1. Partez de la branche `construction` et créez votre propre branche.
2. Modifiez la fiche de poste (`skills/<recrue>/SKILL.md`) ou une fiche métier (`skills/<recrue>/references/`).
3. Lancez les contrôles : `python -m pytest -q`.
4. Ouvrez une demande de modification (pull request) qui explique le problème réglé et, pour une règle de droit, sa source.

Rien n'entre sans relecture. Les demandes qui touchent au droit sont relues contre le texte officiel.

## Les règles du dépôt

- **Aucune donnée réelle.** Ni client, ni cabinet, ni personne réelle, ni marque d'assureur dans les exemples. La démo n'utilise que des noms inventés et des adresses en `.example`.
- **Toute règle de droit a sa source.** Article, lien officiel (Légifrance, ACPR) et date de vérification, dans le fichier `sources-*.md` de la recrue. Sans source, la recrue écrit « à vérifier ».
- **Rien ne part tout seul.** Une recrue prépare un brouillon ; elle n'envoie, ne publie et ne signe rien.
- **Aucun prix qui ne vienne d'un devis.** Une recrue ne donne jamais de tarif de marché.
- **On ne dit jamais « agent ».** Ce sont des recrues.
- **Le règlement commun s'applique à toutes** : `commun/regles-communes.md`.

## Publier une version (mainteneurs)

1. Ajoutez la section de la version dans `CHANGELOG.md`, en termes de courtier : ce qui change pour lui.
2. Poussez l'étiquette : `git tag v0.1.0 && git push origin v0.1.0`. Une étiquette avec un tiret (`v0.1.0-pilote`) publie une pré-version.
3. GitHub construit les paquets, les attache à la version, puis réécrit la branche `versions` avec l'équipe construite. C'est elle que lit la marketplace Claude : les courtiers qui l'ont ajoutée reçoivent la version sans rien faire. Ne modifiez jamais cette branche à la main, et ne posez une étiquette que sur une version relue : elle part chez eux dans l'heure.
4. Annoncez la version dans la veille du lundi : les courtiers qui ont importé un fichier (Claude sans marketplace, ChatGPT, Le Chat) doivent le remplacer.

Les propositions de modification se font sur la branche `construction`, jamais sur `versions`.
