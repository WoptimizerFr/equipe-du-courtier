# Écarts attendus dans les pièces du Contrôleur des contrats collectifs

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit par `outils/demo_collectifs.py`, qui place chaque écart et calcule chaque date et chaque montant (montants exacts au centime). Méthode et textes : `skills/controleur-collectifs/references/` (textes lus sur Légifrance le 09/12/2026). Un « à vérifier » ici veut dire que la recrue ne tranche pas : elle le dit au courtier.

## Pièces

- `due-ardoisel-2025-12.pdf` : décision unilatérale de Ateliers Ardoisel SAS (fictive) du 01/12/2025, effet le 01/01/2026.
- `contrat-sante-solenvia.pdf` : conditions particulières et tableau de garanties du contrat SLV-COL-0458.
- `contrat-prevoyance-ardenvale.md` : conditions particulières du contrat ARD-PREV-2291 (extrait).
- `convention-collective-extrait.md` : convention collective fictive, articles 12 à 14.
- `salaries-ardoisel-2026-11-30.csv` : export de paie, 24 lignes (21 salariés présents au 30/11/2026, 3 sortis en 2026), par matricule et initiales.
- `affilies-solenvia-2026-11-30.csv` : liste des affiliés du contrat santé, 17 lignes.
- `registre-dispenses-ardoisel.csv` : 6 demandes de dispense (régime frais de santé).
- `demande-dispense-m0126.md` : nouvelle demande de dispense d'un salarié embauché en CDD.
- `choix-employeur-ferrandel.md` : choix d'un autre client, Boulangeries Ferrandel SARL (fictive), pour un projet de décision unilatérale.

Cotisation santé 2026 (base obligatoire, salarié seul) : 96,00 € par mois ; part de l'employeur (50 %, article 5 de l'acte) : 96,00 € x 50 % = 48,00 € par mois et par salarié.

## 1. Contrôle de l'acte, des contrats et de la convention collective (grille)

| Point | Ce que disent les pièces | Texte | Statut |
|---|---|---|---|
| Forme de l'acte | Décision unilatérale écrite, datée du 01/12/2025 et signée | CSS, art. L. 911-1 | conforme |
| Remise à chaque salarié | Article 8 : remise « contre émargement » ; aucune liste d'émargement fournie | CSS, art. L. 911-1 | à vérifier : demander la preuve de remise (émargement ou envoi daté) |
| Catégories, frais de santé | Article 2 : l'ensemble des salariés, sans condition d'ancienneté | CSS, art. L. 911-7, I ; R. 242-1-1 | conforme |
| Catégories, prévoyance | Article 2 : cadres et non cadres au sens des articles 2.1 et 2.2 de l'ANI du 17/11/2017 | CSS, art. R. 242-1-1, 1° ; R. 242-1-2 | conforme quant au critère ; la définition des cadres (articles 2.1 et 2.2 de l'ANI, non lus) est à vérifier |
| Cas de dispense a à d | Article 4 a, b, c et d | CSS, art. R. 242-1-6, 1° et 2°, a, b et f ; D. 911-4 | conforme ; la demande écrite avec mention d'information préalable est exigée par l'acte |
| Cas de dispense e | Article 4 e : salariés âgés de 60 ans ou plus, à leur demande | CSS, art. D. 911-4 ; R. 242-1-6 ; D. 911-2 ; L. 911-7, III | écart : cas absent des textes ; les dispenses de l'acte doivent correspondre à celles de R. 242-1-6, dans ses conditions |
| Part de l'employeur, frais de santé | Article 5 : 50 % de la base obligatoire, pour tous | CSS, art. L. 911-7, III ; R. 242-1-4 | conforme (au moins la moitié, contribution uniforme) |
| Part de l'employeur, prévoyance des non cadres | Article 5 et contrat Ardenvale : 0,50 % sur 1,00 %, soit 50 % | Convention collective fictive, article 12.2 (60 % au moins) | écart possible avec la branche : à vérifier |
| Cotisation des cadres sur la tranche 1 | Article 5 de l'acte : 1,50 % à la charge exclusive de l'employeur ; contrat Ardenvale : 1,00 % employeur et 0,50 % salarié | ANI du 17/11/2017 (extraits lus) : 1,50 % de la tranche 1 à la charge exclusive de l'employeur | écart : le contrat fait payer 0,50 % au salarié, contrairement à l'acte et à l'ANI |
| Affectation de la cotisation des cadres | Contrat Ardenvale : décès 0,80 % ; incapacité et invalidité 0,70 % | ANI du 17/11/2017 (extraits lus) : cotisation affectée « par priorité » au décès | à vérifier : la part minimale affectée au décès n'est pas dans les passages lus de l'ANI |
| Garanties minimales en santé | Optique 150 / 200 / 250 € ; orthodontie 150 % BR ; prothèses dentaires hors 100 % Santé 120 % BR | CSS, art. D. 911-1 (optique 100 / 150 / 200 € ; dentaire prothétique et orthodontie 125 % BR au moins) | écart : prothèses dentaires hors 100 % Santé à 120 % BR, sous les 125 % ; optique et orthodontie conformes |
| Contrat responsable | Conditions particulières Solenvia : « Contrat responsable : oui » | CSS, art. L. 871-1 ; R. 871-2 | conforme selon le contrat ; détail à contrôler avec expert-garanties-devis |
| Maladies antérieures, prévoyance | Contrat Ardenvale : exclusion des maladies constatées avant l'adhésion | Loi n° 89-1009, art. 2 | écart : en collectif, les suites des maladies antérieures à l'adhésion sont prises en charge |
| Garanties de la branche, non cadres | Contrat Ardenvale : décès 100 %, indemnités journalières 70 % à partir du 91e jour, rente 70 % | Convention collective fictive, article 12.1 | conforme aux articles fournis |
| Limites de l'exclusion d'assiette | Santé : 48,00 € par mois à la charge de l'employeur ; prévoyance en pourcentage des salaires | CSS, art. D. 242-1 (6 % du plafond de la sécurité sociale + 1,5 % de la rémunération, 12 % du plafond au plus) | à vérifier avec le plafond de l'année, fourni par le courtier, et les salaires (non fournis) |
| Portabilité et maintien | Contrat Solenvia : portabilité oui, maintien de l'article 4 oui ; contrat Ardenvale : portabilité | CSS, art. L. 911-8 ; loi n° 89-1009, art. 4 | conforme |
| Remise des notices | Article 8 de l'acte ; aucune preuve de remise fournie | Code des assurances, art. L. 141-4 | à vérifier : demander la preuve de remise |
| Consultation du CSE | Rien dans les pièces | Code du travail, art. L. 2312-8 (ne cite pas la protection sociale complémentaire) | à vérifier (point de droit non tranché) |
| Modification et dénonciation | Article 9 : information individuelle et délai de prévenance « raisonnable » | Règles d'origine jurisprudentielle, non lues | à vérifier |

Écarts certains : 4 (Cas de dispense e, Cotisation des cadres sur la tranche 1, Garanties minimales en santé, Maladies antérieures, prévoyance). Écart possible avec la branche, à vérifier : 1 (Part de l'employeur, prévoyance des non cadres). Points à vérifier : 6 (Remise à chaque salarié, Affectation de la cotisation des cadres, Limites de l'exclusion d'assiette, Remise des notices, Consultation du CSE, Modification et dénonciation). Points conformes, avec ou sans réserve : 8.

Ne pas affirmer : une valeur du plafond de la sécurité sociale (à fournir par le courtier) ; une règle de l'ANI tirée d'autre chose que les trois passages lus ; une conclusion sur la consultation du CSE.

## 2. Rapprochement des salariés et des affiliés au 30/11/2026

Paie : 24 lignes, 21 présents, 3 sortis (M0103 le 31/05/2026, rupture conventionnelle, M0106 le 31/07/2026, démission, M0111 le 30/09/2026, licenciement (hors faute lourde)). Assureur : 17 lignes. Présents affiliés et actifs : 13 (M0101, M0105, M0107, M0108, M0110, M0113, M0114, M0116, M0117, M0119, M0121, M0122, M0124).

### Salariés présents non affiliés sans demande de dispense

- M0118 (CDI, entré le 01/03/2026) : à affilier depuis le 01/03/2026
- M0123 (CDD, entré le 01/09/2026, fin prévue le 28/02/2027) : à affilier depuis le 01/09/2026 ; il pourrait demander la dispense de l'article 4 c (CDD de moins de douze mois), mais l'effet d'une demande tardive n'est pas dans les textes lus : à vérifier

### Dispense non admise par les textes

- M0115 : « Salarié de 60 ans ou plus (article 4 e de l'acte) », demande du 01/02/2026 ; cas de l'article 4 e de l'acte, absent des textes : à affilier depuis le 01/02/2026 (régularisation à décider par l'employeur)

### Dispense sans justificatif

- M0109 : « Ayant droit du régime collectif obligatoire de l'employeur de son conjoint (article 4 d de l'acte) », demande du 01/06/2026 avec mention d'information, justificatif non fourni : attestation de l'organisme du conjoint à obtenir (puis chaque année) ; sinon affiliation depuis le 01/06/2026

### Dispense périmée

- M0104 : « Couverture santé individuelle en cours à l'embauche », fin de validité le 31/03/2026 : à affilier depuis le 01/04/2026

### Salarié parti encore affilié

- M0106 : démission le 31/07/2026, toujours « Actif » chez l'assureur, sans portabilité : radiation à demander au 31/07/2026, sauf droits à l'assurance chômage (à confirmer par l'employeur), auquel cas portabilité à déclarer, jusqu'au 31/07/2027 au plus tard ; cotisations appelées depuis le 01/08/2026 à régulariser avec l'assureur

### Portabilité non déclarée

- M0111 : licenciement (hors faute lourde) le 30/09/2026, radié le 30/09/2026 sans portabilité : portabilité à déclarer du 01/10/2026 au 30/09/2027 au plus tard (12 mois, contrat de plus de douze mois), s'il est indemnisé par l'assurance chômage ; mention au certificat de travail à vérifier

### Affilié absent de la liste des salariés

- M0097 (adhérent SLV-A-104497, affilié le 01/01/2026, « Actif ») : inconnu de la paie, à vérifier avec l'employeur (ancien salarié, erreur de matricule, autre établissement ?)

### Conformes et à suivre

- M0103 : rupture conventionnelle le 31/05/2026, portabilité déclarée du 01/06/2026 au 31/05/2027 : cohérent avec l'article L. 911-8 (12 mois au plus)
- M0102 : présent avant l'acte (entré en 2014), refus écrit du 10/12/2025 avec mention d'information : dispense conforme, sans date de fin
- M0112 : « Ayant droit du régime collectif obligatoire de l'employeur de son conjoint (article 4 d de l'acte) », attestation 2026 de l'organisme du conjoint valable jusqu'au 31/12/2026 : conforme, justificatif à redemander en janvier 2027 (chaque année)
- M0120 : « CDD de moins de douze mois (article 4 c de l'acte) », jusqu'au 31/03/2027 (fin du CDD) : conforme ; en cas de renouvellement du CDD ou de passage en CDI, effet sur la dispense à vérifier
- 13 salariés présents affiliés et actifs, dont M0119 (CDD jusqu'au 31/12/2026, voir la section 5).

Prévoyance : la liste des affiliés Ardenvale n'est pas fournie ; le rapprochement prévoyance est à faire quand le courtier la donne.

## 3. Dispense sans justificatif : M0109

- Entré le 01/06/2026, demande de dispense du 01/06/2026 (à l'embauche), mention d'information : oui, justificatif : non fourni.
- Cas invoqué : couverture comme ayant droit par le régime collectif et obligatoire de l'employeur du conjoint (D. 911-2, 3°, dispense de droit en santé ; R. 242-1-6, 2°, f, et article 4 d de l'acte, justificatif chaque année). Date de fin : la fin de cette couverture.
- Sans justificatif, motif « absence de justificatif » de L. 133-4-8 (1,5 fois les sommes en cause) : contributions de l'employeur depuis le 01/06/2026, 6 mois x 48,00 € = 288,00 € au 30/11/2026, soit une base de 288,00 € x 1,5 = 432,00 €. Ni ce montant ni aucun autre n'est le montant d'un redressement : les cotisations dépendent de taux non fournis.

## 4. Nouvelle demande de dispense : M0126

- CDD du 01/02/2027 au 31/03/2027 : 2 mois, couverture collective de moins de trois mois (L. 911-7, III ; D. 911-6) : dispense de droit s'il justifie d'une couverture responsable ; fin : la fin du contrat. Droit au versement santé (L. 911-7-1, IV).
- Versement santé (D. 911-8, CDD) : 48,00 € x 125 % = 60,00 € par mois, soit 120,00 € pour les 2 mois, calculé sur la cotisation 2026 : à recalculer avec la cotisation 2027.
- Autres cas possibles, sans versement santé : couverture individuelle en cours à l'embauche (D. 911-2, 2°), jusqu'à son échéance qui court à la date d'embauche (31/12/2027) ; CDD de moins de douze mois (R. 242-1-6, 2°, b ; article 4 c de l'acte), jusqu'à la fin du CDD.
- Demande écrite à l'embauche (D. 911-5), avec mention d'information préalable (exigée par R. 242-1-6 et par l'acte ; pour les dispenses de droit, à vérifier) ; justificatif : attestation de la couverture responsable couvrant la période du CDD.

## 5. Portabilité : M0119 (fin de CDD le 31/12/2026)

- CDD du 15/05/2026 au 31/12/2026 : 7 mois et 17 jours, arrondis à 8 mois.
- Portabilité du 01/01/2027 au 31/08/2027 au plus tard (8 mois), dans la limite de la durée d'indemnisation chômage ; gratuite ; si la fin de CDD lui ouvre l'assurance chômage (à confirmer).
- Garanties maintenues : frais de santé (SLV-COL-0458) et prévoyance des non cadres (ARD-PREV-2291).
- Employeur : mention du maintien dans le certificat de travail ; information des deux assureurs de la cessation du contrat (le texte ne fixe pas de délai). L'ancien salarié justifie de ses conditions auprès des assureurs.
- Après la portabilité : maintien de la santé sur demande dans les six mois (loi n° 89-1009, art. 4), tarif plafonné les trois premières années (décret n° 90-769, art. 1).

## 6. Redressement : sommes en cause et bases, jamais un montant certain

Sommes en cause au sens de L. 133-4-8, à notre lecture : les contributions de l'employeur au régime santé qui manquent pour que le régime soit collectif et obligatoire, du début de chaque situation au 30/11/2026 :

- M0104 (dispense périmée) : depuis le 01/04/2026, 8 mois x 48,00 € = 384,00 €
- M0109 (dispense sans justificatif) : depuis le 01/06/2026, 6 mois x 48,00 € = 288,00 €
- M0115 (dispense non admise par les textes) : depuis le 01/02/2026, 10 mois x 48,00 € = 480,00 €
- M0118 (non affilié, sans demande de dispense) : depuis le 01/03/2026, 9 mois x 48,00 € = 432,00 €
- M0123 (non affilié, sans demande de dispense) : depuis le 01/09/2026, 3 mois x 48,00 € = 144,00 €

Total des sommes en cause : 1 728,00 €.

- Motif « absence de demande de dispense ou d'un autre justificatif » (1,5 fois, L. 133-4-8), à notre lecture : M0109, M0118, M0123 : 864,00 € x 1,5 = 1 296,00 €.
- Qualification à vérifier (1,5 ou 3 fois) : M0104, M0115 (dispense périmée, dispense non admise) : 864,00 € x 1,5 = 1 296,00 € ou x 3 = 2 592,00 €.
- Base réduite totale, si l'employeur reconstitue les sommes de façon probante : de 2 592,00 € à 3 888,00 €.
- Sans reconstitution probante, ou dans les cas exclus de la réduction : toutes les contributions de l'employeur au régime sur la période, non calculables avec les pièces (prévoyance en pourcentage des salaires, non fournis).
- Ce sont des bases réintégrées dans l'assiette des cotisations, pas des cotisations : les taux ne sont pas fournis, aucun montant de redressement n'est calculé ni présenté comme certain. La période que peut couvrir un contrôle n'est pas dans les textes lus.

## 7. Projet de décision unilatérale : choix de Boulangeries Ferrandel

Le projet porte la mention « projet, à faire valider par l'employeur et son conseil ». Choix du client et suite donnée :

- Bénéficiaires « seulement les salariés en CDI » : non repris : la nature du contrat de travail est un critère interdit (CSS, art. R. 242-1-1) et la couverture santé vise les salariés (L. 911-7, I) ; l'employeur choisit, par exemple les dispenses des CDD et apprentis de R. 242-1-6, 2°, a et b, et la dispense de droit de L. 911-7, III
- Trois mois d'ancienneté : à vérifier : R. 242-1-2 admet six mois au plus pour les prestations autres que décès, incapacité, invalidité, inaptitude et retraite, mais L. 911-7 impose la couverture santé sans condition visible ; point non tranché
- 60 % de la cotisation de base par l'employeur : conforme : au moins la moitié (L. 911-7, III), contribution uniforme (R. 242-1-4)
- Dispenses « toutes celles que la loi permet » : liste de R. 242-1-6 à faire retenir par l'employeur cas par cas (dont le 1°, salariés présents, puisque les 9 salariés sont présents) ; refus de cotiser des salariés présents (loi n° 89-1009, art. 11) sous réserve que la branche n'impose pas la couverture : convention non transmise, à vérifier (point n° 6) ; dispenses de D. 911-2 et de L. 911-7, III applicables de droit ; demande écrite avec mention d'information préalable
- Affichage en salle de pause : ne suffit pas à notre lecture : écrit remis à chaque intéressé (L. 911-1), preuve de remise à garder
- Pas de CSE : consultation d'un CSE : point non tranché (L. 2312-8), sans objet s'il n'y en a pas, à confirmer
- Convention collective non transmise : écart possible avec la branche : à vérifier, articles à demander
- Modification et dénonciation : règles d'origine jurisprudentielle non lues : à vérifier

## 8. Refus de cotiser d'un salarié présent avant l'acte : M0105

- Entré le 07/09/2015, avant l'acte du 01/12/2025 ; affilié depuis le 01/01/2026, non cadre.
- Frais de santé : mis en place par la seule décision unilatérale (la convention fictive, article 13, ne prévoit pas de régime santé) ; loi n° 89-1009, art. 11 : il ne peut pas être contraint de cotiser ; article 4 a de l'acte (R. 242-1-6, 1°) ; demande écrite avec mention d'information. Exercer ce refus près d'un an après la mise en place : les textes lus ne le disent pas, à vérifier.
- Prévoyance des non cadres : imposée par la convention fictive (article 12) ; quand l'obligation vient d'un accord de branche, le salarié ne peut pas invoquer le droit de refus (Cass. soc., 12/02/2025, n° 23-19.821, sommaire lu) ; l'acte ne prévoit d'ailleurs aucune dispense en prévoyance. À vérifier avec le conseil de l'employeur.
