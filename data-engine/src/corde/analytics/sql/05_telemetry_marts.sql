-- Profil d'un tour échantillonné. Chaque mesure vaut jusqu'à la suivante : les parts sont donc des parts de temps, et
-- non d'échantillons, dont l'espacement varie. Un trou de mesure ou une valeur retirée (accélérateur à 104 %) ne compte
-- ni au numérateur ni au dénominateur.
CREATE TABLE mart_telemetry_lap AS
WITH held AS (
    SELECT s.*, lead(at_ms) OVER lap - at_ms AS duration_ms, lead(speed_kmh) OVER lap AS next_speed_kmh,
        lag(gear) OVER lap AS previous_gear, p.max_telemetry_gap_ms AS max_gap_ms
    FROM fact_telemetry_sample s CROSS JOIN setting p
    WINDOW lap AS (PARTITION BY session_id, driver_id ORDER BY sample)
),
measured AS (SELECT * FROM held WHERE duration_ms <= max_gap_ms)
SELECT session_id, driver_id, lap_number, any_value(l.lap_time_ms) AS lap_time_ms,
    count(*) AS intervals, round(median(duration_ms))::INTEGER AS median_interval_ms,
    round(100.0 * sum(duration_ms) / any_value(l.lap_time_ms), 1) AS measured_pct,
    round(max(speed_kmh))::INTEGER AS top_speed_kmh, round(min(speed_kmh))::INTEGER AS min_speed_kmh,
    round(sum((speed_kmh + next_speed_kmh) / 2 * duration_ms) / sum(duration_ms), 1) AS mean_speed_kmh,
    round(100.0 * sum(duration_ms) FILTER (throttle_pct >= 99)
        / sum(duration_ms) FILTER (throttle_pct IS NOT NULL), 1) AS full_throttle_pct,
    round(100.0 * sum(duration_ms) FILTER (brake_pct > 0)
        / sum(duration_ms) FILTER (brake_pct IS NOT NULL), 1) AS braking_pct,
    round(100.0 * sum(duration_ms) FILTER (throttle_pct <= 1 AND brake_pct = 0)
        / sum(duration_ms) FILTER (throttle_pct IS NOT NULL AND brake_pct IS NOT NULL), 1) AS coasting_pct,
    count(*) FILTER (gear <> previous_gear) AS gear_changes, max(engine_rpm) AS max_rpm
FROM measured JOIN silver.lap l USING (session_id, driver_id, lap_number)
GROUP BY ALL;
