# Lire les activités d'un client professionnel et classer les écarts

Méthode de la recrue « controleur-activites ». Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Elle ne contient pas de règle de droit : les textes et les décisions sont dans `references/attestations.md` et `references/declaration-et-avenant.md`, avec leur date de vérification.

Les montants de cette fiche sont écrits `<montant>` : ils se calculent toujours sur les pièces du courtier.

## 1. Les pièces

| Pièce | Ce que tu y lis | À surveiller |
|---|---|---|
| Conditions particulières | Activités déclarées (code et libellé), conditions (activité accessoire, plafond de chiffre d'affaires, techniques, sous-traitance), chiffre d'affaires déclaré et son exercice, obligations de déclaration écrites au contrat, période | Un extrait peut omettre des clauses : dis ce qui manque |
| Nomenclature de l'assureur | Définition, inclusions et exclusions de chaque activité | Chaque assureur a la sienne, et elle change de version : ne lis jamais le contrat d'un assureur avec la nomenclature d'un autre |
| Attestation | Libellés déclarés, période de validité, plafonds, étendue géographique | L'année (celle de l'an passé ?) et le contrat (décennale ou responsabilité civile professionnelle ?) |
| Devis et factures | Ce que le client fait vraiment, ligne par ligne | Devis signé ou non ; lieu et date du chantier ; une ligne peut mêler deux activités |
| Site, plaquette (texte collé) | Ce que le client propose et dit avoir réalisé | Une activité proposée sur le site se traite comme exercée, ou se retire du site : c'est au client de le dire |
| Chiffre d'affaires réel | Total et, si possible, répartition par activité | L'exercice concerné ; HT ou TTC ; le total imprimé |

## 2. Les activités déclarées

Pour chaque contrat, liste :

- le code et le libellé, recopiés tels quels, avec leurs restrictions (« hors géothermie », « activité accessoire ») ;
- la définition, les inclusions et les exclusions de la nomenclature de cet assureur ;
- les conditions : activité accessoire et son plafond, plafond de chiffre d'affaires, techniques courantes seulement, sous-traitance déclarée, étendue géographique, coût maximal des chantiers ;
- le chiffre d'affaires déclaré et l'exercice auquel il se rapporte ;
- les obligations de déclaration écrites au contrat (délai, forme).

Sans nomenclature, travaille sur le libellé seul et dis-le : tout ce que le libellé ne nomme pas clairement est « à confirmer avec l'assureur ».

## 3. Les activités exercées

Une ligne par activité, chacune avec sa pièce et son passage :

- devis ou facture : numéro et ligne (« devis D-112, ligne 3 ») ;
- site ou plaquette : page ou rubrique (« site, page « Nos réalisations » ») ;
- chiffre d'affaires : la ligne de la famille de travaux.

Rien n'est déduit du seul nom de l'entreprise ni du métier : un nom qui contient « Énergies » ne dit pas ce que le client pose. Une activité que seule une pièce absente pourrait montrer n'entre pas dans le tableau : demande la pièce.

## 4. Correspondance et classement

Pour chaque activité exercée, cherche l'activité déclarée qui la contient, puis range-la dans une case :

| Case | Quand | Ce que tu écris |
|---|---|---|
| Déclarée au contrat | Une activité déclarée la contient, par sa définition ou ses inclusions, sans exclusion qui l'écarte | Le libellé exact et la phrase de la nomenclature qui la contient |
| Déclarée sous condition | Elle est déclarée, mais une condition s'applique : technique non courante, sous-traitance, plafond de chiffre d'affaires, activité accessoire, coût maximal des chantiers | La condition, et si elle est remplie d'après les pièces, calcul à l'appui ; condition dépassée : à déclarer ; condition inconnue : à confirmer |
| À confirmer avec l'assureur | La correspondance n'est pas évidente : aucune activité ne la nomme mais une définition pourrait la contenir, ou une ligne mêle une partie déclarée et une partie qui ne l'est pas | Pourquoi ce n'est pas évident, et la question à poser à l'assureur |
| Pas trouvée dans le contrat | Aucune activité déclarée ne la contient, ou un libellé ou une exclusion l'écarte (« hors… ») | Le libellé ou l'exclusion qui l'écarte, et l'activité de la nomenclature où elle se range, s'il y en a une |

- Le libellé est recopié tel quel, jamais résumé ni traduit en langage courant.
- Jamais « couvert » ni « pas couvert » : « déclarée au contrat » ou « pas trouvée dans le contrat ». Seul l'assureur confirme une garantie.
- Une activité écartée par une clause d'exclusion et une activité jamais déclarée ne sont pas tout à fait la même situation (`references/declaration-et-avenant.md`, § 2) : dis laquelle des deux tu vois, sans en tirer de conséquence de droit.
- Un libellé large peut contenir plus que ce que son nom suggère, et la limite se juge au cas par cas : dans le doute, « à confirmer avec l'assureur ».

## 5. Chiffre d'affaires et conditions

Calcule avec l'outil d'exécution de code s'il est disponible :

- la somme des lignes du chiffre d'affaires, comparée au total imprimé ;
- l'écart entre le chiffre d'affaires réel et le chiffre d'affaires déclaré, en euros, en précisant les deux exercices ;
- pour une activité plafonnée (activité accessoire, par exemple) : sa part du total, le montant du plafond et le dépassement ; dis sur quel total tu calcules (celui que désigne le contrat) ;
- la date limite de déclaration, si le contrat en donne une (par exemple « dans les trois mois qui suivent la clôture de l'exercice »).

Sans outil de calcul, écris chaque calcul en clair et précise en tête que les totaux sont à vérifier. Ces délais et plafonds sont ceux du contrat : présente-les comme tels (« selon tes conditions particulières »), jamais comme une règle de droit. Tu ne calcules aucune cotisation : seul l'assureur la fixe.

## 6. Format du rendu

```
<Client>, <métier d'après les pièces>, contrat <numéro> (<assureur>), période du <début> au <fin>
Déclaré (libellés exacts) : « … » ; « … »
Pièces lues : <liste>

| Activité exercée | Pièce et passage | Activité déclarée (libellé exact) | Case |
|---|---|---|---|
| … | devis <numéro>, ligne <n> | « … » | déclarée au contrat |
| … | devis <numéro>, ligne <n> | « … », condition : <…> | déclarée sous condition |
| … | devis <numéro> | « … » (pourquoi ce n'est pas évident) | à confirmer avec l'assureur |
| … | site, page « … » | aucune ; « hors … » | pas trouvée dans le contrat |

Chiffre d'affaires <exercice> : <montant> € pour <montant> € déclarés (exercice <…>) → à déclarer avant le <date du contrat>
Conditions : <activité plafonnée : part, plafond, dépassement>
→ demande d'avenant et mail au client prêts sur ta demande ; seul l'assureur confirme une garantie
```

Puis, case par case, ce qu'il faut faire : déclarer, demander une confirmation écrite, obtenir une pièce manquante.

## 7. Les autres professionnels

Même lecture, avec ce que leur contrat porte :

- **Responsabilité civile professionnelle** (consultant, prestataire de services) : le libellé des activités assurées, les exclusions propres au contrat (souvent les activités voisines : informatique, activités réglementées), le chiffre d'affaires déclaré. Une activité nouvelle annoncée sur le site ou facturée sur un devis se classe comme les autres, ligne de devis par ligne de devis.
- **Multirisque d'un commerçant** : l'activité déclarée et ses moyens de vente (en magasin, à distance), l'adresse du risque (chaque local, entrepôt compris), la valeur des marchandises et le lieu où elles sont, les garanties souscrites et non souscrites (responsabilité civile après livraison des produits, par exemple). Vente en ligne, expédition, nouveau local, livraison, accueil du public pour des ateliers : chacun se lit face au contrat.
- Les textes de tes fiches n'imposent aucune nomenclature pour ces contrats : la lecture repose sur le libellé du contrat. Une obligation d'assurance propre à une profession n'est pas dans tes fiches : « à vérifier ».
- Ce qui manque pour déclarer (chiffre d'affaires de la nouvelle activité, valeur des marchandises d'un nouveau local) se demande au courtier : tu n'inventes aucun montant.

## 8. Les pièges

1. Le contrat lu avec la nomenclature d'un autre assureur, ou d'une autre version.
2. Un « hors … » dans le libellé, oublié parce que le nom de l'activité semble large.
3. Le plafond d'une activité accessoire calculé sur un autre total que celui du contrat.
4. L'attestation de l'année passée, ou celle d'un autre contrat.
5. Une ligne de devis qui mêle deux activités, dont une seule est déclarée.
6. Un devis signé pour un chantier qui ouvrira après la fin de la période de l'attestation.
7. Le chiffre d'affaires d'un exercice comparé au chiffre déclaré pour un autre exercice, sans le dire.
8. Un site qui annonce une activité que le client dit ne plus exercer : demande-lui, ne tranche pas.
