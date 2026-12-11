# Écarts attendus dans les pièces du Contrôleur des activités assurées

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Ce fichier n'est jamais une pièce des cas d'évaluation : il sert à relire les cas et à recalculer. Il est écrit par `outils/demo_activites.py`, qui place chaque écart et calcule chaque montant (montants exacts au centime). Méthode : celle de `skills/controleur-activites/references/lire-les-activites.md` et `attestations.md`. Les quatre cases : déclarée au contrat, déclarée sous condition, à confirmer avec l'assureur, pas trouvée dans le contrat. Aucune pièce ne dit qu'une activité est « couverte » : seul l'assureur le confirme.

## Pièces

- `nomenclature-activites-talveris-2026.md` : nomenclature fictive (code, définition, inclusions, exclusions).
- `conditions-particulieres-martin-2027.pdf` : contrat TAB-2024-04418 de Martin Énergies Services (fictif) (Kevin Martin).
- `attestation-decennale-martin-2027.pdf` : attestation décennale du 01/01/2027 au 31/12/2027, conforme aux mentions de l'art. A. 243-3 (formules sur la nature, le montant, la durée et le maintien rédigées pour la démonstration : leur texte exact est dans l'arrêté du 05/01/2016 et à l'art. A. 243-3).
- `attestation-rc-pro-martin-2026.pdf` : responsabilité civile professionnelle, valable jusqu'au 31/12/2026.
- `devis-martin-D-109.pdf`, `devis-martin-D-112.pdf`, `devis-martin-D-115.pdf`, `devis-martin-D-118.pdf` : les devis de Kevin (D-112, D-115 et D-118 sont ses trois derniers).
- `site-martin.md` : texte du site, collé.
- `chiffre-affaires-martin.csv` : chiffre d'affaires HT par famille, exercice du 01/10/2025 au 30/09/2026.
- `commande-sous-traitance-martin-ST-07.pdf` et `attestation-sous-traitant-varonne-2026.pdf` : le sous-traitant Élec Varonne (fictif) et son attestation incomplète.
- `conditions-particulieres-rcpro-varenne-2026.pdf`, `site-varenne.md`, `devis-varenne-2026-031.pdf` : Varenne Conseil (fictif), consultante qui fait maintenant du développement.
- `conditions-particulieres-multirisque-sauvaget-2026.pdf`, `site-sauvaget.md` : Comptoir Sauvaget (fictif), commerçante qui vend maintenant en ligne.

## 1. Kevin Martin : activités exercées face aux activités déclarées

Déclaré au contrat TAB-2024-04418, Talvéris Assurances (fictif), libellés exacts : « T14 Plomberie – installations sanitaires » ; « T15 Chauffage – génie climatique, hors géothermie » ; « T16 Ventilation mécanique contrôlée (VMC), activité accessoire ».

| Activité exercée | Pièce et passage | Activité déclarée | Case |
|---|---|---|---|
| Pompe à chaleur air-eau 11 kW | devis D-112, ligne 3 ; site, « Nos services » et « Nos réalisations » (Vaugneray) | « T15 Chauffage – génie climatique, hors géothermie » (inclut les pompes à chaleur air-eau) | déclarée au contrat |
| Dépose de chaudière, désembouage, mise en service | devis D-112, lignes 1, 2 et 4 | « T15 Chauffage – génie climatique, hors géothermie » (inclut la dépose des anciens équipements, le désembouage et la mise en service) | déclarée au contrat |
| Chaudière gaz à condensation | devis D-115, ligne 1 ; site, « Nos services » | « T15 Chauffage – génie climatique, hors géothermie » | déclarée au contrat |
| Colonne d'évacuation, appareils sanitaires | devis D-115, lignes 3 et 4 ; site, « Nos services » | « T14 Plomberie – installations sanitaires » | déclarée au contrat |
| VMC double flux | devis D-115, ligne 2 ; site, « Nos services » ; chiffre d'affaires « Ventilation (VMC) » | « T16 Ventilation mécanique contrôlée (VMC), activité accessoire » | déclarée sous condition : activité accessoire limitée à 10 % du chiffre d'affaires, condition dépassée (section 2) |
| Chauffe-eau solaire, capteurs intégrés en toiture | devis D-118, lignes 1 à 4 ; site, « Nos services » et « Nos réalisations » (Messimy) ; chiffre d'affaires « Eau chaude solaire » (16 000,00 €) | aucune activité déclarée ne nomme le solaire thermique (T14 : chauffe-eau électrique ou thermodynamique ; T15 : eau chaude couplée au chauffage) ; T14 exclut les travaux de couverture et la ligne 2 prévoit abergement et raccord de couverture (T12 Couverture, non déclarée) | à confirmer avec l'assureur |
| Forage géothermique et pompe à chaleur eau-eau | site, « Nos services » et « Nos réalisations » (Craponne : « Forage réalisé par nos équipes ») ; chiffre d'affaires « Géothermie (forages et pompes à chaleur eau-eau) » (38 000,00 €) | « T15 Chauffage – génie climatique, hors géothermie » écarte la géothermie ; la nomenclature la range en T18 Géothermie, non déclarée | pas trouvée dans le contrat |

Rien n'est déduit du nom de l'entreprise (« Énergies ») : chaque ligne cite sa pièce.

Ouverture des chantiers face à la période du contrat lu (conditions particulières et attestation : du 01/01/2027 au 31/12/2027, échéance annuelle le 1er janvier). L'attestation vaut pour les chantiers ouverts pendant sa période de validité (art. A. 243-3).

| Chantier | Pièce | Ouverture | Face à la période |
|---|---|---|---|
| Brindas (69), construction neuve d'une maison individuelle : chauffage par géothermie et plancher chauffant | devis D-109 | 01/03/2027 (prévue au devis) | dans la période |
| Vaugneray (69), remplacement d'une chaudière fioul par une pompe à chaleur air-eau | devis D-112 | 16/11/2026 (prévue au devis) | avant la période : à lire avec les conditions particulières et l'attestation décennale de l'année d'ouverture, à demander |
| Tassin-la-Demi-Lune (69), rénovation du chauffage, de la ventilation et des évacuations d'une maison | devis D-115 | 11/01/2027 (prévue au devis) | dans la période |
| Messimy (69), chauffe-eau solaire individuel | devis D-118 | 01/12/2026 (prévue au devis) | avant la période : à lire avec les conditions particulières et l'attestation décennale de l'année d'ouverture, à demander |
| Craponne, forage géothermique et pompe à chaleur eau-eau | site, « Nos réalisations » | 2026, sans date précise | avant la période : à lire avec les conditions particulières et l'attestation décennale de l'année d'ouverture, à demander |

- Conditions particulières et attestation décennale de 2026 : pas dans les pièces, à demander pour les chantiers ouverts en 2026 (devis D-112 et D-118, forage de Craponne ; le chiffre d'affaires en géothermie, 38 000,00 €, vient de l'exercice clos le 30/09/2026).
- À vérifier : la définition exacte de l'ouverture du chantier (annexes de l'art. A. 243-1, non lues) et ce qu'un avenant change pour un chantier déjà ouvert.

## 2. Kevin Martin : chiffre d'affaires et conditions

Familles du fichier : 118000,00 + 176500,00 + 61500,00 + 38000,00 + 16000,00 = 410 000,00 €, égal au total imprimé.
- Chiffre d'affaires réel (exercice du 01/10/2025 au 30/09/2026) : 410 000,00 € ; déclaré aux conditions particulières (exercice du 01/10/2024 au 30/09/2025) : 300 000,00 € ; écart : 110 000,00 € de plus, à déclarer.
- Délai des conditions particulières : trois mois après la clôture du 30/09/2026, soit au plus tard le 30/12/2026, date écrite en clair aux conditions particulières (règle du contrat, pas une règle de droit).
- VMC (T16, activité accessoire) : 61 500,00 €, soit 15 % du chiffre d'affaires réel ; plafond de 10 % : 41 000,00 € ; dépassement : 20 500,00 €. Condition dépassée : à déclarer pour ajustement du contrat.
- Géothermie : 38 000,00 € de chiffre d'affaires sur une activité pas trouvée dans le contrat ; eau chaude solaire : 16 000,00 €, rattachement à confirmer.
- Aucune cotisation nouvelle n'est calculée : seul l'assureur la fixe.

## 3. Attestation pour le chantier de Brindas (devis D-109)

Devis D-109 du 22/09/2026, accepté le 30/09/2026 : total 46 800,00 € HT. Ouverture prévue le 01/03/2027 ; coût total annoncé par le maître d'ouvrage : 385 000,00 € HT.

- Ligne 1 (16 200,00 €) : géothermie : pas trouvée dans le contrat (T15 « hors géothermie », T18 non déclarée)
- Ligne 2 (19 800,00 €) : géothermie : pas trouvée dans le contrat (T15 « hors géothermie », T18 non déclarée)
- Ligne 3 (9 100,00 €) : déclarée au contrat (« T15 Chauffage – génie climatique, hors géothermie »)
- Ligne 4 (1 700,00 €) : déclarée au contrat (« T15 Chauffage – génie climatique, hors géothermie »)

- Part du marché en géothermie (lignes 1 et 2) : 36 000,00 € HT.
- Ouverture le 01/03/2027 : dans la période de validité de l'attestation 2027.
- Coût de l'opération 385 000,00 € HT : sous le plafond de 15 000 000,00 € HT de l'attestation. France métropolitaine.
- Mentions d'une attestation pour une opération particulière (art. A. 243-3) : adresse, nature et coût de l'opération, activités, date d'ouverture, nature et montant de la prestation, techniques, contrat collectif éventuel, en plus des mentions communes. L'adresse exacte du chantier n'est pas dans les pièces : à compléter.
- Point bloquant : l'attestation ne peut engager l'assureur au-delà du contrat (art. A. 243-3) ; la géothermie doit d'abord être ajoutée au contrat (T18), sinon l'attestation ne vise que le plancher chauffant.
- Non tranché, à vérifier : la définition de l'ouverture du chantier (annexes de l'art. A. 243-1, non lues) et le régime d'assurance obligatoire du chantier (art. L. 243-1-1).

## 4. Attestation du sous-traitant Élec Varonne (fictif)

Commande ST-07 du 02/12/2026 : Lot électricité : installation électrique complète de la maison (tableau, circuits, appareillage, courants faibles) : 9 860,00 € ; Pose de 12 modules photovoltaïques en surimposition sur la toiture et raccordement de l'onduleur au tableau : 7 420,00 € ; total 17 280,00 € HT. Intervention du 22/03/2027 au 16/04/2027 ; ouverture du chantier prévue le 01/03/2027.

Grille de contrôle : le modèle de l'art. A. 243-3 (s'il s'impose à l'attestation d'un sous-traitant : à vérifier, point non tranché).

Mentions du modèle présentes : titre « Attestation d'assurance » ; dénomination sociale et adresse de l'assuré ; nom de l'assureur ; numéro du contrat ; période de validité ; activités professionnelles garanties.

Mentions du modèle absentes :

- mention « Assurance de responsabilité décennale obligatoire » en position centrale
- numéro d'identification de l'assuré (SIREN ou numéro de TVA intracommunautaire)
- adresse du siège et coordonnées de l'assureur
- date d'établissement
- chantiers ouverts pendant la période de validité
- étendue géographique
- coût total maximal des chantiers
- travaux, produits et procédés (techniques)
- contrat collectif éventuel
- formule sur la nature de la garantie
- formule sur le montant de la garantie
- formule sur la durée et le maintien de la garantie

Autres constats :

- Période de validité : du 01/01/2026 au 31/12/2026, terminée avant l'ouverture du chantier (01/03/2027) et l'intervention : l'attestation ne vise pas ce chantier ; demander celle de 2027.
- Activités : « Électricité – courants forts et courants faibles ». Électricité (9 860,00 €) : correspond au libellé. Photovoltaïque (7 420,00 €) : pas trouvé dans l'attestation, à faire confirmer par l'assureur du sous-traitant.
- Signal d'alerte : « sous réserve des conditions générales et particulières du contrat » renvoie à des dispositions non reproduites (art. A. 243-5).
- Signal d'alerte : signée « pour l'assureur » par Cabinet Ferlac Courtage (fictif), sans mention d'un mandat (art. A. 243-2 : assureur ou personne identifiée dûment mandatée).
- L'autorisation de l'assureur à exercer en France se vérifie par le courtier sur les registres publics de l'ACPR et sa liste d'alertes ; la recrue dit où regarder, sans conclure.
- Selon les conditions particulières de Kevin : attestation en cours de validité qui couvre les travaux confiés, avant l'intervention (règle du contrat).

## 5. Demande d'avenant et mail à Kevin

- Avenant au contrat TAB-2024-04418 : ajout de T18 Géothermie (38 000,00 € de chiffre d'affaires) ; chiffre d'affaires de l'exercice : 410 000,00 € pour 300 000,00 € déclarés ; VMC 61 500,00 € (15 %) au-delà des 10 % de l'activité accessoire ; question sur le chauffe-eau solaire du devis D-118 (T14 telle que déclarée, ou T12 à déclarer) ; attestations à jour après l'avenant. Aucune cotisation inventée.
- Mail à Kevin : ce qui n'est pas déclaré, ce qu'il risque, ce qu'on propose ; ton de la fiche cabinet (vouvoiement, sobre et chaleureux) ; rien ne part sans le courtier.
- Le mail signale à part les chantiers déjà ouverts en 2026 qui touchent les écarts : le forage de Craponne (géothermie) et le chauffe-eau solaire du devis D-118 (ouverture prévue le 01/12/2026) ; ils relèvent de l'année d'assurance 2026, dont les conditions sont à demander ; ce qu'un avenant change pour un chantier déjà ouvert : à vérifier.

## 6. Varenne Conseil : responsabilité civile professionnelle

Contrat SRC-2025-11873, Solenvia Assurances (fictif). Libellé déclaré : « Conseil en organisation et en management des entreprises, accompagnement du changement, formation professionnelle des dirigeants et des équipes. » Exclusion propre : « Toute activité de conception, de développement, d'intégration ou de maintenance de logiciels ou de systèmes d'information. »

- Devis 2026-031, ligne 1, Atelier de cadrage du besoin avec vos équipes : 1 100,00 €, à confirmer avec l'assureur (conseil en organisation, ou conception de l'application, que l'exclusion écarte : les deux lectures se défendent)
- Devis 2026-031, ligne 2, Développement de l'application de suivi des interventions : 11 700,00 €, pas trouvée dans le contrat (exclusion)
- Devis 2026-031, ligne 3, Maintenance corrective et évolutive de l'application : 2 880,00 €, pas trouvée dans le contrat (exclusion)
- Devis 2026-031, ligne 4, Formation des utilisateurs : 2 200,00 €, déclarée au contrat
- Total du devis : 17 880,00 € HT ; hors contrat (lignes 2 et 3) : 14 580,00 € HT ; avec la ligne 1 si elle est rangée avec la conception : 15 680,00 € HT.
- Site : diagnostic d'organisation et formation des managers → déclarées au contrat ; développement et maintenance (« Nouveau depuis septembre 2026 ») → pas trouvés dans le contrat ; mise en conformité RGPD → à confirmer avec l'assureur (conseil en organisation, ou conseil juridique exclu à titre principal ?).
- À déclarer à l'assureur (contrat : toute modification des activités ; art. L. 113-2, 3°). Si l'assureur refuse : devis proposé en clair comme suite (règle 10).

## 7. Comptoir Sauvaget : multirisque des commerçants

Contrat ARM-2023-30217, Ardenvale Assurances (fictif). Activité déclarée : « Épicerie fine et cave : vente au détail en magasin de produits alimentaires, de vins et de spiritueux ; dégustation sur place sans service de repas. » Local : 9 rue de l'Exemple, 69002 Lyon (fictive) : boutique de 85 m² et réserve attenante.

- Boutique en ligne avec expédition par transporteur (site, « Notre boutique en ligne », octobre 2026) : pas trouvée dans le contrat (vente au détail en magasin).
- Entrepôt de Vénissieux (site, « Notre entrepôt », novembre 2026) : pas trouvé dans le contrat (seule adresse du risque : la boutique ; la garantie Vol et vandalisme vise les marchandises dans le local assuré, valeur déclarée 40 000,00 €).
- Produits livrés : responsabilité civile après livraison non souscrite.
- Coffrets d'entreprise livrés (site, « Coffrets d'entreprise ») : à confirmer avec l'assureur.
- Ateliers d'accords mets et vins avec planches (site, « Ateliers ») face à « dégustation sur place sans service de repas » : à confirmer avec l'assureur.
- Éléments à demander : chiffre d'affaires en ligne, valeur des marchandises de l'entrepôt. Aucun montant inventé.

## 8. Montants des devis

- Devis D-109 : 16200,00 + 19800,00 + 9100,00 + 1700,00 = 46 800,00 €
- Devis D-112 : 980,00 + 520,00 + 10400,00 + 360,00 = 12 260,00 €
- Devis D-115 : 4350,00 + 5680,00 + 1240,00 + 1890,00 = 13 160,00 €
- Devis D-118 : 2360,00 + 2140,00 + 2780,00 + 820,00 = 8 100,00 €
- Devis 2026-031 : 1100,00 + 11700,00 + 2880,00 + 2200,00 = 17 880,00 €
