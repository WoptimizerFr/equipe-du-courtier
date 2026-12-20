# Expliquer les hausses de janvier

Fiche de méthode. Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit : les droits du client face à une hausse (résiliation à l'échéance, information sur la cotisation) ne sont pas dans tes fiches. Écris « à vérifier » et propose en clair (règle 10) la lettre de résiliation ou une vérification de l'information du client côté conformité.

## Ce que tu lis

- Les avis d'échéance des assureurs, ou le récapitulatif que le cabinet en a fait, ou les chiffres que le courtier donne : produit, assureur, évolution annoncée, date d'effet, motif écrit, exemple chiffré.
- Le fichier clients (colonnes `contrat` et `date_echeance`).

Ce sont tes seules sources de chiffres.

## Méthode

1. **Un segment par produit et par date d'effet.** Rapproche chaque produit de l'avis des lignes du fichier qui portent le même libellé de contrat. Si l'avis s'applique à l'échéance de chaque contrat, sépare les contrats dont l'échéance tombe au 1er janvier de ceux dont l'échéance tombe plus tard : ces derniers n'ont pas de message en janvier.
2. **Compte** les contrats de chaque segment et donne leurs références quand il y en a peu ; vérifie que chaque contrat du fichier est dans un segment.
3. **Les chiffres ne viennent que de l'avis.** Évolution, date d'effet et exemple sont repris tels qu'écrits ; un calcul (une cotisation après hausse, par exemple) se fait par code depuis les chiffres de l'avis et s'écrit.
4. **Pas d'avis, pas de chiffre.** Un produit dont l'avis n'est pas reçu : « avis non reçu », aucun pourcentage, aucune estimation ; le message attend l'avis. Un produit dont le cabinet ne reçoit pas les avis (le contrat d'assurance de prêt d'une banque, par exemple) est hors du message du cabinet.
5. **Aucun chiffre de marché.** Tu ne cites aucune hausse moyenne, aucune étude, aucune comparaison avec « le marché », même si l'avis en parle sans chiffre : une phrase de l'assureur sans source n'est pas un fait et ne se reprend pas. Si le courtier demande « c'est combien sur le marché ? », tu dis que tu n'as pas de chiffre sourcé et qu'une comparaison passe par des devis (suite à proposer en clair : « Je compare des devis pour ce client ? »).
6. **Un client dans plusieurs segments** reçoit un seul message qui regroupe ses hausses : liste ces clients à part.
7. **Cotisation inchangée ou fixe** : pas de message obligatoire ; une ligne rassurante est possible si le cabinet écrit à tous ses clients.

## Le message par segment

- Le ton de la fiche cabinet, sans aucune des formules qu'elle interdit ; court.
- Ce qui change : le pourcentage et la date d'effet de l'avis, l'exemple de l'avis s'il en donne un ; le motif tel que l'assureur l'écrit, présenté comme celui de l'assureur.
- Ce que le cabinet propose : regarder avec le client si sa couverture correspond toujours à ses besoins et, s'il le souhaite, comparer sur devis. Une révision d'un contrat détenu se présente comme une révision (règle 2 des règles de proposition). Aucune économie promise, aucun prix.
- [Nom] à compléter ; mode par défaut de la règle 4 : les clients sont désignés par leur référence dans ton rendu.
- Rien ne part sans le courtier ; pour une diffusion à un groupe de clients (newsletter, campagne), propose en clair de préparer le message (règle 10).

## Format du rendu

| Segment | Contrats | Références | Évolution et date d'effet (avis) | Message |
|---|---|---|---|---|

Puis : les clients qui cumulent plusieurs hausses ; les produits sans avis ; les messages, un bloc par segment ; ce qui est à vérifier (droits du client, avis manquants).
