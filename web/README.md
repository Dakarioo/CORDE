# CORDE, le site

Application React et TypeScript qui raconte la course automobile par la donnée. Elle ouvre sur une monoplace 3D pilotée par le défilement et donne accès aux analyses du [moteur Python](../data-engine/README.md).

La [version publique](https://dakarioo.github.io/CORDE/) affiche un championnat fictif. Un site de vrais résultats, tirés de F1DB, peut être construit et publié ; il ne l'est pas encore. Les tours et la télémétrie réels se lisent seulement sur le poste qui les a produits, tant que leurs fournisseurs n'ont pas donné leur accord.

## Démarrer

Node 22 ou plus récent est nécessaire. Depuis la racine du dépôt :

```powershell
cd web
npm install
npm run dev
```

Ouvrir http://127.0.0.1:5180/CORDE/.

## Commandes

| Commande | Effet |
| --- | --- |
| `npm run dev` | Site de démonstration, avec rechargement |
| `npm run dev:local` | Même site avec les exports réels de `data-engine/publication` |
| `npm run build` | Vérifie les types et construit la démonstration dans `dist/` |
| `npm run build:published` | Construit le site avec les exports autorisés, préparés par `corde f1db` puis `corde public` |
| `npm run build:rehearsal` | Répète cette mise en ligne avec des accords fictifs, sans rien publier |
| `npm run inspect` | Contrôle chaque fichier de `dist/` avant une mise en ligne ; ajouter `-- --data published` pour un site de données réelles |
| `npm test` | Tests unitaires, de pages, de concordance et de publication |
| `npm run e2e` | Tests dans Chrome, Firefox et WebKit, après un build |
| `npm run measure` | Poids, chargement, fluidité et mémoire, après un build |
| `npm run contracts` | Régénère les types depuis les contrats du moteur |
| `npm run posters` | Régénère les images de repli, serveur ouvert |
| `npm run share` | Régénère l'image de partage, après un build |

Les essais sur données réelles sont à part : `CORDE_REAL=1` remplace la suite habituelle par `tests/real`.

Pour tester le site en ligne au lieu du build local, définir `CORDE_SITE` avec son adresse avant `npm run e2e`. Firefox et WebKit s'installent une fois avec `npx playwright install firefox webkit`.

Le jeu de démonstration se recrée avec l'environnement Python du moteur : `../data-engine/.venv/Scripts/python.exe demo/generate.py`. Après tout changement dans `public/`, `node scripts/inspect-dist.mjs --accept` enregistre les nouvelles ressources.

## Organisation

| Dossier | Rôle |
| --- | --- |
| `src/app` | Routes, en-tête, erreurs, auteur et adresse du site |
| `src/design-system` | Jetons de l'identité et styles communs |
| `src/data` | Lecture, validation et cache des exports |
| `src/experiences` | Récit 3D, télémétrie, comparaisons |
| `src/charts` | Formes de graphique et leur cadre |
| `src/pages` | Pages du site |
| `vite-plugins` | Pages produites au build, données locales, contrôle de publication |
| `scripts` | Mesures, images, serveur local, vérification du site en ligne |
| `demo` | Simulation du championnat fictif |
| `blender` | Script du modèle 3D |
| `tests` | Tests unitaires et navigateurs |

## En savoir plus

[Site de données historiques](reports/phase_05c/PUBLIC_REAL_DATA_REPORT.md) · [Données réelles : modes, droits et bascule](reports/phase_05b/REAL_DATA_INTEGRATION.md) · [Mise en ligne et retour arrière](reports/phase_05/02_GITHUB_PAGES_DEPLOYMENT.md) · [Sécurité des données publiées](reports/phase_05/07_DATA_PUBLICATION_SECURITY.md) · [Bilan de la phase 05](reports/phase_05/PHASE_05_FINAL_REPORT.md) · [Bilan de la phase 04](reports/PHASE_04_FINAL_REPORT.md)
