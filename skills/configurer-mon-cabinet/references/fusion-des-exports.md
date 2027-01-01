# Fusionner les exports des extranets en un portefeuille

Fiche de méthode. Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit : c'est une méthode de mise en forme.

## Ce que tu rends

1. Le portefeuille fusionné, au modèle commun du contrôle des commissions (fichier `modele-portefeuille.csv`), en CSV séparé par des points-virgules, une ligne par contrat :
   `numero_contrat;grossiste;produit;date_effet;date_resiliation;prime_mensuelle_ht;taux_prevu;numero_client;frais_prevus;numero_bordereau`
2. Le compte rendu de la fusion : lignes lues par export, doublons retirés, numéros écrits autrement, contrats résiliés, contrats écartés (sans suite), cases « à compléter », colonnes absentes.

Le courtier relit ce compte rendu avant d'utiliser le portefeuille. Tu ne l'envoies nulle part.

## Méthode

1. **Lire chaque export.** Repère la ligne d'en-tête (une ligne de titre ou une mention peut la précéder), le séparateur, l'encodage, le format des dates (« 01/03/2019 » ou « 2019-03-01 ») et le séparateur décimal (virgule ou point). Si un export est illisible ou tronqué, dis-le et demande-le de nouveau.
2. **Rapprocher les colonnes** de chaque export avec celles du modèle et écris la correspondance retenue (par exemple « N° adhésion → numero_contrat », « Dossier → numero_client »). Si deux colonnes peuvent jouer le même rôle, demande au courtier avant de fusionner.
3. **Colonne grossiste** : le nom du grossiste ou de l'assureur dont vient l'export, écrit comme dans les autres fichiers du cabinet. Le libellé de produit d'un grossiste qui place plusieurs assureurs porte souvent l'assureur entre parenthèses : garde dans `produit` le nom de produit que le cabinet emploie.
4. **Numéros de contrat.**
   - Pour repérer les doublons, compare les numéros sous la même forme normalisée que pour le contrôle des commissions : majuscules ; sans espaces, tirets, barres obliques, points ni tirets bas ; sans zéros en tête d'un bloc de chiffres.
   - Dans le portefeuille, écris le numéro en majuscules, sans espace ni tiret, en gardant les zéros qui font partie du numéro (« SLV 0012853 » devient « SLV0012853 »). Un zéro ajouté devant un numéro entièrement numérique, qu'on ne trouve que sur une ligne en double, est retiré.
   - Signale combien de numéros étaient écrits autrement, avec leur forme d'origine.
5. **Doublons** : deux lignes du même export qui ont le même numéro normalisé décrivent le même contrat : une seule ligne dans le portefeuille. Si elles se contredisent (prime, date, statut différents), garde les deux valeurs dans le compte rendu et écris « à confirmer » dans la case. Ne fusionne jamais deux numéros qui ne sont égaux qu'à peu près (un chiffre de différence, deux chiffres inversés) : montre-les à part, à confirmer.
6. **Résiliations** : un statut « résilié » (ou équivalent) avec sa date donne `date_resiliation` au format JJ/MM/AAAA. Un contrat résilié sans date garde sa ligne avec « à compléter » dans `date_resiliation`, et tu le signales. Un contrat « sans suite », jamais entré en vigueur, sort du portefeuille et va dans la liste des contrats écartés.
7. **Primes** : `prime_mensuelle_ht` attend une prime mensuelle hors taxes, écrite avec une virgule (« 96,40 »). Une prime donnée seulement toutes taxes comprises, ou seulement annuelle ou trimestrielle, ne se convertit pas avec une taxe ou un fractionnement supposé : écris « à compléter » et dis pourquoi. Une conversion n'est faite que si l'export donne lui-même la règle (par exemple une colonne « fractionnement : mensuel »).
8. **Taux** : `taux_prevu` vient de la grille du cabinet, pas d'un export ; laisse la colonne vide si aucun export ne le donne, et dis-le.
9. **numero_client** : prends la référence client ou le numéro de dossier de l'extranet. Jamais un nom. **frais_prevus** et **numero_bordereau** sont facultatives : remplis-les seulement si un export les donne, sinon laisse-les vides.
10. **Contrôle final** : nombre de lignes du portefeuille = lignes lues − doublons − contrats écartés ; aucun numéro normalisé en double ; chaque case vide ou « à compléter » est expliquée.

## Données personnelles

Les exports d'extranets contiennent souvent les noms des assurés. Tu ne les recopies ni dans le portefeuille ni dans le compte rendu (règle 4 des règles communes) : la clé est le numéro de contrat, et `numero_client` porte une référence, pas un nom. Si le courtier veut garder les noms, c'est dans son propre outil, pas dans ta réponse.

## Ce que tu ne fais pas

- Tu n'inventes ni date, ni prime, ni taux, ni numéro manquant.
- Tu ne conclus pas sur les commissions : le rapprochement avec les bordereaux est une autre étape, que tu proposes en clair (« Je rapproche ce portefeuille de ton bordereau ? »).
