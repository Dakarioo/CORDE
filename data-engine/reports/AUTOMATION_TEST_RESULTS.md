# Résultats des tests

Exécutions du 28 décembre 2026, sous Windows 11 avec Python 3.12. Chaque chiffre vient d'une commande lancée pendant la phase.

## Tests automatisés

| Mesure | Résultat |
| --- | --- |
| Tests sans réseau | 241 réussis, aucun échec, aucun ignoré |
| Tests avec réseau (`pytest -m network`) 2 réussis : une vraie requête à chaque fournisseur |
| Couverture des instructions | 98 % : 58 instructions non parcourues sur 3 443 |
| Durée | 47 s avec 9 processus et mesure de couverture |
| Avant la phase 02 | 121 tests, couverture non mesurée |

| Domaine | Fichiers | Tests |
| --- | --- | ---: |
| Connecteurs : quotas, nouvelles tentatives, pagination, contrat | `test_http`, `test_connectors` | 19 |
| Bronze : versions, empreintes, reprise, lecture à une date passée | `test_bronze_collect` | 15 |
| Transformations et télémétrie | `test_transformations`, `test_telemetry`, `test_downsample` | 43 |
| Silver : clés, partitions, réécriture | `test_lake` | 6 |
| Contrôles de qualité, dont 29 défauts injectés | `test_quality` | 32 |
| Indicateurs, sur valeurs calculables à la main | `test_metrics` | 14 |
| Chaîne complète, incrémental, historique, corrections | `test_pipeline`, `test_engine` | 42 |
| Exports et contrats JSON | `test_web_exports`, `test_publication` | 28 |
| Conservation de la publication | `test_publication_store` | 6 |
| Ligne de commande | `test_cli` | 13 |
| Workflows | `test_workflows` | 21 |
| Documentation générée | `test_documentation` | 2 |

Les tests de chaîne utilisent des réponses réelles, réduites à cinq pilotes. Les cas de panne et les petites tables d'indicateurs sont synthétiques et signalés comme tels.

## Autres vérifications

| Vérification | Résultat |
| --- | --- |
| `ruff check` et `ruff format --check` | Aucun écart sur 85 fichiers |
| `corde contracts --check` | 19 schémas à jour |
| Documentation générée | À jour |
| Validation indépendante, avec la bibliothèque `jsonschema` | 162 fichiers publiés, 19 schémas, aucune erreur |
| `actionlint` et `shellcheck` sur les six workflows | Une remarque : la clé `queue` est plus récente que l'outil |
| Étape principale des workflows, lancée dans bash avec un faux `uv` | Six actions correctes, échec partiel géré, saisie malveillante neutralisée |

## Démonstration réelle

`scripts/demonstrate.py` refait toute la chaîne dans un dossier vide, avec de vraies requêtes. Grand Prix d'Abu Dhabi, 6 décembre 2026, plus les résultats des saisons 2023 à 2026.

| Étape | Durée | Constat |
| --- | ---: | --- |
| Collecte et publication | 232,7 s | 122 réponses, 66 fichiers publiés |
| Seconde exécution | 6,6 s | Aucune requête, aucune ligne écrite, publication identique |
| Fournisseurs injoignables | 16,9 s | Code de sortie 1, publication intacte et lisible |
| Rejeu à la date de la collecte | 3,9 s | Mêmes fichiers, octet pour octet |

### Collecte

| Source | Requêtes | Contenu |
| --- | ---: | --- |
| Jolpica | 85 | 70 pour les quatre saisons, 15 pour le Grand Prix |
| OpenF1 | 37 | 4 calendriers, 33 pour le Grand Prix, dont 20 de télémétrie |

| Couche | Première exécution | Seconde exécution |
| --- | --- | --- |
| Bronze | 73 chargements, 15 189 enregistrements écrits | 73 relus du cache, 0 écrit |
| Silver | 57 tables écrites, 15 931 lignes | 58 tables inchangées, 0 ligne écrite |
| Gold | Reconstruit en 1,2 s | Reconstruit en 0,9 s |
| Contrôles et publication | 2,3 s | 1,9 s |

Le réseau occupe 226 des 233 secondes. Jolpica a répondu quatre fois « trop de requêtes » (HTTP 429), alors que le moteur restait à 2 requêtes par seconde pour 4 annoncées. Les attentes demandées ont représenté environ 160 s. Le débit a ensuite été abaissé à 1 requête par seconde.

Le code a encore évolué après cette démonstration. Les calculs ont donc été refaits avec la version finale, à partir des mêmes réponses. Trois fichiers changent : le manifeste, les définitions (deux textes) et les résultats de la course, où chaque arrêt porte désormais l'état de la piste. Les 64 autres sont identiques.

### Contrôles

| Sujet | Réussis | Alertes | Constats | Sans objet | Échecs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grand Prix d'Abu Dhabi | 98 | 2 | 4 | 2 | 0 |
| Saison 2023 | 39 | 2 | 0 | 0 | 0 |
| Saison 2024 | 39 | 2 | 0 | 0 | 0 |
| Saison 2025 | 40 | 1 | 0 | 0 | 0 |
| Saison 2026 | 41 | 0 | 0 | 0 | 0 |

Complétude du Grand Prix : 99,19 % des valeurs attendues ont été reçues.

### Panne

Les adresses des deux fournisseurs ont été remplacées par un port fermé, avec obligation de tout redemander. La connexion a été refusée cinq fois, puis la commande s'est arrêtée. Le bilan nomme la source en panne et l'erreur. La publication est restée la même, à l'octet près, et `corde freshness` a pu la lire.

Seul Jolpica a été sollicité, car il est interrogé en premier. Les pannes d'OpenF1 et les coupures en cours de collecte sont couvertes par les tests automatisés.

## Actualisation des données du projet

Après la démonstration, les commandes prévues pour l'automatisation ont été lancées sur les données du projet, avec de vraies requêtes.

| Commande | Durée | Requêtes | Résultat |
| --- | ---: | ---: | --- |
| `refresh --backfill --max-events 2` | 142 s | 97 | São Paulo et Las Vegas publiés |
| `run`, Abu Dhabi | 12 s | 16 | Télémétrie de huit pilotes de plus |
| `run`, Qatar | 74 s | 16 | Même chose ; une réponse HTTP 429 d'OpenF1 |
| `refresh` | 4 s | 0 | Publication inchangée |
| `refresh --backfill --max-events 1` | 70 s | 50 | Mexico publié |
| `refresh --backfill --max-events 1` | 79 s | 48 | Austin refusé par un contrôle, publication inchangée, code 1 |
| La même, après correction | 8 s | 0 | Austin publié à partir des réponses conservées |
| `export --from-bronze` | 10 s | 0 | Sept Grands Prix recalculés |
| `refresh` | 5 s | 0 | Publication inchangée |

Ces exécutions ont révélé des défauts que les tests ne montraient pas.

| Constat | Correction |
| --- | --- |
| Le compteur de quota repartait de zéro à chaque commande : deux commandes de suite ont dépassé la limite d'OpenF1 | Les envois récents sont relus dans le journal. Aucune réponse 429 sur les 98 requêtes suivantes |
| La reconstruction depuis Bronze oubliait les Grands Prix collectés sans être publiés | Tous les Grands Prix présents sont recalculés |
| Cinq défauts de calcul ou de contrôle | Décrits dans [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md) |

État final : 6 Grands Prix publiés, 161 fichiers, 2,6 Mo, 0,6 Mo compressés. Les cinq versions antérieures ont été archivées avant la première commande, car seules les cinq dernières restent en ligne.

## Ce qui n'a pas été testé

- Les workflows de données sur GitHub.
- Une course en direct : la phase s'est déroulée hors saison. Le report des séances absentes et l'accès réservé aux abonnés pendant le direct sont testés avec des réponses simulées.
- Une vraie correction tardive d'un résultat. Le mécanisme est testé sur des données réelles modifiées pour l'occasion.
