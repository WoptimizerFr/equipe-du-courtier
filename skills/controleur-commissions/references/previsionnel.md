# Le prévisionnel de commissions

Fiche de méthode. Fiche vérifiée le 01/01/2027 ; à partir du 01/07/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit. Les montants s'écrivent `<montant>` ici : ils se calculent toujours avec l'outil d'exécution de code, sur le portefeuille et la grille du courtier.

Un prévisionnel est une projection, pas une promesse. Il se calcule seulement sur les contrats et les bordereaux fournis.

## 1. Les hypothèses, écrites avant les chiffres

Commence le rendu par cette liste, remplie :

- **Période** : premier et dernier mois. Si le courtier ne les donne pas, la période commence au premier mois dont les commissions ne sont pas encore versées (en général le mois en cours, payé le mois suivant), sur la durée demandée ; écris-le comme une hypothèse.
- **Contrats retenus** : ceux en vigueur au premier jour de la période. Les contrats résiliés avant sont exclus ; dis combien. Aucun nouveau contrat, sauf si le courtier donne un rythme de souscription.
- **Taux et modes** : ceux de la grille, produit par produit : taux de première année et des années suivantes, commission linéaire ou précomptée. Produit sans taux connu : tu ne l'inventes pas ; soit tu l'exclus en le disant, soit tu projettes le montant de son dernier bordereau fourni, présenté comme tel.
- **Primes** : constantes, sans revalorisation, sauf si le courtier donne un taux de revalorisation.
- **Paiement** : chaque contrat supposé payé selon la grille, sans retard ni report. Les mois sont ceux des bordereaux ; si le courtier donne un délai de versement, place la première commission d'un contrat récent au mois que donne ce délai.
- **Résiliations** : taux tiré de l'historique fourni, sinon les trois scénarios du § 3.

## 2. La convention de calcul

- Les mois sont numérotés k = 1 pour le premier mois de la période, puis 2, 3…
- Commission du mois = somme, sur les contrats retenus, de la commission due ce mois-là selon la grille.
- **Commission linéaire** : prime × taux, chaque mois.
- **Commission précomptée ou escomptée** : applique la règle de la convention. Avec une règle de précompte sur la première année, rien n'est dû pendant la première année d'un contrat déjà précompté, et le taux des années suivantes s'applique à partir du 13e mois depuis la date d'effet. Avec un taux à trois nombres (« 30/10/0 »), le troisième s'applique au-delà de la durée que fixe la convention. Écris le mois où chaque contrat bascule.
- Le prévisionnel change par paliers : donne le montant du premier mois, puis chaque mois où il change, avec la raison (contrat qui sort de sa première année, par exemple).
- Rends le détail par grossiste et par produit, puis le total.

## 3. Les résiliations

- **Avec un historique** fourni par le courtier (résiliations des 12 derniers mois et nombre de contrats en début de période) : taux annuel = résiliations / contrats en début de période. Écris le calcul.
- **Sans historique** : trois scénarios, nommés comme des scénarios et pas comme une prévision : sans résiliation ; 10 % par an ; 20 % par an.
- Convention commune : la commission du mois de rang k est multipliée par (1 − taux annuel) puissance k/12. C'est une perte lissée au fil des mois ; écris-le dans les hypothèses.
- **Scénario demandé par le courtier** (« et si je perds 10 % de mes contrats santé ? ») : applique-le au seul produit visé et dis comment tu le lis : perte d'un coup dès le premier mois, ou perte au fil des mois sur un an. Par défaut, la perte d'un coup ; propose l'autre lecture. Donne le prévisionnel du scénario, celui de base, et l'écart.

## 4. Ce qui n'est pas compté

Dis-le après les chiffres :

- les montants à réclamer sur des bordereaux passés (ils relèvent du rapprochement) ;
- les reprises de précompte à venir sur des contrats résiliés pendant leur première année : liste-les à part, avec leur calcul selon la convention ;
- les commissions reportées en attente de régularisation ;
- les précomptes de première année dont le bordereau n'a pas été fourni : le prévisionnel les suppose déjà versés, personne ne l'a contrôlé ;
- les nouveaux contrats.

## 5. Format du rendu

```
Prévisionnel de commissions, <premier mois> à <dernier mois> : projection, pas une promesse

Hypothèses : <liste du § 1>

Par grossiste et par produit (sans résiliation) :
- <grossiste>, <produit> : <montant> € par mois (<palier éventuel>), <montant> € sur la période
Mois par mois : <montant> € en <mois>, puis <montant> € à partir de <mois> (<raison>)…

Scénarios de résiliation (aucun taux tiré de l'historique) :
- sans résiliation : <montant> €
- 10 % par an : <montant> €
- 20 % par an : <montant> €

Non compté : <liste du § 4>
Pour remplacer les scénarios par ton taux réel : donne-moi tes résiliations des 12 derniers mois.
```
