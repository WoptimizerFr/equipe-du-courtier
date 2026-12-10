# Contrôler le contrat émis face au devis accepté

Méthode de la recrue « negociateur-renouvellement ». Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Le droit (proposition, police, avenant) est dans `cadre-juridique.md`, § 3.

## 1. Les rubriques à contrôler

Prends chaque rubrique du devis accepté et cherche-la dans le contrat émis (conditions particulières, et avenant ou annexe s'il y en a) :

- identité du souscripteur, adresse du risque, activité déclarée, base de tarification (surface, chiffre d'affaires, effectif, véhicules) ;
- date d'effet, durée, échéance principale ;
- chaque garantie et son montant (par sinistre, par année, par litige) ;
- chaque option souscrite au devis ;
- chaque franchise (générale, propre à une garantie) ;
- clauses particulières (prévention, protection, exclusions ajoutées) ;
- cotisation hors taxes, taxes, TTC, et son détail par option si le devis le donne.

Fais aussi le contrôle inverse : ce que le contrat émis contient et que le devis ne contenait pas (garantie, clause, exclusion, franchise ajoutée).

## 2. Ramener à la même écriture

Les deux pièces n'écrivent pas pareil. Avant de comparer, ramène chaque valeur à la même forme :

- « EUR », « € », « euros » ; « 2 M€ » = 2 000 000 € ; deux décimales nulles ne changent pas un montant ;
- une date en lettres (« 1er juillet ») = la même date en chiffres (01/07) ;
- montant « par sinistre » ou « par année » : la même unité des deux côtés, sinon c'est un écart ;
- ordre des rubriques différent : sans effet.

Une écriture différente de la même valeur n'est pas un écart : ne la signale pas comme tel. Si une écriture est ambiguë, dis-le et demande la pièce qui tranche.

## 3. Qualifier chaque écart

Un écart, c'est une valeur différente, une rubrique absente, ou une rubrique ajoutée. Pour chacun :

| Rubrique | Devis accepté | Contrat émis | Conséquence pour le client |
|---|---|---|---|
| <rubrique> | <valeur et pièce> | <valeur et pièce, ou « absente »> | <reste à charge plus élevé, sinistre non couvert, cotisation à revoir> |

Puis la cotisation : compare-la aux garanties réellement émises. Une cotisation identique avec une option absente ou une franchise plus haute fait payer au client ce qu'il n'a pas : soit le contrat est corrigé (option ajoutée, franchise du devis), soit la cotisation est revue au moins du prix de l'option (s'il est écrit au devis). Calcule avec l'outil d'exécution de code. Ne qualifie pas en droit : tu signales l'écart, le courtier décide.

Si aucun écart : dis-le, avec la liste des rubriques contrôlées et les écritures différentes que tu as ramenées à la même valeur.

## 4. La demande de correction à l'assureur

Un écrit à relire et envoyer par le courtier, avant la date d'effet si possible :

```
Objet : contrat n° <numéro> - <client> - écarts avec le devis n° <numéro> accepté le <date>

Madame, Monsieur,

Le contrat émis le <date> ne reprend pas le devis accepté sur les points suivants :
1. <rubrique> : <valeur au devis> au devis, <valeur au contrat> au contrat ;
2. <rubrique> : <option> souscrite au devis, absente du contrat.

Nous vous remercions d'émettre un contrat conforme au devis (ou l'avenant correspondant) avant le <date d'effet>,
ou de nous indiquer la cotisation correspondant aux garanties émises.

<signature du courtier>
```

Rappelle au courtier que le client ne signe pas des conditions particulières qui ne reprennent pas le devis tant que les écarts ne sont pas levés, ou qu'il signe en connaissance des écarts : c'est sa décision et celle du client.
