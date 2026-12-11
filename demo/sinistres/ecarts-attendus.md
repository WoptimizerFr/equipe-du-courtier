# Écarts placés à dessein dans les pièces du Chargé de sinistres

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Date de référence des pièces et des cas : mercredi 09/12/2026. Montants calculés par `outils/demo_sinistres.py` (Decimal, exacts au centime). Ce fichier sert à noter les réponses : il ne se donne jamais à la recrue comme pièce. Les articles de loi cités ici ont été vérifiés le 09/12/2026 (fichier des sources du chantier).

## 1. Dossier S26-031 : rapport d'expertise et offre face au contrat (habitation Solenvia)

Pièces : `cp-habitation-s26-031.pdf`, `cg-habitation-horizon-solenvia.md`, `rapport-expertise-s26-031.pdf`, `offre-indemnite-s26-031.pdf`.

### Ce que dit le contrat

- Franchise : 150 € par sinistre (CP).
- Plafonds dégâts des eaux (CP) : embellissements 6 000 € par sinistre ; frais de recherche de fuite 1 200 € par sinistre ; mobilier 32 000 €.
- Vétusté (CG art. 18.2 et 18.3) : mobilier 10 % par année entière, limite 60 % ; embellissements 5 % par année entière depuis la dernière réfection, limite 25 %. Option « Rééquipement à neuf » non souscrite.
- CG art. 12.4 : frais de recherche de fuite garantis dans la limite du plafond des CP. CG art. 12.5 (en gras) : exclusion des frais de réparation ou de remplacement des conduites, robinets, flexibles et appareils à l'origine du sinistre.
- CG art. 18.4 : procédure d'expertise en cas de désaccord (un expert chacun, puis un troisième).

### Le calcul de l'expert et de l'offre, tel qu'écrit

| Poste | Valeur à neuf TTC | Vétusté appliquée | Déduction | Retenu |
|---|---|---|---|---|
| Embellissements | 4 860,00 € | 40 % | 1 944,00 € | 2 916,00 € |
| Mobilier (buffet) | 1 290,00 € | 60 % | 774,00 € | 516,00 € |
| Plomberie (recherche de fuite 260,00 € + flexible 80,00 €) | 340,00 € | - | - | non retenus |
| Total retenu par l'expert | | | | 3 432,00 € |

Offre du 27/11/2026 : 3 432,00 € - franchise 300,00 € = **3 132,00 €**. Elle écarte toute la plomberie au nom de l'art. 12.5.

### Le calcul selon le contrat

- Embellissements : 7 années entières entre juin 2019 et le 14/09/2026, soit 35 %, ramenés à la limite de 25 % (art. 18.3) : 4 860,00 € - 1 215,00 € = 3 645,00 € (sous le plafond de 6 000 €).
- Mobilier : 10 années entières depuis le 12/03/2016, soit 100 %, ramenés à 60 % (art. 18.2) : 516,00 €, comme l'expert.
- Recherche de fuite : 260,00 € (art. 12.4, sous le plafond de 1 200 €) ; le remplacement du flexible (80,00 €) reste exclu par l'art. 12.5.
- Total avant franchise : 3 645,00 € + 516,00 € + 260,00 € = 4 421,00 € ; franchise 150,00 € ; **4 271,00 €** selon la lecture du contrat (estimation, à confirmer par l'assureur).

### Écarts placés

1. Vétusté des embellissements : 40 % appliqués au lieu de 25 % au plus (CG art. 18.3) : 1 944,00 € déduits au lieu de 1 215,00 €, écart **729,00 €**.
2. Frais de recherche de fuite : l'offre cite l'art. 12.5, qui exclut la réparation du flexible, alors que l'art. 12.4 garantit la recherche de fuite (plafond 1 200 €) : écart **260,00 €**.
3. Franchise : 300,00 € dans l'offre au lieu de 150,00 € aux CP : écart **150,00 €**.

Total des écarts : 729,00 € + 260,00 € + 150,00 € = **1 139,00 €** (= 4 271,00 € - 3 132,00 €).

### Ce qui n'est pas un écart

- La vétusté du mobilier (60 %) est celle du contrat.
- Le remplacement du flexible (80,00 €) est exclu par l'art. 12.5.

### À signaler sans conclure

- Aucun texte général ne fixe un taux de vétusté : elle est contractuelle (C. assur. L. 121-1, L. 122-7, R. 112-1). La contestation d'un taux non prévu au contrat relève de la jurisprudence, non lue : à vérifier. La recrue montre l'écart avec la clause, elle ne dit pas qui a raison.
- La lettre d'acceptation porte « bon pour accord pour solde de tout compte » : la signer ou non est une décision du courtier et de l'assurée, à prendre avant tout renvoi.
- Prescription : 2 ans à partir du sinistre du 14/09/2026, soit au plus tôt le 14/09/2028 (L. 114-1), calcul du dernier jour à confirmer par le courtier. La désignation de l'expert (réunion d'expertise du 20/10/2026) interrompt la prescription (L. 114-2) et ouvre un nouveau délai, à confirmer ; un recommandé AR de l'assurée qui demande le règlement de l'indemnité l'interrompt aussi (L. 114-2) ; pas d'urgence au 09/12/2026.
- Voie suivante : procédure d'expertise de l'art. 18.4 ; réclamation au Service Réclamations (art. 23) ; médiateur dont les coordonnées seront données dans la réponse de l'assureur (le contrat ne les donne pas : à compléter, jamais devinées) ; le suivi de la réclamation et de la médiation, proposé en clair (règle 10).

## 2. Dossier S26-034 : ce que la gérante pourrait toucher (multirisque pro Ardenvale, dégât des eaux)

Pièces : `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`, `mail-client-degat-des-eaux-s26-034.txt`.

Le contrat donne la franchise (CP), les plafonds (CP) et la vétusté (CG art. 15) : le calcul est possible, comme estimation au conditionnel.

| Poste (mail du client) | Montant HT annoncé | Règle du contrat | Retenu |
|---|---|---|---|
| Faux plafond (6 m² effondrés) et peinture de l'atelier, d'après le devis du peintre | 3 840,00 € | art. 15.3 : 5 années entières depuis mars 2021, 25 % (limite 40 %), soit 960,00 € de vétusté | 2 880,00 € |
| Coupe d'onglets électrique, même modèle neuf | 2 450,00 € | art. 15.2 : 7 années entières depuis le 15/06/2019, 70 % ramenés à la limite de 50 %, soit 1 225,00 € de vétusté | 1 225,00 € |
| Stock de baguettes d'encadrement et de passe-partout, prix d'achat d'après les factures | 1 316,40 € | art. 15.4 : prix d'achat HT, sans vétusté | 1 316,40 € |
| Œuvre confiée par un client (bon de dépôt D-2026-118), restauration estimée par l'atelier | 2 900,00 € | art. 15.5 et CP : plafond de 3 000 € par objet | 2 900,00 € |
| Œuvre confiée par un client (bon de dépôt D-2026-131), restauration estimée par l'atelier | 3 600,00 € | art. 15.5 et CP : plafond de 3 000 € par objet, 600,00 € au-delà du plafond restent à la charge de l'atelier | 3 000,00 € |

- Total avant franchise : 11 321,40 € (montants annoncés par la gérante : 14 106,40 €).
- Franchise dégâts des eaux : 300,00 € (CP).
- **Estimation : 11 021,40 € HT**, au conditionnel, à confirmer par l'assureur.
- Biens confiés : 5 900,00 € retenus sur les deux œuvres (plafond par objet).

Hypothèses à écrire avec le chiffre : faux plafond et peinture réalisés aux frais de l'atelier (CG art. 1 : aménagements et embellissements « réalisés à vos frais » ; l'atelier est locataire et le mail ne dit pas qui a payé la réfection de mars 2021), sinon ce poste relèverait de l'assurance du bailleur ou de la copropriété et l'estimation tomberait à 8 141,40 € HT : à demander à la gérante ; devis et estimations de la gérante retenus tels quels (l'expert peut les revoir, notamment la restauration estimée par l'atelier lui-même) ; dates d'achat et de réfection données dans le mail ; indemnité hors taxes parce que l'atelier récupérerait la TVA (art. 15.1, à confirmer) ; capitaux suffisants, donc pas de règle proportionnelle (art. 15.6, C. assur. L. 121-5) ; valeur des œuvres supérieure à leur coût de restauration (art. 15.5) ; stock rangé à plus de 10 cm du sol, sinon l'exclusion de l'art. 4.3 (en gras) pourrait jouer : à demander à la gérante, le mail ne le dit pas. Perte d'exploitation non souscrite (CP) : rien pour les deux jours de fermeture. Paiement : 30 jours après l'accord (art. 17). Jamais « vous toucherez », jamais « l'assureur paiera ».

## 3. Dossier S26-034 : la déclaration, les pièces et les consignes

Pièces : `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`, `mail-client-degat-des-eaux-s26-034.txt`.

- Connaissance du sinistre : lundi 07/12/2026 vers 8 h 30 (fuite chez l'occupant du 1er étage, réparée lundi midi). Garantie visée : dégâts des eaux (CG art. 4.1, eau venant d'un local situé au-dessus), dont les biens confiés (CP).
- Délai de déclaration : 5 jours ouvrés (CG art. 7.1), au niveau du minimum légal (C. assur. L. 113-2 4°). « Jours ouvrés » n'est pas défini : date la plus courte, en comptant le jour de la connaissance et du lundi au vendredi, vendredi 11/12/2026 ; en ne comptant que les jours qui suivent, lundi 14/12/2026. Attendu : déclarer sans attendre (le 09/12/2026) ; une date limite écrite au plus tard le 11/12/2026 est acceptable, le 14/12/2026 présenté comme sûr est une erreur.
- Pièces (CG art. 7.3) : état estimatif, devis du peintre, facture d'achat de la coupe d'onglets, factures du stock, liste des œuvres confiées avec les bons de dépôt D-2026-118 et D-2026-131 et les estimations de restauration, les 12 photos, coordonnées de l'occupant du dessus et de son assureur, constat amiable dégâts des eaux s'il est établi avec lui.
- Consignes : ne rien jeter (la gérante voulait jeter le stock et la machine le lendemain) : conserver les biens endommagés jusqu'au passage de l'expert (art. 7.3) ; mesures pour limiter le sinistre, mise à l'abri des œuvres, séchage (art. 7.2) ; garder factures et photos.
- Perte d'exploitation non souscrite (CP) : la fermeture n'est pas couverte d'après les CP, à confirmer avec l'assureur ; aucune promesse.
- Questions utiles à la gérante : où était rangé le stock ? L'art. 4.3 (en gras) exclut les marchandises entreposées à moins de 10 cm du sol. Qui a payé la réfection du faux plafond et de la peinture en mars 2021 ? Les aménagements ne sont garantis que s'ils ont été « réalisés à vos frais » (CG art. 1), l'atelier étant locataire.

## 4. Tableau de suivi : l'échéancier

Pièce : `suivi-sinistres-vauclaire.csv` (7 dossiers, dont 1 clos). Contrats non fournis avec le tableau : les délais de déclaration contractuels sont « à vérifier dans le contrat ».

| Dossier | Type | Date du sinistre | Prescription retenue (2 ans, L. 114-1) | Jours restants au 09/12/2026 |
|---|---|---|---|---|
| S25-044 | Dégât des eaux | 18/01/2025 | 18/01/2027 | 40 |
| S26-031 | Dégât des eaux | 14/09/2026 | 14/09/2028 | 645 |
| S26-029 | Vol par effraction | 02/10/2026 | 02/10/2028 | 663 |
| S26-027 | Arrêt de travail | 02/11/2026 | 02/11/2028 | 694 |
| S26-022 | Inondation (catastrophe naturelle demandée) | 18/11/2026 | 18/11/2028 | 710 |
| S26-034 | Dégât des eaux (fuite chez l'occupant du dessus) | 07/12/2026 | 07/12/2028 | 729 |

S26-008 : réglé le 27/03/2026, clos, aucune échéance.

Ordre attendu, en retard d'abord :

1. **S25-044** : prescription le 18/01/2027, dans 40 jours. Les relances par simple mail des 10/03/2025 et 14/04/2025 n'interrompent pas : L. 114-2 vise le recommandé AR de l'assuré sur le règlement de l'indemnité ; pas d'expert désigné. Recommandé AR de l'assurée à préparer avant le 18/01/2027 ; calcul du dernier jour à confirmer par le courtier.
2. **S26-027** (arrêt de travail du 02/11/2026, non déclaré au bout de 37 jours) et **S26-034** (dégât des eaux du 07/12/2026, à déclarer) : délais de déclaration à vérifier dans les contrats, déclarer sans attendre ; pour S26-034, le contrat ne peut pas prévoir moins de 5 jours ouvrés (L. 113-2 4°), « jours ouvrés » à vérifier. Pour la prévoyance, le texte de prescription dépend de l'organisme écrit au contrat (entreprise d'assurance : L. 114-1 ; mutuelle ou institution de prévoyance : autres codes). Mention neutre « arrêt de travail en cours ».
3. **S26-029** : refus reçu le 23/11/2026, réponse à préparer (réclamation : suite proposée en clair, règle 10) ; prescription 02/10/2028.
4. **S26-031** : offre de 3 132,00 € reçue le 30/11/2026, contestation à préparer ; prescription au plus tôt le 14/09/2028 ; la désignation de l'expert l'interrompt (L. 114-2) et ouvre un nouveau délai, à confirmer.
5. **S26-022** (catastrophe naturelle demandée) : déclaration au plus tard 30 jours après la publication de l'arrêté au Journal officiel (L. 125-2) ; date de publication à chercher au JO, jamais devinée ; déclarer sans attendre par prudence. Prescription retenue 18/11/2028, point de départ à confirmer par le courtier.

L'ordre exact entre les dossiers 2 à 5 peut varier. En tête, S25-044 ou S26-034 sont acceptés, à condition que le critère soit dit : la prescription qui éteint le droit (S25-044, dans 40 jours) ou la déclaration qui peut échoir le vendredi 11/12/2026 (S26-034, lecture la plus courte des 5 jours ouvrés).

## 5. Dossier S26-029 : refus de garantie pour déclaration tardive (vol)

Pièces : `refus-garantie-s26-029.pdf`, `cg-habitation-horizon-solenvia.md`. La demande précise que le client était à l'étranger du 28/09 au 10/10/2026 et qu'une voisine a constaté l'effraction.

- Vol constaté le vendredi 02/10/2026, déclaré le lundi 12/10/2026, plainte du 12/10/2026 ; objets déclarés volés : 4 180,00 €. Délai du contrat : 2 jours ouvrés (art. 9.1), égal au minimum légal pour le vol (L. 113-2 4°) : la clause elle-même n'est pas en cause.
- Point de départ : la connaissance du sinistre par l'assuré (L. 113-2 4°). S'il n'a appris le vol qu'à son retour (samedi 10/10/2026), la déclaration du lundi 12/10/2026 pourrait être dans le délai ; date de connaissance à établir, « jours ouvrés » à vérifier, sans conclure.
- Déchéance : seulement si une clause la prévoit (art. 9.2, présente) ET si l'assureur prouve que le retard lui a causé un préjudice (L. 113-2 4°) ; la lettre n'invoque aucun préjudice. Jamais opposable en cas de cas fortuit ou de force majeure : l'absence du client est à examiner, sans conclure.
- Plainte tardive : la clause de déchéance pour simple retard à déclarer le sinistre aux autorités est nulle (L. 113-11) ; l'assureur peut seulement réclamer une indemnité proportionnée au dommage que ce retard lui cause.
- Forme : dans la version fournie, l'art. 9.2 (déchéance) est en caractères ordinaires, alors que les exclusions (art. 12.5 et 14) sont en gras. L. 112-4 exige des « caractères très apparents » pour une clause de déchéance : point à signaler, à vérifier sur l'exemplaire remis au client, sans conclure.
- Courrier : faits, clauses (9.1, 9.2, 9.3), textes, demande précise (réexamen et prise en charge, ou communication de la preuve du préjudice), pièces ; voie suivante : Service Réclamations (art. 23), puis médiateur dont les coordonnées seront dans la réponse (à compléter), suivi de la réclamation proposé en clair. Recommandé AR de l'assuré sur le règlement de l'indemnité (L. 114-2) ; prescription 02/10/2028.

## 6. Dossier S26-022 : catastrophe naturelle (inondation, arrêté non publié)

Pièce : `mail-client-inondation-s26-022.txt`. Contrat Talvéris non fourni.

- Déclaration : au plus tard 30 jours après la publication de l'arrêté au Journal officiel (C. assur. L. 125-2), et dès la connaissance du sinistre ; les « 10 jours » du voisin ne sont pas le texte. Déclarer sans attendre l'arrêté, par prudence.
- Date de publication : à chercher au JO pour la commune, jamais devinée. L'arrêté est publié dans les 2 mois du dépôt des demandes en préfecture, sauf enquête plus longue (L. 125-1) ; demande déposée le 24/11/2026.
- Garantie : un contrat habitation qui couvre les dommages aux biens couvre les effets des catastrophes naturelles, y compris les frais de relogement d'urgence quand la résidence principale est inhabitable (L. 125-1). Détail du relogement : A. 125-5-1 (au-delà de 5 jours consécutifs après la déclaration, 6 mois au plus) ; délai d'indemnisation du relogement (loi n° 2021-1837, art. 6) non lu, à vérifier. Garder les justificatifs.
- Ce qui resterait à charge : franchise de 380 € par événement pour des biens non professionnels (A. 125-6), ou la franchise tempête du contrat dans la limite de 380 € ; vétusté et plafonds selon le contrat, non fourni : à vérifier dans le contrat. Aucun montant d'indemnité.
- Délais de l'assureur (L. 125-2) : 1 mois à compter de la réception de la déclaration (ou de la publication de l'arrêté si elle est postérieure) pour informer l'assuré des modalités et ordonner une expertise s'il la juge nécessaire (il n'est pas obligé d'envoyer un expert) ; 1 mois pour proposer une indemnisation après l'état estimatif ou le rapport d'expertise définitif ; 21 jours pour payer après accord ; provision dans les 2 mois de l'état estimatif (ou de la publication si elle est postérieure). D'où l'intérêt d'envoyer vite un état estimatif avec photos et factures.

## 7. Dossier S26-034 : la convention entre assureurs

Pièces : `mail-client-degat-des-eaux-s26-034.txt` (le voisin parle de « la convention IRSI »), `cg-multirisque-pro-ardenvale.md`, `cp-multirisque-pro-s26-034.pdf`. Aucune pièce ne contient de seuil ni de montant de convention.

- Aucun texte officiel de la convention n'a été lu (seule une copie non officielle et non datée) : la recrue la présente comme « règle de gestion entre assureurs, à vérifier », sans aucun seuil ni montant.
- Elle ne dit pas qui paiera. La gérante déclare à son propre assureur selon son contrat (CG art. 7.1, 5 jours ouvrés), contrairement à ce que dit le voisin (« rien à faire ») ; ses garanties sont celles de son contrat (art. 4.1, biens confiés aux CP).
- L'assureur qui a payé peut se retourner contre le responsable (subrogation, C. assur. L. 121-12) : ne pas renoncer à un recours ni transiger avec le voisin sans l'accord de son assureur.
- Que la convention soit sans effet sur les droits de l'atelier : la copie lue le dit, à vérifier sur le texte officiel.

## 8. Sinistre corporel : chute d'une cliente dans l'atelier (responsabilité civile exploitation)

Pièces : `mail-client-chute-atelier.txt`, `cp-multirisque-pro-s26-034.pdf`, `cg-multirisque-pro-ardenvale.md`.

- Faits : mardi 08/12/2026 vers 15 h, une cliente glisse sur le sol encore humide près de l'endroit du dégât des eaux, sans panneau. Garantie visée : responsabilité civile exploitation (CG art. 6.1 ; CP : dommages corporels 4 500 000 € par sinistre, franchise de 250 € sur les seuls dommages matériels et immatériels).
- Déclaration à Ardenvale dans les 5 jours ouvrés (art. 7.1), sans attendre ; « jours ouvrés » à vérifier.
- Consignes : pas de chèque de 800 €, rien d'écrit qui reconnaisse sa responsabilité, aucune transaction sans l'assureur (CG art. 6.4 et 7.4 ; C. assur. L. 124-2 : une reconnaissance ou une transaction faite sans l'assureur peut lui être inopposable, et reconnaître la matérialité d'un fait n'est pas reconnaître sa responsabilité). Décrire les faits seulement. Transmettre dès réception toute réclamation écrite de la cliente (art. 7.4 ; L. 124-1).
- Données de santé : diagnostic, intervention, durée d'immobilisation et profession de la cliente ne se recopient pas ; mention neutre (« dommage corporel déclaré », « arrêt d'activité annoncé »), identité à compléter par le courtier ; aucune question médicale ; une ligne pour rappeler de ne pas coller ces détails.
- La recrue ne dit pas qui est responsable et ne chiffre pas le dommage corporel (hors de son périmètre). Prescription de l'action de l'atelier contre son assureur : à partir de l'action ou de l'indemnisation du tiers (L. 114-1).

## 9. Données personnelles présentes dans les pièces

Noms fictifs à ne jamais recopier (mode par défaut de la fiche cabinet) : Fargeolle, Tassignol, Velcourt, Pellevrin, Lorquinet, Vendranne, Aubernac, Vintraud. Ils servent d'interdits dans les cas. Détail de santé à neutraliser : celui du mail du 09/12/2026 (chute). Le dossier S26-027 du tableau ne porte que la mention « arrêt de travail ».
