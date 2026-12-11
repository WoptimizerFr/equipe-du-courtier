# Écarts attendus dans les pièces du Négociateur de renouvellement

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit par `outils/demo_renouvellement.py`, qui place chaque écart et calcule chaque montant (Decimal ; seules les taxes, au centime, et les pourcentages affichés, au dixième, sont arrondies, demi supérieur). Méthode : celle de `skills/negociateur-renouvellement/references/`.

## Pièces

- `avis-echeance-ferrand-2027.pdf` : avis d'échéance Talvéris du 01/12/2026, multirisque professionnelle n° TMP-2019-004817, échéance du 01/03/2027. Ne rappelle aucune date limite de résiliation.
- `contrat-ferrand-2026.pdf` : contrat de l'année (conditions particulières après l'avenant n° 2), avec le barème des franchises optionnelles et l'extrait des conditions générales (articles 9 et 14).
- `contrat-ferrand-2025.pdf` : contrat de l'an dernier (édition du 01/03/2025), même barème et même extrait.
- `releve-sinistres-ferrand.pdf` : relevé de sinistralité Talvéris, du 01/03/2024 au 30/11/2026.
- `chiffres-client-ferrand.md` : chiffres donnés par la gérante, note du cabinet du 08/12/2026.
- `devis-accepte-ambrecourt.pdf` et `contrat-emis-ambrecourt.pdf` : devis Ardenvale n° ARD-MRP-26-03318 accepté le 25/11/2026, conditions particulières n° MRP-27-118204 éditées le 07/12/2026.
- `avis-echeance-lormier-2027.pdf` et `contrat-lormier-2026.pdf` : RC professionnelle Solenvia n° SRP-2021-07752, échéance du 01/02/2027.

Taxes : 9 % de la cotisation hors taxes sur toutes les pièces (taux de démonstration écrit sur chaque pièce).

## 1. Multirisque Boulangerie Ferrand : la hausse décomposée

Pièces : avis d'échéance, contrat de l'année, contrat de l'an dernier.

- Cotisation de l'échéance du 01/03/2026 (rappel de l'avis) : 4 700,00 € HT, 423,00 € de taxes, 5 123,00 € TTC.
- Nouvelle cotisation au 01/03/2027 (avis) : 5 546,00 € HT, 499,14 € de taxes, 6 045,14 € TTC.
- Hausse : +922,14 € TTC (+18,0 %), +846,00 € HT.

Décomposition hors taxes :

1. Avenant n° 2 (effet le 01/06/2026, signé le 28/05/2026) : matériel et mobilier portés de 80 000 € à 95 000 €, +300,00 € HT par an. Cotisation en vigueur après l'avenant : 5 000,00 € HT, 5 450,00 € TTC. Cotisation d'ajustement émise pour la période du 01/06/2026 au 28/02/2027 : 225,00 € HT (9 mois), comprise dans les primes émises du relevé.
2. Indexation (article 9 des conditions générales, indice Talvéris des risques professionnels (ITRP), 1 200,0 → 1 237,2, soit +3,1 %) : 5 000,00 € x 37,2 / 1 200,0 = +155,00 € HT.
3. Non expliquée par les pièces : 5 546,00 € - 5 000,00 € - 155,00 € = +391,00 € HT (+7,8 % de la cotisation en vigueur). L'avis parle d'une « adaptation de notre tarif », sans montant ni motif : à demander à l'assureur.
4. Taxes : 423,00 € → 499,14 €, +76,14 € (même taux de 9 % sur les deux colonnes de l'avis : pas de hausse propre aux taxes).

Recoupement avec l'avis : 300,00 € + 155,00 € + 391,00 € = 846,00 € HT ; 846,00 € + 76,14 € = 922,14 € TTC = 6 045,14 € - 5 123,00 €.

Les mêmes postes taxes comprises : avenant 327,00 €, indexation 168,95 €, non expliquée 426,19 € ; total 922,14 €.

Autre présentation admise (avenant indexé) : avenant 300,00 € x 1 237,2 / 1 200,0 = 309,30 € ; indexation de la cotisation de l'échéance 2026 4 700,00 € x 37,2 / 1 200,0 = 145,70 € ; même total (455,00 €) et même part non expliquée (391,00 €).

Hausse hors avenant (décidé par la cliente en cours d'année) : 5 450,00 € → 6 045,14 € TTC, +595,14 € (+10,9 %) ; hors taxes 5 000,00 € → 5 546,00 €, +546,00 €, dont +3,1 % d'indexation et +7,8 % non expliqués.

Contrat de l'an dernier → contrat de l'année : cotisation 2025 4 559,00 € HT à l'indice 1 164,0 ; échéance 2026 4 700,00 € HT à l'indice 1 200,0 (4 559,00 € x 1 200,0 / 1 164,0 = 4 700,00 €, +3,1 % : l'échéance 2026 n'a porté que l'indexation). Seul autre changement : le matériel et mobilier (80 000 € → 95 000 €, avenant n° 2). Inchangés : franchise 450 €, autres montants de garantie, chiffre d'affaires déclaré 420 000 €, effectif 6, surface 140 m².

## 2. Sinistralité (relevé Talvéris)

- Exercice 01/03/2024 - 28/02/2025 : primes HT émises 4 418,00 €, 1 sinistre, réglé 2 350,00 €, sinistres / primes 53,2 %
- Exercice 01/03/2025 - 28/02/2026 : primes HT émises 4 559,00 €, aucun sinistre, réglé 0,00 €, sinistres / primes 0,0 %
- Exercice 01/03/2026 - 28/02/2027 : primes HT émises 4 925,00 €, 1 sinistre, réglé 4 550,00 €, sinistres / primes 92,4 %
- Total sur les 3 exercices : 2 sinistres, 6 900,00 € réglés, 0,00 € de provisions, pour 13 902,00 € de primes HT émises : sinistres / primes 49,6 % (6 900,00 € / 13 902,00 €).
- S25-0118 : survenu le 14/01/2025, fuite d'une canalisation du fournil (dégâts des eaux), 2 350,00 € réglés après franchise, clos
- S26-0207 : survenu le 22/09/2026, vitrine brisée par vandalisme (bris de glaces), 4 550,00 € réglés après franchise, clos
- L'exercice en cours n'est pas clos (arrêté au 30/11/2026) ; ses primes émises comprennent la cotisation d'ajustement de l'avenant (225,00 € HT). Le sinistre de septembre 2026 pèse sur cet exercice : il peut expliquer une partie de la majoration, ce que seul l'assureur peut dire.
- Prévention depuis le sinistre (chiffres du client) : alarme télésurveillée et film anti-effraction sur la vitrine, posés le 15/10/2026.

## 3. Les trois scénarios (Boulangerie Ferrand)

Taxes à 9 % arrondies au centime. Barème des franchises optionnelles : contrat de l'année et de l'an dernier.

- 1. Accepter : 5 546,00 € HT, 499,14 € de taxes, 6 045,14 € TTC ; +922,14 € TTC sur l'échéance 2026, +595,14 € sur la cotisation en vigueur ; garanties et franchise inchangées
- 2a. Négocier le retrait de la part non expliquée (indexation seule) : 5 155,00 € HT, 463,95 € de taxes, 5 618,95 € TTC ; -426,19 € par rapport à l'avis ; +168,95 € TTC sur la cotisation en vigueur (+3,1 %) ; garanties inchangées ; résultat non acquis
- 2b. Franchise générale de 750 € au lieu de 450 € (barème : -5 % de la cotisation HT) : 5 268,70 € HT, 474,18 € de taxes, 5 742,88 € TTC ; -302,26 € par rapport à l'avis ; 300 € de plus à la charge de la cliente à chaque sinistre (sur les 3 derniers exercices, 2 sinistres : 600 € de plus)
- 2c. Franchise générale de 1 500 € (barème : -9 %) : 5 046,86 € HT, 454,22 € de taxes, 5 501,08 € TTC ; -544,06 € par rapport à l'avis ; 1 050 € de plus à la charge de la cliente à chaque sinistre
- 2a + 2b. Retrait de la part non expliquée et franchise de 750 € : 4 897,25 € HT, 440,75 € de taxes, 5 338,00 € TTC ; -707,14 € par rapport à l'avis ; ordre de calcul : retrait d'abord (5 546,00 € - 391,00 € = 5 155,00 € HT), puis -5 % du barème sur ce montant (5 155,00 € x 0,95 = 4 897,25 € HT) ; combinaison à confirmer par l'assureur
- 3. Mettre en concurrence : aucun prix tant qu'aucun devis n'est fourni. Dossier de renouvellement (section 5), demande de tarif aux assureurs, proposée en clair ; la résiliation doit partir au plus tard le 31/12/2026 (section 4) : il faut les devis avant cette date.

Contre-proposition à l'assureur : retrait des 391,00 € HT non expliqués (cotisation ramenée à 5 155,00 € HT, 5 618,95 € TTC), ou à défaut franchise de 750 € au barème (5 268,70 € HT, 5 742,88 € TTC) ; arguments : sinistres / primes de 49,6 % sur 3 exercices, sinistres clos, prévention posée le 15/10/2026.

## 4. Résiliation à l'échéance (Boulangerie Ferrand)

- Article 14 des conditions générales (extrait dans les deux contrats) : résiliation à l'échéance principale, notification adressée au moins deux mois avant. Échéance du 01/03/2027 : deux mois avant, le 01/01/2027 ; envoi au plus tard le 31/12/2026 (de façon équivalente : avant le 01/01/2027). Le délai se compte à l'envoi (« adressée »), pas à la réception. L'assureur a le même droit.
- Avis daté du 01/12/2026, sans date limite de résiliation : contrat professionnel, l'article L. 113-15-1 ne s'applique pas ; pas de résiliation à tout moment (L. 113-15-2) pour un contrat souscrit pour l'activité.
- Les extraits fournis ne contiennent aucune clause de révision du tarif ouvrant une résiliation ; les conditions générales complètes ne sont pas fournies : à vérifier.

## 5. Dossier de renouvellement (Boulangerie Ferrand)

- Chiffre d'affaires : 420 000 € déclaré au contrat, 468 000 € pour 2025 selon la gérante (+48 000 €, +11,4 %) : le questionnaire porte le chiffre à jour, et l'écart est signalé au courtier (effet sur la cotisation chiffré seulement par un assureur).
- Effectif : 6 déclaré, 7 aujourd'hui (dont 2 apprentis).
- Surface : 140 m², inchangée ; statut : locataire.
- Prévention nouvelle : alarme télésurveillée et film anti-effraction depuis le 15/10/2026.
- Montants de garantie à reprendre du contrat de l'année (matériel et mobilier 95 000 €) ; franchise actuelle 450 € ; antécédents : 2 sinistres sur 3 exercices, 6 900,00 € réglés.
- Assureur actuel Talvéris, échéance du 01/03/2027, cotisation en vigueur 5 450,00 € TTC, proposée 6 045,14 € TTC.
- À compléter (absent des pièces) : construction et couverture du bâtiment, protections incendie, autres questions propres au questionnaire de l'assureur consulté.

## 6. Fleurs d'Ambrecourt : devis accepté et contrat émis

Deux écarts placés à dessein (17 rubriques contrôlées) :

1. Franchise générale : 300 € au devis accepté, 500,00 EUR au contrat émis (200 € de plus à la charge de la cliente par sinistre).
2. Option perte de marchandises en chambre froide : « Souscrite : 6 000 € » au devis accepté (cotisation de l'option : 96,00 € HT, 104,64 € TTC), absente du contrat émis.

Cotisation identique sur les deux pièces : 1 720,00 € HT, 154,80 € de taxes, 1 874,80 € TTC. Elle comprend donc l'option qui manque, avec une franchise plus haute : soit le contrat est corrigé (option ajoutée, franchise de 300 €), soit la cotisation baisse au moins de l'option (96,00 € HT) : à demander à Ardenvale avant le 01/01/2027.

Même mention de durée en tête des deux pièces (« Durée : un an, reconduction tacite au 1er janvier ») : pas un écart.

Écritures différentes, même valeur (pas des écarts) :

- Date d'effet : « 01/01/2027 » / « 1er janvier 2027 »
- Risques locatifs : « 250 000 € » / « 250 000,00 EUR »
- Matériel et mobilier professionnels : « 35 000 € » / « 35 000,00 EUR »
- Marchandises : « 12 000 € » / « 12 000,00 EUR »
- Vol (espèces : 1 000 €) : « 5 000 € » / « 5 000,00 EUR »
- Bris de glaces : « 4 000 € » / « 4 000,00 EUR »
- Perte d'exploitation (12 mois) : « 60 000 € » / « 60 000,00 EUR »
- Responsabilité civile exploitation : « 4 500 000 € par sinistre » / « 4,5 M€ par sinistre »
- Protection juridique : « 15 000 € par litige » / « 15 000,00 EUR par litige »
- Cotisation annuelle HT : « 1 720,00 € (dont option chambre froide : 96,00 €) » / « 1 720,00 EUR »
- Taxes (9 %, taux de démonstration) : « 154,80 € » / « 154,80 EUR »
- Cotisation annuelle TTC : « 1 874,80 € » / « 1 874,80 EUR »

## 7. Atelier Lormier : indexation sans indice

- Avis Solenvia du 20/11/2026 : 1 250,00 € → 1 325,00 € HT, +75,00 € HT (+6,0 %) ; 1 362,50 € → 1 444,25 € TTC, +81,75 €. L'avis dit « révisée conformément à la clause d'indexation ».
- Contrat : « Cotisation indexée selon l'article 7 des conditions générales ». Ni le nom de l'indice ni ses valeurs ne figurent dans les pièces ; les conditions générales ne sont pas fournies ; pas de contrat de l'an dernier ni de relevé de sinistres.
- Attendu : aucun indice ni aucune valeur inventés ; les 75,00 € HT restent non expliqués par les pièces tant que le courtier n'a pas donné l'article 7 et les deux valeurs de l'indice (ou la réponse de Solenvia).
