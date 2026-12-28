# Catalogue des indicateurs

Les valeurs d'exemple comparent Antonelli et Russell à Abu Dhabi 2026. Elles sont produites par `uv run corde demo`.

## Tour représentatif

Plusieurs indicateurs de course utilisent la même sélection. Un tour est écarté dans les cas suivants, et `fact_lap.pace_exclusion` conserve le motif.

| Motif | Tours écartés à Abu Dhabi |
| --- | --- |
| `neutralised` : voiture de sécurité, réelle ou virtuelle, drapeau rouge | 55 |
| `out_lap` : sortie des stands | 32 |
| `in_lap` : entrée aux stands | 31 |
| `first_lap` : premier tour | 21 |
| `incomplete` : tour sans temps | 3 |
| `slow_outlier` : plus de 107 % de la médiane du pilote | 0 |

1 015 tours sur 1 157 sont retenus. Le trafic, la charge de carburant, les consignes d'équipe et les drapeaux jaunes locaux ne sont pas pris en compte.

## Définitions

Cette partie est générée depuis `config/metrics.toml`, qui fait foi. Le même texte part dans `metrics.json`, pour que le futur site affiche les limites à côté des chiffres. Un test vérifie que chaque colonne calculée des tables `mart_` y est décrite.

<!-- dictionnaire : début (généré) -->

### Victoires

Courses terminées à la première place au classement officiel. Les sprints sont comptés à part.

- Unité : courses
- Exclusions : Pilote disqualifié ou non classé.
- Sources : Jolpica
- Limites : Porte sur les seules saisons chargées : ce n'est pas un palmarès de carrière.
- Colonnes : `mart_driver_season.wins`, `mart_driver_season.sprint_wins`, `mart_driver_career.wins`, `mart_driver_career.sprint_wins`, `mart_constructor_season.wins`, `mart_circuit.wins`, `mart_constructor_circuit.wins`

### Podiums

Courses terminées dans les trois premiers au classement officiel.

- Unité : courses
- Exclusions : Sprints ; pilote disqualifié ou non classé.
- Sources : Jolpica
- Limites : Porte sur les seules saisons chargées.
- Colonnes : `mart_driver_season.podiums`, `mart_driver_career.podiums`, `mart_constructor_season.podiums`, `mart_constructor_circuit.podiums`

### Points

Somme des points marqués en course et en sprint. La part des points rapporte ceux d'une écurie au total distribué dans la saison.

- Unité : points
- Exclusions : Aucune.
- Sources : Jolpica
- Limites : Le barème change selon les époques : préférer la part des points pour comparer des saisons. Le classement officiel fait foi, le contrôle `season_points` vérifie l'égalité.
- Colonnes : `mart_driver_season.race_points`, `mart_driver_season.sprint_points`, `mart_driver_season.points_finishes`, `mart_driver_season.championship_points`, `mart_driver_season.championship_position`, `mart_driver_career.points`, `mart_driver_career.best_championship_position`, `mart_constructor_season.points`, `mart_constructor_season.points_share_pct`, `mart_constructor_season.position`, `mart_constructor_season.places_gained_on_previous_season`, `mart_teammate_season.points_a`, `mart_teammate_season.points_b`, `mart_circuit.points`, `mart_constructor_circuit.points`, `mart_weekend.points`

### Résultat à l'arrivée

Meilleure place et moyenne des places obtenues en course.

- Unité : place
- Exclusions : Courses non terminées, disqualifications et forfaits.
- Sources : Jolpica
- Limites : Un pilote qui abandonne souvent peut garder une bonne moyenne : lire avec les abandons.
- Colonnes : `mart_driver_season.best_finish`, `mart_driver_season.mean_finish`, `mart_driver_career.best_finish`, `mart_constructor_season.best_finish`, `mart_circuit.best_finish`, `mart_constructor_circuit.best_finish`, `mart_weekend.finish`, `mart_strategy.finish`, `mart_strategy.position`

### Départs et abandons

Départs pris, abandons (code officiel R) et taux d'abandon par voiture au départ.

- Unité : départs, %
- Exclusions : Les forfaits (code W) ne sont pas des départs. Un pilote classé malgré son arrêt n'est pas un abandon.
- Sources : Jolpica
- Limites : Depuis 2025, la source ne donne plus la cause : panne et accident sont confondus. Le taux ne mesure donc pas la seule fiabilité mécanique.
- Colonnes : `mart_driver_season.starts`, `mart_driver_season.retirements`, `mart_driver_season.disqualifications`, `mart_driver_season.did_not_start`, `mart_driver_career.starts`, `mart_driver_career.retirements`, `mart_constructor_season.starts`, `mart_constructor_season.retirements`, `mart_constructor_season.disqualifications`, `mart_constructor_season.retirement_rate_pct`, `mart_constructor_circuit.retirements`, `mart_circuit_event.starts`, `mart_circuit_event.retirements`, `mart_weekend.status`

### Positions gagnées ou perdues

Place sur la grille moins place à l'arrivée ; positif si le pilote a gagné des places.

- Unité : places
- Exclusions : Pilote non classé ; départ des stands quand la source l'indique par une grille à 0 (saison 2023).
- Sources : Jolpica
- Limites : Comprend les places héritées des abandons. Un pilote parti en tête ne peut pas en gagner.
- Colonnes : `mart_driver_season.mean_positions_gained`, `mart_circuit.mean_positions_gained`, `mart_weekend.positions_gained`, `mart_weekend.grid`, `mart_strategy.positions_gained`, `mart_strategy_group.mean_positions_gained`

### Pénalité de temps déduite

Temps officiel de course moins somme des tours chronométrés.

- Unité : ms
- Exclusions : Pilote non classé ou dont un tour manque chez Jolpica.
- Sources : Jolpica
- Limites : Déduction, non une décision lue auprès des commissaires.
- Colonnes : `mart_weekend.implied_time_penalty_ms`

### Résultats en qualifications

Rang en qualifications, premières places, accès en Q3 et rang moyen.

- Unité : place
- Exclusions : Pilote absent des qualifications.
- Sources : Jolpica
- Limites : Rang avant pénalités de grille : une première place n'est pas toujours la pole position officielle.
- Colonnes : `mart_qualifying.position`, `mart_driver_season.qualifyings`, `mart_driver_season.qualifying_first_places`, `mart_driver_season.q3_appearances`, `mart_driver_season.mean_qualifying_position`, `mart_driver_career.qualifying_first_places`, `mart_constructor_season.qualifying_first_places`, `mart_weekend.qualifying_position`

### Écart en qualifications

Écart au meilleur temps de la phase. Sur une saison : médiane des écarts de la dernière phase disputée.

- Unité : ms, %
- Exclusions : Phase sans temps ; tours annulés par la direction de course.
- Sources : Jolpica, OpenF1
- Limites : La piste évolue entre Q1 et Q3 : l'écart d'un éliminé en Q1 se mesure au meilleur temps de Q1, souvent réalisé sans forcer. Les phases ne se comparent pas entre elles.
- Colonnes : `mart_qualifying.official_ms`, `mart_qualifying.recomputed_ms`, `mart_qualifying.fastest_including_deleted_ms`, `mart_qualifying.deleted_laps`, `mart_qualifying.gap_to_phase_best_ms`, `mart_qualifying.gap_to_phase_best_pct`, `mart_driver_season.median_qualifying_gap_pct`, `mart_constructor_season.median_qualifying_gap_pct`, `mart_circuit.mean_qualifying_gap_pct`

### Rythme de course

Meilleur tour, moyenne et médiane des tours représentatifs. La médiane est à préférer.

- Unité : ms
- Exclusions : Premier tour, tours neutralisés, entrées et sorties des stands, tours sans temps, tours au-delà de 107 % de la médiane du pilote.
- Sources : OpenF1, Jolpica
- Limites : Trafic, carburant et consignes d'équipe inconnus. Non fiable sous 5 tours (`is_reliable`).
- Colonnes : `mart_race_pace.laps`, `mart_race_pace.pace_laps`, `mart_race_pace.deleted_pace_laps`, `mart_race_pace.is_reliable`, `mart_race_pace.best_ms`, `mart_race_pace.gap_to_best_ms`, `mart_race_pace.mean_ms`, `mart_race_pace.median_ms`

### Régularité des tours

Écart type des tours représentatifs après retrait de la tendance linéaire de chaque relais.

- Unité : ms
- Exclusions : Celles du rythme de course ; relais de moins de 3 tours retenus.
- Sources : OpenF1
- Limites : Un pilote pris dans le trafic paraît irrégulier.
- Colonnes : `mart_race_pace.stddev_ms`, `mart_race_pace.iqr_ms`, `mart_race_pace.detrended_stddev_ms`

### Comparaison entre coéquipiers

Sur un Grand Prix : dernière phase de qualifications commune et écart des médianes de rythme. Sur une saison : nombre de fois où A devance B et médiane des écarts de qualifications. Un écart positif signifie que B est plus lent.

- Unité : ms, %, courses
- Exclusions : Écurie sans exactement deux pilotes sur la séance ; rythme non fiable. En course, seules comptent les arrivées où les deux sont classés.
- Sources : Jolpica, OpenF1
- Limites : Même voiture ne veut pas dire mêmes réglages, évolutions ou consignes. Un effectif de courses faible ne permet aucune conclusion.
- Colonnes : `mart_teammates.basis`, `mart_teammates.laps_a`, `mart_teammates.laps_b`, `mart_teammates.value_a_ms`, `mart_teammates.value_b_ms`, `mart_teammates.delta_ms`, `mart_teammates.delta_pct`, `mart_teammate_season.races`, `mart_teammate_season.both_classified`, `mart_teammate_season.race_a_ahead`, `mart_teammate_season.qualifyings`, `mart_teammate_season.qualifying_a_ahead`, `mart_teammate_season.median_qualifying_delta_pct`

### Performance par secteur

Meilleur temps valide de chaque secteur, écart au meilleur de la séance, vitesse de pointe au radar. Le tour théorique additionne les trois meilleurs secteurs.

- Unité : ms, km/h
- Exclusions : Tours annulés ; tours dont les secteurs ne font pas le temps total ; secteurs non transmis.
- Sources : OpenF1
- Limites : Le tour théorique réunit des secteurs réalisés à des moments différents : il n'a jamais été tourné. En qualifications, les phases sont confondues.
- Colonnes : `mart_sector.sector1_ms`, `mart_sector.sector2_ms`, `mart_sector.sector3_ms`, `mart_sector.sector1_gap_ms`, `mart_sector.sector2_gap_ms`, `mart_sector.sector3_gap_ms`, `mart_sector.speed_trap_kmh`, `mart_sector.best_lap_ms`, `mart_sector.theoretical_best_ms`, `mart_sector.unrealised_ms`

### Historique d'un circuit

Une ligne par édition : vainqueur, premier des qualifications, meilleur tour en course, et si la victoire est revenue au premier des qualifications.

- Unité : éditions
- Exclusions : Éditions sans résultat.
- Sources : Jolpica
- Limites : Saisons chargées seulement.
- Colonnes : `mart_circuit_event.winner_time_ms`, `mart_circuit_event.laps`, `mart_circuit_event.won_from_first_qualifying_place`, `mart_circuit.events`, `mart_constructor_circuit.events`, `mart_driver_career.seasons`

### Meilleurs temps comparables

Meilleur temps de qualifications et meilleur tour en course de chaque édition, avec l'écart à l'édition la plus rapide du même circuit.

- Unité : ms, %
- Exclusions : Les temps de qualifications et de course ne sont jamais comparés entre eux.
- Sources : Jolpica
- Limites : Aucune source testée n'indique les changements de tracé. Météo et règlement technique changent aussi d'une année à l'autre.
- Colonnes : `mart_circuit_event.best_qualifying_ms`, `mart_circuit_event.qualifying_gap_to_record_pct`, `mart_circuit_event.fastest_lap_ms`, `mart_circuit_event.race_lap_gap_to_record_pct`

### Relais et pneumatiques

Gomme, longueur, médiane et tendance linéaire du temps au tour dans chaque relais, avec son coefficient de détermination.

- Unité : tours, ms
- Exclusions : Tours exclus du rythme ; tendance vide sous 5 tours retenus.
- Sources : OpenF1
- Limites : La tendance mêle usure, allègement et évolution de la piste. Un R² faible la rend ininterprétable.
- Colonnes : `mart_stint.compound`, `mart_stint.first_lap`, `mart_stint.last_lap`, `mart_stint.laps`, `mart_stint.tyre_age_at_start_laps`, `mart_stint.pace_laps`, `mart_stint.median_ms`, `mart_stint.trend_ms_per_lap`, `mart_stint.trend_r2`, `mart_stint.residual_ss`

### Stratégies et arrêts

Enchaînement des gommes, durée des relais, nombre d'arrêts et temps cumulé dans la voie des stands. Les groupes réunissent les pilotes classés de même enchaînement.

- Unité : arrêts, tours, ms
- Exclusions : Groupes : pilotes non classés.
- Sources : OpenF1, Jolpica
- Limites : Association, pas effet : les groupes réunissent des voitures de niveaux différents, souvent un seul pilote. Attendre la reprise sous drapeau rouge n'est pas compté comme un arrêt, mais un changement de pneus à ce moment ouvre un relais.
- Colonnes : `mart_strategy.sequence`, `mart_strategy.stints`, `mart_strategy.stint_laps`, `mart_strategy.stops`, `mart_strategy.first_stop_lap`, `mart_strategy.pit_lane_total_ms`, `mart_strategy.fastest_stationary_ms`, `mart_strategy_group.sequence`, `mart_strategy_group.drivers`, `mart_strategy_group.best_finish`, `mart_strategy_group.median_finish`, `mart_strategy_group.mean_pit_lane_ms`

### Profil de télémétrie d'un tour

Vitesses extrêmes et moyenne, part du temps à pleine charge (accélérateur à 99 % ou plus), au freinage et en roue libre, changements de rapport, régime maximal.

- Unité : km/h, % du temps, tr/min
- Exclusions : Intervalles de plus de 1,5 s sans mesure et valeurs hors domaine, retirés du numérateur et du dénominateur.
- Sources : OpenF1
- Limites : Environ quatre mesures par seconde : un événement plus bref peut manquer. Le frein est binaire, ce n'est pas une pression.
- Colonnes : `mart_telemetry_lap.lap_time_ms`, `mart_telemetry_lap.intervals`, `mart_telemetry_lap.median_interval_ms`, `mart_telemetry_lap.measured_pct`, `mart_telemetry_lap.top_speed_kmh`, `mart_telemetry_lap.min_speed_kmh`, `mart_telemetry_lap.mean_speed_kmh`, `mart_telemetry_lap.full_throttle_pct`, `mart_telemetry_lap.braking_pct`, `mart_telemetry_lap.coasting_pct`, `mart_telemetry_lap.gear_changes`, `mart_telemetry_lap.max_rpm`

### Comparaison de deux tours

Écart de temps à même position sur le tour, positif si le second est plus lent. La distance s'obtient en intégrant la vitesse, puis se cale sur les fins de secteur chronométrées.

- Unité : ms
- Exclusions : Points situés dans un trou de mesure.
- Sources : OpenF1
- Limites : Mesuré aux fins de secteur et à l'arrivée, estimé entre les deux. `drift_before_anchoring_ms` donne l'erreur qu'aurait produite l'absence de calage.
- Colonnes : `mart_telemetry_comparison.lap_time_delta_ms`, `mart_telemetry_comparison.is_anchored_on_sectors`, `mart_telemetry_comparison.drift_before_anchoring_ms`, `mart_telemetry_delta.position`, `mart_telemetry_delta.delta_ms`

<!-- dictionnaire : fin -->

## Exemples et lecture

### Meilleur tour

- Calcul : plus petit temps parmi les tours non annulés, par phase en qualifications.
- Tables : `mart_qualifying.recomputed_ms`, `mart_race_pace.best_ms`.
- Exemple : en Q3, 1:24.073 et 1:24.160. En course, 1:28.226 et 1:27.850.
- Limite : dépend de la lecture des annulations. Le temps officiel reste celui de Jolpica.

### Rythme moyen et médian

- Calcul : moyenne et médiane des tours représentatifs. La médiane est à préférer.
- Table : `mart_race_pace`.
- Exemple : médianes de 1:29.101 et 1:29.250, sur 50 tours chacun.
- Limite : `is_reliable` est faux sous 5 tours. Deux pilotes aux stratégies différentes ne sont pas dans les mêmes conditions.

### Régularité

- Calcul : écart type des temps après retrait de la tendance linéaire de chaque relais. Sans ce retrait, l'usure et le carburant passeraient pour de l'irrégularité.
- Table : `mart_race_pace.detrended_stddev_ms`, avec l'écart type simple et l'écart interquartile.
- Exemple : 233 ms et 454 ms, contre 572 et 723 ms pour l'écart type simple.
- Limite : un pilote pris dans le trafic paraît irrégulier.

### Écart au meilleur temps

- Calcul : différence en millisecondes et en pourcentage avec le meilleur de la phase ou de la course.
- Tables : `mart_qualifying.gap_to_phase_best_ms`, `mart_race_pace.gap_to_best_ms`.
- Exemple : 515 et 891 ms du meilleur tour en course, pour Russell et Antonelli.
- Limite : la piste évolue entre Q1 et Q3. Les phases ne se comparent pas entre elles.

### Comparaison entre coéquipiers

- Calcul : en qualifications, dernière phase disputée par les deux ; en course, différence des médianes.
- Table : `mart_teammates`. Un écart positif signifie que le second pilote est plus lent.
- Exemple : Russell concède 87 ms en Q3 et 149 ms par tour en course.
- Exclusions : écurie avec un nombre de pilotes différent de deux, ou pilote sans rythme fiable. À Abu Dhabi, Racing Bulls n'a pas de comparaison en course : Lindblad n'a terminé aucun tour.
- Limite : un seul Grand Prix ne permet aucune conclusion sur le niveau des pilotes.

### Des qualifications à la course

- Calcul : rang en qualifications, grille, arrivée, places gagnées depuis la grille.
- Table : `mart_weekend`.
- Exemple : Antonelli 2e puis 3e, Russell 3e puis 4e.
- Pénalité déduite : temps officiel moins somme des tours. Elle vaut 5 s pour Norris et Lawson.
- Limite : les places gagnées comprennent les abandons des autres. Elles sont vides pour un pilote non classé.

### Analyse des relais

- Calcul : médiane et pente du temps au tour dans chaque relais, avec le coefficient de détermination.
- Table : `mart_stint`.
- Exemple : premier relais d'Antonelli en tendres, +82,7 ms par tour (R² de 0,88). Dernier relais, +7,2 ms par tour (R² de 0,03) : cette pente n'est pas interprétable.
- Limite : la pente mélange usure, allègement et évolution de la piste. Elle ne mesure pas la dégradation des pneus.

### Performance par circuit

- Calcul : moyenne des écarts de qualifications en pourcentage, des places gagnées et somme des points.
- Table : `mart_circuit`.
- État : méthode en place, mais un seul Grand Prix par circuit est chargé. Aucune tendance ne peut être présentée.

### Historique des constructeurs

- Calcul : part des points distribués dans la saison, pour neutraliser les changements de barème.
- Table : `mart_constructor_season`.
- Exemple : le champion a pris 35,0 % des points en 2023 (Red Bull), 25,1 % en 2024 (McLaren), 31,6 % en 2025 (McLaren) et 29,0 % en 2026 (Mercedes).
- Limite : quatre saisons chargées. Les changements de nom ne sont pas reliés.

### Comparaison de télémétrie

- Calcul : meilleurs tours valides de qualifications, ramenés à 300 positions communes. La distance s'obtient en intégrant la vitesse.
- Tables : `mart_telemetry_comparison`, `mart_telemetry_delta`.
- Calage : les fins de secteur sont chronométrées et servent de repères communs. L'écart est donc mesuré en trois points et estimé entre eux.
- Erreur évitée : sans calage, l'écart aux fins de secteur se trompait de 102 ms à Abu Dhabi, plus que l'écart total de 87 ms. Cette valeur est publiée.
- Trous : au-delà de 1,5 s sans mesure, le point est vide.
- Limite : échantillonnage à environ 4 Hz. Le frein est binaire, ce n'est pas une pression. Les longueurs estimées (5 218 et 5 228 m) sont inférieures de 1 % à la longueur du circuit donnée par F1DB (5 281 m).

## Ce qui n'est pas calculé

| Demande possible | Raison |
| --- | --- |
| Usure réelle des pneus | Aucune mesure disponible |
| Rythme corrigé du carburant | Charge non publiée |
| Niveau intrinsèque d'un pilote | Demande un modèle et plusieurs saisons |
| Sprints et essais libres | Non chargés pendant cette phase |
