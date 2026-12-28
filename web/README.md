# CORDE, le site

Application React et TypeScript qui raconte la course automobile par la donnée. Elle ouvre sur une monoplace 3D pilotée par le défilement et donne accès aux analyses du [moteur Python](../data-engine/README.md).

La version publique affiche un championnat fictif. Les données réelles se lisent sur le poste qui les a produites, jamais en ligne tant que les fournisseurs n'ont pas donné leur accord.

## Démarrer

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\web"
npm install
npm run dev
```

Ouvrir http://127.0.0.1:5180/CORDE/. Node 22 ou plus récent est nécessaire.

## Commandes

| Commande | Effet |
| --- | --- |
| `npm run dev` | Site de démonstration, avec rechargement |
| `npm run dev:local` | Même site avec les exports réels de `data-engine/publication` |
| `npm run build` | Vérifie les types et construit `dist/` |
| `npm test` | Tests unitaires, de pages et de concordance |
| `npm run e2e` | Tests dans Chrome, après un build |
| `npm run measure` | Poids, chargement, fluidité et mémoire, après un build |
| `npm run contracts` | Régénère les types depuis les contrats du moteur |
| `npm run posters` | Régénère les images de repli, serveur ouvert |

Le jeu de démonstration se recrée avec l'environnement Python du moteur : `../data-engine/.venv/Scripts/python.exe demo/generate.py`.

## Organisation

| Dossier | Rôle |
| --- | --- |
| `src/app` | Routes, en-tête, erreurs |
| `src/design-system` | Jetons de l'identité et styles communs |
| `src/data` | Lecture, validation et cache des exports |
| `src/experiences` | Récit 3D, télémétrie, comparaisons |
| `src/charts` | Formes de graphique et leur cadre |
| `src/pages` | Pages du site |
| `demo` | Simulation du championnat fictif |
| `blender` | Script du modèle 3D |
| `tests` | Tests unitaires et navigateur |

## En savoir plus

[Bilan de la phase 04](reports/PHASE_04_FINAL_REPORT.md) · [Données et droits](reports/DATA_INTEGRATION_REPORT.md) · [Préparation à GitHub Pages](reports/GITHUB_PAGES_READINESS.md)
