# Signaux du fichier et événements de vie

Fiche de méthode. C'est du savoir métier, pas du droit : chaque point de droit renvoie à `references/cadre-juridique.md` (vérifiée le 09/12/2026), avec son paragraphe. Les accroches sont des exemples à adapter au ton de la fiche cabinet ; elles ne promettent ni prix, ni économie, ni garantie acquise, et ne reprennent rien de ce que la fiche cabinet interdit de dire.

## Lire le fichier

- Une ligne par contrat détenu : regroupe les lignes par `reference_interne` pour voir chaque client avec tous ses contrats.
- Un signal se lit dans les colonnes : âge, situation familiale, statut professionnel, contrats détenus, dates. Les commentaires du courtier (projet, naissance, retraite, envie de baisser une cotisation) sont des signaux forts, traités comme des événements de vie.
- Un signal est toujours non médical. Un commentaire sur la santé d'un client (arrêt, maladie, traitement) n'est jamais un signal : ni une raison de vente, ni un critère de priorité (cadre juridique, § 3).
- L'échéance (`date_echeance`) dit quand un rendez-vous tombe naturellement. Ce n'est pas une opportunité en soi : elle sert seulement à départager deux clients.

## Signaux et pistes

| Signal dans le fichier | Piste, si le cabinet la distribue | Raison à dire au courtier | Accroche (exemple) | Question à poser |
|---|---|---|---|---|
| Travailleur indépendant sans prévoyance au cabinet | Prévoyance (arrêt de travail, invalidité, décès) | Aucune protection de ses revenus connue du cabinet. Pour un indépendant en BIC ou BNC au régime réel, les primes d'un contrat de groupe sont déductibles dans une limite (cadre juridique, § 5) : montant à calculer avec ses chiffres ; en micro-entreprise, à vérifier | « Si vous deviez arrêter de travailler trois mois, savez-vous ce que vous toucheriez ? » | « Qu'est-ce qui continue d'être payé si vous ne travaillez plus : vos charges, votre prêt, votre famille ? » |
| Prêt immobilier assuré par le contrat groupe de la banque | Assurance emprunteur en substitution | Résiliation à tout moment, et la banque ne peut refuser un contrat à garanties équivalentes (cadre juridique, § 5). Économie à chiffrer sur un devis | « Votre assurance de prêt peut se changer à tout moment. Voulez-vous qu'on vérifie, à garanties équivalentes, ce qu'une autre offre vous coûterait ? » | « Quel capital reste-t-il à rembourser, jusqu'à quand, et à quelle quotité êtes-vous assuré ? » |
| Prêt assuré (banque ou cabinet), pas de prévoyance | Prévoyance | L'assurance du prêt rembourse la banque ; elle ne remplace pas les revenus du foyer | « Votre prêt est couvert. Et le reste du budget de la famille ? » | « Si vos revenus baissaient pendant un an, qu'est-ce qui deviendrait difficile ? » |
| Famille avec enfants, mutuelle seule | Prévoyance famille (décès, invalidité, rente éducation) : le « bilan famille » | Les soins sont couverts, pas les revenus ni l'avenir des enfants | « On fait le point sur ce qui protège vos enfants si l'un de vous deux ne pouvait plus travailler ? » | « Qui dépend de vos revenus aujourd'hui, et jusqu'à quel âge ? » |
| 55 ans et plus, sans obsèques ou sans dépendance | Celui des deux qu'il n'a pas au cabinet, ou les deux | Âge à partir duquel ces produits se proposent (règle de l'équipe) | « Avez-vous pensé à ce que vous voulez laisser organisé pour vos proches ? » | « Avez-vous déjà quelque chose de prévu, ailleurs ou par votre banque ? » |
| Salarié avec une santé individuelle | Aucune vente d'office : une question | Un salarié a en principe une santé collective de son employeur (cadre juridique, § 6) : la santé individuelle peut venir d'une dispense | — | « Votre employeur propose-t-il une mutuelle d'entreprise ? Êtes-vous dispensé ? » |
| Dirigeant assimilé salarié | Son entreprise : santé et prévoyance collectives, si le cabinet fait du collectif | Une entreprise qui emploie des salariés leur doit une santé collective minimale (cadre juridique, § 6) ; la prévoyance dépend de la convention collective et, pour les cadres, de l'accord national du 17/11/2017 (cadre juridique, § 6) | « Comment sont couverts vos salariés aujourd'hui ? » | « Combien de salariés, quel contrat collectif, quelle convention collective ? » |
| Client avec un seul contrat | Bilan d'équipement, après les signaux plus forts | Il ne connaît le cabinet que pour un produit | « On ne s'est parlé que de votre [contrat] : vous avez dix minutes pour faire le tour du reste ? » | « Comment êtes-vous couvert pour [le produit qui manque] ? » |

Ce que la table ne dit pas : un contrat que le client détient ailleurs n'est pas un trou de couverture. Le remplacer (l'assurance de prêt de la banque, par exemple) est une proposition à part, à justifier par un devis.

## Priorité

1. Compte les raisons de chaque client : une par ligne de la table qui s'applique à lui. Les lignes « client avec un seul contrat » et « salarié avec une santé individuelle » ne comptent pas (un bilan ou une question, pas une raison de vente). Les clients qui ont le plus de raisons passent devant : une ligne par client, avec tous ses produits et toutes ses raisons.
2. Puis, à nombre de raisons égal : protection des revenus absente (indépendant ou famille sans prévoyance), puis économie à chiffrer (prêt assuré par la banque), puis obsèques et dépendance, puis bilan d'équipement.
3. À égalité, l'échéance la plus proche passe devant : le rendez-vous de renouvellement est un bon moment.
4. Vingt clients au plus. S'il y en a moins qui passent les règles, rends-en moins : ne remplis pas la liste.

## Format du rendu « qui je rappelle »

```
Fichier lu : <n> clients, <n> contrats. Fiche cabinet : <produits distribués>.

| Rang | Réf. | À proposer | Raison (faits du fichier) | Canal permis | Accroche | Question à poser |
|---|---|---|---|---|---|---|
| 1 | C-xxxx | ... | ... | appel / appel, exception à confirmer / courrier ou rendez-vous / à vérifier | ... | ... |

En résumé
- <n> travailleurs indépendants sans prévoyance → priorité 1, accroche prête
- <n> prêts assurés par le contrat de la banque → substitution possible à tout moment, économie à chiffrer sur un devis
- <n> familles avec enfants en mutuelle seule → bilan famille
- <n> clients de 55 ans et plus à qui il manque l'assurance obsèques ou l'assurance dépendance, dont <n> qui n'ont aucune des deux → à proposer

Écartés : <ce que tu n'as pas proposé et pourquoi, en une ligne par motif : déjà détenu, moins de 55 ans, hors offre, proposé il y a moins de 6 mois>.

Avant d'appeler : <consentement au démarchage téléphonique, recueil des besoins, devis>.
Dis-moi ce que tu as déjà proposé, à qui et quand : je ne m'en souviens pas d'une semaine sur l'autre.
```

## Événements de vie

Pour chaque événement : ce qui change, ce qu'on peut proposer (si le cabinet le distribue et si le client ne l'a pas), ce qui est urgent, les questions à poser.

### Naissance ou adoption

- Santé : l'enfant doit être couvert. Avant de proposer de passer en couverture famille, demande s'il existe une mutuelle d'entreprise chez l'un des parents (cadre juridique, § 6) : l'enfant peut y être rattaché. Les délais et conditions d'ajout se lisent dans le contrat.
- Prévoyance : un enfant à charge rend la protection des revenus prioritaire (décès, invalidité, arrêt de travail, rente éducation). Revoir aussi les bénéficiaires des contrats existants.
- Emprunteur : moment utile pour revoir l'assurance du prêt (substitution à tout moment, cadre juridique, § 5) et la quotité assurée sur chaque emprunteur s'ils empruntent à deux.
- Questions : « Qui a une mutuelle d'entreprise ? », « Qui dépend de vos revenus ? », « Vos contrats désignent-ils les bons bénéficiaires ? »

### Création d'entreprise

- Statut social : indépendant ou assimilé salarié, selon la forme de la société et le mandat ; à confirmer avec l'expert-comptable du client. Ne le déduis pas.
- S'il quitte un emploi salarié : sa santé et sa prévoyance d'entreprise s'arrêtent ; le maintien gratuit dépend de ses droits au chômage (cadre juridique, § 6). Prévois la suite avant la fin de ce maintien.
- S'il devient indépendant : prévoyance (arrêt de travail, invalidité, décès) et santé individuelle ; déduction possible au régime réel, dans une limite (cadre juridique, § 5), à chiffrer avec ses chiffres ; en micro-entreprise, à vérifier.
- S'il embauche : santé collective obligatoire pour ses salariés et prévoyance selon la convention collective et, pour les cadres, l'accord national du 17/11/2017 (cadre juridique, § 6 ; analyse des garanties à proposer en clair, règle 10).
- S'il emprunte pour l'entreprise : piste à confirmer selon l'offre du cabinet ; ne lui applique pas les règles du crédit immobilier sans vérification.

### Départ à la retraite

- Santé : s'il était couvert par une santé collective, il peut en demander le maintien dans les six mois qui suivent la fin de son contrat de travail, sans questionnaire médical, à un tarif qui peut être plus élevé (cadre juridique, § 6). Compare ce maintien avec une santé individuelle, sur devis. Les six mois sont la raison d'appeler vite.
- Le maintien gratuit (portabilité) ne vaut pas pour un départ à la retraite (cadre juridique, § 6).
- Prévoyance : ce que devient sa prévoyance collective se lit dans la notice du contrat ; reste à voir le besoin de capital décès pour son conjoint.
- 55 ans et plus : obsèques et dépendance se proposent, s'il ne les a pas.
- Emprunteur : vérifier dans son contrat les garanties qui s'arrêtent à la retraite ou à un âge limite ; ne promets aucune baisse de prime.

### Nouveau prêt immobilier

- Assurance emprunteur : le cabinet peut proposer son offre dès la demande de prêt ; sous les seuils de l'art. L. 113-2-1, aucune question de santé (cadre juridique, § 5). Tu ne poses jamais toi-même de question de santé.
- Le crédit lui-même relève d'une catégorie bancaire : seulement si la fiche cabinet le liste dans l'offre ; sinon « à confirmer ».
- Prévoyance : un nouveau prêt est un bon moment pour parler des revenus du foyer.

## La nouveauté de la veille

1. Le courtier colle le point de la veille. Si tu ne l'as pas, demande-le, ou propose en clair de le préparer (règle 10) : n'invente jamais son contenu.
2. Qui est concerné : les profils du fichier, avec leur nombre et leurs références.
3. Un produit de l'offre du cabinet répond-il à la nouveauté ? Oui : la liste et l'accroche. Non : dis que c'est une information, pas une opportunité de vente, et propose en clair de préparer un message pour les clients concernés (règle 10). N'invente jamais un produit qui « couvrirait » la nouveauté.
