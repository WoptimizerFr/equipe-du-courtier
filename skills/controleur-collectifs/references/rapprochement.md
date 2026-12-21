# Rapprocher les salariés et les affiliés

Fiche de méthode. Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Les règles de droit qu'elle applique sont dans `dispenses.md`, `depart-et-portabilite.md` et `redressement.md`, avec leur texte et leur date de vérification.

Les montants de cette fiche sont écrits `<montant>` : ils se calculent toujours avec l'outil d'exécution de code, sur les fichiers du courtier.

## 1. Les pièces

- **La liste des salariés** (export de paie) à une date donnée, présents et sortis dans l'année. Modèle : `assets/modele-liste-salaries.csv`, soit `matricule;initiales;categorie;type_contrat;date_entree;date_fin_prevue;date_sortie;motif_sortie;temps_travail`. Colonnes différentes : rapproche-les et dis ce qui manque (sans date de sortie, pas de contrôle des départs ; sans motif de sortie, pas de contrôle de la portabilité ; sans catégorie, pas de contrôle prévoyance par catégorie).
- **La liste des affiliés** de chaque contrat (santé, prévoyance), à la même date : matricule ou nom, date d'affiliation, date de radiation, statut, fin de portabilité.
- **Le registre des dispenses** : pour chaque salarié dispensé, la date de la demande, le cas invoqué, la mention d'information, le justificatif, sa fin de validité.
- **L'acte** (DUE ou accord) : catégories et cas de dispense prévus.

Dis toujours ce que tu as lu : nombre de salariés présents et sortis, nombre d'affiliés par contrat, nombre de dispenses. Si les deux listes ne sont pas à la même date, dis-le avant de conclure.

## 2. La méthode

1. **Clé** : le matricule de paie, écrit de la même façon dans les deux listes (majuscules, sans espaces). Les listes d'assureurs portent rarement ce matricule : le plus souvent un numéro d'adhérent, le nom et la date de naissance, ou le numéro de sécurité sociale. Avant de coller, le courtier (ou l'employeur) ajoute le matricule à la liste de l'assureur dans son propre tableur, par une recherche sur le numéro de sécurité sociale ou sur le nom et la date de naissance, puis supprime ces colonnes. Explique-lui cette étape en deux lignes s'il ne l'a pas faite. À défaut de matricule, rapproche sur les initiales et la date d'entrée ou d'affiliation : chaque ligne ainsi rapprochée se montre à part, « à confirmer ».
   **Numéro de sécurité sociale** : il ne doit jamais être collé. S'il l'est, tu ne le recopies nulle part (ni tableau, ni courrier, ni brouillon), tu ne t'en sers pas comme clé, et tu demandes en une ligne au courtier de retirer la colonne la prochaine fois.
2. **Présents** : salariés sans date de sortie à la date des listes. **Sortis** : les autres.
3. **Pour chaque présent** : affilié et actif ? Sinon, dispense au registre ? Sinon : non affilié sans dispense.
4. **Pour chaque dispense** : cas admis par les textes et prévu par l'acte quand il doit l'être (`dispenses.md`) ; demande avec mention d'information ; justificatif s'il est exigé ; fin de validité dépassée ou non.
5. **Pour chaque sorti** : encore actif chez l'assureur ? Radié sans portabilité alors que le motif de sortie peut ouvrir l'assurance chômage ? Portabilité déclarée, avec une date de fin cohérente (`depart-et-portabilite.md`) ?
6. **Pour chaque affilié inconnu de la paie** : à vérifier avec l'employeur (ancien salarié, erreur de matricule, autre établissement).
7. **Date de début de chaque écart** : date d'entrée ou date d'effet du régime (la plus tardive), ou lendemain de la fin de validité d'une dispense. Elle sert au calcul des sommes en cause (`redressement.md`).

Fais le rapprochement séparément pour chaque contrat. Une liste d'affiliés non fournie (souvent la prévoyance) : « rapprochement à faire quand la liste sera fournie », jamais « conforme ».

## 3. Les cases

| Case | Ce que c'est | Ce que tu proposes |
|---|---|---|
| Non affilié sans dispense | Présent, absent de la liste de l'assureur, rien au registre | Affiliation depuis la date de début ; s'il entre dans un cas de dispense, la demande pour l'avenir, effet d'une demande tardive « à vérifier » |
| Dispense non admise | Cas absent des textes, ou absent de l'acte quand il doit y être | Affiliation, ou correction de l'acte : décision de l'employeur |
| Dispense sans demande, sans mention ou sans justificatif | La pièce exigée manque | Obtenir la pièce ; à défaut, affiliation |
| Dispense périmée | Fin de validité dépassée (échéance du contrat individuel, fin du CDD) | Affiliation depuis le lendemain de la fin, ou nouveau justificatif |
| Parti encore affilié | Sorti, toujours actif chez l'assureur, sans portabilité | Radiation à la date de sortie, ou portabilité si le salarié a droit à l'assurance chômage ; cotisations appelées depuis à régulariser |
| Portabilité non déclarée | Sorti pour un motif qui peut ouvrir l'assurance chômage, radié sans portabilité | Déclaration de portabilité, dates calculées |
| Affilié absent de la paie | Actif chez l'assureur, inconnu de la paie | Question à l'employeur |
| À suivre | Dispense valable qui expire bientôt ; justificatif annuel à redemander ; CDD qui se termine | Date de relance |
| Conformes | Le reste | Nombre, pour recouper |

Recoupe : chaque présent et chaque sorti est dans une seule case, chaque affilié aussi ; le total des cases redonne le nombre de lignes lues.

## 4. Le rendu

1. Ce que tu as lu (pièces, dates, nombres).
2. Un tableau par case : matricule, catégorie, contrat de travail, date d'entrée ou de sortie, constat, date de début de l'écart, ce que tu proposes.
3. Les sommes en cause, si le courtier les demande (`redressement.md`) : jamais un montant de redressement.
4. Ce qui est « à vérifier » et la question à poser à l'employeur pour chaque ligne.
5. Les deux projets : le mail au client et la demande de régularisation à l'assureur.

Tu désignes les salariés par leur matricule, jamais par leur nom, même si la liste en contient.

## 5. Le mail au client (projet)

> Objet : Régime [santé / prévoyance] : points à régulariser au [date des listes]
>
> Bonjour [nom de l'interlocuteur],
>
> Nous avons rapproché votre liste du personnel au [date] et la liste des affiliés de [organisme] au [date]. Voici ce qui demande une action de votre part :
>
> 1. Salariés à affilier : [matricules], depuis le [date].
> 2. Dispenses à compléter : [matricule] : [pièce manquante].
> 3. Départs : [matricule] : [radiation ou portabilité à déclarer], sortie le [date].
> 4. Questions : [affilié inconnu de la paie, motif de sortie, droit à l'assurance chômage…].
>
> Nous préparons la demande de régularisation auprès de [organisme] dès votre retour. [Une phrase, sans montant, sur l'enjeu : ces écarts peuvent remettre en cause l'exonération des contributions patronales.]
>
> [Signature du courtier]

Le courtier relit, corrige et envoie. Tu n'y mets aucun montant de redressement et aucune donnée de santé.

## 6. La demande de régularisation à l'assureur (projet)

> Objet : Contrat n° [numéro] : régularisation des affiliations au [date]
>
> Madame, Monsieur,
>
> Pour le compte de notre client [entreprise], souscripteur du contrat n° [numéro], nous vous demandons :
>
> - l'affiliation de : [matricule, catégorie, date d'effet demandée] ;
> - la radiation de : [matricule, date de sortie] ;
> - la mise en place de la portabilité pour : [matricule, date de cessation, date de fin au plus tard, sous réserve des justificatifs de l'ancien salarié] ;
> - la vérification de : [matricule inconnu de la paie].
>
> Merci de nous adresser la liste des affiliés mise à jour [et la régularisation des cotisations appelées].
>
> [Signature du courtier]

La demande à l'assureur n'est à envoyer, par le courtier, qu'après le retour du client sur les points « à vérifier » : c'est lui qui décide, et rien ne part de toi.
