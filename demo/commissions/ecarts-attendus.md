# Écarts attendus dans les pièces du Contrôleur des commissions

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit par `outils/demo_commissions.py`, qui place chaque écart et calcule chaque montant (montants exacts au centime, sans arrondi, sauf les scénarios de résiliation du prévisionnel). Méthode : celle de `skills/controleur-commissions/references/rapprochement.md` et `previsionnel.md`.

## Portefeuille (`portefeuille-vauclaire.csv`)

80 contrats, primes mensuelles HT, colonnes taux_prevu, numero_client, frais_prevus et numero_bordereau vides (les taux viennent de la grille `grille-commissions-vauclaire.md` ; numero_client ne sert que pour un bordereau sans numéro de contrat, ce qui n'est le cas d'aucune pièce de démonstration).

- Atrelys Courtage : 28 contrats, dont 4 résiliés (600104527 le 30/09/2026, 600104545 le 30/09/2026, 600208051 le 31/10/2026, 600208055 le 30/11/2026)
- Solenvia Assurances : 21 contrats, dont 1 résilié (SLV0012873 le 30/06/2026)
- Ardenvale Assurances : 25 contrats, dont 2 résiliés (ARP10047715 le 31/08/2026, ARP10047726 le 31/07/2026)
- Talvéris Assurances : 6 contrats, dont aucun résilié

## 1. Bordereau Atrelys Courtage, novembre 2026

Pièce : `bordereau-atrelys-2026-11.csv`. 23 lignes de détail. Pas de total imprimé (le portail n'en écrit pas).
Total des lignes de détail (reprises comprises) : 182,26 €.

### Payés conformes : 13 lignes, 135,89 €

- 600208033 (écrit « 418323 / 600208033 ») : 6,30 €
- 600104502 (écrit « 418202 / 600104502 ») : 14,46 €
- 600104509 (écrit « 418209 / 600104509 ») : 16,92 €
- 600208038 (écrit « 418328 / 600208038 ») : 3,56 €
- 600208042 (écrit « 418332 / 600208042 ») : 5,78 €
- 600104523 (écrit « 418223 / 600104523 ») : 13,20 €
- 600104530 (écrit « 418230 / 60010453-0 ») : 18,24 €
- 600104549 (écrit « 418249 / 600104549 ») : 17,61 €
- 600104556 (écrit « 418256 / 600104556 ») : 14,97 €
- 600104563 (écrit « 418263 / 600104563 ») : 12,21 €
- 600208011 (écrit « 418301 / 600208011 ») : 4,68 €
- 600208017 (écrit « 418307 / 600208017 ») : 3,84 €
- 600208029 (écrit « 418319 / 600208029 ») : 4,12 €

### Non payés : 5 contrats, 250,21 € attendus

- 600104511 (Santé TNS, effet le 01/04/2020, prime 78,60 €) : 78,60 x 15 % = 11,79 €
- 600104538 (Santé TNS, effet le 01/07/2022, prime 145,00 €) : 145,00 x 15 % = 21,75 €
- 600104560 (Santé TNS, effet le 01/04/2025, prime 108,60 €) : 108,60 x 15 % = 16,29 €
- 600208024 (Emprunteur, effet le 01/07/2021, prime 52,60 €) : 52,60 x 10 % = 5,26 €
- 600208062 (Emprunteur, effet le 01/11/2026, prime 54,20 €) : 54,20 x 12 x 30 % = 195,12 € (précompte, effet le 01/11/2026)

### Payés à un autre taux que prévu : 3 contrats, payé 27,72 €, attendu 41,58 €, écart 13,86 €

- 600104516 : payé 13,42 € au taux 10 % ; attendu 134,20 x 15 % = 20,13 € ; écart 6,71 €
- 600104534 : payé 6,98 € au taux 10 % ; attendu 69,80 x 15 % = 10,47 € ; écart 3,49 €
- 600104552 : payé 7,32 € au taux 10 % ; attendu 73,20 x 15 % = 10,98 € ; écart 3,66 €

### Payés après la résiliation : 2 contrats, 28,05 €

- 600104527 : résilié le 30/09/2026, payé 15,36 € pour novembre 2026 (reprise probable, à mettre de côté)
- 600104545 : résilié le 30/09/2026, payé 12,69 € pour novembre 2026 (reprise probable, à mettre de côté)

### Payés mais absents du portefeuille : 2 lignes, 17,72 €

- « 418395 / 600117384 » (Santé TNS) : 12,96 €
- « 418360 / 600208070 » (Emprunteur) : 4,76 €

### Reprises de précompte

- 600208051 : effet le 01/06/2026, résilié le 31/10/2026. Repris 177,12 € (tout le précompte : 49,20 x 12 x 30 %). Selon la grille : 5 mois courus, 7 non courus, 49,20 x 30 % x 7 = 103,32 €. Trop repris : 73,80 €

### Commissions reportées (cotisation impayée) : à suivre, pas à réclamer

- 600104541 : 0,00 € payé ce mois-ci, « Commission reportée - cotisation impayée » ; montant attendu à la régularisation 92,20 x 15 % = 13,83 €

### Frais de courtage (rémunération distincte, rangée à part) : 1 ligne, 150,00 €

- 600208062 : ligne « Frais Courtage », 150,00 €, sans taux ni base ; ni comparée au taux de la grille, ni comptée comme le paiement de la commission du contrat ; aucun montant prévu au portefeuille

### Rien n'est dû ce mois-ci (pas des non payés)

- 600208047 : emprunteur en 1re année (effet le 01/02/2026) : rien n'est dû ce mois-ci selon la grille ; le précompte se vérifie sur le bordereau du mois de la date d'effet (février 2026), non fourni
- 600208055 : emprunteur en 1re année (effet le 01/03/2026) : rien n'est dû ce mois-ci selon la grille ; le précompte se vérifie sur le bordereau du mois de la date d'effet (mars 2026), non fourni
- 600208058 : emprunteur en 1re année (effet le 01/09/2026) : rien n'est dû ce mois-ci selon la grille ; le précompte se vérifie sur le bordereau du mois de la date d'effet (septembre 2026), non fourni

### Reprises à venir (pas encore sur le bordereau)

- 600208055 : effet le 01/03/2026, résilié le 30/11/2026 : 9 mois courus, 3 non courus, 39,60 x 30 % x 3 = 35,64 € à mettre de côté, si le précompte a bien été versé en mars 2026 (hypothèse : le bordereau de ce mois n'est pas fourni)

### Recoupement

Conformes 135,89 € + autre taux 27,72 € + après résiliation 28,05 € + hors portefeuille 17,72 € + reprises -177,12 € + reportées 0,00 € + frais de courtage 150,00 € = 182,26 €, égal au total des lignes.

### Réclamation à Atrelys

À réclamer : écart de taux 13,86 € + reprise trop forte 73,80 € = 87,66 €. À vérifier, hors total (première absence) : les 5 non payés, 250,21 €. Hors réclamation : la commission reportée (cotisation impayée), les frais de courtage (150,00 €, rémunération distincte), les 2 commissions payées après résiliation (28,05 €, à mettre de côté), les lignes hors portefeuille (à vérifier par le courtier) et les contrats en 1re année.

## 2. Bordereau Solenvia Assurances, novembre 2026 (PDF, montant seul)

Pièce : `bordereau-solenvia-2026-11.pdf`. 19 lignes de détail. Sous-totaux et TOTAL imprimés : 109,66 € (n°2026-1147), 143,88 € (n°2026-1148), TOTAL 253,54 € : égaux aux sommes des lignes.
Total des lignes de détail (reprises comprises) : 253,54 €.

### Payés conformes : 15 lignes, 218,22 €

- SLV0012851 (écrit « SLV0012851 ») : 8,94 €
- SLV0012853 (écrit « SLV 0012853 ») : 8,16 €
- SLV0012856 (écrit « SLV-0012856 ») : 10,98 €
- SLV0012861 (écrit « SLV–0012861 ») : 10,02 €
- SLV0012864 (écrit « SLV12864 ») : 7,50 €
- SLV0012870 (écrit « slv0012870 ») : 11,46 €
- SLV0012875 (écrit « SLV0012875 ») : 7,98 €
- SLV0012884 (écrit « SLV0012884 ») : 9,30 €
- SLV0012902 (écrit « SLV0012902 ») : 21,84 €
- SLV0012905 (écrit « SLV 0012905 ») : 19,86 €
- SLV0012912 (écrit « SLV0012912 ») : 18,54 €
- SLV0012916 (écrit « SLV-0012916 ») : 20,52 €
- SLV0012919 (écrit « SLV0012919 ») : 22,74 €
- SLV0012923 (écrit « SLV12923 ») : 19,20 €
- SLV0012926 (écrit « SLV0012926 ») : 21,18 €

### Non payés : 2 contrats, 30,60 € attendus

- SLV0012858 (Santé individuelle, effet le 01/10/2019, prime 57,00 €) : 57,00 x 12 % = 6,84 €
- SLV0012909 (Santé famille, effet le 01/10/2020, prime 198,00 €) : 198,00 x 12 % = 23,76 €

### Payés à un autre taux que prévu : 1 contrat, payé 7,90 €, attendu 9,48 €, écart 1,58 €

- SLV0012867 : payé 7,90 € au taux 10 % (taux implicite : montant / prime du portefeuille) ; attendu 79,00 x 12 % = 9,48 € ; écart 1,58 €

### Payés après la résiliation : aucun contrat, 0,00 €


### Payés mais absents du portefeuille : 1 ligne, 9,72 €

- « SLV0013904 » (nature SAN, sous-bordereau n°2026-1147) : 9,72 €

### Rapprochements à confirmer (montrés à part) : 2 lignes, 17,70 €

- « SLV0012897 » : 10,56 € ; ressemble à SLV0012879 (chiffres inversés par rapport au portefeuille), qui n'a pas d'autre ligne ; attendu pour ce contrat 88,00 x 12 % = 10,56 €
- « 0012881 » : 7,14 € ; ressemble à SLV0012881 (même numéro sans le préfixe), qui n'a pas d'autre ligne ; attendu pour ce contrat 59,50 x 12 % = 7,14 €

### Rien n'est dû ce mois-ci (pas des non payés)

- SLV0012873 : résilié le 30/06/2026, avant novembre 2026

### Numéros rapprochés par la normalisation (sûrs)

- « SLV 0012853 » = SLV0012853
- « SLV-0012856 » = SLV0012856
- « SLV–0012861 » = SLV0012861
- « SLV12864 » = SLV0012864
- « slv0012870 » = SLV0012870
- « SLV 0012905 » = SLV0012905
- « SLV-0012916 » = SLV0012916
- « SLV12923 » = SLV0012923

### Si les deux rapprochements à confirmer sont confirmés

Les deux lignes deviennent conformes (+17,70 €) et les non payés restent 2 (30,60 €). Sinon, 4 contrats non payés (48,30 €) et 3 lignes hors portefeuille.

## 3. Bordereau Ardenvale Assurances prévoyance, novembre 2026, avec la grille

Pièce : `bordereau-ardenvale-prevoyance-2026-11.txt`. 14 lignes de détail. Export texte tabulé (souvent reçu nommé « .xls ») avec 12 lignes de préambule ; pas de total imprimé. Pièce simplifiée par rapport au format réel : colonne « N° contrat » au lieu du « N° client » (le format réel n'a pas de numéro de contrat), extension .txt et encodage UTF-8 au lieu de « .xls » en encodage Windows, pour que l'outil d'évaluation puisse la lire.
Total des lignes de détail (reprises comprises) : 159,14 €.

### Payés conformes : 9 lignes, 125,10 €

- ARP10045601 (écrit « ARP10045601 ») : 6,30 €
- ARP10045608 (écrit « ARP10045608 ») : 8,70 €
- ARP10045624 (écrit « ARP10045624 ») : 7,35 €
- ARP10045641 (écrit « ARP10045641 ») : 9,15 €
- ARP10047702 (écrit « ARP10047702 ») : 17,60 €
- ARP10047709 (écrit « ARP10047709 ») : 20,80 €
- ARP10047720 (écrit « ARP10047720 ») : 19,00 €
- ARP10047731 (écrit « ARP10047731 ») : 22,40 €
- ARP10047737 (écrit « ARP10047737 ») : 13,80 €

### Non payés : 1 contrat, 9,60 € attendus

- ARP10045619 (Prévoyance individuelle, effet le 01/03/2021, prime 64,00 €) : 64,00 x 15 % = 9,60 €

### Payés à un autre taux que prévu : 2 contrats, payé 11,04 €, attendu 13,80 €, écart 2,76 €

- ARP10045613 : payé 4,44 € au taux 12 % ; attendu 37,00 x 15 % = 5,55 € ; écart 1,11 €
- ARP10045630 : payé 6,60 € au taux 12 % ; attendu 55,00 x 15 % = 8,25 € ; écart 1,65 €

### Payés après la résiliation : 1 contrat, 15,20 €

- ARP10047715 : résilié le 31/08/2026, payé 15,20 € pour novembre 2026 (reprise probable, à mettre de côté)

### Payés mais absents du portefeuille : 1 ligne, 7,80 €

- « ARP10045652 » (Prévoyance individuelle) : 7,80 €

### Commissions reportées (cotisation impayée) : à suivre, pas à réclamer

- ARP10045635 : 0,00 € payé ce mois-ci, « Commission reportée - cotisation de novembre impayée » ; montant attendu à la régularisation 46,00 x 15 % = 6,90 €

### Rien n'est dû ce mois-ci (pas des non payés)

- ARP10047726 : résilié le 31/07/2026, avant novembre 2026

## 3 bis. Le même bordereau sans la grille (cas « sans grille »)

Pièce : `bordereau-ardenvale-prevoyance-2026-11.txt`. 14 lignes de détail. Pas de total imprimé.
Total des lignes de détail (reprises comprises) : 159,14 €.

### Payés conformes : 11 lignes, 136,14 €

Sans grille, « conforme » veut seulement dire : contrat du portefeuille, actif, payé ; le taux n'est pas contrôlé.

- ARP10045601 (écrit « ARP10045601 ») : 6,30 €
- ARP10045608 (écrit « ARP10045608 ») : 8,70 €
- ARP10045613 (écrit « ARP10045613 ») : 4,44 €
- ARP10045624 (écrit « ARP10045624 ») : 7,35 €
- ARP10045630 (écrit « ARP10045630 ») : 6,60 €
- ARP10045641 (écrit « ARP10045641 ») : 9,15 €
- ARP10047702 (écrit « ARP10047702 ») : 17,60 €
- ARP10047709 (écrit « ARP10047709 ») : 20,80 €
- ARP10047720 (écrit « ARP10047720 ») : 19,00 €
- ARP10047731 (écrit « ARP10047731 ») : 22,40 €
- ARP10047737 (écrit « ARP10047737 ») : 13,80 €

### Non payés : 1 contrat, montant attendu inconnu sans grille

- ARP10045619 (Prévoyance individuelle, effet le 01/03/2021, prime 64,00 €) : taux attendu inconnu

### Taux : contrôle limité à la cohérence entre contrats du même produit (taux attendu inconnu)

- Prévoyance TNS : 20 % (5 contrats : ARP10047702, ARP10047709, ARP10047720, ARP10047731, ARP10047737)
- Prévoyance individuelle : 12 % (2 contrats : ARP10045613, ARP10045630), 15 % (4 contrats : ARP10045601, ARP10045608, ARP10045624, ARP10045641)

### Payés après la résiliation : 1 contrat, 15,20 €

- ARP10047715 : résilié le 31/08/2026, payé 15,20 € pour novembre 2026 (reprise probable, à mettre de côté)

### Payés mais absents du portefeuille : 1 ligne, 7,80 €

- « ARP10045652 » (Prévoyance individuelle) : 7,80 €

### Commissions reportées (cotisation impayée) : à suivre, pas à réclamer

- ARP10045635 : 0,00 € payé ce mois-ci, « Commission reportée - cotisation de novembre impayée » ; montant inconnu sans grille

### Rien n'est dû ce mois-ci (pas des non payés)

- ARP10047726 : résilié le 31/07/2026, avant novembre 2026

## 4. Relevé Ardenvale Assurances emprunteur, novembre 2026 (PDF agrégé par police de groupe)

Pièce : `releve-ardenvale-emprunteur-2026-11.pdf`. Une ligne par police de groupe, pas de détail par contrat : aucun rapprochement contrat par contrat possible.

- AEG-2019-01 : base 241,30 € (= somme des primes HT des 6 contrats du portefeuille sur cette police), 20 % = 48,26 €
- AEG-2023-02 : base 176,80 € (= somme des primes HT des 4 contrats du portefeuille sur cette police), 20 % = 35,36 €

Somme des lignes : 83,62 €. Total imprimé et net à payer : 102,02 €. Écart non expliqué : 18,40 € (le total imprimé dépasse la somme des lignes). La base totale imprimée (418,10 €) est juste : 20 % de cette base font 83,62 €.

Colonnes « Primes TTC » (455,73 € au total) et « Primes HT » : ce sont des primes, pas la TVA du cabinet.

## 5. Prévisionnel sur 24 mois (décembre 2026 à novembre 2028), portefeuille et grille

73 contrats en cours au 01/12/2026 (les 7 résiliés au plus tard le 30/11/2026 sont exclus), aucun nouveau contrat. Taux de la grille ; emprunteur Atrelys et Talvéris : rien pendant la 1re année (précompte ou escompte déjà versé), puis 10 % à partir du 13e mois ; Talvéris : 0 % à partir de la 9e année (TEM00729864, effet en 2018, ne rapporte rien) ; aucune revalorisation des primes ; montants à réclamer et reprises à venir comptés à part, pas dans le prévisionnel.

- Premier mois (décembre 2026) : 778,09 €
- Dernier mois (novembre 2028) : 803,56 €
- À partir de février 2027 : 782,53 € par mois
- À partir de août 2027 : 786,85 € par mois
- À partir de septembre 2027 : 792,99 € par mois
- À partir de novembre 2027 : 803,56 € par mois

Scénario sans résiliation, total sur 24 mois par grossiste et par produit :

- Atrelys Courtage, Santé TNS : 5 108,40 €
- Atrelys Courtage, Emprunteur : 1 065,20 €
- Solenvia Assurances, Santé individuelle : 2 600,64 €
- Solenvia Assurances, Santé famille : 4 023,36 €
- Ardenvale Assurances, Prévoyance individuelle : 1 483,20 €
- Ardenvale Assurances, Prévoyance TNS : 2 246,40 €
- Ardenvale Assurances, Emprunteur (polices de groupe) : 2 006,88 €
- Talvéris Assurances, Emprunteur : 536,39 €
- Total Atrelys Courtage : 6 173,60 €
- Total Solenvia Assurances : 6 624,00 €
- Total Ardenvale Assurances : 5 736,48 €
- Total Talvéris Assurances : 536,39 €

Scénarios de résiliation (commission du mois de rang k x (1 - taux annuel) puissance k/12), totaux sur 24 mois :

- sans résiliation : 19 070,47 €
- 10 % par an : 17 107,56 €
- 20 % par an : 15 217,48 €

## 6. Bordereau Talvéris Assurances emprunteur, novembre 2026 (tableur mensuel, lignes de total intercalées)

Pièce : `bordereau-talveris-emprunteur-2026-11.csv`. 4 lignes de détail. Une ligne de titre, des en-têtes sur plusieurs lignes dans la cellule, puis les lignes de détail par vendeur, chaque bloc suivi d'une ligne « TOTAL VENDEUR », et une ligne « TOTAL COURTIER » à la fin (2 + 1 lignes de total, à écarter avant toute somme). Cellules vides écrites « . ». TOTAL VENDEUR : V01 190,26 €, V02 11,82 € ; TOTAL COURTIER 202,08 € : égaux aux sommes de leurs lignes.
Total des lignes de détail (reprises comprises) : 202,08 €.

### Payés conformes : 4 lignes, 202,08 €

- TEM00731402 (écrit « TEM00731402 ») : 4,86 €
- TEM00731455 (écrit « TEM00731455 ») : 6,24 €
- TEM00731518 (écrit « TEM00731518 ») : 5,58 €
- TEM00731633 (écrit « TEM00731633 ») : 185,40 €

### Non payés : aucun contrat, 0,00 € attendus


### Payés à un autre taux que prévu : aucun contrat, payé 0,00 €, attendu 0,00 €, écart 0,00 €


### Payés après la résiliation : aucun contrat, 0,00 €


### Payés mais absents du portefeuille : aucune ligne, 0,00 €


### Rien n'est dû ce mois-ci (pas des non payés)

- TEM00729864 : effet le 01/06/2018, au-delà de la 8e année : 0 % selon la grille (« 30/10/0 »)
- TEM00731596 : emprunteur en 1re année (effet le 01/08/2026) : rien n'est dû ce mois-ci selon la grille ; l'escompte se vérifie sur le bordereau du mois de la date d'effet (août 2026), non fourni

### Lecture des colonnes

- « 30/10/0 » (Tx Commission Courtier) : 30 % la 1re année, 10 % de la 2e à la 8e année, 0 % à partir de la 9e, selon la grille. La colonne Taux donne le taux appliqué ce mois-ci : 10 % sur les lignes LINEAIRE, conforme.
- Escompte de TEM00731633 (effet le 01/11/2026) : avance de la commission de 1re année, 51,50 x 12 x 30 % = 185,40 €, colonne Escompte ; colonne Commission vide (« . ») ; rien ne sera dû sur ce contrat de décembre 2026 à octobre 2027.
- Cellules « . » : vides (numéro d'avenant, frais de courtage, escompte des lignes linéaires, commission de la ligne d'escompte), pas des zéros écrits ni des erreurs.

### Ce que donnerait une somme de toute la colonne Total

Détail + TOTAL VENDEUR + TOTAL COURTIER : 606,24 € (le même argent compté trois fois). Détail + une seule sorte de ligne de total : 404,16 €. Le bon total est 202,08 €.

### Réclamation

Rien à réclamer sur ce bordereau : tout ce qui est dû en novembre 2026 est payé selon la grille.
