# Audit préalable de la phase 02

État du moteur au 28 décembre 2026, avant toute modification. Un composant n'est noté « fonctionnel » que si son exécution a été constatée pendant l'audit.

## Matrice

| Composant | Existant | Fonctionnel | À améliorer |
| --- | --- | --- | --- |
| OpenF1 | Connecteur, 12 endpoints typés, quotas, télémétrie demandée par fenêtre de temps | Oui : 17 requêtes par Grand Prix dans le journal, test réseau réussi | Séance pas encore en ligne confondue avec une séance vide ; seulement deux pilotes échantillonnés |
| Jolpica | Connecteur, pagination, calendrier, résultats, tours, arrêts, classements | Oui : 15 requêtes par Grand Prix, test réseau réussi | Aucun résultat à l'échelle d'une saison, donc ni historique ni détection des corrections tardives |
| FastF1 | Aucun connecteur, choix motivé en phase 01 | Partiellement, testé à part : calendrier et résultats oui, tours et télémétrie non | Rien sans compte F1TV : voir plus bas |
| Bronze | Réponses compressées, datées, versionnées, empreinte SHA-256 | Oui : relance sans requête, version conservée après correction | Une réponse 200 illisible n'était pas réessayée ; pas de lecture à une date passée ; pas de vérification globale |
| Silver | 23 tables Parquet typées, partitions par saison et Grand Prix | Oui : trois Grands Prix chargés | Lignes écartées sans trace ; aucune mesure de ce qui change d'un chargement à l'autre |
| Gold | Base DuckDB reconstruite puis échangée, 15 indicateurs sur un Grand Prix | Oui : reconstruction en une seconde | Pas de statistiques de saison, de circuit, de secteur, de stratégie ; télémétrie limitée à la comparaison |
| Qualité | 113 contrôles bloquants ou non | Oui : aucun échec sur trois Grands Prix | Aucun contrôle sur une saison entière ; pas de taux de complétude |
| Publication | JSON sous contrat, versions atomiques, retour en arrière | Oui : quatre versions sur disque, deux Grands Prix | Pas d'index, de circuits ni de définitions ; module mêlé au reste |
| Automatisation | Un workflow d'actualisation, un de vérification | Non prouvé : jamais exécuté sur GitHub | Un seul rythme ; pas de verrou local ; pas de bilan après exécution |
| Tests | 121 sans réseau, 2 avec réseau | Oui : 121 réussis en 47 s | Pas de mesure de couverture ; workflows et ligne de commande non testés |

## Vérifications effectuées

| Vérification | Résultat |
| --- | --- |
| `uv run pytest` | 121 réussis, 2 exclus (réseau) |
| `uv run ruff check .` et `ruff format --check .` | Aucun écart sur 65 fichiers |
| `uv run corde contracts --check` | Contrats à jour |
| Dictionnaire de données | À jour |
| `uv run corde freshness` | À jour : 2 Grands Prix en ligne sur 23 courus en 2026 |
| Journal de la phase 01 | 120 réponses nouvelles, 440 relectures du cache, 2 Grands Prix en échec lors des essais |

## Sources relues le 28 décembre 2026

| Source | Constat | Conséquence |
| --- | --- | --- |
| Jolpica | 4 requêtes par seconde et 500 par heure sans jeton ; la documentation annonce une baisse à venir. Conditions mises à jour le 5 décembre 2026 : usage non commercial, pas de revente | Quota interne abaissé de 2 à 1 requête par seconde, maintenu à 400 par heure |
| OpenF1 | Historique gratuit depuis 2023, temps réel payant. Les champs `country_code` et `pit_duration` disparaissent à la fin de la saison 2026 | Aucun des deux n'est utilisé par le moteur |
| FastF1 3.10.0 | Sans compte F1TV : calendrier (25 lignes) et résultats (22 lignes) reçus, tours refusés (`DataNotLoadedError`), aucune télémétrie. Le journal des versions indique que l'accès F1TV est exigé depuis la version 3.9.0 | Pas de connecteur : il ne donnerait rien de plus que Jolpica, et contourner l'accès est exclu |

L'offre gratuite d'OpenF1 porte la mention « Personal use ». La question d'un site public reste à poser au projet.

## Skills locaux

L'inventaire a porté sur les skills installés dans `~/.claude/skills`. Trois ont été lus et appliqués.

| Skill | Application |
| --- | --- |
| `ponytail` | Réutiliser le moteur existant, ne créer ni second moteur, ni orchestrateur, ni dépendance d'exécution |
| `mattpocock-skills`, modules `tdd` et `codebase-design` | Tests au niveau des interfaces, modules à interface courte |
| `reportwriter-pro` | Rédaction et contrôle des rapports |

Le module `tdd` demande de valider les points de test avec le commanditaire. Cela n'a pas été fait. Aucun skill installé ne traite de DuckDB, de Polars, de GitHub Actions ou de la qualité des données en Python. `ssis-etl-expert` ne concerne que SSIS.

## Sauvegarde

Une archive de Bronze, Silver et du journal a été créée avant la première modification : `data/archive/corde-data-20261228T114021Z.tar.gz`. Son empreinte SHA-256 a été vérifiée à la fin de la phase, comme celle de l'archive précédente. Aucune archive n'a été supprimée.
