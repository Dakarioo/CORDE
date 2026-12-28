# Comparer des pilotes et des écuries

## Règles communes

1. **Appariement.** Deux pilotes ne sont comparés que sur les courses où les deux ont pris le départ. Le rythme se compare au même numéro de tour, tours retenus des deux côtés, même état de piste.
2. **Qualifications.** L'écart porte sur la dernière phase où les deux ont un temps. Un temps de Q3 n'est jamais comparé à un temps de Q1.
3. **Échelle.** Les écarts sont en pourcentage, seule unité comparable d'un circuit à l'autre.
4. **Incertitude.** Un intervalle à 95 % est calculé en rééchantillonnant des Grands Prix entiers. Sous cinq Grands Prix, seule l'estimation est donnée.
5. **Points.** Un barème commun s'applique à toutes les saisons, sprints exclus. Les points officiels restent affichés à côté.
6. **Exclusions.** Courses sans adversaire, abandons hors duel de course et rythme non chargé sont comptés et nommés.

## Deux pilotes sur une saison

`compare_drivers`, saison 2026, Antonelli (A) et Russell (B), même écurie.

| Grandeur | Antonelli | Russell |
| --- | ---: | ---: |
| Courses communes | 23 | 23 |
| Victoires | 10 | 3 |
| Podiums | 18 | 9 |
| Arrivée médiane, courses classées | 2 | 4 |
| Points officiels des courses | 411 | 260 |
| Duels en qualifications | 13 | 10 |
| Duels en course, deux pilotes classés | 15 | 6 |

| Écart de Russell sur Antonelli | Estimation et intervalle à 95 % | Grands Prix | |
| --- | ---: | ---: | --- |
| Qualifications | +0,20 % [−0,24 ; +0,34] | 23 | Zéro possible |
| Rythme de course | +0,27 % [+0,11 ; +0,56]* | 22 | Zéro exclu |

Antonelli gagne plus et finit plus haut. En qualifications, l'écart entre les deux n'est pas établi : 13 duels à 10, un partage que le hasard produirait deux fois sur trois. En course, Antonelli est plus rapide d'environ 0,27 % au même tour, soit un quart de seconde sur un tour de 90 s, et l'intervalle exclut zéro.

Le duel en course, 15 à 6, reste compatible avec le hasard au seuil de 5 % (probabilité 0,078). Le rythme tour par tour est plus précis que le classement final, qui dépend aussi des arrêts et des incidents. Le Grand Prix d'Azerbaïdjan 2026 donne un écart de qualifications atypique : il est signalé et conservé.

La même méthode accepte un circuit, un seul Grand Prix ou plusieurs saisons. Sur un seul Grand Prix, l'intervalle porte sur des blocs de tours, moins fiables que des courses entières.

## Coéquipiers

La voiture est la plus proche possible, sans être garantie identique : évolutions, réglages et consignes diffèrent. C'est la comparaison la moins mauvaise pour parler d'un pilote.

Saison 2026, paires ayant couru au moins dix fois ensemble. Écart positif : le second pilote nommé est plus lent.

| Écurie | Pilotes | Duels en qualifications | Écart en qualifications | Rythme de course |
| --- | --- | ---: | ---: | ---: |
| Alpine F1 Team | Colapinto, Gasly | 5 à 18 | −0,25 % [−0,67 ; −0,06]* | −0,26 % [−0,56 ; −0,08]* |
| Aston Martin | Alonso, Stroll | 19 à 2 | +0,36 % [+0,16 ; +0,70]* | +0,19 % [−0,07 ; +0,54] |
| Audi | Bortoleto, Hülkenberg | 9 à 12 | −0,18 % [−0,56 ; +0,44] | −0,09 % [−0,36 ; +0,08] |
| Cadillac F1 Team | Bottas, Pérez | 10 à 12 | −0,11 % [−0,71 ; +0,28] | −0,74 % [−0,98 ; −0,20]* |
| Ferrari | Hamilton, Leclerc | 10 à 13 | −0,05 % [−0,18 ; +0,09] | +0,03 % [−0,18 ; +0,13] |
| Haas F1 Team | Bearman, Ocon | 13 à 4 | +0,26 % [+0,12 ; +0,45]* | +0,10 % [−0,22 ; +0,34] |
| McLaren | Norris, Piastri | 15 à 6 | +0,12 % [+0,01 ; +0,20]* | +0,12 % [−0,09 ; +0,46] |
| Mercedes | Antonelli, Russell | 13 à 10 | +0,20 % [−0,24 ; +0,34] | +0,27 % [+0,11 ; +0,56]* |
| RB F1 Team | Lindblad, Lawson | 9 à 10 | −0,05 % [−0,50 ; +0,36] | −0,20 % [−0,49 ; −0,06]* |
| Red Bull | Hadjar, Verstappen | 6 à 13 | −0,13 % [−0,27 ; +0,05] | −0,43 % [−0,87 ; −0,21]* |
| Williams | Albon, Sainz | 4 à 16 | −0,21 % [−0,55 ; −0,05]* | 0,00 % [−0,32 ; +0,25] |

Un astérisque signale un intervalle à 95 % qui ne contient pas zéro. Onze paires et deux mesures donnent 22 intervalles à 95 % : environ une exclusion de zéro est attendue par simple hasard.

Les deux mesures ne disent pas toujours la même chose. Chez Mercedes et Red Bull, l'écart n'apparaît qu'en course ; chez McLaren et Haas, seulement en qualifications. Chez Ferrari, aucun écart n'est établi.

## Un pilote d'une saison à l'autre

`compare_driver_seasons`, Russell chez Mercedes de 2023 à 2026.

| Saison | Départs | Points par départ, barème commun | Classé | Écart médian en qualifications | Rythme relatif médian | Courses avec rythme |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023 | 22 | 7,1 | 86 % | 0,72 % | −0,47 % | 22 |
| 2024 | 24 | 9,3 | 92 % | 0,59 % | −0,61 % | 24 |
| 2025 | 24 | 12,0 | 100 % | 0,39 % | −0,48 % | 23 |
| 2026 | 23 | 11,3 | 91 % | 0,24 % | −1,12 % | 22 |

L'écart de Russell au meilleur temps des qualifications diminue chaque année, de 0,72 % à 0,24 %. Aucun passage d'une saison à la suivante n'exclut pourtant zéro : la tendance est régulière, chaque étape reste incertaine. En rythme de course, seul le passage de 2025 à 2026 est net (−0,63 % [−1,09 ; −0,44]).

Cette évolution mêle le pilote, la voiture et les adversaires. Quand un pilote change d'écurie, l'analyse l'écrit dans ses avertissements.

## Écuries

`compare_constructors` compare la meilleure voiture de chaque écurie, course par course. Les points ne mesurent pas la vitesse d'une voiture : fiabilité, stratégie et pilotes comptent aussi. Le taux d'abandon et l'écart entre coéquipiers sont donnés à part.

## Garde-fous

| Risque | Protection |
| --- | --- |
| Comparer deux voitures différentes | Avertissement en tête de l'analyse |
| Retenir un écart dû à une seule course | Médiane, et signalement des Grands Prix atypiques sans les retirer |
| Lire un duel serré comme une domination | `sign_probability` : probabilité d'un partage au moins aussi déséquilibré à chances égales |
| Multiplier les comparaisons | Rappel que certains intervalles s'écartent de zéro par hasard |
| Sauter une saison incomplète | Couverture annoncée, saison par saison |
| Pilote ambigu | Refus, avec les candidats : `VER` pourrait désigner deux Verstappen dans un historique plus long |

## Limites

- Le moteur ne sépare pas la voiture du pilote.
- Un duel de course ne compte que si les deux pilotes sont classés. Un abandon pour panne ne pénalise donc personne dans ce duel, mais il reste visible dans le bilan.
- Les essais libres ne sont pas chargés.
- Le rythme de course n'existe que pour les Grands Prix détaillés : voir [02_HISTORICAL_COVERAGE.md](02_HISTORICAL_COVERAGE.md).
