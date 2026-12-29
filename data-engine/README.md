# CORDE : moteur de données

Moteur Python qui collecte des données de Formule 1, les contrôle, calcule des indicateurs et publie des fichiers JSON pour un futur site statique. Il fonctionne sans interface et sans serveur.

Projet non officiel, sans lien avec la Formule 1. Usage non commercial.

## Installation

Il faut [uv](https://docs.astral.sh/uv/) ; il installe lui-même Python 3.12. Depuis le dossier `CORDE`, sous Windows :

```powershell
winget install astral-sh.uv
cd data-engine
uv sync
```

## Démonstration

```powershell
uv run corde demo
```

La commande traite les qualifications et la course d'Abu Dhabi 2026, compare Antonelli et Russell, affiche les contrôles et publie le résultat. La première exécution charge aussi les résultats des saisons 2023 à 2026 : voir les durées mesurées dans [AUTOMATION_TEST_RESULTS.md](reports/AUTOMATION_TEST_RESULTS.md). Les suivantes relisent les réponses conservées : 12 heures pour la saison en cours, 30 jours pour les saisons terminées, sans limite pour un Grand Prix définitif.

Résultat attendu :

```
  pilote  qualif  Q1        Q2        Q3        grille  arrivée  meilleur  médiane   tours  régularité
  ANT     2       1:25.142  1:24.692  1:24.073  2       3        1:28.226  1:29.101  50     233 ms
  RUS     3       1:24.965  1:24.495  1:24.160  3       4        1:27.850  1:29.250  50     454 ms
```

Pour rejouer la démonstration sans réseau après une première collecte :

```powershell
uv run corde demo --offline
```

## Comparer des performances

```powershell
uv run corde analyze drivers season=2026 driver_a=ANT driver_b=RUS
uv run corde analyze laps event=2026-12-06 session=Q driver_a=ANT driver_b=RUS
uv run corde analyze race-pace event=2026-12-06
uv run corde analyze driver-seasons driver=RUS seasons=2023,2024,2025,2026
```

Chaque réponse est un JSON qui porte ses unités, sa méthode, ses exclusions, ses avertissements et ses sources. `uv run corde analyze --help` liste les onze analyses ; [07_ANALYTICS_CONTRACTS.md](reports/phase_03/07_ANALYTICS_CONTRACTS.md) décrit la réponse.

## Commandes

| Commande | Effet |
| --- | --- |
| `uv run corde run --race-date 2026-11-29` | Collecte, contrôle et publie un Grand Prix |
| `uv run corde run --race-date 2026-07-05 --no-publish` | Même chose, sans publier |
| `uv run corde refresh --dry-run` | Affiche ce qui serait actualisé |
| `uv run corde refresh` | Actualise les Grands Prix récents, manquants, provisoires ou corrigés, et le catalogue |
| `uv run corde refresh --backfill --season 2025 --max-events 10` | Ajoute un lot de Grands Prix anciens, avec une seule publication |
| `uv run corde coverage` | Grands Prix chargés, manquants et coût de ce qui reste |
| `uv run corde telemetry --race-date 2026-12-06 --session R --laps ANT:40,RUS:40` | Charge la télémétrie de tours choisis |
| `uv run corde analyze <analyse> clé=valeur` | Analyse de performance, en JSON |
| `uv run corde f1db` | Charge la dernière version de F1DB et construit la chaîne historique, depuis 2010 |
| `uv run corde f1db --due` | Dit si une nouvelle version est à traiter, sans rien charger |
| `uv run corde rights` | Droits de mise en ligne, par source et par catégorie |
| `uv run corde public` | Prépare les seuls exports que ces droits permettent de publier |
| `uv run corde maintain` | Relit toutes les saisons, reprend les corrections, vérifie Bronze et rejoue les contrôles |
| `uv run corde export` | Recalcule Gold et tous les exports, sans requête |
| `uv run corde export --from-bronze` | Refait aussi Silver, après une évolution du code. `--online` redemande ce qui manque dans Bronze |
| `uv run corde replay --race-date 2026-12-06 --as-of 2026-12-28T12:00:00 --into <dossier>` | Refait un calcul avec les réponses connues à cette date |
| `uv run corde due` | Grands Prix à traiter d'après le calendrier publié, sans requête |
| `uv run corde status` | Bilan : sources, fraîcheur, qualité, taille des exports |
| `uv run corde freshness` | Code 1 si la dernière course manque |
| `uv run corde rollback <identifiant>` | Remet en service une publication conservée |
| `uv run corde contracts --check` | Vérifie les JSON Schema |
| `uv run corde archive` | Crée une archive de Bronze, Silver et du journal |

Options utiles de `run` : `--sessions Q`, `--compare ANT,RUS`, `--offline`, `--force`. `uv run corde <commande> --help` donne le détail.

Les commandes qui écrivent prennent un verrou : une seconde s'arrête aussitôt. Elles laissent leur bilan dans `data/reports/latest.md`.

## Tests

```powershell
uv run pytest -n auto
uv run ruff check .
uv run pytest -m network
uv run python scripts/demonstrate.py --into <dossier vide>
uv run python scripts/demonstrate_performance.py
```

La première commande fonctionne sans réseau, sur des réponses réelles réduites. La troisième envoie deux vraies requêtes aux API et charge la dernière version de F1DB. La quatrième refait toute la chaîne sur un vrai Grand Prix dans un dossier isolé : collecte, seconde exécution, panne des fournisseurs, rejeu. La dernière exécute les quatre démonstrations de la phase 03 sur les données locales, recalcule les résultats par un second chemin et s'arrête en erreur au moindre écart.

`scripts/measure_alignment.py` et `scripts/measure_intervals.py` mesurent la précision de l'écart progressif et des intervalles.

## Où trouver quoi

| Dossier | Contenu |
| --- | --- |
| `src/corde/` | Code du moteur |
| `src/corde/performance/` | Analyses de performance, sans logique d'affichage |
| `src/corde/web_exports/` | Module qui produit les fichiers du site, indépendant de la collecte |
| `config/` | Quotas, droits, catégories d'exports, seuils, règles d'autorité, définition des indicateurs |
| `data/` | Bronze, Silver, Gold, journal, bilans (hors Git) |
| `publication/` | Fichiers destinés au web (hors Git) |
| `contracts/v1/` | JSON Schema des fichiers publiés |
| `scripts/` | Fixtures, documentation générée, démonstrations, mesures de précision, conservation de la publication |
| `reports/` | Rapports ; commencer par [PHASE_03_FINAL_REPORT.md](reports/phase_03/PHASE_03_FINAL_REPORT.md) |

| Question | Rapport |
| --- | --- |
| Comment la chaîne fonctionne-t-elle ? | [PIPELINE_ARCHITECTURE.md](reports/PIPELINE_ARCHITECTURE.md) |
| Quand une donnée est-elle redemandée ? | [INGESTION_STRATEGY.md](reports/INGESTION_STRATEGY.md) |
| Que doit lire le futur site ? | [WEB_EXPORT_SPECIFICATION.md](reports/WEB_EXPORT_SPECIFICATION.md) |
| Que vaut chaque donnée ? | [DATA_QUALITY_REPORT.md](reports/DATA_QUALITY_REPORT.md) |
| Que signifie chaque indicateur ? | [05_ANALYTICS_CATALOG.md](reports/05_ANALYTICS_CATALOG.md) |
| Quels Grands Prix sont chargés ? | [02_HISTORICAL_COVERAGE.md](reports/phase_03/02_HISTORICAL_COVERAGE.md) |
| Que vaut l'écart entre deux tours ? | [03_TELEMETRY_INTELLIGENCE.md](reports/phase_03/03_TELEMETRY_INTELLIGENCE.md) |
| Comment lire un rythme, un relais, une stratégie ? | [04_RACE_PACE_AND_STRATEGY.md](reports/phase_03/04_RACE_PACE_AND_STRATEGY.md) |
| Comment comparer deux pilotes ? | [05_DRIVER_COMPARISON.md](reports/phase_03/05_DRIVER_COMPARISON.md) |
| Que valent les intervalles ? | [06_STATISTICAL_METHODS.md](reports/phase_03/06_STATISTICAL_METHODS.md) |
| Quelles colonnes en Silver ? | [03_DATA_MODEL.md](reports/03_DATA_MODEL.md) |

`data/gold/corde.duckdb` s'ouvre avec n'importe quel client DuckDB.

## Automatisation

Les workflows se trouvent dans `../.github/workflows` et supposent que `CORDE` est la racine du dépôt. Deux variables de dépôt les activent quand elles valent `true` : `CORDE_SCHEDULE` pour les actualisations programmées, `CORDE_PAGES` pour construire le site public avec les exports autorisés et suivre les versions de F1DB. Aucune des deux n'existe : seules des exécutions manuelles ont eu lieu, sans mise en ligne de données réelles. Voir [GITHUB_ACTIONS_STRATEGY.md](reports/GITHUB_ACTIONS_STRATEGY.md) et [l'actualisation des données historiques](../web/reports/phase_05c/AUTOMATIC_REFRESH_REPORT.md).

## Sources et licence des données

| Source | Données | Licence |
| --- | --- | --- |
| [jolpica-f1](https://github.com/jolpica/jolpica-f1) | Calendrier, résultats, classements | CC BY-NC-SA 4.0 |
| [OpenF1](https://openf1.org) | Tours, pneus, météo, télémétrie | CC BY-NC-SA 4.0 |
| [F1DB](https://github.com/f1db/f1db) | Calendriers, résultats, qualifications, arrêts, classements | CC BY 4.0 |

Les fichiers tirés de Jolpica et d'OpenF1 héritent de leurs conditions : attribution, usage non commercial, partage à l'identique. Leur mise en ligne reste bloquée tant que ces fournisseurs n'ont pas confirmé qu'elle est permise. F1DB a sa propre chaîne, qui ne lit rien des deux autres : ses exports peuvent être publiés avec leur attribution. Voir [les droits par source](../web/reports/phase_05c/PUBLIC_DATA_RIGHTS.md).
