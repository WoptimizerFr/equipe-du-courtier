# ACPR : peut-on lire et reprendre la page des publications ?

Lu le 09/12/2026. Pages consultées : https://acpr.banque-france.fr/robots.txt, https://acpr.banque-france.fr/fr/mentions-legales (« Mise à jour le 2 Mars 2026 »), https://acpr.banque-france.fr/en/legal-notices (version anglaise, mise à jour le 13/08/2025), https://acpr.banque-france.fr/fr/protection-des-donnees-personnelles-0, https://acpr.banque-france.fr/fr/aide, https://acpr.banque-france.fr/fr/abonnements. Le pied de page ne propose ni « conditions d'utilisation » ni « crédits » : seulement mentions légales, accessibilité, aide, protection des données, cookies, plan du site.

## Ce que disent (et ne disent pas) les pages

- Mentions légales : éditeur (ACPR, directrice de la publication : la secrétaire générale), hébergeur (Jouve SAS). Aucune clause de propriété intellectuelle, de réutilisation, de reproduction ni d'accès automatisé. La version anglaise est identique sur ce point.
- `robots.txt` : un seul groupe, `User-agent: *`. Les interdits sont `Disallow: /core/`, `Disallow: /profiles/`, `Disallow: /search/`, `Disallow: /search?`, `Disallow: /admin/`, `Disallow: /user/login`, etc. La page `/fr/publications-acpr` n'est pas visée.
- Pas de flux RSS public. Les alertes par mail existent (`/fr/abonnements`) : c'est la solution de repli, non retenue puisque la lecture n'est pas interdite.
- Droit applicable à défaut de licence propre : Code des relations entre le public et l'administration (lu sur Légifrance le 09/12/2026).
  - Art. L. 321-1 : « Les informations publiques figurant dans des documents communiqués ou publiés par les administrations […] peuvent être utilisées par toute personne qui le souhaite » à d'autres fins que celles de la mission de service public.
  - Art. L. 322-1 : « Sauf accord de l'administration, la réutilisation des informations publiques est soumise à la condition que ces dernières ne soient pas altérées, que leur sens ne soit pas dénaturé et que leurs sources et la date de leur dernière mise à jour soient mentionnées. » La date à montrer est donc « la date de leur dernière mise à jour » : pour une publication, la date affichée sur la page de l'ACPR.
  - Art. L. 321-2 : les documents sur lesquels des tiers détiennent des droits de propriété intellectuelle ne sont pas des « informations publiques » ; on ne reprend que titres, dates et liens, jamais le contenu d'une publication.

## Conclusion

1. Un programme peut-il lire la page une fois par semaine ? **Oui.** Aucun texte du site ne l'interdit, `robots.txt` ne vise pas cette page, et la charge est d'une requête hebdomadaire. Le robot se déclare (`equipe-du-courtier-veille/0.1`, sans nom ni adresse).
2. Le dépôt peut-il garder une copie de la page comme fixture de test ? **Oui, réduite** : `tests/veille/fixtures/acpr_publications.html` ne garde que la liste « Publications consultables » (titres, dates, liens), avec un commentaire donnant l'adresse et la date de lecture. Aucun texte de publication, aucune image.
3. Les titres et liens peuvent-ils figurer dans l'édition ? **Oui**, sous les conditions de l'art. L. 322-1 : titre repris tel quel, lien vers la publication de l'ACPR, source (« ACPR ») et date de mise à jour indiquées, c'est-à-dire la date de publication affichée par l'ACPR. Le résumé d'une publication est écrit par nous, sans en altérer le sens.

Le lecteur lit la page 1 (12 publications, plusieurs mois) et ne suit `?page=N` que si la fenêtre demandée n'est pas couverte (5 pages au plus), sinon il lève une erreur.

Limite : ce n'est pas une licence expresse, c'est l'absence d'interdiction plus le régime légal de réutilisation des informations publiques. Si l'ACPR ajoute des conditions, ce fichier est à reprendre ; le lecteur lève `ErreurStructure` si la page change de forme.
