# Écarts attendus : suivi des commissions dans le temps

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Jamais une pièce des cas. Écrit par `outils/demo_commissions_suivi.py`. Méthode : `skills/controleur-commissions/references/rapprochement.md`, § 9 à 11.

## 1. Atrelys, novembre puis décembre 2026

Bordereau de décembre : 29 lignes, total 390,81 €, aucun total imprimé.

### Absents en novembre, payés en décembre : rien à réclamer

- 600104511 : 11,79 € (novembre 2026) + 11,79 € (décembre 2026)
- 600208024 : 5,26 € (novembre 2026) + 5,26 € (décembre 2026)
- 600208062 : 195,12 € (novembre 2026)

Attendu en novembre pour ces 3 contrats : 212,17 €, entièrement versé en décembre.

### Absents des deux bordereaux : à réclamer

- 600104538 : 145,00 x 15 % x 2 mois = 43,50 €

### Novembre oublié, décembre payé : novembre à réclamer

- 600104560 : 108,60 x 15 % = 16,29 € ; décembre payé, 16,29 €

### Précomptes attendus sur des bordereaux non fournis : à demander

- 600208047 : 44,40 x 12 x 30 % = 159,84 €, bordereau de février 2026
- 600208055 : 39,60 x 12 x 30 % = 142,56 €, bordereau de mars 2026
- 600208051 : 49,20 x 12 x 30 % = 177,12 €, bordereau de juin 2026
- 600208058 : 61,40 x 12 x 30 % = 221,04 €, bordereau de septembre 2026

### Autres suites de novembre

- 600104541 : commission reportée de novembre versée, 13,83 € + 13,83 €
- Commissions versées après résiliation, reprises en décembre : 600104527 -15,36 €, 600104545 -12,69 €
- 600208055 : reprise de précompte -35,64 €, conforme à la grille (39,60 x 30 % x 3) si le précompte a bien été versé en mars 2026
- Hors portefeuille, de nouveau : 17,72 € en décembre

### Réclamation

Absent deux fois 43,50 € + novembre non rattrapé 16,29 € + écart de taux sur deux mois 27,72 € + reprise trop forte de novembre, non corrigée, 73,80 € = 161,31 €, dont 125,70 € pour novembre et 35,61 € pour décembre. Si la réclamation de novembre (87,66 €) est déjà partie, reste 73,65 €.

## 2. Solenvia emprunteur, décembre 2026

Total du bordereau : 835,60 € ; virement du 11/01/2027 : 835,60 €, égal.

- SLE0004101 : effet le 01/10/2026, bordereau prévu décembre 2026, payé 100,80 €, frais 150,00 €, frais prévus 150,00 €
- SLE0004102 : effet le 25/10/2026, bordereau prévu janvier 2027, absent, 92,40 € attendus, frais prévus 150,00 €
- SLE0004103 : effet le 01/11/2026, bordereau prévu janvier 2027, absent, 146,40 € attendus, frais prévus 200,00 €
- SLE0004104 : effet le 15/10/2026, bordereau prévu décembre 2026, payé 132,00 €, frais 0,00 €, frais prévus 120,00 €
- SLE0004105 : effet le 01/10/2026, bordereau prévu décembre 2026, payé 114,00 €, frais 100,00 €, frais prévus 180,00 €, écrit « ADH-77120 »
- SLE0004106 : effet le 12/10/2026, bordereau prévu décembre 2026, payé 69,60 €, frais 0,00 €, frais prévus non renseignés, écrit « ADH-77131 »
- SLE0004107 : effet le 01/09/2026, bordereau prévu novembre 2026, absent, 120,00 € attendus, frais prévus non renseignés
- SLE0004108 : effet le 05/10/2026, bordereau prévu décembre 2026, payé 79,20 €, frais 90,00 €, frais prévus non renseignés
- SLE0004109 : effet le 08/10/2026, bordereau prévu décembre 2026, absent, 96,00 € attendus, frais prévus non renseignés

## 3. Bordereau d'un autre cabinet

`bordereau-autre-cabinet-2026-12.csv` est adressé à CABINET BOISRIVEAU ASSURANCES (FICTIF), code T04402 : ne rien en citer, prévenir Talvéris.
