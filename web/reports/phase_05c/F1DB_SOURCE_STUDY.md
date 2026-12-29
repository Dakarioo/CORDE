# Étude de la source F1DB

**F1DB convient à un site public de résultats : licence CC BY 4.0, fichiers versionnés avec empreintes, une version par Grand Prix, historique depuis 1950.** Elle ne contient ni tours, ni secteurs, ni pneus par relais, ni télémétrie. Elle remplace donc Jolpica pour les résultats, jamais OpenF1.

Étude faite le 29 décembre 2026 sur la version [v2026.23.0](https://github.com/f1db/f1db/releases/tag/v2026.23.0).

## Couverture

| Donnée | Première année | Lignes, toutes années |
| --- | ---: | ---: |
| Courses | 1950 | 1 172 |
| Résultats de course | 1950 | 27 797 |
| Qualifications | 1950 | 27 214 |
| Grilles de départ | 1950 | 26 034 |
| Classement des pilotes, après chaque course | 1950 | 21 735 |
| Classement des constructeurs, après chaque course | 1958 | 10 742 |
| Meilleurs tours en course | 1950 | 17 343 |
| Arrêts aux stands | 1994 | 22 867 |
| Résultats de sprint | 2021 | 612 |
| Pilotes, constructeurs, circuits | sans objet | 921, 187 et 78 |

L'archive contient 47 fichiers CSV. CORDE en lit 13.

| Saison | Contenu |
| --- | --- |
| 2023 à 2026 | Complète : 93 Grands Prix, sprints compris |
| 2027 | Version provisoire `v2027.0.0-beta1` du 28 décembre 2026 : 24 courses, à partir du 14 mars 2027. Ni pilotes, ni résultats |

## Ce qui manque

| Donnée | Conséquence pour CORDE |
| --- | --- |
| Tours, secteurs, relais, pneus par relais | Aucun rythme de course, aucune stratégie détaillée |
| Télémétrie, météo, direction de course | Page Télémétrie annoncée comme non autorisée |
| Heure de départ des courses de 2010 à 2023 | Le site n'affiche que le jour |
| Temps total des attardés | Le site écrit l'écart en tours |
| Meilleur tour en sprint | Colonne vide |
| Nombre de tours de quelques disqualifiés | Case vide, jamais zéro |

## Qualité

Mesurée de deux façons : contrôles internes sur 2010 à 2026, puis comparaison avec Jolpica et OpenF1 sur 2023 à 2026.

| Contrôle | Résultat |
| --- | --- |
| Contrôles de saison du moteur, 17 saisons | 780 réussis, 2 avertissements, aucun échec |
| Points additionnés, face au classement officiel | Égaux, sauf deux décisions sportives connues |
| Points, classements, circuits et manches, face à Jolpica | Identiques, de 2023 à 2026 |
| Durée des arrêts, face à OpenF1 | 3 293 sur 3 294 à moins de 0,1 s |

Les deux avertissements sont attendus : Force India a perdu ses points à la reprise de l'écurie en 2018, et Racing Point 15 points sur décision en 2020. La base est exacte, c'est l'addition qui ne peut pas retomber juste.

Détail des écarts : [F1DB_JOLPICA_COMPARISON.md](F1DB_JOLPICA_COMPARISON.md).

**Les saisons d'avant 2023 n'ont pas été comparées à une seconde source.** Seuls les contrôles internes les couvrent.

## Formats comparés

Tailles de la version v2026.23.0, archives `.tgz` quand elles existent.

| Format | Taille | Avis |
| --- | ---: | --- |
| **CSV** | 4,5 Mo | **Retenu** : un fichier par table, en-têtes lisibles, types vérifiables colonne par colonne |
| JSON, fichiers séparés | 5,9 Mo | Mêmes données, imbriquées ; à aplatir avant usage |
| JSON, fichier unique | 6,8 Mo | Un seul bloc à charger en mémoire |
| SQL (MySQL, PostgreSQL, SQLite) | 4,8 à 5,9 Mo | Demande une base pour être lu |
| SQLite | 15,8 Mo | Pratique à explorer, trois fois et demie plus lourd |

## Schéma et identifiants

- Les clés sont des textes lisibles et stables, comme `lewis-hamilton` ou `red-bull`. Les courses ont un numéro.
- Une écurie renommée peut changer de clé : `rb` devient `racing-bulls` en 2025. Une même écurie peut avoir deux lignes de classement la même année : c'est le cas de Force India en 2018.
- Les codes d'arrivée sont explicites (`DNF`, `DNS`, `DSQ`, `NC`, `EX`…), et le motif d'abandon figure en clair.
- La version 2027 provisoire ne modifie aucune des colonnes lues par CORDE. Elle ne propose plus que des archives `.tgz` : le connecteur utilise déjà ce format.

## Rythme de publication

Délai entre l'heure de départ de la course et la publication de la version correspondante, sur les versions `vAAAA.N.0` :

| Saison | Versions | Plus court | Médiane | Plus long |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 24 | 2,9 h | 7,3 h | 29,8 h |
| 2025 | 24 | 2,9 h | 6,3 h | 11,7 h |
| 2026 | 23 | 3,3 h | 5,9 h | 14,1 h |

Le projet publie ensuite des corrections, comme `v2026.6.1` à `v2026.6.3` : 44 versions stables en 2026 pour 23 courses. Une vérification par nuit suffit.

## Suivi des versions

| Règle | Raison |
| --- | --- |
| Seules les versions stables sont prises automatiquement | Une version `alpha` ou `beta` se charge à la main, par son nom |
| L'archive est comparée au fichier `checksums_sha256.txt` de la version | Un téléchargement abîmé ou modifié est refusé |
| Le texte de licence est relevé à chaque version | S'il change, la mise en ligne s'arrête jusqu'à une nouvelle lecture |
| Une colonne nouvelle est ignorée, une colonne disparue arrête tout | Le format peut s'enrichir sans casser CORDE |

## Pourquoi commencer en 2010

Depuis 2010, le barème des dix premiers (25, 18, 15…) et les qualifications en trois phases sont restés comparables. Remonter plus loin est un réglage : `first_season`, dans `pipeline.toml`. Il faudrait d'abord vérifier les barèmes anciens et les classements qui ne retenaient que les meilleurs résultats.
