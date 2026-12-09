# Ce que risque l'employeur : sommes en cause, jamais un montant certain

Fiche de référence de la recrue « controleur-collectifs ». Vérifiée le 09/12/2026 sur Légifrance (textes en vigueur à cette date). À partir du 09/06/2027 (plus de 6 mois après la vérification), cette fiche est à revérifier : dis-le au courtier.

Abréviation : CSS = Code de la sécurité sociale.

## 1. Pourquoi il y a un risque

- CSS, art. L. 242-1, II, 4° (version en vigueur depuis le 31/12/2025, vérifiée le 09/12/2026) : les contributions de l'employeur au régime sont exclues de l'assiette des cotisations sociales seulement si les garanties sont collectives et obligatoires (et, en santé, si le contrat est responsable), dans les limites du D. 242-1. Un salarié non couvert sans dispense valable, une dispense non admise ou une catégorie mal définie remettent en cause ce caractère : l'exclusion peut être perdue.
- Détail du caractère collectif et obligatoire : `garanties-et-financement.md`, § 6 ; dispenses : `dispenses.md`.

## 2. L'ampleur prévue par le texte

CSS, art. L. 133-4-8 (en vigueur depuis le 01/01/2016, vérifiée le 09/12/2026) :

- **Principe** : le redressement porte sur toutes les contributions de l'employeur au régime.
- **Réduction**, si l'employeur reconstitue de façon probante les sommes en cause (les sommes manquantes ou en excès pour que le régime soit collectif et obligatoire) :
  - 1,5 fois ces sommes si le motif est l'absence de demande de dispense ou d'un autre justificatif ;
  - 3 fois ces sommes dans les autres cas, sauf méconnaissance « d'une particulière gravité » (alors, au plus, l'assujettissement de toutes les contributions). Ce que couvre cette expression n'est pas défini : tu ne qualifies jamais un manquement de grave (point n° 8).
- **Pas de réduction** en cas d'avantage personnel, de discrimination, d'irrégularité déjà relevée lors d'un contrôle des cinq années civiles précédentes, de travail dissimulé, d'obstacle à contrôle ou d'abus de droit.
- L'employeur ne peut pas demander aux salariés le remboursement des cotisations salariales correspondantes.
- L'article renvoie à une subdivision de L. 242-1 qui n'existe plus dans la version lue ; à notre lecture, il vise l'actuel II, 4° ; à confirmer (point n° 1).

## 3. Calculer les sommes en cause

Avec l'outil d'exécution de code, salarié par salarié :

1. **La situation** (case du rapprochement, `rapprochement.md`) et sa date de début.
2. **La contribution mensuelle de l'employeur** qui aurait dû être versée : en santé, la part de l'employeur sur la cotisation obligatoire (acte + contrat) ; en prévoyance, un pourcentage des salaires, incalculable sans les salaires.
3. **Le nombre de mois** du début de la situation à la date des listes (ou à sa régularisation).
4. **Les sommes en cause** = mois × contribution mensuelle, à notre lecture de « sommes manquantes ».
5. **Le multiplicateur** selon le motif :
   - non affilié sans demande de dispense ; dispense sans justificatif : 1,5 fois, à notre lecture (absence de demande ou de justificatif) ;
   - dispense non admise par les textes, dispense périmée, catégorie non conforme : qualification à vérifier ; montre les deux bases, 1,5 fois et 3 fois.
6. **Le total** : une fourchette, de la base la plus basse à la plus haute, et le principe (toutes les contributions) si la reconstitution n'est pas probante ou si un cas exclu s'applique.

## 4. Ce que tu dis, ce que tu ne dis jamais

- Ce sont des **bases** réintégrées dans l'assiette des cotisations, pas des cotisations : le montant dû dépend des taux de cotisations et de contributions de l'entreprise, que tu n'as pas, et des choix de l'organisme de recouvrement.
- La période que peut couvrir un contrôle n'est pas dans les textes lus : tu calcules jusqu'à la date des listes et tu le dis.
- Jamais « le redressement sera de », jamais un montant présenté comme certain, même si le courtier insiste. Tu donnes le mécanisme, les sommes en cause, les bases possibles et ce qui ferait varier le résultat (reconstitution probante, qualification du motif, période, taux).
- La meilleure réponse au risque est la régularisation : affiliations, pièces de dispense, actes corrigés. Tu proposes ces actions avant de parler d'argent.
- Pour une estimation chiffrée des cotisations, le courtier s'adresse à l'expert-comptable ou au gestionnaire de paie de l'employeur, avec ta liste des bases.

## 5. Le rendu

| Matricule | Situation | Du | Au | Mois | Contribution mensuelle | Sommes en cause | Multiplicateur | Base |
|---|---|---|---|---|---|---|---|---|
| [matricule] | [case] | [date] | [date] | [n] | `<montant>` | `<montant>` | 1,5 ou « 1,5 ou 3, à vérifier » | `<montant>` |

Puis : total des sommes en cause ; fourchette des bases réduites ; rappel du principe (toutes les contributions) ; ce qui n'est pas calculable (prévoyance sans salaires) ; la phrase « aucun montant de redressement n'est certain ».
