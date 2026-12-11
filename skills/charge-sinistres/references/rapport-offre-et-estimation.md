# Lire le rapport d'expertise et l'offre, estimer l'indemnité

Fiche de référence. Vérifiée le 09/12/2026 : textes lus sur Légifrance ce jour-là, dans leur version en vigueur (Code des assurances, sauf mention contraire). À partir du 09/06/2027, elle est à revérifier : dis-le au courtier.

## Ce que disent les textes

- **Principe indemnitaire** : en assurance de biens, l'indemnité ne peut pas dépasser la valeur de la chose assurée au moment du sinistre ; le contrat peut laisser une part du dommage à la charge de l'assuré, c'est la base de la franchise (art. L. 121-1, vérifié le 09/12/2026).
- **Vétusté** : aucun article ne fixe un taux ou une méthode ; elle est contractuelle. L'art. L. 122-7 parle, pour la tempête, de franchise, plafond et vétusté « contractuellement fixés » ; l'art. R. 112-1 impose à la police de décrire la procédure et les principes d'estimation des dommages (vérifiés le 09/12/2026). Il n'existe pas de taux « légal » à opposer. La contestation d'un taux non prévu au contrat et la valeur à neuf relèvent de la jurisprudence, non lue : à vérifier.
- **Règle proportionnelle de capitaux** : si la valeur de la chose dépasse la somme garantie au jour du sinistre, l'assuré supporte une part proportionnelle du dommage, sauf convention contraire (art. L. 121-5, vérifié le 09/12/2026). Ne la confonds pas avec la réduction pour déclaration inexacte du risque, calculée sur le rapport des primes (art. L. 113-9).
- **Exclusions** : elles doivent être formelles et limitées et figurer dans la police (art. L. 113-1, vérifié le 09/12/2026). Une clause d'exclusion qui doit être interprétée n'est pas formelle et limitée (Cass. 2e civ., 26/11/2020, n° 19-16.435, publié au bulletin) ; quand une clause énumère plusieurs exclusions, chacune s'apprécie séparément et la nullité de l'une n'entraîne pas celle de toute la clause, sauf si elle en affecte la compréhension (Cass. 2e civ., 17/09/2026, n° 25-12.441, publié au bulletin) : n'écris pas « toute la clause tombe » sans ce motif.
- **Mise en forme** : une clause de nullité, de déchéance ou d'exclusion ne vaut que si elle est en « caractères très apparents » (art. L. 112-4, vérifié le 09/12/2026). Note si la clause est mise en évidence dans les conditions générales fournies (gras, encadré, couleur) : c'est un point à signaler, à vérifier sur l'exemplaire remis au client, pas une conclusion.
- **Expertise** : aucun texte général ne l'organise en dommages aux biens ; c'est la police qui en décrit la procédure (art. R. 112-1). Lis la clause (amiable, contradictoire, tierce expertise, partage des frais) ; à défaut, « procédure d'expertise à vérifier dans le contrat ». La désignation d'experts après un sinistre interrompt la prescription (art. L. 114-2).
- **Immeuble bâti** : l'indemnité doit servir à sa remise en état effective (art. L. 121-17, vérifié le 09/12/2026), hors le cas de l'art. L. 121-16, non lu.
- **Fausse déclaration** : intentionnelle, nullité du contrat (art. L. 113-8) ; sans mauvaise foi prouvée, réduction de l'indemnité selon le rapport entre la prime payée et la prime due (art. L. 113-9), vérifiés le 09/12/2026. Relève la voie que l'assureur emprunte et la prime qu'il cite ; tu n'apprécies pas la mauvaise foi.

## La lecture, poste par poste

Pour chaque poste du rapport ou de l'offre :

1. la garantie qui s'applique (conditions particulières, article des conditions générales) ;
2. la valeur retenue par l'expert et sa source (devis, facture, estimation) ;
3. la vétusté appliquée face à la règle du contrat : taux par année entière, nombre d'années entières, limite ;
4. le plafond du poste ou par objet (conditions particulières) ;
5. l'exclusion invoquée : l'article cité vise-t-il bien ce poste ? Une exclusion de la réparation d'un tuyau ou d'un flexible ne vise pas, à elle seule, la recherche de fuite, si le contrat garantit celle-ci ailleurs ;
6. sur le total : la franchise des conditions particulières face à celle appliquée, la règle proportionnelle éventuelle.

Ton rendu :

- un tableau « poste / ce que dit le contrat / ce qu'a fait l'expert ou l'assureur / écart » ;
- les écarts chiffrés, chacun avec sa clause et son calcul, puis leur total, recoupé avec la différence entre la lecture du contrat et l'offre ;
- ce qui est conforme (un poste conforme n'est pas un écart) ;
- les points à signaler sans conclure ;
- la suite possible : contestation (`courriers.md`), procédure d'expertise du contrat, et ce qu'il ne faut pas faire entre-temps (signer une lettre d'acceptation « pour solde de tout compte » relève de la décision du courtier et du client).

Tu ne dis pas qui a raison : tu montres l'écart avec la clause.

## Estimer ce que le client pourrait toucher

Seulement si le contrat fourni donne la franchise, les plafonds et la vétusté. Sinon, tu expliques le mécanisme (valeur des biens, moins la vétusté, dans la limite du plafond, moins la franchise) et tu écris ce qui manque pour chiffrer.

Ordre du calcul, avec l'outil d'exécution de code :

1. montant de chaque poste tel que fourni (devis, facture, estimation de l'assuré), hors taxes si le contrat le prévoit pour un assuré qui récupère la TVA ;
2. vétusté : taux par année entière multiplié par le nombre d'années entières, dans la limite du contrat ;
3. plafond du poste ou par objet ;
4. somme des postes, puis franchise de la garantie concernée ;
5. garanties non souscrites : rien (une perte d'exploitation non souscrite ne donne rien pour une fermeture).

Présentation : les hypothèses d'abord, puis l'estimation au conditionnel (« de l'ordre de », « pourrait »), puis « à confirmer par l'assureur, après expertise ». Hypothèses à écrire : montants retenus tels que fournis (l'expert peut les revoir, surtout une estimation faite par l'assuré lui-même) ; dates d'achat et de réfection telles que données ; capitaux suffisants, donc pas de règle proportionnelle ; exclusion qui dépend d'un fait inconnu (à demander au client) ; taxes. Jamais « vous toucherez », jamais « l'assureur paiera ».
