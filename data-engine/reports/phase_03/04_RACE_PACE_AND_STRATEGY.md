# Rythme de course et stratégies

Trois analyses portent sur une course : `analyze_race_pace`, `analyze_stints` et `compare_strategies`. Les trois décrivent. Aucune n'attribue une victoire à un choix.

## Tours retenus

| Motif d'exclusion | Cas |
| --- | --- |
| `first_lap` | Départ arrêté |
| `safety_car`, `virtual_safety_car`, `red_flag` | Au moins une partie du tour sous neutralisation |
| `in_lap`, `out_lap` | Entrée ou sortie des stands |
| `incomplete` | Temps absent |
| `slow_outlier` | Plus de 107 % de la médiane du pilote sur le même état de piste |

Chaque analyse montre le même pilote sur trois sélections : tous les tours chronométrés, ceux sans perturbation, ceux jugés représentatifs. Le lecteur voit ainsi ce que le filtrage change. Rien n'est écarté sans motif.

Le meilleur tour en course suit la règle de la FIA : ni premier tour, ni passage par les stands, ni temps annulé. Il est identique au meilleur tour officiel dans 1 815 résultats sur 1 817. Les deux exceptions viennent de la source officielle : elle garde un tour annulé d'Albon à Austin 2023 et ignore le dernier tour d'Ocon à Silverstone 2023.

## Rythme relatif

Un temps au tour dépend du circuit, du carburant et de la piste. Le moteur compare donc chaque tour à la médiane des voitures retenues au même numéro de tour, sur le même état de piste. Le résultat s'exprime en pourcentage : une valeur négative signifie plus rapide que la voiture médiane.

Cette référence a deux limites. Elle change quand une voiture abandonne ou s'arrête. Elle reste relative : un peloton entier qui ralentit ne se voit pas. Pour deux pilotes précis, l'écart apparié au même tour est plus sûr.

### Abu Dhabi 2026

| Pilote | Rythme relatif | Tours comparés | Tours indépendants équivalents | Régularité | Écart au meilleur en qualifications |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verstappen | −1,20 % | 50 | 25 | 268 ms | 0,25 % |
| Antonelli | −1,10 % | 50 | 9 | 233 ms | 0,14 % |
| Russell | −1,06 % | 50 | 12 | 454 ms | 0,24 % |
| Hamilton | −1,05 % | 50 | 22 | 364 ms | 0,32 % |
| Leclerc | −0,93 % | 52 | 29 | 375 ms | 0,52 % |
| Norris | −0,42 % | 52 | 11 | 385 ms | 0,42 % |
| Hülkenberg | +0,15 % | 52 | 28 | 382 ms | 1,31 % |
| Gasly | +0,19 % | 52 | 3 | 206 ms | 1,26 % |
| Pérez | +2,12 % | 50 | 25 | 906 ms | 2,90 % |

Verstappen a le meilleur rythme et gagne en partant quatrième. Piastri finit deuxième avec le septième rythme (−0,68 %) : la position de départ et le moment des arrêts comptent aussi. Les quatre premiers rythmes tiennent en 0,15 point, soit environ 0,13 s par tour.

La série de Gasly montre l'intérêt des tours équivalents : ses 52 tours se ressemblent tant qu'ils n'en valent que 3. Son rythme médian est donc bien moins sûr que celui de Leclerc.

La régularité est l'écart type des temps une fois retirée la tendance de chaque relais. Les tours indépendants équivalents disent ce que vaut réellement la série : 50 tours très semblables peuvent ne porter que l'information d'une dizaine.

Entre coéquipiers, l'écart par tour apparié est accompagné d'un intervalle. À Abu Dhabi, 10 paires ont été testées et 1 s'écarte de zéro.

## Relais et gommes

| Mesure | Lecture |
| --- | --- |
| `early_to_late_pct` | Dernier tiers du relais moins premier tiers, en rythme relatif |
| `relative_trend_pct_per_lap` | Pente robuste du rythme relatif |
| `change_from_previous_stint_pct` | Rythme face au relais précédent |
| `compound_pairs` | Écart entre deux gommes, chez les seuls pilotes ayant utilisé les deux |

Une pente nulle ne dit pas que les gommes tiennent. Elle dit que le pilote évolue comme le peloton, dont les gommes s'usent aussi. Usure, carburant, piste et gestion restent mêlés, et le moteur ne les sépare pas.

À Abu Dhabi, 19 pilotes ont utilisé les tendres et les mediums. Les tendres y sont plus rapides de 0,26 % en médiane, avec des gommes plus âgées de 3 tours. Quatre pilotes montrent l'inverse. Un seul pilote relie les dures aux deux autres gommes : rien n'en est conclu.

## Stratégies

### Situer un résultat

Partir en tête laisse peu de places à gagner. Comparer les places gagnées favoriserait donc toujours les voitures parties loin. Le moteur ajuste une droite entre la grille et l'arrivée des pilotes classés de la saison, puis mesure l'écart à cette droite. Une valeur positive signifie une arrivée meilleure que cette droite.

En 2026, la grille explique 55 % de la variance des arrivées, sur 416 résultats.

### Saison 2026, courses comparables

Courses sèches, sans suspension, avec des relais tous identifiés.

| Arrêts | Pilotes classés | Courses | Arrivée médiane | Places face à l'attendu | Rythme relatif | Dont arrêt sous neutralisation |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 141 | 12 | 8,0 | +0,66 | −0,07 % | 45 % |
| 2 | 137 | 18 | 12,0 | −0,50 | +0,19 % | 44 % |
| 3 | 28 | 10 | 9,5 | −0,06 | −0,49 % | 79 % |
| 4 | 1 | 1 | 16,0 | −7,57 | +0,02 % | 100 % |
| 6 | 1 | 1 | 20,0 | −6,45 | +0,64 % | 100 % |

Les pilotes à un arrêt finissent un peu mieux que prévu depuis leur grille, ceux à deux arrêts un peu moins bien. Ce n'est pas l'effet de l'arrêt. Les deux groupes ne viennent pas des mêmes courses (12 et 18), et un pilote en difficulté s'arrête plus souvent. À trois arrêts, le rythme est meilleur mais 79 % des pilotes ont profité d'une neutralisation. Les deux dernières lignes ne comptent qu'un pilote.

### Coéquipiers aux choix différents

C'est la comparaison la plus proche à voiture comparable. À Abu Dhabi :

| Écurie | Pilote | Stratégie | Grille | Arrivée | Places face à l'attendu |
| --- | --- | --- | ---: | ---: | ---: |
| Alpine F1 Team | Colapinto | MEDIUM-HARD-SOFT | 13 | 11 | 0,0 |
| Alpine F1 Team | Gasly | SOFT-MEDIUM | 11 | 9 | +0,7 |
| Williams | Albon | MEDIUM-SOFT-SOFT | 17 | 17 | −3,5 |
| Williams | Sainz | SOFT-MEDIUM-SOFT | 15 | 14 | −1,7 |

Deux cas ne suffisent pas à départager des stratégies.

## Facteurs de confusion

| Facteur | Effet sur la lecture |
| --- | --- |
| Niveau de la voiture | Les écuries rapides choisissent plus librement |
| Position sur la piste | Un pilote dégagé garde ses gommes ; un pilote bloqué s'arrête plus tôt |
| Neutralisations | Un arrêt sous voiture de sécurité coûte moins, et le hasard en décide |
| Réaction | Un arrêt supplémentaire répond souvent à un problème déjà présent |
| Abandons | Les pilotes non classés sont exclus, ce qui trie les stratégies |

Chaque analyse de stratégie rappelle ces facteurs dans ses avertissements.

## Limites

- Trafic, masse de carburant, consignes et réglages sont inconnus.
- OpenF1 ne donne pas l'état des gommes neuves ou usées au-delà de leur âge en tours au début du relais.
- Une course disputée en partie sous la pluie donne deux références, sec et mouillé. Le rythme de chaque pilote y mêle les deux.
- Les arrêts des six premières courses de 2023 viennent de Jolpica : l'immobilisation y est inconnue.
- Un relais de moins de cinq tours comparables ne reçoit ni pente ni évolution.
- Les stratégies de 2023 et 2024 reposent sur les relais d'OpenF1, dont quelques gommes sont inconnues. Ces courses sortent du regroupement de saison.
