-- Faits. `pace_exclusion` dit pourquoi un tour de course ne compte pas dans le rythme ; NULL = tour retenu.

CREATE TABLE fact_entry AS SELECT * FROM silver.entry;
CREATE TABLE fact_race_result AS SELECT * FROM silver.race_result;
CREATE TABLE fact_qualifying_result AS SELECT * FROM silver.qualifying_result;
CREATE TABLE fact_stint AS SELECT * FROM silver.stint;
CREATE TABLE fact_pit_stop AS SELECT * EXCLUDE (reference_pit_lane_ms) FROM silver.pit_stop;
CREATE TABLE fact_weather AS SELECT * FROM silver.weather;

CREATE TABLE fact_lap AS
WITH classified AS (
    SELECT
        l.*,
        s.code AS session_code,
        CASE
            WHEN s.code <> 'R' THEN 'not_race'
            WHEN l.lap_time_ms IS NULL THEN 'incomplete'
            WHEN l.lap_number = 1 THEN 'first_lap'
            WHEN l.track_status <> 'green' THEN 'neutralised'
            WHEN l.is_in_lap THEN 'in_lap'
            WHEN l.is_out_lap THEN 'out_lap'
        END AS structural_exclusion
    FROM silver.lap l JOIN silver.session s USING (session_id)
),
reference AS (
    SELECT session_id, driver_id, median(lap_time_ms) AS median_ms
    FROM classified WHERE structural_exclusion IS NULL GROUP BY ALL
)
SELECT
    c.* EXCLUDE (structural_exclusion),
    coalesce(
        c.structural_exclusion,
        CASE WHEN c.lap_time_ms > r.median_ms * (SELECT slow_lap_ratio FROM setting) THEN 'slow_outlier' END
    ) AS pace_exclusion
FROM classified c LEFT JOIN reference r USING (session_id, driver_id);
