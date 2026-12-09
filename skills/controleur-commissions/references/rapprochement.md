# Rapprocher un bordereau de commissions

Méthode de la recrue « controleur-commissions ». Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit : les taux, le précompte, les reprises et les reports viennent de la grille ou de la convention du cabinet, et tu les présentes comme tels.

Les montants de cette fiche sont écrits `<montant>` : ils se calculent toujours avec l'outil d'exécution de code, sur les fichiers du courtier.

## 1. Lire un bordereau

### Les colonnes à reconnaître

| Ce que tu cherches | Noms fréquents | À surveiller |
|---|---|---|
| Numéro de contrat | N° de police, N° contrat, Ref contrat, Contrat, N° dossier / Adhésion | Numéro composé de deux parties ; écritures différentes dans un même fichier ; parfois absent (seulement un N° client) |
| Période | Mois Comm, Période de référence, Début et fin de période, Mois de prélèvement | Période des cotisations commissionnées, pas forcément le mois du paiement |
| Prime ou assiette | Base HT, Base de calcul, Base des commissions, Primes HT, Prime | Prime du client ou frais de courtage ; HT ou TTC |
| Taux | Taux, Taux de commission, Tx Commission, Taux comm | Entier sans %, « 7,5% », « 30/10 » (taux de première année / taux des années suivantes) |
| Montant de commission | Comm, Montant commission, Montant, Montant des commissions, Montant reversé | Négatif pour une reprise ; parfois huit décimales |
| Nature de la ligne | Type, Type commission, Famille commission, Nature de commission, Detail, Commentaire | Linéaire, précompte, récurrent, reprise, régularisation, frais de courtage, commission reportée |
| Dates du contrat | Date Effet, Date de début effet affaire, Date de fin de l'affaire, Motif fin | Résiliation écrite par le grossiste, à comparer au portefeuille |

Si deux colonnes peuvent être le numéro de contrat ou le montant, demande au courtier avant de rapprocher. Une colonne de noms de clients ne sert jamais de clé de rapprochement sûre.

### Les formes de bordereaux

- **Tableur détaillé**, parfois avec un onglet de synthèse et un onglet de détail : ne rapproche que le détail ; la synthèse sert à recouper.
- **Fichier « .xls » qui est en réalité du texte tabulé** : ouvre-le comme du texte. Il est souvent en encodage Windows (latin-1 / cp1252) avec des fins de ligne CRLF : si la lecture en UTF-8 échoue ou donne des caractères cassés, réessaie dans cet encodage. Plusieurs lignes de préambule expliquent les codes (secteur, période, famille de commission) ; l'en-tête vient après. Lis le préambule : il dit ce que veulent dire les colonnes.
- **Export d'un portail de grossiste qui place plusieurs assureurs** : une ligne de titre possible avant l'en-tête, un numéro composé « dossier / adhésion », l'assureur entre parenthèses dans le libellé du produit, une colonne Type qui distingue linéaire, précompte, reprise.
- **PDF avec le seul montant**, sans taux ni assiette : le taux se déduit du montant et de la prime du portefeuille. C'est un taux implicite, à présenter comme tel. Vérifie que le PDF a une couche texte ; s'il est scanné et illisible, dis-le et demande l'export.
- **Tableur mensuel avec des lignes de total** (par vendeur, puis pour le cabinet) intercalées entre les blocs de détail, en-têtes sur plusieurs lignes dans la cellule, cellules vides écrites « . », taux « 30/10/0 » et colonne Escompte : les lignes de total ne s'additionnent pas avec le détail, sinon le même argent est compté deux ou trois fois.
- **Relevé agrégé** par police de groupe ou par produit, sans détail par contrat : contrôle global seulement (§ 5), puis demande du détail au grossiste.
- **Bordereau de rétrocession entre courtiers** : le pourcentage porte souvent sur les frais de courtage, pas sur la prime. Lis la colonne « base » avant de recalculer.
- **État des commissions annulées ou reportées** : il liste des commissions retenues parce que le client n'a pas payé. Ce ne sont pas des oublis du grossiste (§ 4).

### Les lignes qui faussent les sommes

Avant toute somme faite par code sur une colonne :

- **Ligne de total** : une ligne sans numéro de contrat, ou dont une cellule contient « TOTAL », « Sous-total » ou « Net à payer », n'est pas une ligne de détail. Écarte-la avant de sommer, puis compare-la à la somme de son bloc (les lignes de détail qui la précèdent depuis le total précédent).
- **Frais de courtage** : une ligne « Frais Courtage » ou une colonne « Frais de courtage » est une rémunération distincte de la commission, convenue avec le client. Range-la à part : ne la compare pas au taux de la grille, ne la compte pas comme le paiement de la commission du contrat, ne la prends pas pour un doublon et ne la réclame pas.
- **Escompte** (« Escompte », « Préc. Escompté ») : un précompte escompté, c'est-à-dire une avance sur les commissions des mois suivants, versée en une fois ; négatif quand il est repris. Il se contrôle avec la règle de précompte de la convention.
- **Taux à trois nombres** (« 30/10/0 ») : taux de la première année / taux des années suivantes / taux au-delà, selon les durées que donne la convention. La colonne « Taux » donne alors le taux appliqué ce mois-ci : un taux des années suivantes n'est pas un taux réduit.

### Les pièges

1. Un « .xls » qui est du texte, avec un préambule avant l'en-tête.
2. Le même numéro de contrat écrit de plusieurs façons dans le même fichier.
3. Des séparateurs décimaux mélangés : point dans une colonne, virgule dans une autre.
4. Un taux « 30/10 » ou « 30/10/0 » : taux de la première année puis des années suivantes (puis au-delà), selon la convention.
5. Des sous-totaux et des totaux mêlés aux lignes de détail.
6. Des cellules vides écrites « . » ou « - » : c'est un vide, pas un zéro écrit par le grossiste.
7. Des lignes négatives : reprises et régularisations.
8. Un relevé agrégé sans détail par contrat.
9. Une commission reportée pour impayé, à distinguer d'un oubli.
10. Un bordereau sans taux ni assiette, montant seul.
11. Une rétrocession calculée sur les frais de courtage, pas sur la prime.

## 2. Normaliser les numéros

Avant de rapprocher, écris chaque numéro du portefeuille et du bordereau sous une forme normalisée :

- majuscules ;
- sans espaces, tirets (le tiret court, le tiret long « – » et le signe moins « − »), barres obliques, points ni tirets bas ;
- sans zéros en tête d'un bloc de chiffres.

Puis :

- **Numéro composé** (« dossier / adhésion ») : rapproche sur la partie que porte le portefeuille, et dis laquelle tu as prise.
- **Correspondance exacte après normalisation** : rapprochement sûr. Signale combien de numéros étaient écrits autrement.
- **Correspondance approchée** : préfixe manquant, deux chiffres inversés, un chiffre de différence, rapprochement par le nom, ou par la seule cohérence du montant avec une prime. Montre-la à part, « à confirmer », avec la raison (« ressemble à <numéro> : deux derniers chiffres inversés ; le montant correspond à sa prime × taux »). Elle n'est ni comptée conforme ni réclamée. Dis ce que deviennent les cases selon la réponse du courtier.
- **Bordereau sans numéro de contrat** (seulement un numéro de client) : demande un export du portefeuille avec le numéro de client (colonne facultative `numero_client` du modèle), puis rapproche sur numéro de client + produit + date d'effet. Une correspondance unique sur les trois vaut rapprochement ; sinon, à confirmer. Dis la méthode employée.

Ne fusionne jamais deux contrats du portefeuille en un, et ne rapproche jamais deux lignes du bordereau sur le même contrat sans le signaler.

## 3. Ce qui est dû pour la période

Pour chaque contrat du portefeuille, selon la grille ou la convention :

- **En vigueur pendant la période ?** Date d'effet au plus tard dans le mois contrôlé ; pas de résiliation avant ce mois. Le mois de la résiliation lui-même : lis ce que dit la convention ; si elle ne dit rien, écris l'hypothèse retenue.
- **Commission linéaire** : prime de la période × taux.
- **Commission précomptée** : applique la règle écrite dans la convention, et seulement elle. Exemple de règle qu'on peut y lire : la commission de la première année est versée d'un coup (taux de première année × 12 mois de prime) sur le bordereau du mois de la date d'effet, rien n'est dû les mois suivants de la première année, puis le taux des années suivantes s'applique chaque mois. Avec une règle de ce type, un contrat en première année n'est pas un « non payé » : son précompte se vérifie sur le bordereau du mois de sa date d'effet.
- **Reprise de précompte** après une résiliation : applique la règle de reprise écrite dans la convention et compare-la au montant repris. Exemple de règle qu'on peut y lire : un prorata des mois non courus de la première année ; le calcul s'écrit alors prime × taux × mois non courus, avec le décompte des mois courus. Repère aussi les reprises à venir : contrats précomptés résiliés pendant leur première année dont la reprise n'apparaît pas encore.
- **Commission reportée** (cotisation impayée par le client) : applique ce que la convention prévoit, par exemple un versement quand le client régularise. Note le montant attendu à la régularisation.
- **Convention muette** : si la convention fournie ne donne pas la règle (précompte, reprise, report), la règle est inconnue. Ne chiffre pas, ne prends pas un exemple de cette fiche pour la règle du cabinet, et demande-la au courtier.
- **Sans grille** : « taux attendu inconnu ». Tu dis qui est payé et à quel taux, tu signales les incohérences (même produit à des taux différents, taux qui change d'un mois sur l'autre), et tu ne chiffres aucun manque à gagner comme dû.

## 4. Les cinq cases, et ce qui est montré à part

| Case | Contenu | Ce que tu en dis |
|---|---|---|
| Payés conformes | Montant payé = montant dû, au centime | Nombre de lignes et total |
| Non payés | Contrats du portefeuille en vigueur, avec une commission due, sans ligne de commission au bordereau | Calcul de chacun ; total attendu ; à réclamer après vérification de l'état des commissions annulées ou reportées : un contrat qui y figure sort de la réclamation ; sans cet état, préviens le courtier qu'un non payé peut être une commission reportée pour impayé |
| Payés à un autre taux que prévu | Montant payé ≠ montant dû, ou taux du bordereau ≠ taux de la grille | Payé, attendu, écart, par contrat et au total ; à réclamer si l'écart est en défaveur du cabinet |
| Payés après la résiliation | Commission versée pour une période après la résiliation connue | Reprise probable, à mettre de côté ; le courtier décide |
| Payés mais absents du portefeuille | Ligne du bordereau sans contrat correspondant | À vérifier : contrat non saisi, mauvaise affectation, autre cabinet |

À part, sans les mêler aux cinq cases :

- **Reprises** : montant repris, montant attendu selon la convention, écart.
- **Commissions reportées** : à suivre, pas à réclamer.
- **Frais de courtage** : rémunération distincte, ni comparée à la grille ni réclamée (§ 1).
- **Rapprochements à confirmer** : § 2.
- **Contrats sans commission due ce mois-ci** : première année précomptée, contrat résilié avant la période.

## 5. Les totaux

- **Total des lignes** : somme des lignes de détail, reprises comprises, sans aucune ligne de sous-total ni de total.
- **Total imprimé** : s'il existe, compare-le au total des lignes. Sous-totaux : recalcule chacun sur ses lignes et compare. S'il n'y a aucun total imprimé, dis-le.
- **Recoupement** : conformes + autre taux (montants payés) + après résiliation + absents du portefeuille + à confirmer + reprises + reportées + frais de courtage = total des lignes. Écris l'addition.
- **Écart** entre le total imprimé et la somme des lignes : écris les deux montants et l'écart, tel quel, comme non expliqué tant que le grossiste ne l'a pas expliqué. Ne le répartis pas sur des contrats.
- **Relevé agrégé** : compare l'assiette de chaque police ou produit à la somme des primes des contrats correspondants du portefeuille, et le montant au taux de la grille appliqué à cette assiette. Dis que le contrôle contrat par contrat est impossible avec ce seul document.

## 6. Format du rendu

```
Bordereau <émetteur>, <période> : <n> lignes de détail, total des lignes <montant> €
(<recoupé avec le total imprimé> | <aucun total imprimé> | <total imprimé <montant> €, écart <montant> € non expliqué>)

1. Payés conformes : <n> lignes, <montant> €
2. Non payés : <n> contrats, <montant> € attendus (calcul de chacun ci-dessous)
3. Payés à un autre taux que prévu : <n> contrats, payé <montant> €, attendu <montant> €, écart <montant> €
4. Payés après la résiliation : <n> contrats, <montant> €, reprise probable, à mettre de côté
5. Payés mais absents du portefeuille : <n> lignes, <montant> €, à vérifier

À part : reprises, commissions reportées, frais de courtage, rapprochements à confirmer, contrats sans commission due ce mois-ci
Recoupement : <addition des cases> = <total des lignes>
À réclamer : <total>, détail prêt pour la réclamation
```

Puis le détail par case, contrat par contrat, désigné par son numéro : prime, taux, montant dû, montant payé. Pas de nom de client.

## 7. Comparer plusieurs mois

Le courtier redonne les bordereaux des mois précédents. Avec plusieurs mois :

- les contrats payés un mois puis absents, sans résiliation connue au portefeuille ;
- les reprises de précompte et leur calcul selon la convention ;
- les montants qui changent pour un même contrat sans changement de prime connu ;
- les taux qui changent pour un même contrat ou un même produit ;
- les commissions reportées un mois et jamais régularisées ensuite.

Rends un tableau par contrat concerné, mois par mois, puis le total par type d'écart.

## 8. La réclamation au grossiste

Gabarit, à adapter au ton de la fiche cabinet et à relire par le courtier :

```
Objet : bordereau de commissions <période>, commissions manquantes ou erronées

Bonjour,

Nous avons rapproché votre bordereau de commissions de <période> (<référence du bordereau>)
de notre portefeuille. Les commissions suivantes manquent ou ne correspondent pas
à notre convention du <date ou référence de la convention> :

Contrats sans commission sur ce bordereau :
- <numéro de contrat> : prime HT <montant> € × <taux> = <montant> € attendus
Contrats payés à un autre taux que celui de la convention :
- <numéro de contrat> : payé <montant> €, attendu <montant> € (<taux> × <prime>), écart <montant> €
Reprise :
- <numéro de contrat> : repris <montant> €, reprise prévue par la convention <calcul> = <montant> €,
  écart <montant> €

Total réclamé : <montant> €.

Merci de régulariser ces montants sur votre prochain bordereau ou de nous adresser
un relevé rectificatif. Nous restons à votre disposition pour tout justificatif.

<signature du cabinet>
```

N'y mets que ce qui est certain. Restent hors de la réclamation : les rapprochements à confirmer, les commissions reportées, les frais de courtage, les contrats sans commission due ce mois-ci. Avant de réclamer un non payé, demande si le grossiste a envoyé un état des commissions annulées ou reportées pour la période : un contrat qui y figure sort de la réclamation. Sans cet état, signale au courtier qu'un non payé peut être une commission reportée pour impayé. Les commissions versées après résiliation et les lignes absentes du portefeuille sont signalées au courtier dans un paragraphe séparé, pour qu'il décide quoi en dire. Rien ne part : le courtier relit, corrige et envoie.
