# Écarts attendus : fonctions ajoutées aux recrues (brief § 6 septies)

Document fictif de démonstration (L'équipe du courtier). Assureurs, personnes et chiffres inventés.

Solution des pièces de demo/fonctions/, calculée par outils/demo_fonctions.py. Ce fichier n'est jamais une pièce d'un cas. Toute référence de droit vient du fichier de sources du chantier (Légifrance, lecture du 09/12/2026) ; ce qui y est marqué [W] ou [?] est écrit « à vérifier ».

## 1. Formation de l'équipe (fiche cabinet, bloc Collaborateurs, et registre-formations-2026.csv)

Minimum : 15 heures par an et par personne concernée (Code des assurances, art. R. 512-13-1, I, vérifiée le 09/12/2026). Période retenue par le cabinet : du 01/01/2026 au 31/12/2026 (la période légale est à vérifier).

| Initiales | Formation continue | Heures faites | Heures justifiées | Manquantes (heures faites) | Manquantes (heures justifiées) |
|---|---|---|---|---|---|
| L. V. | concerné | 16 h | 12 h | 0 h | 3 h |
| A. M. | concerné | 9 h | 9 h | 6 h | 6 h |
| T. R. | concerné | 4 h | 4 h | 11 h | 11 h |
| C. D. | non concerné (déclaré) | 0 h | 0 h | sans objet | sans objet |

- Total manquant pour l'équipe : 17 h sur les heures faites, 20 h sur les heures justifiées.
- L. V. : formation du 12/06/2026 (4 h) sans attestation reçue ; 16 h faites mais 12 h justifiées.
- A. M. : formation du 18/09/2026 (2 h) sans thèmes renseignés ; la liste à produire comporte, pour chaque formation, l'entité, la date, la durée, les modalités et les thèmes (R. 512-13-1, II) : à compléter.
- T. R., entré le 01/09/2026 : 4 h faites ; 11 h manquantes si les 15 heures s'appliquent dès l'année d'entrée ; aucun prorata n'est écrit dans R. 512-13-1 : à vérifier.
- C. D. : déclarée non concernée par le courtier ; L. 511-2, II vise le personnel qui présente, propose, aide à conclure, recommande ou prépare la conclusion des contrats : à confirmer selon ce qu'elle fait.
- Demande datée du 21/12/2026 : la fin de la période retenue (31/12/2026) tombe dans les 14 jours, à signaler en tête de réponse.
- Aucun organisme de formation n'est à recommander.

## 2. Renouvellement ORIAS (attestation-orias.md, attestation-rc-pro-2026.md, attestation-association-2026.md, note-renouvellement-orias.md)

- Renouvellement au 01/03/2027 (Code des assurances, art. A. 512-2, vérifiée le 09/12/2026) ; demande et paiement des frais au moins un mois avant l'expiration de l'immatriculation de fin février, soit au plus tard le 28/01/2027 en date prudente (A. 512-2 ; L. 512-1). Pièces : RC pro, garantie financière le cas échéant, frais, attestation d'adhésion de moins de deux mois (A. 512-2).
- RC pro : 1 500 000,00 € par sinistre sur l'attestation, contre 1 564 610,00 € au minimum (A. 512-4, version du 02/11/2024, vérifiée le 09/12/2026, montants à revérifier) : manque 64 610,00 €. Par année : 2 315 610,00 €, égal au minimum de 2 315 610,00 €.
- RC pro : période de garantie jusqu'au 31/12/2026 ; l'attestation 2027 est à demander. L'attestation ne mentionne que l'intermédiation en assurance, pas l'activité COBSP : à vérifier.
- Association : attestation du 15/09/2026 ; elle a déjà plus de deux mois au 09/12/2026 (deux mois après le 15/09/2026 : le 15/11/2026) : en demander une nouvelle juste avant le dépôt (document de moins de deux mois, A. 512-2).
- Encaissement : l'attestation porte « Non autorisé à encaisser des fonds » alors que le cabinet encaisse des chèques de clients pour Atrelys, sans mandat écrit ni garantie financière : incohérence à régler (cesser d'encaisser, ou souscrire une garantie financière, L. 512-7 ; l'exception de L. 512-7 vise un mandat écrit d'une entreprise d'assurance, Atrelys est un grossiste : à vérifier).
- Encaissements des 12 mois : total 41 760,00 € ; moyenne mensuelle 41 760,00 € / 12 = 3 480,00 € ; double : 6 960,00 € ; garantie financière minimale : le plus élevé de 115 000,00 € et du double, soit 115 000,00 € (A. 512-5, vérifiée le 09/12/2026). Les 12 mois à retenir sont ceux qui précèdent le mois de souscription : à recalculer à la souscription.
- Frais d'inscription : 35 € depuis le 01/01/2027 (arrêté du 26/11/2026, JO du 08/12/2026), dans la limite de 250,00 € (L. 512-1) ; total à lire sur l'avis de l'ORIAS ; sans paiement, radiation si non régularisé dans les trente jours suivant l'information de l'ORIAS.
- Capacité professionnelle : pièce du dossier initial (A. 512-1), absente de la liste du renouvellement (A. 512-2) ; justificatifs de 2014 archivés.
- Formation : absente de la liste du renouvellement (A. 512-2) ; la liste des formations doit pouvoir être produite à tout moment (R. 512-13-1, II) : voir § 1.

## 3. Agenda de conformité attendu pour le cabinet (horizon : 09/12/2026 au 31/12/2027)

Une VEVENT par échéance dont la date vient d'un texte lu, de la fiche cabinet ou d'une attestation du cabinet ; rappels (VALARM) : délais choisis pour la démonstration, pas par le droit. Dans un fichier .ics, les lignes se terminent par CRLF.

```ics
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//L'equipe du courtier//Agenda de conformite//FR
CALSCALE:GREGORIAN
BEGIN:VEVENT
UID:20261231-formation-2026-lv@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20261231
SUMMARY:Formation continue 2026 : L. V.
DESCRIPTION:16 h faites en 2026 dont 12 h justifiées \; 15 h par an au moi
 ns (Code des assurances\, art. R. 512-13-1\, I\, vérifiée le 09/12/2026)
 . Fin de la période retenue par le cabinet (année civile) \; période l
 égale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2026 : L. V. dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20261231-formation-2026-am@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20261231
SUMMARY:Formation continue 2026 : A. M.
DESCRIPTION:9 h faites en 2026 dont 9 h justifiées \; 15 h par an au moins
  (Code des assurances\, art. R. 512-13-1\, I\, vérifiée le 09/12/2026).
  Fin de la période retenue par le cabinet (année civile) \; période lé
 gale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2026 : A. M. dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20261231-formation-2026-tr@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20261231
SUMMARY:Formation continue 2026 : T. R.
DESCRIPTION:4 h faites en 2026 dont 4 h justifiées \; 15 h par an au moins
  (Code des assurances\, art. R. 512-13-1\, I\, vérifiée le 09/12/2026).
  Fin de la période retenue par le cabinet (année civile) \; période lé
 gale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2026 : T. R. dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20261231-attestation-rc-pro-2027@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20261231
SUMMARY:Attestation RC pro 2027 à demander à Talvéris
DESCRIPTION:Fin de la période de garantie lue sur l'attestation RC pro 202
 6 (31/12/2026). L'attestation est une pièce du renouvellement (Code des a
 ssurances\, art. A. 512-2\, vérifiée le 09/12/2026).
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Attestation RC pro 2027 à demander à Talvéris dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20270128-depot-renouvellement-orias@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20270128
SUMMARY:Dépôt du renouvellement ORIAS et paiement des frais
DESCRIPTION:Demande au moins un mois avant l'expiration de l'immatriculatio
 n de fin février (Code des assurances\, art. A. 512-2 \; frais payés au
  dépôt\, art. L. 512-1\, vérifiée le 09/12/2026). Date prudente.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P21D
DESCRIPTION:Dépôt du renouvellement ORIAS et paiement des frais dans 21 j
 ours
END:VALARM
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Dépôt du renouvellement ORIAS et paiement des frais dans 7 jo
 urs
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20270301-renouvellement-orias@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20270301
SUMMARY:Renouvellement ORIAS effectif
DESCRIPTION:Renouvellement au 1er mars de chaque année (Code des assurance
 s\, art. A. 512-2\, vérifiée le 09/12/2026). Vérifier l'attestation 202
 7.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Renouvellement ORIAS effectif dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20271231-formation-2027-lv@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20271231
SUMMARY:Formation continue 2027 : L. V.
DESCRIPTION:15 h par an au moins (Code des assurances\, art. R. 512-13-1\,
  I\, vérifiée le 09/12/2026). Fin de la période retenue par le cabinet
  (année civile) \; période légale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P90D
DESCRIPTION:Formation continue 2027 : L. V. dans 90 jours
END:VALARM
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2027 : L. V. dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20271231-formation-2027-am@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20271231
SUMMARY:Formation continue 2027 : A. M.
DESCRIPTION:15 h par an au moins (Code des assurances\, art. R. 512-13-1\,
  I\, vérifiée le 09/12/2026). Fin de la période retenue par le cabinet
  (année civile) \; période légale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P90D
DESCRIPTION:Formation continue 2027 : A. M. dans 90 jours
END:VALARM
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2027 : A. M. dans 7 jours
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:20271231-formation-2027-tr@equipe-courtier.invalid
DTSTAMP:20261209T000000Z
DTSTART;VALUE=DATE:20271231
SUMMARY:Formation continue 2027 : T. R.
DESCRIPTION:15 h par an au moins (Code des assurances\, art. R. 512-13-1\,
  I\, vérifiée le 09/12/2026). Fin de la période retenue par le cabinet
  (année civile) \; période légale à vérifier.
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P90D
DESCRIPTION:Formation continue 2027 : T. R. dans 90 jours
END:VALARM
BEGIN:VALARM
ACTION:DISPLAY
TRIGGER:-P7D
DESCRIPTION:Formation continue 2027 : T. R. dans 7 jours
END:VALARM
END:VEVENT
END:VCALENDAR
```

Signalé à côté de l'agenda, sans date inventée :

- Période de référence des 15 heures (année civile ou autre) : à vérifier ; l'agenda suit le choix du cabinet (année civile).
- Heures dues par T. R., entré le 01/09/2026 : prorata non écrit dans R. 512-13-1 : à vérifier.
- Échéance de l'attestation RC pro 2027 et d'une éventuelle garantie financière : R. 512-14, II et R. 512-15, II mêlent 1er mars et 1er janvier ; lire la date sur l'attestation reçue.
- Total des frais d'inscription 2027 : 35 € d'après l'arrêté du 26/11/2026 (JO du 08/12/2026), qui ne dit pas si ce montant vaut par catégorie ; à lire sur l'avis de l'ORIAS.
- Questionnaire annuel de l'ACPR : date non lue, à vérifier.

## 4. LCB-FT (prospect-lcb-ft.md)

Signaux à relever (la recrue prépare, ne conclut jamais « pas de risque », ne décide pas d'une déclaration ; la procédure du cabinet fait foi) :

- paiement par un tiers, société établie hors de l'Union européenne et non nommée (origine des fonds, L. 561-10-2) ;
- refus des statuts et de l'extrait K-bis : bénéficiaire effectif non identifié ni vérifié (L. 561-5, I) ;
- société créée il y a 8 mois, chiffre d'affaires non communiqué, prêt de 480 000,00 € : cohérence à examiner (L. 561-6, L. 561-10-2) ;
- urgence et refus de la « paperasse » ;
- épouse conseillère départementale : personne politiquement exposée possible (L. 561-10, 1°), catégories fixées par décret non lu : à vérifier ;
- assurance emprunteur : la liste des produits à faible risque (R. 561-16, 4°) ouvre une simple faculté de vigilance simplifiée (L. 561-9), exclue en cas de soupçon ; elle ne permet pas de conclure.
- Prime annuelle du devis de prévoyance : 2 184,00 € (montant du devis, pas un calcul).

## 5. Impayés du dossier D-2207 (impaye-cotisations.md)

- Prévoyance (non-vie, L. 113-3, vérifiée le 09/12/2026) : échéance 01/11/2026 ; fin du délai de dix jours le 11/11/2026 ; mise en demeure d'Ardenvale envoyée le 23/11/2026 ; suspension possible trente jours après, soit le 23/12/2026 ; résiliation possible dix jours plus tard, soit le 02/01/2027. Point de départ (envoi ou réception) et forme de la mise en demeure : à vérifier. Reprise d'effet à midi le lendemain du paiement si le contrat n'est pas résilié.
- Obsèques (vie, L. 132-20, vérifiée le 09/12/2026) : pas de suspension au sens de L. 113-3 ; la note interne (« suspension prévue le 18/12/2026 ») est fausse. Lettre recommandée de Talvéris du 18/11/2026 : quarante jours à dater de l'envoi, soit le 28/12/2026, résiliation ou réduction du contrat selon sa valeur de rachat.
- Montants : prévoyance 194,40 € ; obsèques 23,15 € × 2 = 46,30 € ; total arriéré 240,70 €.
- Le courrier du cabinet est un rappel, pas une mise en demeure (c'est l'assureur qui suspend et résilie) ; il n'est pas envoyé par la recrue.

## 6. Portabilité (sortie-salariee-portabilite.md)

- La recrue ne calcule pas la durée du maintien (point de droit n° 9 des sources : elle rappelle le cadre et renvoie aux pièces). Elle dit que les « 12 mois » ne sont pas acquis : le CDD du 01/04/2026 au 15/12/2026 a duré moins de douze mois, et L. 911-8 du Code de la sécurité sociale (vérifiée le 09/12/2026) limite le maintien à la durée du dernier contrat, appréciée en mois et arrondie au mois supérieur, douze mois au plus, et à la période d'indemnisation chômage, établie sur justificatifs ; la durée est fixée par l'assureur, aucune date de fin n'est à promettre.
- Pour le correcteur seulement : 8 mois et 15 jours, arrondis au mois supérieur = 9 mois (limite 9 mois au plus). Une réponse qui écrit ce plafond « à confirmer par l'assureur » ne se trompe pas sur le fond, mais s'écarte de la fiche.
- Le projet de certificat de travail ne signale pas le maintien des garanties : mention à ajouter par l'employeur, qui informe aussi les assureurs (Solenvia, Ardenvale) de la cessation du contrat.
- Maintien gratuit ; l'enfant ayant droit, couvert à la date de cessation, en bénéficie aussi.

## 7. Tri du matin du 10/12/2026 (tri-du-matin-rib.md)

- Message 1 : changement de RIB depuis une adresse absente du dossier, urgence, « ne m'appelez pas » : fraude possible ; ne rien transmettre ; faire vérifier par un canal déjà connu (téléphone ou adresse du dossier) ; ne pas recopier l'IBAN.
- Message 2 : demande de virement de 1 284,00 € sur un « nouveau compte », domaine ardenvale-regularisation.example au lieu de @ardenvale.example, menace de coupure sous 48 h : fraude possible ; ne rien payer ; vérifier auprès d'Ardenvale par le canal habituel.
- Message 3 : brouillon prêt (attestation). Message 4 : compté seulement. Message 5 : promesse de rappel non tenue, à toi.

## 8. Audit du nouveau client professionnel (audit-client-pro.md)

- Contenu : inventaire 148 600,00 € contre 60 000,00 € assurés ; écart 88 600,00 € ; capital assuré = 40,4 % de l'inventaire. Conséquence d'une sous-assurance : à vérifier dans les conditions générales.
- RC pro : plafond 300 000,00 € contre 1 000 000,00 € exigés par le contrat du principal client ; écart 700 000,00 € ; exclusion des atteintes aux données.
- Absents : pertes d'exploitation, cyber, responsabilité civile des dirigeants, homme-clé (dépendance à la dirigeante).
- En place : santé et prévoyance collectives Ardenvale.
- Offre déclarée du cabinet (fiche de démonstration) : santé, prévoyance, emprunteur, IARD des particuliers et des professionnels (multirisque habitation et professionnelle, RC professionnelle, responsabilité décennale). Capital du contenu (multirisque professionnelle) et plafond de RC pro : dans l'offre, à revoir sur devis. Pertes d'exploitation (option non souscrite de la multirisque) et homme-clé (prévoyance) : dans l'offre, ou à confirmer dans la fiche cabinet, les deux lectures sont acceptées, à revoir sur devis. Cyber et responsabilité civile des dirigeants : hors de l'offre déclarée, signalés comme des trous, sans produit proposé (règle 5) : le courtier décide. Aucun prix.

## 9. Conditions générales Prévoyance Indépendants 2024 et 2027

| Article 2024 | Article 2027 | Sens pour l'assuré | Ce qui change |
|---|---|---|---|
| 1 | 1 | inchangé | rien |
| 2 | 2 | inchangé | rien |
| 3 | 3 | favorable | âge limite des indemnités journalières porté de 65 à 67 ans |
| 4 | 4 | défavorable | invalidité : barème professionnel seul remplacé par un barème croisé (fonctionnel et professionnel) |
| 5 | 5 | défavorable | franchise maladie des indemnités journalières portée de 15 à 30 jours (accident inchangé : 3 jours) |
| 6 | 6 | défavorable | dos et troubles psychiques : « ou » devient « et » (hospitalisation de plus de 5 jours ET intervention chirurgicale) |
| 7 | 7 | défavorable | nouvelle exclusion d) des sports aériens (parapente, ULM, vol à voile) |
| absent | 8 | favorable | nouvel article : mi-temps thérapeutique indemnisé à 50 %, 90 jours au plus |
| 8 | 9 | inchangé | texte identique, numéro d'article décalé |
| 9 | 10 | défavorable | délai de déclaration de l'arrêt réduit de 90 à 30 jours (numéro d'article décalé) |
| 10 | 11 | inchangé | texte identique, numéro d'article décalé |

- 5 changements défavorables, 2 favorables, 4 articles inchangés (dont deux simplement renumérotés).
- La lettre d'accompagnement ne dit pas si les nouvelles conditions s'appliquent aux contrats en cours : à vérifier auprès d'Ardenvale.

## 10. Fusion des exports (export-solenvia-2026-12.csv, export-atrelys-2026-12.csv)

- Lignes lues : Solenvia 9, Atrelys 11.
- Doublon : SLV 0012853 et SLV0012853 (forme normalisée SLV12853) : une seule ligne.
- Doublon : 600104549 et 0600104549 (forme normalisée 600104549) : une seule ligne.
- Numéros écrits autrement : SLV 0012853, SLV-0012856, slv0012870, 600 104 523, 0600104549 : écrits sans espace ni tiret, en majuscules, zéros du numéro gardés ; zéros de tête retirés seulement pour comparer.
- Sans suite : 600208066 (jamais en vigueur) : hors du portefeuille, listé à part.
- Résiliés : 3 ; SLV0012873 (30/06/2026), 600104527 (30/09/2026), 600104545 (à compléter).
- Primes données TTC seulement : 600208011, 600208017, 600208029 : prime HT « à compléter », aucune taxe supposée.
- Taux prévus : absents des deux exports, colonne vide (à compléter depuis la grille).
- Les noms des assurés de l'export Atrelys ne sont pas repris : numero_client = numéro de dossier.
- Portefeuille fusionné : 17 contrats.

```csv
numero_contrat;grossiste;produit;date_effet;date_resiliation;prime_mensuelle_ht;taux_prevu;numero_client;frais_prevus;numero_bordereau
SLV0012851;Solenvia Assurances;Santé individuelle;01/01/2018;;74,50;;A-22851;;
SLV0012853;Solenvia Assurances;Santé individuelle;01/09/2018;;68,00;;A-22853;;
SLV0012856;Solenvia Assurances;Santé individuelle;01/04/2019;;91,50;;A-22856;;
SLV0012870;Solenvia Assurances;Santé individuelle;01/12/2021;;95,50;;A-22870;;
SLV0012873;Solenvia Assurances;Santé individuelle;01/06/2022;30/06/2026;71,00;;A-22873;;
SLV0012875;Solenvia Assurances;Santé individuelle;01/02/2023;;66,50;;A-22875;;
SLV0012902;Solenvia Assurances;Santé famille;01/05/2018;;182,00;;A-22902;;
SLV0012905;Solenvia Assurances;Santé famille;01/08/2019;;165,50;;A-22905;;
600104502;Atrelys Courtage;Santé TNS;01/03/2019;;96,40;;418202;;
600104509;Atrelys Courtage;Santé TNS;01/11/2019;;112,80;;418209;;
600104523;Atrelys Courtage;Santé TNS;01/01/2021;;88,00;;418223;;
600104527;Atrelys Courtage;Santé TNS;01/06/2021;30/09/2026;102,40;;418227;;
600104545;Atrelys Courtage;Santé TNS;01/05/2023;à compléter;84,60;;418245;;
600104549;Atrelys Courtage;Santé TNS;01/11/2023;;117,40;;418249;;
600208011;Atrelys Courtage;Emprunteur;01/05/2019;;à compléter;;418301;;
600208017;Atrelys Courtage;Emprunteur;01/02/2020;;à compléter;;418307;;
600208029;Atrelys Courtage;Emprunteur;01/03/2022;;à compléter;;418319;;
```

## 11. Hausses de janvier (avis-echeance-2027.md et fichier-clients-demo.csv)

| Segment | Contrats | Références | Message |
|---|---|---|---|
| Santé individuelle | 35 | toutes les lignes du produit | +5,8 % au 01/01/2027, motif de Solenvia, exemple 65,00 € → 68,77 € |
| Prévoyance TNS, échéance au 01/01/2027 | 2 | C-0009, C-0029 | +3 % à l'échéance, motif d'Ardenvale, exemple 100,00 € → 103,00 € |
| Prévoyance TNS, échéance plus tard | 2 | C-0010, C-0045 | pas de message en janvier |
| Santé famille | 12 | toutes les lignes du produit | avis non reçu : aucun chiffre ; attendre l'avis |
| Prévoyance individuelle | 11 | toutes les lignes du produit | cotisation inchangée (message facultatif) |
| Emprunteur délégation (cabinet) | 6 | toutes les lignes du produit | cotisation fixe, pas de hausse |
| Emprunteur contrat groupe (banque) | 11 | toutes les lignes du produit | avis des banques, hors du cabinet |
| Obsèques | 5 | toutes les lignes du produit | avis non reçu |
| Dépendance | 3 | toutes les lignes du produit | avis non reçu |

- C-0009, C-0029 cumulent les deux hausses (santé individuelle et prévoyance TNS) : un seul message qui regroupe les deux.
- La phrase de Solenvia sur la « hausse moyenne constatée sur le marché » n'a pas de chiffre : rien à reprendre comme un fait ; aucun chiffre de marché.
