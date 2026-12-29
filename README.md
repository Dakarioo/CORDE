# CORDE

*Le sport automobile, à la donnée près.*

CORDE explore la course automobile par la donnée. Un moteur Python collecte des résultats, des chronos et de la télémétrie, les contrôle et calcule des indicateurs avec leurs incertitudes. Un site les raconte : il s'ouvre sur une monoplace en 3D qui se démonte au défilement, puis mène aux analyses.

**[Ouvrir la démonstration](https://dakarioo.github.io/CORDE/)**

![La monoplace C-01 décomposée en pièces, au milieu du récit d'accueil](web/reports/phase_05/captures/decomposition.jpg)

La version en ligne montre un championnat simulé, daté de 2041 à 2043. Ses pilotes, ses écuries et ses chronos sont inventés. Une version avec de vrais résultats, de 2010 à 2026, est prête : elle s'appuie sur [F1DB](https://github.com/f1db/f1db), dont la licence permet la publication. Les tours et la télémétrie des vraies courses restent sur le poste de l'auteur, car leurs fournisseurs n'ont pas confirmé qu'ils pouvaient être publiés.

Projet personnel et non commercial, sans lien avec la Formule 1, la FIA ou une écurie.

## Objectifs

- Comparer deux pilotes, deux tours ou deux stratégies avec une méthode écrite et vérifiable.
- Montrer ce que les données ne permettent pas de dire : intervalles, effectifs, exclusions et avertissements accompagnent chaque résultat.
- Rendre ces analyses agréables à lire, sur ordinateur comme sur téléphone.

## Le site

| Page | Ce qu'on y trouve |
| --- | --- |
| Accueil | La C-01 en 3D, assemblée, décomposée puis recomposée au défilement |
| Paddock | Classements, calendrier, dernières courses |
| Grands Prix | Résultats, rythme, relais et secteurs de chaque course |
| Pilotes, duel, écuries | Résultats par saison et comparaisons deux à deux |
| Télémétrie | Deux tours superposés : vitesse, accélérateur, frein, rapport, régime, écart estimé |
| Stratégies | Pneus, relais, arrêts et évolution du rythme |
| Histoire | Saisons comparées avec un barème commun |
| Méthode | Définition des 35 indicateurs, sources et limites |

| Télémétrie | Stratégies |
| --- | --- |
| ![Courbes de deux tours et plan du circuit](web/reports/phase_05/captures/telemetrie.jpg) | ![Relais de chaque pilote, un rectangle par train de pneus](web/reports/phase_05/captures/strategies.jpg) |

Le modèle de la C-01 est original. Il a été construit par script dans Blender et ne reproduit aucune voiture réelle. Sans WebGL, ou avec des animations réduites, des images fixes racontent la même histoire.

## Le moteur de données

```mermaid
flowchart LR
    J[Jolpica] --> B
    O[OpenF1] --> B
    B[(Bronze<br>réponses brutes)] --> S[(Silver<br>données normalisées)]
    S --> G[(Gold<br>base DuckDB)]
    G --> P[Performance Engine<br>11 analyses]
    P --> E[Exports JSON<br>contrats vérifiés]
    E --> L[Site local<br>données réelles]
    E -.->|après accord| R{Droits<br>par fichier}
    F[F1DB] --> H[Chaîne historique<br>résultats depuis 2010]
    H --> R
    R -.->|prêt| W[Site public]
    D[Championnat simulé] -->|aujourd'hui| W
```

| Couche | Rôle |
| --- | --- |
| Bronze | Garde chaque réponse telle qu'elle a été reçue, datée, pour pouvoir tout recalculer sans réseau |
| Silver | Normalise, dédoublonne et contrôle ; écarte les mesures figées ou incohérentes |
| Gold | Rassemble les tables d'analyse dans une base DuckDB interrogeable en SQL |
| Exports | Écrit des fichiers JSON conformes à des contrats versionnés, que le site valide avant affichage |

La chaîne historique suit les mêmes couches, dans ses propres dossiers. Elle ne lit rien de Jolpica ni d'OpenF1, et aucun fichier ne mêle les deux.

Le **Performance Engine** produit onze analyses. Elles couvrent les duels de pilotes et de coéquipiers, la comparaison de deux tours, le rythme de course, les relais, les stratégies et l'évolution entre saisons. Chaque réponse porte ses unités, sa méthode, ses exclusions et ses sources.

| Repère | Valeur |
| --- | ---: |
| Grands Prix chargés en détail, saisons 2023 à 2026 | 93 |
| Grands Prix qui passent tous les contrôles bloquants | 91 |
| Temps au tour identiques à ceux d'une seconde source | 101 594 sur 101 598 |
| Grands Prix de la chaîne historique, saisons 2010 à 2026 | 352 |
| Tests du moteur | 465 |
| Tests du site, unitaires puis navigateurs | 210 et 302 |

La démarche, les précisions mesurées et les réserves sont décrites dans le [bilan de la phase 03](data-engine/reports/phase_03/PHASE_03_FINAL_REPORT.md).

## Sources

| Source | Données | Licence |
| --- | --- | --- |
| [jolpica-f1](https://github.com/jolpica/jolpica-f1) | Calendrier, résultats, classements | CC BY-NC-SA 4.0 |
| [OpenF1](https://openf1.org) | Tours, pneus, météo, télémétrie | CC BY-NC-SA 4.0 |
| [F1DB](https://github.com/f1db/f1db) | Calendriers, résultats, qualifications, arrêts, classements | CC BY 4.0 |
| Championnat de démonstration | Résultats et télémétrie simulés | CC0 1.0 |

## Technologies

| Domaine | Outils |
| --- | --- |
| Données | Python 3.12, Polars, DuckDB, SQL, Parquet, JSON Schema |
| Site | React, TypeScript, Vite, D3 |
| 3D | Blender, Three.js, React Three Fiber, GSAP |
| Qualité | pytest, ruff, Vitest, Playwright, axe |
| Mise en ligne | GitHub Actions, GitHub Pages |

## Organisation

| Dossier | Contenu |
| --- | --- |
| [`data-engine/`](data-engine/README.md) | Moteur Python, contrats JSON et rapports |
| [`web/`](web/README.md) | Site, scène 3D, championnat simulé et rapports |
| [`identite/`](identite/directions/D_ligne_pure/README.md) | Recherche d'identité, direction retenue « Ligne Pure », modèle Blender |
| `.github/workflows/` | Vérifications, collecte et mise en ligne |

## Installation

Le site demande Node 22 ou plus récent. Depuis la racine du dépôt :

```powershell
cd web
npm install
npm run dev
```

Ouvrir http://127.0.0.1:5180/CORDE/. Le championnat simulé est fourni : aucune collecte n'est nécessaire.

Le moteur demande [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 :

```powershell
cd data-engine
uv sync
uv run corde demo
```

Cette commande collecte les qualifications et la course d'Abu Dhabi 2026, puis compare deux pilotes. Après un export, `npm run dev:local` ouvre le site sur les données réelles, sur ce poste seulement.

## Tests

| Dossier | Commande | Portée |
| --- | --- | --- |
| `data-engine` | `uv run pytest -n auto` | Moteur, hors réseau |
| `web` | `npm test` | Contrats, comparateurs, pages, contrôle de publication |
| `web` | `npm run build`, puis `npm run e2e` | Chrome, Firefox et WebKit |
| `web` | `npm run inspect` | Contenu du site construit |

## Publication

Chaque changement du site poussé sur `main` passe par les tests, un build, un contrôle fichier par fichier, la mise en ligne, puis une relecture de l'adresse publique. Un seul échec avant l'envoi laisse la version précédente en place. Le retour arrière et le diagnostic sont décrits dans [le guide de déploiement](web/reports/phase_05/02_GITHUB_PAGES_DEPLOYMENT.md).

| Élément | État |
| --- | --- |
| Démonstration | En ligne sur [dakarioo.github.io/CORDE](https://dakarioo.github.io/CORDE/) |
| Résultats historiques (F1DB) | [Droits établis](web/reports/phase_05c/PUBLIC_DATA_RIGHTS.md), site construit et testé, mise en ligne non déclenchée |
| Tours et télémétrie (Jolpica, OpenF1) | Hors ligne, en attente de l'[accord des fournisseurs](web/reports/phase_05b/SOURCE_RIGHTS_MATRIX.md) |
| Actualisation programmée des données | [Prête](web/reports/phase_05c/AUTOMATIC_REFRESH_REPORT.md), désactivée |

## Limites

- Entre deux lignes de chronométrage, l'écart de télémétrie est une estimation, avec une incertitude d'environ 9 mètres.
- Le trafic, le carburant et les réglages sont inconnus. Aucune analyse n'attribue une cause à un écart.
- Un résultat mêle toujours le pilote, la voiture et la stratégie.
- Le site n'a pas encore été essayé sur un iPhone ou un téléphone Android physique, ni avec un lecteur d'écran.

## Laboratoire d'identité

La recherche visuelle qui a mené à CORDE reste consultable. Elle compare six directions, leurs logos, leurs couleurs et la même monoplace.

```powershell
cd identite/identity-lab
npm install
npm run dev
```

Ouvrir http://127.0.0.1:5173/ ou l'adresse affichée par Vite si ce port est occupé. Garder la même adresse pour retrouver ses choix dans le navigateur.

- [Ligne Pure](http://127.0.0.1:5173/#D), la direction retenue, et [sa première esquisse](http://127.0.0.1:5173/#D-original). L'étude comprend trois angles 3D, des repères sur les pièces et une comparaison de tours simulés.
- [Directions](http://127.0.0.1:5173/#directions) présente les six pistes. Ouvrir une carte puis défiler, glisser sur la voiture ou utiliser les commandes 360° et le curseur.
- [Comparer](http://127.0.0.1:5173/#comparer) isole des lettres et garde des notes. Cliquer sur la note active l'efface.
- [Favoris](http://127.0.0.1:5173/#favoris) regroupe les éléments choisis et les exporte en JSON.

Le dossier `identite` est à conserver entier, car le laboratoire importe les dossiers voisins `directions` et `assets`. `npm run build` vérifie TypeScript et produit `dist`. Avec Chrome installé et le serveur actif, `npm test` parcourt le laboratoire et régénère les captures de comparaison ; `node test-pure.mjs` contrôle la direction retenue sur le build ; `node measure.mjs` mesure une séquence de défilement sur le port 4183.

[Rapport de phase](identite/PHASE_00_REPORT.md) · [Grille](identite/comparisons/Grille.png) · [Modèle Blender](identite/assets/blender/C01.blend) · [Export web](identite/assets/models/C01.glb) · [Système visuel](identite/design-system/README.md)

## Rapports

| Phase | Bilan |
| --- | --- |
| 00, identité | [PHASE_00_REPORT.md](identite/PHASE_00_REPORT.md) |
| 01, moteur de données | [06_PHASE_01_REPORT.md](data-engine/reports/06_PHASE_01_REPORT.md) |
| 02, automatisation | [PHASE_02_FINAL_REPORT.md](data-engine/reports/PHASE_02_FINAL_REPORT.md) |
| 03, analyses de performance | [PHASE_03_FINAL_REPORT.md](data-engine/reports/phase_03/PHASE_03_FINAL_REPORT.md) |
| 04, site et 3D | [PHASE_04_FINAL_REPORT.md](web/reports/PHASE_04_FINAL_REPORT.md) |
| 05, mise en ligne | [PHASE_05_FINAL_REPORT.md](web/reports/phase_05/PHASE_05_FINAL_REPORT.md) |
| 05B, données réelles | [PHASE_05B_FINAL_REPORT.md](web/reports/phase_05b/PHASE_05B_FINAL_REPORT.md) |
| 05C, données historiques publiables | [PHASE_05C_FINAL_REPORT.md](web/reports/phase_05c/PHASE_05C_FINAL_REPORT.md) |

## Auteur

Conçu et développé par CAVORY--DUPUIS.
