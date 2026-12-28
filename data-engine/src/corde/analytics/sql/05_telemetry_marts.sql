-- Profil d'un tour échantillonné. Chaque mesure vaut jusqu'à la suivante : les parts sont donc des parts de temps, et
-- non d'échantillons, dont l'espacement varie. Un trou de mesure ou une valeur retirée (accélérateur à 104 %) ne compte
-- ni au numérateur ni au dénominateur.
CREATE TABLE mart_telemetry_lap AS
WITH held AS (
    SELECT s.*, lead(at_ms) OVER lap - at_ms AS duration_ms, lead(speed_kmh) OVER lap AS next_speed_kmh,
        lag(gear) OVER lap AS previous_gear, p.max_telemetry_gap_ms AS max_gap_ms,
        p.full_throttle_pct AS full_throttle, p.closed_throttle_pct AS closed_throttle
    FROM fact_telemetry_sample s CROSS JOIN setting p
    WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
measured AS (SELECT * FROM held WHERE duration_ms <= max_gap_ms)
SELECT session_id, driver_id, lap_number, any_value(l.lap_time_ms) AS lap_time_ms,
    count(*) AS intervals, round(median(duration_ms))::INTEGER AS median_interval_ms,
    round(100.0 * sum(duration_ms) / any_value(l.lap_time_ms), 1) AS measured_pct,
    round(max(speed_kmh))::INTEGER AS top_speed_kmh, round(min(speed_kmh))::INTEGER AS min_speed_kmh,
    round(sum((speed_kmh + next_speed_kmh) / 2 * duration_ms) / sum(duration_ms), 1) AS mean_speed_kmh,
    round(100.0 * sum(duration_ms) FILTER (throttle_pct >= full_throttle)
        / sum(duration_ms) FILTER (throttle_pct IS NOT NULL), 1) AS full_throttle_pct,
    round(100.0 * sum(duration_ms) FILTER (brake_pct > 0)
        / sum(duration_ms) FILTER (brake_pct IS NOT NULL), 1) AS braking_pct,
    round(100.0 * sum(duration_ms) FILTER (throttle_pct <= closed_throttle AND brake_pct = 0)
        / sum(duration_ms) FILTER (throttle_pct IS NOT NULL AND brake_pct IS NOT NULL), 1) AS coasting_pct,
    count(*) FILTER (gear <> previous_gear) AS gear_changes, max(engine_rpm) AS max_rpm
FROM measured JOIN silver.lap l USING (session_id, driver_id, lap_number)
GROUP BY ALL;

-- Phases de freinage. OpenF1 donne le frein par tout ou rien, à environ 4 Hz : le vrai début de l'appui se trouve entre
-- `earliest_position` (dernière mesure sans frein) et `start_position` (première mesure avec frein).
CREATE TABLE mart_braking_zone AS
WITH sample AS (
    SELECT s.*, lag(at_ms) OVER lap AS previous_ms, lag(position) OVER lap AS previous_position,
        lag(speed_kmh) OVER lap AS previous_speed_kmh, lead(at_ms) OVER lap AS next_ms,
        lead(speed_kmh) OVER lap AS next_speed_kmh
    FROM fact_telemetry_sample s WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
braking AS (
    SELECT *, lag(next_ms) OVER (PARTITION BY session_id, driver_id, lap_number ORDER BY sample) AS released_ms
    FROM sample WHERE brake_pct > 0
),
numbered AS (
    SELECT b.*, max_telemetry_gap_ms,
        count(*) FILTER (released_ms IS NULL OR at_ms - released_ms > brake_merge_ms) OVER (
            PARTITION BY session_id, driver_id, lap_number ORDER BY sample ROWS UNBOUNDED PRECEDING
        ) AS zone
    FROM braking b CROSS JOIN setting
)
SELECT session_id, driver_id, lap_number, zone,
    round(min(at_ms))::INTEGER AS start_ms,
    round(max(coalesce(next_ms, at_ms)) - min(at_ms))::INTEGER AS duration_ms,
    round(min(at_ms) - arg_min(previous_ms, sample))::INTEGER AS onset_uncertainty_ms,
    round(min(position), 5) AS start_position, round(arg_min(previous_position, sample), 5) AS earliest_position,
    round(arg_min(estimated_distance_m, sample))::INTEGER AS start_distance_m,
    round(greatest(arg_min(speed_kmh, sample), coalesce(arg_min(previous_speed_kmh, sample), 0)))::INTEGER
        AS entry_speed_kmh,
    round(least(min(speed_kmh), min(next_speed_kmh)))::INTEGER AS min_speed_kmh,
    -- Un trou de mesure touche la phase : son début, sa fin ou sa durée peuvent être faux.
    coalesce(max(next_ms - at_ms) > any_value(max_telemetry_gap_ms), false)
        OR coalesce(min(at_ms) - arg_min(previous_ms, sample) > any_value(max_telemetry_gap_ms), false) AS touches_gap
FROM numbered GROUP BY ALL;

-- Profil de conduite descriptif. Chaque part est une part du temps mesuré, comme dans `mart_telemetry_lap`.
CREATE TABLE mart_driving_profile AS
WITH held AS (
    SELECT s.*, lead(at_ms) OVER lap - at_ms AS duration_ms,
        throttle_pct >= p.full_throttle_pct AS is_full, throttle_pct > p.closed_throttle_pct AS is_open,
        brake_pct > 0 AS is_braking, p.max_telemetry_gap_ms AS max_gap_ms
    FROM fact_telemetry_sample s CROSS JOIN setting p
    WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
measured AS (
    SELECT *, lag(is_full) OVER lap AS was_full, lag(is_braking) OVER lap AS was_braking FROM held
    WHERE duration_ms <= max_gap_ms
    WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
profile AS (
    SELECT session_id, driver_id, lap_number,
        sum(throttle_pct * duration_ms) / sum(duration_ms) FILTER (throttle_pct IS NOT NULL) AS mean_throttle,
        sum(throttle_pct ^ 2 * duration_ms) / sum(duration_ms) FILTER (throttle_pct IS NOT NULL) AS mean_square,
        100.0 * sum(duration_ms) FILTER (is_open AND NOT is_full) / sum(duration_ms) FILTER (throttle_pct IS NOT NULL)
            AS partial_throttle_pct,
        100.0 * coalesce(sum(duration_ms) FILTER (is_open AND is_braking), 0)
            / sum(duration_ms) FILTER (throttle_pct IS NOT NULL AND brake_pct IS NOT NULL) AS overlap_pct,
        count(*) FILTER (was_full AND NOT is_full) AS full_throttle_releases,
        quantile_cont(speed_kmh, [0.1, 0.5, 0.9]) AS speeds
    FROM measured GROUP BY ALL
),
zones AS (
    SELECT session_id, driver_id, lap_number, count(*) AS braking_phases, median(duration_ms) AS median_braking_ms,
        max(entry_speed_kmh - min_speed_kmh) AS largest_speed_drop_kmh
    FROM mart_braking_zone GROUP BY ALL
)
SELECT session_id, driver_id, lap_number,
    round(mean_throttle, 1) AS mean_throttle_pct,
    round(sqrt(greatest(mean_square - mean_throttle ^ 2, 0)), 1) AS throttle_stddev_pct,
    round(partial_throttle_pct, 1) AS partial_throttle_pct, round(overlap_pct, 1) AS throttle_brake_overlap_pct,
    full_throttle_releases, coalesce(braking_phases, 0) AS braking_phases,
    round(median_braking_ms)::INTEGER AS median_braking_ms, largest_speed_drop_kmh,
    round(speeds[1])::INTEGER AS speed_p10_kmh, round(speeds[2])::INTEGER AS speed_p50_kmh,
    round(speeds[3])::INTEGER AS speed_p90_kmh
FROM profile LEFT JOIN zones USING (session_id, driver_id, lap_number);

-- Part du temps passée sur chaque rapport et dans chaque tranche de vitesse. `bucket` : rapport, ou borne basse en km/h.
CREATE TABLE mart_lap_distribution AS
WITH held AS (
    SELECT s.*, lead(at_ms) OVER lap - at_ms AS duration_ms, p.max_telemetry_gap_ms AS max_gap_ms, p.speed_bands_kmh
    FROM fact_telemetry_sample s CROSS JOIN setting p
    WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
banded AS (
    SELECT * EXCLUDE (speed_bands_kmh),
        coalesce(list_max(list_filter(speed_bands_kmh, lambda bound: bound <= speed_kmh)), 0) AS band FROM held
),
bucketed AS (
    SELECT session_id, driver_id, lap_number, 'gear' AS dimension, gear AS bucket, duration_ms FROM banded
    WHERE duration_ms <= max_gap_ms AND gear IS NOT NULL
    UNION ALL
    SELECT session_id, driver_id, lap_number, 'speed_band', band, duration_ms FROM banded
    WHERE duration_ms <= max_gap_ms
),
total AS (
    SELECT session_id, driver_id, lap_number, dimension, bucket, sum(duration_ms) AS held_ms FROM bucketed GROUP BY ALL
)
SELECT session_id, driver_id, lap_number, dimension, bucket,
    round(100.0 * held_ms / sum(held_ms) OVER (PARTITION BY session_id, driver_id, lap_number, dimension), 1)
        AS share_pct
FROM total;

-- Longueur estimée de chaque secteur chronométré, face à la médiane des tours du même Grand Prix : le circuit et les
-- lignes sont les mêmes pour tous. Un secteur trop court ou trop long trahit une distance fausse, par exemple quand
-- vitesse et coordonnées se figent ensemble. Sous `clock_min_laps` tours, aucune médiane ne fait référence.
CREATE TABLE mart_telemetry_sector AS
WITH line AS (
    SELECT session_id, driver_id, lap_number, unnest([0, 1, 2, 3]) AS sector,
        unnest([0, sector1_ms, sector1_ms + sector2_ms, l.lap_time_ms])::DOUBLE AS line_ms
    FROM mart_telemetry_lap JOIN silver.lap l USING (session_id, driver_id, lap_number)
    WHERE sector1_ms > 0 AND sector2_ms > 0
),
step AS (
    SELECT session_id, driver_id, lap_number, at_ms, estimated_distance_m AS metres,
        lead(at_ms) OVER lap - at_ms AS step_ms, lead(estimated_distance_m) OVER lap - estimated_distance_m AS step_m
    FROM fact_telemetry_sample WINDOW lap AS (PARTITION BY session_id, driver_id, lap_number ORDER BY sample)
),
passage AS (
    SELECT n.*, metres + coalesce((line_ms - at_ms) * step_m / nullif(step_ms, 0), 0) AS metres
    FROM line n ASOF JOIN step s ON n.session_id = s.session_id AND n.driver_id = s.driver_id
        AND n.lap_number = s.lap_number AND n.line_ms >= s.at_ms
),
sector AS (
    SELECT *, metres - lag(metres) OVER (PARTITION BY session_id, driver_id, lap_number ORDER BY sector) AS length_m
    FROM passage
),
compared AS (
    SELECT s.*, CASE WHEN count(*) OVER same_sector >= clock_min_laps THEN median(length_m) OVER same_sector END
        AS median_m, max_sector_length_gap_pct AS allowed_pct
    FROM sector s JOIN dim_session USING (session_id) CROSS JOIN setting
    WHERE length_m IS NOT NULL WINDOW same_sector AS (PARTITION BY event_id, sector)
)
SELECT session_id, driver_id, lap_number, sector, round(length_m, 1) AS estimated_length_m,
    round(100 * (length_m / median_m - 1), 2) AS length_gap_pct,
    abs(100 * (length_m / median_m - 1)) <= allowed_pct AS is_consistent
FROM compared;
