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
- Exclusions : Premier tour, tours neutralisés, entrées et sorties des stands, tours sans temps, tours au-delà de 107 % de la médiane du pilote. Le meilleur tour n'écarte que le premier tour, les passages par les stands et les temps annulés.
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
- Exclusions : Intervalles de plus de 1,5 s sans mesure, mesures figées et valeurs hors domaine, retirés du numérateur et du dénominateur.
- Sources : OpenF1
- Limites : Environ quatre mesures par seconde : un événement plus bref peut manquer. Le frein est binaire, ce n'est pas une pression.
- Colonnes : `mart_telemetry_lap.lap_time_ms`, `mart_telemetry_lap.intervals`, `mart_telemetry_lap.median_interval_ms`, `mart_telemetry_lap.measured_pct`, `mart_telemetry_lap.top_speed_kmh`, `mart_telemetry_lap.min_speed_kmh`, `mart_telemetry_lap.mean_speed_kmh`, `mart_telemetry_lap.full_throttle_pct`, `mart_telemetry_lap.braking_pct`, `mart_telemetry_lap.coasting_pct`, `mart_telemetry_lap.gear_changes`, `mart_telemetry_lap.max_rpm`

### Comparaison de deux tours

Écart de temps à même position sur le tour, positif si le second est plus lent. La distance s'obtient en intégrant la vitesse, puis se cale sur les fins de secteur chronométrées. Dans un trou de plus de 1,5 s, la distance vient des coordonnées de la voiture.

- Unité : ms
- Exclusions : Points situés dans un trou de mesure. Des mesures figées (cinq canaux identiques au moins trois fois de suite) comptent comme un trou. Tour refusé si les mesures ne le couvrent pas du départ à l'arrivée.
- Sources : OpenF1
- Limites : Mesuré aux fins de secteur et à l'arrivée, estimé entre les deux. `drift_before_anchoring_ms` donne l'erreur qu'aurait produite l'absence de calage.
- Colonnes : `mart_telemetry_comparison.lap_time_delta_ms`, `mart_telemetry_comparison.is_anchored_on_sectors`, `mart_telemetry_comparison.drift_before_anchoring_ms`, `mart_telemetry_delta.position`, `mart_telemetry_delta.delta_ms`

### Longueur estimée des secteurs

Distance obtenue entre deux lignes de chronométrage en intégrant la vitesse, et écart à la médiane des tours échantillonnés du même Grand Prix. Au-delà de 2 %, le tour est signalé et son écart progressif n'est plus jugé.

- Unité : m
- Exclusions : Tours sans temps de secteur. Moins de trois tours échantillonnés : aucune médiane, donc aucun avis.
- Sources : OpenF1
- Limites : Révèle une distance fausse sur un secteur entier. Deux erreurs qui se compensent à l'intérieur d'un secteur restent invisibles.
- Colonnes : `mart_telemetry_sector.estimated_length_m`, `mart_telemetry_sector.length_gap_pct`, `mart_telemetry_sector.is_consistent`

### Rythme relatif

Écart, tour par tour, entre le temps du pilote et la médiane des tours retenus des voitures au même numéro de tour et sur le même état de piste, puis médiane sur la course ou le relais. Négatif : plus rapide que la voiture médiane. L'écart au meilleur rapporte ce rythme à celui du pilote le plus rapide de la course.

- Unité : % de la médiane du peloton
- Exclusions : Tours incomplets, premier tour, voiture de sécurité réelle ou virtuelle, drapeau rouge, entrée et sortie des stands, tours au-delà de 1,07 fois la médiane du pilote sur cet état de piste, et tours où moins de cinq voitures ont un tour retenu. Une course dont moins de 99 % des tours sont confirmés par Jolpica est écartée en entier (`unconfirmed_race`).
- Sources : OpenF1, Jolpica
- Limites : Carburant et évolution de la piste sont à peu près communs à un même numéro de tour, mais l'âge des gommes et le trafic ne le sont pas. La voiture médiane change quand une autre s'arrête ou abandonne : pour deux pilotes précis, l'écart apparié est plus sûr. Un pilote à un tour de retard est comparé au même numéro de tour, disputé un peu plus tard.
- Colonnes : `mart_relative_pace.relative_pace_pct`, `mart_relative_pace.relative_iqr_pct`, `mart_relative_pace.relative_laps`, `mart_relative_pace.gap_to_best_pace_pct`, `mart_relative_pace.is_reliable`, `mart_relative_pace.conditions`, `mart_driver_event.relative_pace_pct`, `mart_driver_event.relative_laps`, `mart_driver_event.has_reliable_pace`, `mart_strategy_detail.relative_pace_pct`

### Tours confirmés par une seconde source

Tours de course listés par Jolpica, premier tour exclu, et nombre d'entre eux retrouvés chez OpenF1 au même temps, à 1 ms près. Une course est confirmée à partir de 99 %.

- Unité : tours
- Exclusions : Premier tour, que les deux sources ne mesurent pas depuis le même instant.
- Sources : OpenF1, Jolpica
- Limites : Les deux sources partent du même chronométrage officiel : l'accord écarte une perte ou une erreur de transmission, pas une erreur commune.
- Colonnes : `mart_lap_agreement.reference_laps`, `mart_lap_agreement.confirmed_laps`, `mart_lap_agreement.is_confirmed`

### Avant et après filtrage des tours

Moyenne, médiane, écart type et écart interquartile du même pilote à trois étapes : tous les tours chronométrés (`timed`), sans les tours perturbés (`structural`), sans les tours très lents (`representative`). Le nombre de tours écartés est donné par motif.

- Unité : ms, tours
- Exclusions : Aucune à la première étape ; les motifs sont ceux de `mart_lap_exclusion.exclusion`.
- Sources : OpenF1
- Limites : Un tour porte un seul motif, le premier rencontré : une entrée aux stands sous voiture de sécurité est comptée sous voiture de sécurité.
- Colonnes : `mart_lap_filter.filter`, `mart_lap_filter.laps`, `mart_lap_filter.mean_ms`, `mart_lap_filter.median_ms`, `mart_lap_filter.stddev_ms`, `mart_lap_filter.iqr_ms`, `mart_lap_exclusion.exclusion`, `mart_lap_exclusion.laps`

### Évolution dans un relais

Rythme relatif médian du dernier tiers du relais moins celui du premier tiers, pente médiane du rythme relatif par tour (Theil-Sen, sur toutes les paires de tours du relais), et écart au relais précédent. Positif : le pilote perd du temps face au peloton.

- Unité : %, % par tour
- Exclusions : Tours écartés du rythme relatif ; relais de moins de cinq tours retenus.
- Sources : OpenF1
- Limites : Le peloton use aussi ses gommes et change de relais : une valeur nulle dit que le pilote évolue comme les autres. Ce n'est pas une mesure de la dégradation des pneus.
- Colonnes : `mart_stint_evolution.relative_laps`, `mart_stint_evolution.relative_pace_pct`, `mart_stint_evolution.early_to_late_pct`, `mart_stint_evolution.relative_trend_pct_per_lap`, `mart_stint_evolution.change_from_previous_stint_pct`

### Rythme par gomme

Rythme médian de chaque gomme, puis écart entre deux gommes chez les seuls pilotes ayant roulé avec les deux : le niveau de la voiture et du pilote s'annule. Positif : la gomme B est plus lente.

- Unité : %, ms, tours
- Exclusions : Tours écartés du rythme ; pilotes ayant moins de cinq tours retenus sur l'une des deux gommes ; gommes d'états de piste différents.
- Sources : OpenF1
- Limites : Association, pas effet : la gomme dépend du moment de la course, de l'âge du train et de la stratégie. La différence d'âge médiane est donnée à côté.
- Colonnes : `mart_compound_pace.compound`, `mart_compound_pace.condition`, `mart_compound_pace.drivers`, `mart_compound_pace.laps`, `mart_compound_pace.median_ms`, `mart_compound_pace.relative_pace_pct`, `mart_compound_pace.median_tyre_age_laps`, `mart_compound_pair.compound_a`, `mart_compound_pair.compound_b`, `mart_compound_pair.drivers`, `mart_compound_pair.delta_pct`, `mart_compound_pair.drivers_slower_on_b`, `mart_compound_pair.tyre_age_difference_laps`

### Bilan d'un pilote par course

Grille, arrivée, issue, qualifications et points d'un pilote pour une course. Toutes les comparaisons de saison partent de cette table.

- Unité : place, %, points
- Exclusions : Sprints.
- Sources : Jolpica
- Limites : Le rang d'un pilote non classé est celui du tableau officiel : il ne mesure pas une performance.
- Colonnes : `mart_driver_event.grid`, `mart_driver_event.rank`, `mart_driver_event.finish`, `mart_driver_event.outcome`, `mart_driver_event.status`, `mart_driver_event.points`, `mart_driver_event.laps`, `mart_driver_event.qualifying_position`, `mart_driver_event.qualifying_gap_pct`, `mart_driver_event.qualifying_phase`

### Points au barème commun

Points recalculés avec le même barème pour toutes les saisons : 25, 18, 15, 12, 10, 8, 6, 4, 2, 1 aux dix premiers classés.

- Unité : points
- Exclusions : Sprints et point du meilleur tour, dont l'existence a varié ; pilotes non classés.
- Sources : Jolpica
- Limites : Ce ne sont pas les points officiels. Ils mesurent un résultat, pas la vitesse de la voiture.
- Colonnes : `mart_driver_event.common_points`, `mart_driver_trend.common_points`, `mart_driver_trend.common_points_per_start`, `mart_constructor_trend.common_points`, `mart_constructor_trend.common_points_share_pct`

### Arrivée attendue depuis la grille

Droite ajustée entre la place de grille et la place d'arrivée des pilotes classés d'une saison. `places_vs_expected` est la place attendue moins la place obtenue : positif si le pilote arrive devant ce que la grille laissait attendre.

- Unité : places
- Exclusions : Pilotes non classés et départs des stands.
- Sources : Jolpica
- Limites : Description de la saison, pas une prévision. Le coefficient de détermination (`r2`) dit quelle part des arrivées la grille suffit à décrire.
- Colonnes : `mart_grid_expectation.classified`, `mart_grid_expectation.slope`, `mart_grid_expectation.intercept`, `mart_grid_expectation.r2`, `mart_strategy_detail.places_vs_expected`, `mart_strategy_season.mean_places_vs_expected`

### Détail d'une stratégie

Enchaînement des gommes, tours d'arrêt, arrêts effectués sous voiture de sécurité, et circonstances qui rendent la course peu comparable : pneus pluie, suspension, gomme inconnue.

- Unité : tours, arrêts
- Exclusions : Attente dans la voie des stands sous drapeau rouge.
- Sources : OpenF1, Jolpica
- Limites : Association, pas effet : grille, niveau de la voiture, trafic et neutralisations pèsent à la fois sur le choix et sur l'arrivée.
- Colonnes : `mart_strategy_detail.sequence`, `mart_strategy_detail.stops`, `mart_strategy_detail.stop_laps`, `mart_strategy_detail.neutralised_stops`, `mart_strategy_detail.used_wet_tyres`, `mart_strategy_detail.has_unknown_tyre`, `mart_strategy_detail.was_suspended`, `mart_strategy_detail.outcome`, `mart_strategy_detail.grid`, `mart_strategy_detail.rank`

### Stratégies d'une saison par nombre d'arrêts

Pilotes classés réunis par nombre d'arrêts sur l'ensemble de la saison, avec leur arrivée médiane, leur rythme relatif médian et la part de ceux qui se sont arrêtés sous voiture de sécurité.

- Unité : pilotes, places, %
- Exclusions : Courses suspendues ; pilotes ayant chaussé des pneus pluie ou dont une gomme est inconnue ; pilotes non classés.
- Sources : OpenF1, Jolpica
- Limites : Association, pas effet. Les circuits qui demandent un ou deux arrêts ne sont pas les mêmes : la comparaison la plus proche reste celle de deux coéquipiers dans une même course.
- Colonnes : `mart_strategy_season.stops`, `mart_strategy_season.drivers`, `mart_strategy_season.events`, `mart_strategy_season.median_finish`, `mart_strategy_season.relative_pace_pct`, `mart_strategy_season.with_neutralised_stop_pct`

### Tendances d'une saison à l'autre

Médianes par saison : écart de qualifications au meilleur temps de la phase, rythme relatif en course, place à l'arrivée. Pour une écurie, la meilleure de ses voitures est retenue à chaque course, et l'écart entre coéquipiers est donné à part.

- Unité : %, places, courses
- Exclusions : Rythme : courses non chargées en détail et pilotes ayant moins de cinq tours comparables.
- Sources : Jolpica, OpenF1
- Limites : Le nombre de courses disposant du rythme (`events_with_pace`) varie selon les saisons. Un changement d'écurie ou de règlement se mêle à l'évolution du pilote.
- Colonnes : `mart_driver_trend.starts`, `mart_driver_trend.classified_rate_pct`, `mart_driver_trend.median_finish`, `mart_driver_trend.median_qualifying_gap_pct`, `mart_driver_trend.median_relative_pace_pct`, `mart_driver_trend.events_with_pace`, `mart_constructor_trend.events`, `mart_constructor_trend.starts`, `mart_constructor_trend.retirement_rate_pct`, `mart_constructor_trend.median_best_qualifying_gap_pct`, `mart_constructor_trend.median_best_relative_pace_pct`, `mart_constructor_trend.median_teammate_pace_gap_pct`, `mart_constructor_trend.events_with_pace`

### Caractère d'un circuit

Pour chaque édition chargée : part de tours neutralisés, temps de stand médian sous drapeau vert, arrêts par pilote classé, corrélation des rangs de grille et d'arrivée, puis part du tour à pleine charge et au freinage sur les meilleurs tours de qualifications.

- Unité : %, ms, km/h
- Exclusions : Arrêts sous neutralisation pour les temps de stand ; pilotes non classés pour la corrélation ; tours ajoutés à la demande pour la télémétrie.
- Sources : OpenF1, Jolpica
- Limites : Une course ne suffit pas à caractériser un circuit. Le règlement 2026 change la gestion de l'énergie : pleine charge et vitesse de pointe ne se comparent pas aux saisons précédentes.
- Colonnes : `mart_circuit_profile.neutralised_laps_pct`, `mart_circuit_profile.green_stops`, `mart_circuit_profile.median_pit_lane_ms`, `mart_circuit_profile.median_stationary_ms`, `mart_circuit_profile.mean_stops`, `mart_circuit_profile.had_wet_tyres`, `mart_circuit_profile.grid_finish_correlation`, `mart_circuit_profile.telemetry_laps`, `mart_circuit_profile.median_full_throttle_pct`, `mart_circuit_profile.median_braking_pct`, `mart_circuit_profile.median_top_speed_kmh`

### Profil de conduite d'un tour

Accélérateur moyen et sa dispersion, part du temps à charge partielle, part où accélérateur et frein sont actionnés ensemble, nombre de fois où la pleine charge est relâchée, freinages, vitesses aux 10e, 50e et 90e centiles, puis part du temps par rapport et par tranche de vitesse.

- Unité : % du temps, km/h, ms
- Exclusions : Intervalles de plus de 1 500 ms sans mesure ; valeurs hors domaine. Seuils dans `[driving]` : pleine charge à partir de 99 %, accélérateur fermé jusqu'à 1 %.
- Sources : OpenF1
- Limites : Mesures à environ 4 Hz : un geste plus court qu'un quart de seconde peut manquer. Le profil décrit ce qui a été mesuré, pas l'intention du pilote ni ses réglages.
- Colonnes : `mart_driving_profile.mean_throttle_pct`, `mart_driving_profile.throttle_stddev_pct`, `mart_driving_profile.partial_throttle_pct`, `mart_driving_profile.throttle_brake_overlap_pct`, `mart_driving_profile.full_throttle_releases`, `mart_driving_profile.braking_phases`, `mart_driving_profile.median_braking_ms`, `mart_driving_profile.largest_speed_drop_kmh`, `mart_driving_profile.speed_p10_kmh`, `mart_driving_profile.speed_p50_kmh`, `mart_driving_profile.speed_p90_kmh`, `mart_lap_distribution.dimension`, `mart_lap_distribution.bucket`, `mart_lap_distribution.share_pct`

### Phases de freinage

Appuis sur le frein, réunis s'ils sont séparés de moins de 300 ms : début, durée, vitesse d'entrée et vitesse minimale. Le vrai début se trouve entre `earliest_position` (dernière mesure sans frein) et `start_position` (première mesure avec frein).

- Unité : ms, m, km/h
- Exclusions : Aucune ; `touches_gap` signale une phase bordée ou coupée par un trou de mesure.
- Sources : OpenF1
- Limites : La source donne le frein par tout ou rien, à environ 4 Hz : le point de freinage n'est connu qu'à un quart de seconde près, soit une vingtaine de mètres à 300 km/h. Deux débuts plus proches que cela ne se distinguent pas.
- Colonnes : `mart_braking_zone.zone`, `mart_braking_zone.start_ms`, `mart_braking_zone.duration_ms`, `mart_braking_zone.onset_uncertainty_ms`, `mart_braking_zone.start_position`, `mart_braking_zone.earliest_position`, `mart_braking_zone.start_distance_m`, `mart_braking_zone.entry_speed_kmh`, `mart_braking_zone.min_speed_kmh`, `mart_braking_zone.touches_gap`

### Incertitude de l'écart progressif

Deux contrôles indépendants, face au tour le plus rapide de la séance. Repères : erreur commise à une fin de secteur quand on la retire du calage. Coordonnées : désaccord avec l'écart obtenu par les seules positions de la voiture, sans la vitesse. L'erreur est à peu près constante en mètres : `coordinate_gap_p90_m` divisé par la vitesse donne l'incertitude en un point du tour.

- Unité : ms, m
- Exclusions : Tours sans temps de secteur ou dont les mesures ne couvrent pas tout le tour ; points situés dans un trou.
- Sources : OpenF1
- Limites : Le second contrôle est lui-même bruité : il majore plutôt l'erreur. Aux fins de secteur et à l'arrivée, l'écart est chronométré et n'est pas concerné.
- Colonnes : `mart_telemetry_uncertainty.landmark_checks`, `mart_telemetry_uncertainty.landmark_error_median_ms`, `mart_telemetry_uncertainty.landmark_error_p90_ms`, `mart_telemetry_uncertainty.coordinate_checks`, `mart_telemetry_uncertainty.coordinate_gap_median_ms`, `mart_telemetry_uncertainty.coordinate_gap_p90_ms`, `mart_telemetry_uncertainty.coordinate_gap_p90_m`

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
