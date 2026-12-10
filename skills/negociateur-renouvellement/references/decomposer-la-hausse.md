# Décomposer la hausse d'un renouvellement

Méthode de la recrue « negociateur-renouvellement ». Fiche vérifiée le 09/12/2026 ; à partir du 09/06/2027, elle est à revérifier : dis-le au courtier. Elle ne contient aucune règle de droit : l'indexation, les franchises et les barèmes viennent du contrat, et tu les présentes comme tels. Le droit est dans `cadre-juridique.md`.

Les montants de cette fiche sont écrits `<montant>` : ils se calculent toujours avec l'outil d'exécution de code, sur les pièces du courtier. Sans cet outil, écris chaque calcul ligne à ligne et écris en tête que les totaux sont à vérifier.

## 1. Lire les pièces

| Pièce | Ce que tu y lis | À surveiller |
|---|---|---|
| Avis d'échéance | Ancienne et nouvelle cotisation (hors taxes, taxes, TTC), date d'échéance, pourcentage annoncé, parfois l'indice | L'« ancienne » cotisation est souvent celle de la dernière échéance, avant les avenants de l'année. Le pourcentage annoncé est souvent calculé sur le TTC. Une phrase du type « adaptation de notre tarif » ne donne ni montant ni motif |
| Contrat de l'année | Conditions particulières à jour (édition après le dernier avenant), montants de garantie, franchises, cotisation en vigueur, barème des options | Une cotisation d'ajustement d'avenant (au prorata) n'est pas la cotisation annuelle |
| Contrat de l'an dernier | Les mêmes rubriques un an plus tôt | Compare rubrique par rubrique : ce qui a changé et par quel avenant |
| Conditions générales | Clause d'indexation (indice, valeur retenue, ce qui est indexé), clause de résiliation | Souvent absentes : sans elles, l'indexation et le délai de résiliation ne sont pas lus |
| Relevé de sinistres | Sinistres par exercice, réglés, provisions, état ; parfois les primes | Exercice en cours non clos ; montants après franchise ou non |
| Chiffres du client | Chiffre d'affaires, effectif, surfaces, véhicules, prévention | Ce sont des déclarations : écris leur source et leur date |

Dis en tête ce que tu as lu et ce qui manque, et ce que chaque manque empêche.

## 2. Comparer le contrat de l'an dernier et celui de l'année

Fais un tableau, une ligne par rubrique : garanties et montants, franchises, options, base de tarification déclarée (chiffre d'affaires, effectif, surface, véhicules), indice de la cotisation, cotisation hors taxes. Pour chaque différence : la valeur de chaque contrat et l'avenant qui l'explique (numéro, date d'effet, signature). Une différence sans avenant est à signaler au courtier (`cadre-juridique.md`, § 3).

Vérifie aussi que la cotisation de l'année est bien celle de l'an dernier indexée : cotisation de l'an dernier × indice de l'année / indice de l'an dernier. Si l'écart n'est pas nul, il y a eu une autre hausse l'an dernier : écris-le.

## 3. Les postes de la hausse

Pars des deux cotisations hors taxes de l'avis. L'écart se décompose en postes, dans cet ordre :

1. **Avenants de l'année** : cotisation annuelle hors taxes ajoutée ou retirée par chaque avenant, lue à l'avenant (pas la cotisation d'ajustement au prorata). C'est une décision du client : présente-le à part.
2. **Indexation** : seulement si tu as lu la clause, le nom de l'indice et ses deux valeurs (celle de la cotisation en vigueur et celle d'échéance), dans le contrat, l'avis ou un document du courtier. Calcul : base indexée × (indice d'échéance − indice en vigueur) / indice en vigueur. La base est ce que la clause indexe, en général la cotisation hors taxes en vigueur, avenants compris. Si la clause dit que les montants ou franchises ne sont pas indexés, ne les indexe pas.
3. **Base de tarification** (chiffre d'affaires, effectif, surface, véhicules, montants de garantie) : un montant seulement si une pièce de l'assureur le donne. Une base déclarée qui a changé sans montant dans les pièces s'écrit « effet à chiffrer par l'assureur ».
4. **Part non expliquée** : écart total − postes 1 à 3. Écris son montant hors taxes et son pourcentage de la cotisation en vigueur, et « non expliquée par les pièces : à demander à l'assureur ». Ne la répartis pas, ne l'attribue pas à la sinistralité, au marché ou à un arrondi sans pièce qui le dise.
5. **Taxes** : variation des taxes entre les deux cotisations. Si le taux est le même sur les deux, dis qu'il n'y a pas de hausse propre aux taxes ; sinon, isole l'effet du changement de taux.

Recoupe et écris l'addition : postes 1 + 2 + 3 + 4 = écart hors taxes de l'avis ; écart hors taxes + écart de taxes = écart TTC de l'avis. Si l'addition ne tombe pas au centime, ne la force pas : cherche l'erreur ou écris l'écart restant.

Deux présentations sont justes et donnent la même part non expliquée : avenant non indexé et indexation sur la cotisation en vigueur avenant compris ; ou avenant indexé et indexation sur la cotisation de la dernière échéance. Dis laquelle tu utilises.

Puis donne **la hausse hors avenants** : nouvelle cotisation face à la cotisation en vigueur (avenants compris), hors taxes et TTC, avec la part d'indexation et la part non expliquée. C'est la hausse décidée par l'assureur, celle qui se négocie.

## 4. Si l'indice n'est pas dans les pièces

Le contrat renvoie à une clause des conditions générales non fournies, ou l'avis dit « indexation » sans indice ni valeurs : l'indexation n'est pas chiffrable. N'emploie aucun indice d'usage, aucun indice d'une autre branche, aucune valeur supposée, aucun indice public dont tu ne sais pas s'il est celui du contrat. Écris :

- l'écart total, hors taxes et TTC, et son pourcentage ;
- « hausse dite d'indexation, non vérifiable : indice et valeurs absents des pièces » ;
- ce qu'il faut : la clause d'indexation (article des conditions générales), le nom de l'indice, ses deux valeurs, ou la réponse écrite de l'assureur ;
- la même absence pour la clause de résiliation si elle renvoie aussi aux conditions générales.

## 5. La sinistralité

Depuis le relevé de l'assureur :

- par exercice : nombre de sinistres, montants réglés, provisions, primes si le relevé les donne ;
- sur la période : totaux et rapport sinistres / primes = (réglés + provisions) / primes, sur la même base que celle du relevé (hors taxes en général) ; par exercice aussi, en disant qu'un exercice non clos est partiel ;
- pour chaque sinistre : date, nature, garantie, montant, état (clos, en cours) ;
- la prévention mise en place depuis, avec sa source.

Sans primes au relevé, ne calcule pas de rapport avec des primes reconstituées sans le dire : écris d'où viennent les primes utilisées. Un sinistre récent peut expliquer une majoration ; seul l'assureur peut le dire, et tu l'écris ainsi.

## 6. Ce qui se négocie

À partir des postes : la part non expliquée (justification ou retrait), les options du barème du contrat (franchise, garanties optionnelles), les montants de garantie à revoir avec le client, la base de tarification à mettre à jour si elle a baissé (`cadre-juridique.md`, § 2 pour la diminution du risque), la mise en concurrence. Un avenant décidé par le client ne se négocie pas comme une hausse : il se confirme ou se retire avec lui.

## 7. Le rendu

```
Hausse de la <garantie> <client> au <date d'échéance>, assureur <assureur>
Pièces lues : <liste> ; manquent : <liste et ce que cela empêche>

Cotisation de la dernière échéance : <montant> HT, <montant> de taxes, <montant> TTC
Nouvelle cotisation : <montant> HT, <montant> de taxes, <montant> TTC
Hausse : +<montant> TTC (+<pourcentage>), +<montant> HT

Postes hors taxes
- Avenant n° <n> (<objet>, effet le <date>) : +<montant>
- Indexation (<article>, <indice>, <valeur> → <valeur>) : <base> × <variation> / <valeur> = +<montant>
- Non expliquée par les pièces : +<montant> (+<pourcentage> de la cotisation en vigueur), à demander à l'assureur
- Taxes : +<montant> (taux identique / différent)
Recoupement : <addition> = <écart de l'avis>

Hausse hors avenants : <montant> → <montant> TTC, +<montant> (+<pourcentage>)
Sinistralité : <n> sinistres sur <n> exercices, <montant> réglés, <montant> de provisions, primes <montant>, sinistres / primes <pourcentage>
Ce qui se négocie : <liste>
```
