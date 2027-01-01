# Rapprocher un bordereau de commissions

Fiche de méthode. Fiche vérifiée le 01/01/2027 ; à partir du 01/07/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit : les taux, le précompte, les reprises et les reports viennent de la grille ou de la convention du cabinet, et tu les présentes comme tels.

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
- **Frais de courtage** : une ligne « Frais Courtage » ou une colonne « Frais de courtage » est une rémunération distincte de la commission, convenue avec le client. Range-la à part : ne la compare pas au taux de la grille, ne la compte pas comme le paiement de la commission du contrat et ne la prends pas pour un doublon. Elle se compare aux frais prévus (§ 10).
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

- **Numéro du grossiste différent de celui du cabinet** : si la colonne facultative `numero_bordereau` est remplie, rapproche sur elle ; c'est un rapprochement sûr. Si tous les contrats d'un même grossiste manquent, pense d'abord à une autre numérotation : demande le numéro qu'il emploie au lieu d'annoncer autant de non payés.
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
| Non payés | Contrats du portefeuille en vigueur, avec une commission due, sans ligne de commission au bordereau | Calcul et statut de chacun (§ 9) ; total attendu ; « à vérifier » à la première absence, « à réclamer » pour chaque mois que le bordereau suivant n'a pas rattrapé, après vérification de l'état des commissions annulées ou reportées : un contrat qui y figure sort de la réclamation ; sans cet état, préviens le courtier qu'un non payé peut être une commission reportée pour impayé |
| Payés à un autre taux que prévu | Montant payé ≠ montant dû, ou taux du bordereau ≠ taux de la grille | Payé, attendu, écart, par contrat et au total ; à réclamer si l'écart est en défaveur du cabinet. Taux juste mais base différente de la prime du portefeuille : « prime à vérifier », hors réclamation. Bordereau sans taux ni base : fais confirmer la prime avant de réclamer |
| Payés après la résiliation | Commission versée pour une période après la résiliation connue | Reprise probable, à mettre de côté ; le courtier décide |
| Payés mais absents du portefeuille | Ligne du bordereau sans contrat correspondant | À vérifier : contrat non saisi, mauvaise affectation, autre cabinet |

À part, sans les mêler aux cinq cases :

- **Reprises** : montant repris, montant attendu selon la convention, écart.
- **Commissions reportées** : à suivre, pas à réclamer.
- **Frais de dossier ou de courtage** : rémunération distincte, jamais comparée à la grille ; comparée aux frais prévus s'ils sont donnés (§ 10).
- **Rapprochements à confirmer** : § 2.
- **Contrats sans commission due ce mois-ci** : pas encore dus selon le délai de versement (§ 9), première année dont le précompte est déjà versé, contrat résilié avant la période.
- **Bordereaux à fournir** : commission unique (précompte, escompte) attendue sur un bordereau que tu n'as pas. Donne le mois et le montant attendu, et demande le bordereau : sans lui, personne n'a contrôlé cette commission.

## 5. Les totaux

- **Total des lignes** : somme des lignes de détail, reprises comprises, sans aucune ligne de sous-total ni de total.
- **Total imprimé** : s'il existe, compare-le au total des lignes. Sous-totaux : recalcule chacun sur ses lignes et compare. S'il n'y a aucun total imprimé, dis-le.
- **Recoupement** : conformes + autre taux (montants payés) + après résiliation + absents du portefeuille + à confirmer + reprises + reportées + frais de courtage = total des lignes. Écris l'addition.
- **Frais dans une colonne** et non sur une ligne : le total des lignes est alors commission + frais (+ escompte). Les frais vont une seule fois dans « frais », même quand la ligne est à confirmer, hors portefeuille ou après résiliation ; la case ne reçoit que la commission.
- **Écart** entre le total imprimé et la somme des lignes : écris les deux montants et l'écart, tel quel, comme non expliqué tant que le grossiste ne l'a pas expliqué. Ne le répartis pas sur des contrats.
- **Relevé agrégé** : compare l'assiette de chaque police ou produit à la somme des primes des contrats correspondants du portefeuille, et le montant au taux de la grille appliqué à cette assiette. Dis que le contrôle contrat par contrat est impossible avec ce seul document.

## 6. Format du rendu

```
Bordereau <émetteur>, <période> : <n> lignes de détail, total des lignes <montant> €
« Payé » veut dire ici « annoncé au bordereau » (ligne retirée si le virement est donné et égal)
(<recoupé avec le total imprimé> | <aucun total imprimé> | <total imprimé <montant> €, écart <montant> € non expliqué>)

1. Payés conformes : <n> lignes, <montant> €
2. Non payés : <n> contrats, <montant> € attendus, dont à réclamer <montant> € et à vérifier <montant> € (calcul de chacun ci-dessous)
3. Payés à un autre taux que prévu : <n> contrats, payé <montant> €, attendu <montant> €, écart <montant> €
4. Payés après la résiliation : <n> contrats, <montant> €, reprise probable, à mettre de côté
5. Payés mais absents du portefeuille : <n> lignes, <montant> €, à vérifier

À part : reprises, commissions reportées, rapprochements à confirmer, contrats sans commission due ce mois-ci (dont pas encore dus : <mois prévu>), bordereaux à fournir
Frais : reçus <montant> €, dont <montant> € sans montant prévu ; manque <montant> € (contrats dont les frais sont prévus et déjà dus)
Recoupement : <addition des cases> = <total des lignes>
À réclamer maintenant : <total>
À vérifier : <total>, à revoir avec le bordereau suivant
Virement : <annoncé, virement à donner | payé, virement du <date> égal au bordereau | écart <montant> €>
```

Puis le détail par case, contrat par contrat, désigné par son numéro : prime, taux, montant dû, montant payé. Pour une ligne absente du portefeuille ou à confirmer, ajoute le nom écrit sur le bordereau s'il y est : il aide le courtier à la reconnaître.

## 7. Comparer plusieurs mois

Le courtier redonne les bordereaux des mois précédents. Avec plusieurs mois :

- les contrats payés un mois puis absents, sans résiliation connue au portefeuille ;
- les reprises de précompte et leur calcul selon la convention ;
- les montants qui changent pour un même contrat sans changement de prime connu ;
- les taux qui changent pour un même contrat ou un même produit ;
- les commissions reportées un mois et jamais régularisées ensuite ;
- les mois manquants que le bordereau suivant n'a pas rattrapés, à réclamer (§ 9), et ceux qu'il a rattrapés, à sortir de la liste.

Rends un tableau par contrat concerné, mois par mois, puis le total par type d'écart et le total par mois. Demande ce qui a déjà été réclamé ou régularisé : le total à réclamer peut contenir des sommes d'une réclamation déjà partie.

## 8. La réclamation au grossiste

Gabarit, à adapter au ton de la fiche cabinet et à relire par le courtier :

```
Objet : bordereau de commissions <période>, commissions manquantes ou erronées

Bonjour,

Nous avons rapproché votre bordereau de commissions de <période> (<référence du bordereau>)
de notre portefeuille. Les commissions suivantes manquent ou ne correspondent pas
à notre convention du <date ou référence de la convention> :

Commissions absentes de vos bordereaux, non rattrapées à ce jour (mois manquants indiqués) :
- <numéro de contrat> : prime HT <montant> € × <taux> × <nombre de mois manquants> = <montant> € attendus
Contrats payés à un autre taux que celui de la convention :
- <numéro de contrat> : payé <montant> €, attendu <montant> € (<taux> × <prime>), écart <montant> €
Reprise :
- <numéro de contrat> : repris <montant> €, reprise prévue par la convention <calcul> = <montant> €,
  écart <montant> €
Frais :
- <numéro de contrat> : versé <montant> €, prévu <montant> €, écart <montant> €

Total réclamé : <montant> €.

À vérifier de votre côté (hors total) : ces contrats ne figurent pas sur votre bordereau de <mois>.
Merci de nous dire s'ils sont en vigueur chez vous, sous quel numéro, et sur quel bordereau
leur commission est prévue.
- <numéro de contrat> : date d'effet <date>, <montant> € attendus
Frais absents de ce bordereau, à vérifier aussi :
- <numéro de contrat> : <montant> € prévus

Merci de régulariser ces montants sur votre prochain bordereau ou de nous adresser
un relevé rectificatif. Nous restons à votre disposition pour tout justificatif.

<signature du cabinet>
```

Retire les rubriques vides. Le total réclamé ne contient que ce qui est certain. Restent hors du courrier : les rapprochements à confirmer, les commissions reportées, les contrats sans commission due ce mois-ci, les frais sans montant prévu. Demande au courtier si chaque contrat réclamé est toujours en vigueur. Avant de réclamer un non payé, demande si le grossiste a envoyé un état des commissions annulées ou reportées pour la période : un contrat qui y figure sort de la réclamation. Sans cet état, signale au courtier qu'un non payé peut être une commission reportée pour impayé. Les commissions versées après résiliation et les lignes absentes du portefeuille sont signalées au courtier dans un paragraphe séparé, pour qu'il décide quoi en dire. Rien ne part : le courtier relit, corrige et envoie.

## 9. Où en est chaque contrat

Une absence sur un bordereau n'est pas encore une erreur du grossiste. Donne un statut à chaque contrat :

| Statut | Quand | Ce que tu fais |
|---|---|---|
| Pas encore dû | Selon le délai de versement, la commission doit figurer sur un bordereau plus récent que ceux que tu as | Écris le mois prévu |
| Bordereau à fournir | Le bordereau où elle devait figurer existe mais n'a pas été donné | On ne sait pas : demande-le, ne conclus rien |
| À vérifier | Première absence, sur le bordereau où elle devait figurer ; ou date d'effet manquante, délai inconnu. Un numéro douteux va dans « à confirmer » (§ 2), pas ici | Calcule le montant attendu ; question au grossiste, hors du total réclamé |
| À réclamer | Mois de commission absent du bordereau où il devait figurer et non payé par le suivant, lus tous les deux, même si le suivant paie son propre mois ; numéro sûr ; pas de commission reportée | Calcule chaque mois manquant. Dès qu'un mois est à réclamer, les mois du même contrat qui manquent à la suite, chacun sur son propre bordereau, le sont également, sans attendre un bordereau de plus |
| Annoncé | Commission lue sur un bordereau | Attends le virement |
| Payé | Virement donné par le courtier, du même émetteur, égal au total du bordereau | Rien |

- **Seuls « à vérifier » et « à réclamer » comptent dans la case des non payés.** « Pas encore dû » et « bordereau à fournir » restent à part, hors de son total.
- **Délai de versement** : sa durée et son point de départ (effet, signature, encaissement de la prime) se lisent dans la convention ou chez le courtier. Exemple de règle qu'on peut y lire : bordereau du mois qui suit la date d'effet, un mois de plus quand l'effet tombe en fin de mois. Chaque assureur a le sien.
- **Délai inconnu** : pour un contrat dont la date d'effet précède le bordereau de moins de trois mois, écris « à vérifier, délai inconnu » et demande-le. Avec plusieurs bordereaux, tu peux l'observer sur les contrats déjà payés ; présente-le comme une observation, pas comme la règle.
- **Date d'effet différente sur le bordereau** : signale-la et recalcule le mois prévu avec celle du bordereau.
- **Rattrapage** : un bordereau peut payer deux mois d'un coup, sur une ou deux lignes. Compare le total aux mois manquants avant de parler d'un autre taux, puis sors de la liste les seuls mois payés. Si le bordereau suivant ne paie que son propre mois, le mois manquant est à réclamer. De même pour un contrat payé un mois sur deux.
- **Virement** : compare-le au total du bordereau ; si le total imprimé diffère de la somme des lignes, compare-le aux deux. S'il diffère, écris les deux montants et l'écart, et demande s'il regroupe plusieurs bordereaux. Une date de paiement imprimée ne prouve pas le paiement.

## 10. Les frais de dossier et de courtage

Compare-les seulement aux frais prévus (colonne facultative `frais_prevus`, ou liste du courtier), dans un total séparé des commissions :

- **conformes**, **versés en partie**, **absents** (pas de ligne, ou 0,00 sur le bordereau), ou **reçus sans montant prévu** ;
- dans le portefeuille, une case vide ou à 0 veut dire « non renseigné » : n'en conclus pas que le grossiste a trop versé ;
- lis dans la convention qui les encaisse et quand ils sont reversés. Si le cabinet les facture lui-même au client, le grossiste ne doit rien. Si la convention prévoit plusieurs versements, un versement partiel n'est pas un écart ;
- les statuts du § 9 s'appliquent : des frais absents pour la première fois sont à vérifier ; un versement partiel est à réclamer seulement si la convention prévoit un seul versement. Convention muette : à vérifier ;
- ne compense pas un manque par des frais reçus sans montant prévu, et ne compte pas les frais pas encore dus.

**Avance de frais** : certains assureurs versent les frais avant la commission, avec un avis et un virement séparés.

- Si l'avis est un cumul, le virement du mois ne paie que la différence avec l'avis précédent : demande les deux avis.
- Un contrat qui disparaît de l'avis sans que ses frais figurent sur un bordereau : avance peut-être reprise, à vérifier.
- Si le bordereau montre ensuite les frais puis les annule (colonne « avance »), ils ont en principe déjà été avancés : ni oubli ni second paiement, à vérifier sur l'avis et son virement.

## 11. Est-ce le bon document ?

À faire avant toute lecture du détail :

- **Destinataire** : compare le nom du courtier écrit sur le document à la fiche cabinet, aux autres bordereaux ou à ce que dit le courtier. Même nom, autre code : continue et signale-le. Autre nom : arrête-toi et demande si c'est un ancien nom ou une autre société du cabinet. Aucun destinataire écrit, ou nom du cabinet inconnu : dis-le en une ligne et continue. Si c'est un autre cabinet, n'utilise pas le document et n'en cite rien (ni contrat, ni client, ni montant). Conseille de le supprimer et de prévenir l'expéditeur ; propose le mail.
- **Plusieurs codes chez un même assureur** : il y a souvent un bordereau par code. Cherche un contrat sur tous les codes avant de le dire absent, et demande les bordereaux qui manquent.
- **Doublon** : même émetteur, même période, même code et même total : ne le compte qu'une fois. Même période et autre total : demande si l'un remplace l'autre (bordereau rectificatif) avant de les additionner.
- **Mois** : le mois du nom de fichier peut être celui du paiement. Prends la période écrite dans le document.
