# Sécurité des données publiées

Le site public ne contient que le championnat simulé. Les données d'OpenF1 et de Jolpica restent sur le poste qui les a collectées, tant que ces fournisseurs n'ont pas confirmé leur mise en ligne.

## Deux environnements

| | Local | Public |
| --- | --- | --- |
| Commande | `npm run dev:local` | `npm run build` |
| Données | Exports réels de `data-engine/publication` | Championnat fictif, saisons 2041 à 2043 |
| Accès | Serveur de développement, adresse 127.0.0.1 | GitHub Pages |
| Étiquette | « Données réelles, poste local » | « Démonstration » sur chaque page |
| Construction possible | Non, la commande s'arrête en erreur | Oui |

Le mode `published`, prévu pour les données réelles, refuse de se construire. Il lit `data-engine/config/sources.toml`, où l'autorisation de redistribution vaut « non » pour les deux sources. L'intégration vérifie ce refus à chaque envoi.

## Contrôle de l'artefact

`npm run inspect` examine chaque fichier du site construit. Il s'exécute avant l'envoi vers GitHub Pages. Un seul écart arrête la publication, et un contrôle qui échoue la refuse aussi.

| Contrôle | Ce qui est refusé |
| --- | --- |
| Liste des ressources | Tout fichier absent de la liste ou du manifeste de démonstration |
| Empreinte SHA-256 | Une ressource modifiée sans avoir été acceptée |
| Fournisseur | Toute donnée dont la source n'est pas `demo` |
| Licence | Toute donnée dont la licence n'est pas CC0 1.0 |
| Dates | Une saison antérieure à 2040 |
| Noms | Une quarantaine de pilotes et d'écuries réels |
| Adresses | Les serveurs des fournisseurs de données |
| Secrets | Jetons GitHub, clés d'accès, clés privées, jetons de session |
| Poste de travail | Chemins personnels, courriels, cartes de source |
| Images | Métadonnées Exif, XMP ou texte |
| Code | Un programme qui lirait `data/v1` ou `data/local` |
| Poids | Plus de 20 Mo |

La règle ne dépend donc pas du nom des dossiers. Les tests placent des fichiers interdits dans un vrai site construit et vérifient chaque refus : [inspection.test.ts](../../tests/unit/inspection.test.ts).

Résultat sur le site livré : 553 fichiers conformes, 8,5 Mo.

Une ressource ajoutée dans `public/` doit être acceptée par `node scripts/inspect-dist.mjs --accept`. La modification de [public-assets.json](../../public-assets.json) apparaît alors dans le commit, où elle peut être relue.

## Après la publication

Le workflow relit l'adresse publique et compare chaque fichier à l'inventaire contrôlé, octet par octet. Il s'assure aussi que des adresses sensibles répondent 404, par exemple `.env`, `.git/config` ou `data/v1/manifest.json`.

## Protection du visiteur

| Mesure | Effet |
| --- | --- |
| Politique de sécurité du contenu | Rien ne se charge ni ne s'envoie hors du site |
| Aucun cookie, aucune mesure d'audience | Pas de bandeau à afficher |
| Polices, modèle et bibliothèques servis par le site | Aucun appel à un tiers |
| Page « Mentions et crédits » | Auteur, hébergeur, sources, licences et vie privée |

GitHub Pages ne permet pas de choisir les en-têtes HTTP. La politique de sécurité est donc écrite dans la page. Elle ne peut pas interdire l'affichage du site dans un cadre d'un autre site ; le risque est faible, puisqu'il n'y a ni compte ni formulaire.

## Workflows

Les droits par défaut sont en lecture. Seul le job de déploiement peut écrire vers Pages. Les actions externes sont fixées par leur empreinte. L'environnement `github-pages` n'accepte que la branche `main`.

Une collecte ne déclenche aucune publication. Il faudrait réunir la variable `CORDE_PAGES` et un accord consigné pour chaque fichier. Aucun des deux n'existe. La phase 05B a précisé ces règles : voir [REAL_DATA_INTEGRATION.md](../phase_05b/REAL_DATA_INTEGRATION.md).

## État des droits

| Source | Licence | Mise en ligne de fichiers dérivés |
| --- | --- | --- |
| Jolpica | CC BY-NC-SA 4.0 | Non confirmée |
| OpenF1 | CC BY-NC-SA 4.0 | Non confirmée |

La demande aux fournisseurs reste à envoyer par le propriétaire. Les [messages sont prêts](../phase_05b/PROVIDER_PERMISSION_REQUESTS.md). Ils mentionnent aussi les [réponses gardées dans les tests](01_PRODUCTION_AUDIT.md#constats-sur-les-fichiers-suivis).
