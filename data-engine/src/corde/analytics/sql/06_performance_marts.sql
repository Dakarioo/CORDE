-- Comparaisons : rythme rapporté au peloton, relais, gommes, stratégies et tendances. Rien ici n'établit une cause.

-- Une course ne sert aux comparaisons que si ses tours sont ceux de Jolpica, source indépendante. OpenF1 a perdu les
-- tours 2 à 25 de Miami 2025 : ce qui reste est exact, mais ne décrit pas la course. Le premier tour n'est pas mesuré de
-- la même façon par les deux sources. Sans référence, rien ne contredit les tours reçus.
CREATE TABLE mart_lap_agreement AS
SELECT s.session_id, count(r.lap_number) AS reference_laps,
    count(*) FILTER (abs(l.lap_time_ms - r.lap_time_ms) <= lap_reference_tolerance_ms) AS confirmed_laps,
    100.0 * count(*) FILTER (abs(l.lap_time_ms - r.lap_time_ms) <= lap_reference_tolerance_ms)
        >= min_confirmed_laps_pct * count(r.lap_number) AS is_confirmed
FROM dim_session s CROSS JOIN setting
LEFT JOIN silver.lap_reference r ON r.session_id = s.session_id AND r.lap_number > 1
LEFT JOIN fact_lap l ON l.session_id = r.session_id AND l.driver_id = r.driver_id AND l.lap_number = r.lap_number
WHERE s.code = 'R' GROUP BY s.session_id, lap_reference_tolerance_ms, min_confirmed_laps_pct;

-- Tours de course avec le motif d'exclusion détaillé. Le seuil de lenteur est calculé par état de piste : un tour sous
-- la pluie n'est pas un tour lent face à des tours sur le sec. `relative_pct` compare le tour à la médiane du peloton
-- au même numéro de tour : carburant embarqué et évolution de la piste sont alors à peu près communs.
CREATE TABLE fact_pace_lap AS
WITH race AS (
    SELECT session_id, driver_id, lap_number, stint_number, compound, tyre_age_laps, lap_time_ms, is_deleted,
        CASE WHEN compound IN ('SOFT', 'MEDIUM', 'HARD') THEN 'dry'
            WHEN compound IN ('INTERMEDIATE', 'WET') THEN 'wet' ELSE 'unknown' END AS condition,
        CASE WHEN NOT is_confirmed THEN 'unconfirmed_race'
            WHEN pace_exclusion = 'neutralised'
            THEN CASE track_status WHEN 'sc' THEN 'safety_car' WHEN 'vsc' THEN 'virtual_safety_car' ELSE 'red_flag' END
            WHEN pace_exclusion <> 'slow_outlier' THEN pace_exclusion END AS structural
    FROM fact_lap JOIN mart_lap_agreement USING (session_id)
),
reference AS (
    SELECT session_id, driver_id, condition, median(lap_time_ms) AS median_ms FROM race WHERE structural IS NULL
    GROUP BY ALL
),
selected AS (
    SELECT r.* EXCLUDE (structural),
        coalesce(structural, CASE WHEN lap_time_ms > median_ms * slow_lap_ratio THEN 'slow_outlier' END) AS exclusion
    FROM race r LEFT JOIN reference USING (session_id, driver_id, condition) CROSS JOIN setting
),
field AS (
    SELECT session_id, lap_number, condition, median(lap_time_ms) AS median_ms, count(*)::INTEGER AS cars
    FROM selected WHERE exclusion IS NULL GROUP BY ALL
)
SELECT s.*, f.cars AS field_cars,
    CASE WHEN s.exclusion IS NULL AND f.cars >= field_min_cars THEN round(100.0 * (s.lap_time_ms / f.median_ms - 1), 4)
        END AS relative_pct
FROM selected s LEFT JOIN field f USING (session_id, lap_number, condition) CROSS JOIN setting;

-- Ce que le filtrage change, étape par étape. `timed` : tout tour chronométré ; `structural` : sans les tours perturbés
-- (départ, neutralisation, stands) ; `representative` : sans les tours très lents.
CREATE TABLE mart_lap_filter AS
WITH step AS (
    SELECT *, 'timed' AS filter FROM fact_pace_lap WHERE lap_time_ms IS NOT NULL
    UNION ALL SELECT *, 'structural' FROM fact_pace_lap WHERE exclusion IS NULL OR exclusion = 'slow_outlier'
    UNION ALL SELECT *, 'representative' FROM fact_pace_lap WHERE exclusion IS NULL
)
SELECT session_id, driver_id, filter, count(*) AS laps, round(avg(lap_time_ms))::INTEGER AS mean_ms,
    round(median(lap_time_ms))::INTEGER AS median_ms, round(stddev_samp(lap_time_ms))::INTEGER AS stddev_ms,
    round(quantile_cont(lap_time_ms, 0.75) - quantile_cont(lap_time_ms, 0.25))::INTEGER AS iqr_ms
FROM step GROUP BY ALL;

CREATE TABLE mart_lap_exclusion AS
SELECT session_id, driver_id, exclusion, count(*) AS laps FROM fact_pace_lap WHERE exclusion IS NOT NULL GROUP BY ALL;

-- Rythme d'un pilote rapporté au peloton. Négatif : plus rapide que la voiture médiane.
CREATE TABLE mart_relative_pace AS
WITH pace AS (
    SELECT session_id, driver_id, count(*) AS relative_laps, median(relative_pct) AS median_pct,
        quantile_cont(relative_pct, 0.75) - quantile_cont(relative_pct, 0.25) AS iqr_pct,
        count(DISTINCT condition) AS conditions
    FROM fact_pace_lap WHERE relative_pct IS NOT NULL GROUP BY ALL
)
SELECT session_id, driver_id, constructor_id, relative_laps, relative_laps >= min_laps_for_pace AS is_reliable,
    round(median_pct, 3) AS relative_pace_pct, round(iqr_pct, 3) AS relative_iqr_pct,
    round(median_pct - min(median_pct) FILTER (relative_laps >= min_laps_for_pace) OVER (PARTITION BY session_id), 3)
        AS gap_to_best_pace_pct,
    conditions
FROM pace JOIN fact_race_result USING (session_id, driver_id) CROSS JOIN setting;

-- Évolution dans un relais : premier tiers contre dernier tiers, et pente face au peloton. La pente est la médiane des
-- pentes de toutes les paires de tours (Theil-Sen) : un tour gêné ne la déplace presque pas. Le peloton use aussi ses
-- gommes : une pente nulle dit que le pilote évolue comme les autres, pas que ses gommes ne s'usent pas.
CREATE TABLE mart_stint_evolution AS
WITH lap AS (
    SELECT session_id, driver_id, stint_number, lap_number, lap_time_ms, relative_pct,
        ntile(3) OVER (PARTITION BY session_id, driver_id, stint_number ORDER BY lap_number) AS third
    FROM fact_pace_lap WHERE relative_pct IS NOT NULL AND stint_number IS NOT NULL
),
stint AS (
    SELECT session_id, driver_id, stint_number, count(*) AS relative_laps, median(relative_pct) AS median_pct,
        median(relative_pct) FILTER (third = 1) AS early_pct, median(relative_pct) FILTER (third = 3) AS late_pct
    FROM lap GROUP BY ALL
),
trend AS (
    SELECT session_id, driver_id, stint_number,
        median((b.relative_pct - a.relative_pct) / (b.lap_number - a.lap_number)) AS slope
    FROM lap a JOIN lap b USING (session_id, driver_id, stint_number) WHERE a.lap_number < b.lap_number GROUP BY ALL
)
SELECT session_id, driver_id, stint_number, relative_laps, round(median_pct, 3) AS relative_pace_pct,
    CASE WHEN relative_laps >= min_laps_for_pace THEN round(late_pct - early_pct, 3) END AS early_to_late_pct,
    CASE WHEN relative_laps >= min_laps_for_pace THEN round(slope, 4) END AS relative_trend_pct_per_lap,
    round(median_pct - lag(median_pct) OVER (PARTITION BY session_id, driver_id ORDER BY stint_number), 3)
        AS change_from_previous_stint_pct
FROM stint LEFT JOIN trend USING (session_id, driver_id, stint_number) CROSS JOIN setting;

-- Gommes d'une course, et même comparaison chez les seuls pilotes ayant utilisé les deux gommes : le niveau de la
-- voiture et du pilote s'annule. L'âge des gommes et le moment de la course restent mêlés à l'écart.
CREATE TABLE mart_compound_pace AS
SELECT session_id, compound, condition, count(DISTINCT driver_id) AS drivers, count(*) AS laps,
    round(median(lap_time_ms))::INTEGER AS median_ms, round(median(relative_pct), 3) AS relative_pace_pct,
    round(median(tyre_age_laps), 1) AS median_tyre_age_laps
FROM fact_pace_lap WHERE exclusion IS NULL AND compound IS NOT NULL GROUP BY ALL;

CREATE TABLE mart_compound_pair AS
WITH driver AS (
    SELECT session_id, driver_id, compound, condition, count(*) AS laps, median(relative_pct) AS pct,
        median(tyre_age_laps) AS age
    FROM fact_pace_lap WHERE relative_pct IS NOT NULL AND compound IS NOT NULL GROUP BY ALL
)
SELECT a.session_id, a.compound AS compound_a, b.compound AS compound_b, count(*) AS drivers,
    round(median(b.pct - a.pct), 3) AS delta_pct,
    count(*) FILTER (b.pct > a.pct) AS drivers_slower_on_b,
    round(median(b.age - a.age), 1) AS tyre_age_difference_laps
FROM driver a JOIN driver b USING (session_id, driver_id, condition) CROSS JOIN setting
WHERE a.compound < b.compound AND least(a.laps, b.laps) >= min_laps_for_pace GROUP BY ALL;

-- Une ligne par pilote et par course : la brique de toutes les comparaisons de saison. `common_points` applique le même
-- barème à toutes les saisons. Le rythme n'existe que pour les Grands Prix chargés en détail.
CREATE TABLE mart_driver_event AS
SELECT r.season, r.event_id, r.driver_id, r.constructor_id, r.grid, r.position AS rank,
    r.position_text AS finish, r.outcome, r.status, r.points, r.laps,
    CASE WHEN r.outcome = 'classified' THEN coalesce(points_scale[r.position], 0) ELSE 0 END AS common_points,
    q.position AS qualifying_position, q.gap_pct AS qualifying_gap_pct, q.last_phase AS qualifying_phase,
    p.relative_pace_pct, p.relative_laps, coalesce(p.is_reliable, false) AS has_reliable_pace
FROM fact_season_result r
CROSS JOIN setting
LEFT JOIN fact_season_qualifying q USING (event_id, driver_id)
LEFT JOIN dim_session d ON d.event_id = r.event_id AND d.code = 'R'
LEFT JOIN mart_relative_pace p ON p.session_id = d.session_id AND p.driver_id = r.driver_id
WHERE r.session_code = 'R';

-- Arrivée attendue d'après la grille : droite ajustée sur les pilotes classés de la saison. Partir devant laisse peu de
-- places à gagner ; sans cette correction, toute stratégie choisie par les premiers paraîtrait mauvaise.
CREATE TABLE mart_grid_expectation AS
SELECT season, count(*) AS classified, round(regr_slope(rank, grid), 4) AS slope,
    round(regr_intercept(rank, grid), 4) AS intercept, round(regr_r2(rank, grid), 3) AS r2
FROM mart_driver_event WHERE outcome = 'classified' AND grid > 0 GROUP BY season;

CREATE TABLE mart_strategy_detail AS
WITH stops AS (
    SELECT session_id, driver_id, count(*) FILTER (track_status IN ('sc', 'vsc')) AS neutralised_stops,
        list(lap_number ORDER BY lap_number) AS stop_laps
    FROM fact_pit_stop WHERE track_status <> 'red' GROUP BY ALL
),
suspended AS (
    SELECT session_id, count(*) FILTER (track_status = 'red') > 0 AS was_suspended FROM fact_pit_stop GROUP BY ALL
),
tyres AS (
    SELECT session_id, driver_id, bool_or(compound IN ('INTERMEDIATE', 'WET')) AS used_wet_tyres,
        bool_or(compound IS NULL OR compound NOT IN ('SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET')) AS has_unknown_tyre
    FROM fact_stint GROUP BY ALL
)
SELECT s.session_id, s.driver_id, s.constructor_id, s.sequence, s.stops, coalesce(x.stop_laps, []) AS stop_laps,
    coalesce(x.neutralised_stops, 0) AS neutralised_stops, t.used_wet_tyres, t.has_unknown_tyre,
    coalesce(w.was_suspended, false) AS was_suspended, e.outcome, e.grid, s.position AS rank,
    CASE WHEN e.outcome = 'classified' AND e.grid > 0 THEN round(g.intercept + g.slope * e.grid - s.position, 2) END
        AS places_vs_expected,
    e.relative_pace_pct
FROM mart_strategy s
JOIN dim_session d USING (session_id)
JOIN mart_driver_event e ON e.event_id = d.event_id AND e.driver_id = s.driver_id
LEFT JOIN mart_grid_expectation g ON g.season = d.season
LEFT JOIN stops x ON x.session_id = s.session_id AND x.driver_id = s.driver_id
LEFT JOIN suspended w ON w.session_id = s.session_id
LEFT JOIN tyres t ON t.session_id = s.session_id AND t.driver_id = s.driver_id;

-- Regroupement par nombre d'arrêts sur les courses comparables : sèches, sans suspension, relais connus.
CREATE TABLE mart_strategy_season AS
SELECT d.season, s.stops, count(*) AS drivers, count(DISTINCT s.session_id) AS events,
    round(median(s.rank), 1) AS median_finish, round(avg(s.places_vs_expected), 2) AS mean_places_vs_expected,
    round(median(s.relative_pace_pct), 3) AS relative_pace_pct,
    round(100.0 * count(*) FILTER (s.neutralised_stops > 0) / count(*), 1) AS with_neutralised_stop_pct
FROM mart_strategy_detail s JOIN dim_session d USING (session_id)
WHERE s.outcome = 'classified' AND NOT s.used_wet_tyres AND NOT s.was_suspended AND NOT s.has_unknown_tyre
GROUP BY ALL;

-- Tendances d'une saison à l'autre : barème commun et écarts en pourcentage, seules grandeurs comparables.
CREATE TABLE mart_driver_trend AS
SELECT season, driver_id, list(DISTINCT constructor_id ORDER BY constructor_id) AS constructors,
    count(*) FILTER (outcome <> 'did_not_start') AS starts, sum(common_points)::INTEGER AS common_points,
    round(sum(common_points) / nullif(count(*) FILTER (outcome <> 'did_not_start'), 0), 2) AS common_points_per_start,
    round(100.0 * count(*) FILTER (outcome = 'classified') / nullif(count(*) FILTER (outcome <> 'did_not_start'), 0), 1)
        AS classified_rate_pct,
    round(median(rank) FILTER (outcome = 'classified'), 1) AS median_finish,
    round(median(qualifying_gap_pct), 3) AS median_qualifying_gap_pct,
    round(median(relative_pace_pct) FILTER (has_reliable_pace), 3) AS median_relative_pace_pct,
    count(*) FILTER (has_reliable_pace) AS events_with_pace
FROM mart_driver_event GROUP BY ALL;

CREATE TABLE mart_constructor_trend AS
WITH car AS (
    SELECT season, event_id, constructor_id, count(*) FILTER (outcome <> 'did_not_start') AS starts,
        sum(common_points) AS common_points, count(*) FILTER (outcome = 'retired') AS retirements,
        min(qualifying_gap_pct) AS best_qualifying_gap_pct,
        min(relative_pace_pct) FILTER (has_reliable_pace) AS best_relative_pace_pct,
        CASE WHEN count(relative_pace_pct) FILTER (has_reliable_pace) = 2 THEN max(relative_pace_pct)
            - min(relative_pace_pct) END AS teammate_pace_gap_pct
    FROM mart_driver_event GROUP BY ALL
)
SELECT season, constructor_id, count(*) AS events, sum(starts)::INTEGER AS starts,
    sum(common_points)::INTEGER AS common_points,
    round(100.0 * sum(common_points) / sum(sum(common_points)) OVER (PARTITION BY season), 2) AS common_points_share_pct,
    round(100.0 * sum(retirements) / nullif(sum(starts), 0), 1) AS retirement_rate_pct,
    round(median(best_qualifying_gap_pct), 3) AS median_best_qualifying_gap_pct,
    round(median(best_relative_pace_pct), 3) AS median_best_relative_pace_pct,
    round(median(teammate_pace_gap_pct), 3) AS median_teammate_pace_gap_pct,
    count(best_relative_pace_pct) AS events_with_pace
FROM car GROUP BY season, constructor_id;

-- Caractère d'un circuit, édition par édition, d'après les séances chargées en détail.
CREATE TABLE mart_circuit_profile AS
WITH race AS (
    SELECT session_id, round(100.0 * count(*) FILTER (track_status <> 'green') / count(*), 1) AS neutralised_laps_pct
    FROM fact_lap JOIN mart_lap_agreement USING (session_id) WHERE is_confirmed GROUP BY session_id
),
stops AS (
    SELECT session_id, count(*) AS green_stops, round(median(pit_lane_ms))::INTEGER AS median_pit_lane_ms,
        round(median(stationary_ms))::INTEGER AS median_stationary_ms
    FROM fact_pit_stop WHERE track_status = 'green' GROUP BY session_id
),
strategy AS (
    SELECT session_id, round(avg(stops), 2) AS mean_stops, bool_or(used_wet_tyres) AS had_wet_tyres
    FROM mart_strategy_detail WHERE outcome = 'classified' GROUP BY session_id
),
ranked AS (
    SELECT event_id, rank() OVER (PARTITION BY event_id ORDER BY grid) AS grid_rank,
        rank() OVER (PARTITION BY event_id ORDER BY rank) AS finish_rank
    FROM mart_driver_event WHERE outcome = 'classified' AND grid > 0
),
link AS (SELECT event_id, round(corr(grid_rank, finish_rank), 3) AS grid_finish_correlation FROM ranked GROUP BY ALL),
lap AS (
    SELECT s.event_id, count(*) AS telemetry_laps, round(median(full_throttle_pct), 1) AS median_full_throttle_pct,
        round(median(braking_pct), 1) AS median_braking_pct, round(median(top_speed_kmh))::INTEGER AS median_top_speed_kmh
    FROM mart_telemetry_lap JOIN dim_session s USING (session_id)
    JOIN silver.telemetry_lap t USING (session_id, driver_id, lap_number)
    WHERE s.code = 'Q' AND NOT coalesce(t.is_requested, false) GROUP BY ALL
)
SELECT e.circuit_id, e.season, e.event_id, r.* EXCLUDE (session_id), p.* EXCLUDE (session_id),
    t.* EXCLUDE (session_id), k.grid_finish_correlation, l.* EXCLUDE (event_id)
FROM dim_event e
JOIN dim_session d ON d.event_id = e.event_id AND d.code = 'R'
JOIN race r USING (session_id)
LEFT JOIN stops p USING (session_id)
LEFT JOIN strategy t USING (session_id)
LEFT JOIN link k ON k.event_id = e.event_id
LEFT JOIN lap l ON l.event_id = e.event_id;
