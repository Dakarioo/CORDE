-- Indicateurs. Définitions, périmètres et limites : reports/05_ANALYTICS_CATALOG.md.

-- Qualifications : temps officiel de chaque phase et temps recalculé à partir des tours valides.
CREATE TABLE mart_qualifying AS
WITH official AS (
    UNPIVOT (SELECT session_id, driver_id, constructor_id, position, q1_ms, q2_ms, q3_ms FROM fact_qualifying_result)
    ON q1_ms, q2_ms, q3_ms INTO NAME phase_name VALUE official_ms
),
recomputed AS (
    SELECT session_id, driver_id, qualifying_phase AS phase,
        min(lap_time_ms) FILTER (NOT is_deleted) AS recomputed_ms,
        min(lap_time_ms) AS fastest_including_deleted_ms,
        count(*) FILTER (is_deleted) AS deleted_laps
    FROM fact_lap WHERE session_code = 'Q' AND NOT is_out_lap GROUP BY ALL
)
SELECT
    o.session_id, o.driver_id, o.constructor_id, o.position,
    substr(o.phase_name, 2, 1)::INTEGER AS phase,
    o.official_ms, r.recomputed_ms, r.fastest_including_deleted_ms, coalesce(r.deleted_laps, 0) AS deleted_laps,
    o.official_ms - min(o.official_ms) OVER best AS gap_to_phase_best_ms,
    round(100.0 * (o.official_ms / min(o.official_ms) OVER best - 1), 3) AS gap_to_phase_best_pct
FROM official o
LEFT JOIN recomputed r
    ON r.session_id = o.session_id AND r.driver_id = o.driver_id AND r.phase = substr(o.phase_name, 2, 1)::INTEGER
WINDOW best AS (PARTITION BY o.session_id, o.phase_name);

-- Relais de course : tendance linéaire du temps au tour, carburant et piste compris.
CREATE TABLE mart_stint AS
SELECT
    s.session_id, s.driver_id, s.stint_number, s.compound, s.first_lap, s.last_lap,
    s.last_lap - s.first_lap + 1 AS laps, s.tyre_age_at_start_laps,
    count(l.lap_number) AS pace_laps,
    round(median(l.lap_time_ms))::INTEGER AS median_ms,
    CASE WHEN count(l.lap_number) >= any_value(p.min_laps_for_pace)
        THEN round(regr_slope(l.lap_time_ms, l.lap_number), 1) END AS trend_ms_per_lap,
    CASE WHEN count(l.lap_number) >= any_value(p.min_laps_for_pace)
        THEN round(regr_r2(l.lap_time_ms, l.lap_number), 3) END AS trend_r2,
    -- Somme des carrés des écarts à la tendance, reprise dans la régularité du pilote.
    CASE WHEN count(l.lap_number) >= 3
        THEN regr_syy(l.lap_time_ms, l.lap_number)
            - regr_sxy(l.lap_time_ms, l.lap_number) ^ 2 / regr_sxx(l.lap_time_ms, l.lap_number) END AS residual_ss
FROM fact_stint s
JOIN dim_session d ON d.session_id = s.session_id AND d.code = 'R'
CROSS JOIN setting p
LEFT JOIN fact_lap l
    ON l.session_id = s.session_id AND l.driver_id = s.driver_id AND l.stint_number = s.stint_number
    AND l.pace_exclusion IS NULL
GROUP BY ALL;

-- Rythme de course par pilote.
CREATE TABLE mart_race_pace AS
WITH valid AS (
    -- Comme la FIA : ni le départ arrêté, ni un tour raccourci ou rallongé par la voie des stands.
    SELECT session_id, driver_id, min(lap_time_ms) AS best_ms
    FROM fact_lap WHERE session_code = 'R' AND NOT is_deleted AND lap_number > 1 AND NOT is_in_lap AND NOT is_out_lap
    GROUP BY ALL
),
pace AS (
    SELECT session_id, driver_id,
        count(*) AS pace_laps, count(*) FILTER (is_deleted) AS deleted_pace_laps,
        avg(lap_time_ms) AS mean_ms, median(lap_time_ms) AS median_ms,
        stddev_samp(lap_time_ms) AS stddev_ms,
        quantile_cont(lap_time_ms, 0.75) - quantile_cont(lap_time_ms, 0.25) AS iqr_ms
    FROM fact_lap WHERE pace_exclusion IS NULL GROUP BY ALL
),
regularity AS (
    SELECT session_id, driver_id, sqrt(sum(residual_ss) / (sum(pace_laps) - 2 * count(*))) AS detrended_stddev_ms
    FROM mart_stint WHERE residual_ss IS NOT NULL
    GROUP BY ALL HAVING sum(pace_laps) > 2 * count(*)
)
SELECT
    r.session_id, r.driver_id, r.constructor_id, r.laps, coalesce(p.pace_laps, 0) AS pace_laps,
    coalesce(p.deleted_pace_laps, 0) AS deleted_pace_laps,
    coalesce(p.pace_laps, 0) >= s.min_laps_for_pace AS is_reliable,
    v.best_ms,
    v.best_ms - min(v.best_ms) OVER (PARTITION BY r.session_id) AS gap_to_best_ms,
    round(p.mean_ms)::INTEGER AS mean_ms,
    round(p.median_ms)::INTEGER AS median_ms,
    round(p.stddev_ms)::INTEGER AS stddev_ms,
    round(p.iqr_ms)::INTEGER AS iqr_ms,
    round(g.detrended_stddev_ms)::INTEGER AS detrended_stddev_ms
FROM fact_race_result r
CROSS JOIN setting s
LEFT JOIN valid v USING (session_id, driver_id)
LEFT JOIN pace p USING (session_id, driver_id)
LEFT JOIN regularity g USING (session_id, driver_id);

-- Coéquipiers : écart de B par rapport à A (positif = B plus lent), A étant le premier par ordre d'identifiant.
CREATE TABLE mart_teammates AS
WITH pair AS (
    SELECT session_id, constructor_id, min(driver_id) AS driver_a, max(driver_id) AS driver_b
    FROM fact_entry GROUP BY ALL HAVING count(*) = 2
),
qualifying AS (
    SELECT p.*, 'qualifying_last_common_phase' AS basis, a.phase, NULL::BIGINT AS laps_a, NULL::BIGINT AS laps_b,
        a.official_ms AS value_a_ms, b.official_ms AS value_b_ms
    FROM pair p
    JOIN mart_qualifying a ON a.session_id = p.session_id AND a.driver_id = p.driver_a
    JOIN mart_qualifying b ON b.session_id = p.session_id AND b.driver_id = p.driver_b AND b.phase = a.phase
    QUALIFY row_number() OVER (PARTITION BY p.session_id, p.constructor_id ORDER BY a.phase DESC) = 1
),
race AS (
    SELECT p.*, 'race_median_pace' AS basis, NULL::INTEGER AS phase, a.pace_laps AS laps_a, b.pace_laps AS laps_b,
        a.median_ms AS value_a_ms, b.median_ms AS value_b_ms
    FROM pair p
    JOIN mart_race_pace a ON a.session_id = p.session_id AND a.driver_id = p.driver_a AND a.is_reliable
    JOIN mart_race_pace b ON b.session_id = p.session_id AND b.driver_id = p.driver_b AND b.is_reliable
)
SELECT *, value_b_ms - value_a_ms AS delta_ms, round(100.0 * (value_b_ms / value_a_ms - 1), 3) AS delta_pct
FROM (FROM qualifying UNION ALL BY NAME FROM race);

-- Du samedi au dimanche. La pénalité est déduite : temps officiel moins somme des tours chronométrés.
CREATE TABLE mart_weekend AS
WITH timed AS (
    SELECT session_id, driver_id, count(*) AS laps, sum(lap_time_ms) AS laps_ms FROM silver.lap_reference GROUP BY ALL
)
SELECT
    s.event_id, r.driver_id, r.constructor_id,
    q.position AS qualifying_position, r.grid, r.position_text AS finish, r.status, r.points,
    CASE WHEN regexp_full_match(r.position_text, '\d+') THEN r.grid - r.position END AS positions_gained,
    CASE WHEN t.laps = r.laps THEN (r.total_time_ms - t.laps_ms)::INTEGER END AS implied_time_penalty_ms
FROM fact_race_result r
JOIN dim_session s USING (session_id)
LEFT JOIN dim_session qs ON qs.event_id = s.event_id AND qs.code = 'Q'
LEFT JOIN fact_qualifying_result q ON q.session_id = qs.session_id AND q.driver_id = r.driver_id
LEFT JOIN timed t ON t.session_id = r.session_id AND t.driver_id = r.driver_id;

-- Secteurs : meilleurs temps valides de chaque pilote et tour théorique qui les réunirait. Les temps d'un tour dont les
-- secteurs ne font pas le total ne comptent pas : rien ne dit laquelle des valeurs est fausse.
CREATE TABLE mart_sector AS
WITH valid AS (
    SELECT l.*, coalesce(
        abs(sector1_ms + sector2_ms + sector3_ms - lap_time_ms) <= p.sector_sum_tolerance_ms, true
    ) AS is_consistent
    FROM fact_lap l CROSS JOIN setting p WHERE NOT is_deleted
),
best AS (
    SELECT session_id, driver_id,
        min(sector1_ms) FILTER (is_consistent) AS sector1_ms,
        min(sector2_ms) FILTER (is_consistent) AS sector2_ms,
        min(sector3_ms) FILTER (is_consistent) AS sector3_ms,
        max(speed_trap_kmh) AS speed_trap_kmh,
        min(lap_time_ms) FILTER (is_consistent) AS best_lap_ms
    FROM valid GROUP BY ALL
)
SELECT *,
    sector1_ms - min(sector1_ms) OVER session AS sector1_gap_ms,
    sector2_ms - min(sector2_ms) OVER session AS sector2_gap_ms,
    sector3_ms - min(sector3_ms) OVER session AS sector3_gap_ms,
    sector1_ms + sector2_ms + sector3_ms AS theoretical_best_ms,
    best_lap_ms - (sector1_ms + sector2_ms + sector3_ms) AS unrealised_ms
FROM best
WINDOW session AS (PARTITION BY session_id);

-- Stratégie de course : enchaînement des gommes, relais et arrêts d'un pilote. Attendre la reprise dans la voie des
-- stands, sous drapeau rouge, n'est pas un arrêt.
CREATE TABLE mart_strategy AS
WITH stints AS (
    SELECT session_id, driver_id, count(*) AS stints,
        string_agg(coalesce(compound, 'UNKNOWN'), '-' ORDER BY stint_number) AS sequence,
        list(last_lap - first_lap + 1 ORDER BY stint_number) AS stint_laps
    FROM fact_stint GROUP BY ALL
),
stops AS (
    SELECT session_id, driver_id, count(*) AS stops, min(lap_number) AS first_stop_lap,
        sum(pit_lane_ms)::INTEGER AS pit_lane_total_ms, min(stationary_ms) AS fastest_stationary_ms
    FROM fact_pit_stop WHERE track_status <> 'red' GROUP BY ALL
)
SELECT r.session_id, r.driver_id, r.constructor_id, s.sequence, s.stints, s.stint_laps,
    coalesce(p.stops, 0) AS stops, p.first_stop_lap, p.pit_lane_total_ms, p.fastest_stationary_ms,
    r.position_text AS finish, r.position,
    CASE WHEN regexp_full_match(r.position_text, '\d+') AND r.grid > 0 THEN r.grid - r.position END AS positions_gained
FROM fact_race_result r
JOIN stints s USING (session_id, driver_id)
LEFT JOIN stops p USING (session_id, driver_id);

-- Pilotes classés réunis par enchaînement de gommes. Une association, pas un effet : les voitures diffèrent.
CREATE TABLE mart_strategy_group AS
SELECT session_id, sequence, count(*) AS drivers, min(position) AS best_finish, median(position) AS median_finish,
    round(avg(positions_gained), 2) AS mean_positions_gained,
    round(avg(pit_lane_total_ms))::INTEGER AS mean_pit_lane_ms
FROM mart_strategy WHERE regexp_full_match(finish, '\d+') GROUP BY ALL;
