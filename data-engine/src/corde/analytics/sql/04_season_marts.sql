-- Indicateurs de saison et historiques. Ils portent sur toutes les courses des saisons chargées, y compris celles
-- dont le détail (tours, pneus, télémétrie) n'est pas collecté.

-- `outcome` traduit le code officiel. Un pilote qui n'a pas pris le départ ne compte pas dans les départs.
CREATE TABLE fact_season_result AS
SELECT *,
    CASE
        WHEN regexp_full_match(position_text, '\d+') THEN 'classified'
        WHEN position_text IN ('D', 'E') THEN 'disqualified'
        WHEN position_text IN ('W', 'F') THEN 'did_not_start'
        ELSE 'retired'
    END AS outcome
FROM silver.season_result;

-- Écart en pourcentage au meilleur temps de la dernière phase disputée par le pilote.
CREATE TABLE fact_season_qualifying AS
WITH gaps AS (
    SELECT *,
        100.0 * (q1_ms / min(q1_ms) OVER event - 1) AS q1_gap,
        100.0 * (q2_ms / min(q2_ms) OVER event - 1) AS q2_gap,
        100.0 * (q3_ms / min(q3_ms) OVER event - 1) AS q3_gap
    FROM silver.season_qualifying WINDOW event AS (PARTITION BY event_id)
)
SELECT * EXCLUDE (q1_gap, q2_gap, q3_gap),
    CASE WHEN q3_ms IS NOT NULL THEN 3 WHEN q2_ms IS NOT NULL THEN 2 WHEN q1_ms IS NOT NULL THEN 1 END AS last_phase,
    round(coalesce(q3_gap, q2_gap, q1_gap), 3) AS gap_pct
FROM gaps;

CREATE TABLE mart_driver_season AS
WITH race AS (
    SELECT season, driver_id,
        list(DISTINCT constructor_id ORDER BY constructor_id) AS constructors,
        count(*) FILTER (outcome <> 'did_not_start') AS starts,
        count(*) FILTER (outcome = 'classified' AND position = 1) AS wins,
        count(*) FILTER (outcome = 'classified' AND position <= 3) AS podiums,
        count(*) FILTER (points > 0) AS points_finishes,
        count(*) FILTER (outcome = 'retired') AS retirements,
        count(*) FILTER (outcome = 'disqualified') AS disqualifications,
        count(*) FILTER (outcome = 'did_not_start') AS did_not_start,
        min(position) FILTER (outcome = 'classified') AS best_finish,
        round(avg(position) FILTER (outcome = 'classified'), 2) AS mean_finish,
        round(avg(grid - position) FILTER (outcome = 'classified' AND grid > 0), 2) AS mean_positions_gained,
        sum(points) AS race_points
    FROM fact_season_result WHERE session_code = 'R' GROUP BY ALL
),
sprint AS (
    SELECT season, driver_id, sum(points) AS sprint_points,
        count(*) FILTER (outcome = 'classified' AND position = 1) AS sprint_wins
    FROM fact_season_result WHERE session_code = 'S' GROUP BY ALL
),
qualifying AS (
    SELECT season, driver_id, count(*) AS qualifyings, count(*) FILTER (position = 1) AS first_places,
        count(*) FILTER (last_phase = 3) AS q3_appearances, round(avg(position), 2) AS mean_qualifying_position,
        round(median(gap_pct), 3) AS median_qualifying_gap_pct
    FROM fact_season_qualifying GROUP BY ALL
)
SELECT r.*, coalesce(s.sprint_points, 0) AS sprint_points, coalesce(s.sprint_wins, 0) AS sprint_wins,
    coalesce(q.qualifyings, 0) AS qualifyings, coalesce(q.first_places, 0) AS qualifying_first_places,
    coalesce(q.q3_appearances, 0) AS q3_appearances, q.mean_qualifying_position, q.median_qualifying_gap_pct,
    t.position AS championship_position, t.points AS championship_points
FROM race r
LEFT JOIN sprint s USING (season, driver_id)
LEFT JOIN qualifying q USING (season, driver_id)
LEFT JOIN silver.driver_standing t USING (season, driver_id);

CREATE TABLE mart_driver_career AS
SELECT driver_id, min(season) AS first_season, max(season) AS last_season, count(*) AS seasons,
    sum(starts)::INTEGER AS starts, sum(wins)::INTEGER AS wins, sum(podiums)::INTEGER AS podiums,
    sum(qualifying_first_places)::INTEGER AS qualifying_first_places, sum(sprint_wins)::INTEGER AS sprint_wins,
    sum(retirements)::INTEGER AS retirements, sum(race_points + sprint_points) AS points,
    min(best_finish) AS best_finish, min(championship_position) AS best_championship_position
FROM mart_driver_season GROUP BY driver_id;

-- Duels de coéquipiers : paires ayant partagé une écurie lors d'une même course. A précède B par identifiant.
CREATE TABLE mart_teammate_season AS
WITH race AS (
    SELECT a.season, a.constructor_id, a.driver_id AS driver_a, b.driver_id AS driver_b, a.event_id,
        a.outcome = 'classified' AND b.outcome = 'classified' AS both_classified,
        a.position < b.position AS a_ahead, a.points AS points_a, b.points AS points_b
    FROM fact_season_result a
    JOIN fact_season_result b ON b.event_id = a.event_id AND b.session_code = a.session_code
        AND b.constructor_id = a.constructor_id AND b.driver_id > a.driver_id
    WHERE a.session_code = 'R'
),
qualifying AS (
    SELECT a.season, a.constructor_id, a.driver_id AS driver_a, b.driver_id AS driver_b,
        count(*) AS qualifyings, count(*) FILTER (a.position < b.position) AS qualifying_a_ahead,
        -- Dernière phase où les deux ont un temps : seule comparaison à piste équivalente.
        round(median(CASE
            WHEN a.q3_ms IS NOT NULL AND b.q3_ms IS NOT NULL THEN 100.0 * (b.q3_ms / a.q3_ms - 1)
            WHEN a.q2_ms IS NOT NULL AND b.q2_ms IS NOT NULL THEN 100.0 * (b.q2_ms / a.q2_ms - 1)
            WHEN a.q1_ms IS NOT NULL AND b.q1_ms IS NOT NULL THEN 100.0 * (b.q1_ms / a.q1_ms - 1)
        END), 3) AS median_qualifying_delta_pct
    FROM fact_season_qualifying a
    JOIN fact_season_qualifying b ON b.event_id = a.event_id AND b.constructor_id = a.constructor_id
        AND b.driver_id > a.driver_id
    GROUP BY ALL
),
races AS (
    SELECT season, constructor_id, driver_a, driver_b, count(*) AS races,
        count(*) FILTER (both_classified) AS both_classified,
        count(*) FILTER (both_classified AND a_ahead) AS race_a_ahead,
        sum(points_a) AS points_a, sum(points_b) AS points_b
    FROM race GROUP BY ALL
)
SELECT r.*, coalesce(q.qualifyings, 0) AS qualifyings, coalesce(q.qualifying_a_ahead, 0) AS qualifying_a_ahead,
    q.median_qualifying_delta_pct
FROM races r LEFT JOIN qualifying q USING (season, constructor_id, driver_a, driver_b);

-- Écuries : part des points distribués (le barème change selon les époques) et fiabilité par voiture engagée.
CREATE TABLE mart_constructor_season AS
WITH race AS (
    SELECT season, constructor_id,
        count(*) FILTER (outcome <> 'did_not_start') AS starts,
        count(*) FILTER (outcome = 'classified' AND position <= 3) AS podiums,
        count(*) FILTER (outcome = 'retired') AS retirements,
        count(*) FILTER (outcome = 'disqualified') AS disqualifications,
        min(position) FILTER (outcome = 'classified') AS best_finish
    FROM fact_season_result WHERE session_code = 'R' GROUP BY ALL
),
qualifying AS (
    SELECT season, constructor_id, count(*) FILTER (position = 1) AS qualifying_first_places,
        round(median(gap_pct), 3) AS median_qualifying_gap_pct
    FROM fact_season_qualifying GROUP BY ALL
)
SELECT t.season, t.constructor_id, t.position, t.points, t.wins,
    round(100.0 * t.points / nullif(sum(t.points) OVER (PARTITION BY t.season), 0), 2) AS points_share_pct,
    coalesce(r.starts, 0) AS starts, coalesce(r.podiums, 0) AS podiums,
    coalesce(q.qualifying_first_places, 0) AS qualifying_first_places,
    coalesce(r.retirements, 0) AS retirements, coalesce(r.disqualifications, 0) AS disqualifications,
    round(100.0 * r.retirements / nullif(r.starts, 0), 2) AS retirement_rate_pct,
    r.best_finish, q.median_qualifying_gap_pct,
    -- Vide si l'écurie était absente la saison précédente, ou si cette saison n'est pas chargée.
    p.position - t.position AS places_gained_on_previous_season
FROM silver.constructor_standing t
LEFT JOIN race r USING (season, constructor_id)
LEFT JOIN qualifying q USING (season, constructor_id)
LEFT JOIN silver.constructor_standing p ON p.season = t.season - 1 AND p.constructor_id = t.constructor_id;

-- Circuits : une ligne par édition, avec le vainqueur, le plus rapide en qualifications et le meilleur tour en course.
CREATE TABLE mart_circuit_event AS
WITH race AS (
    SELECT event_id, arg_min(driver_id, position) AS winner_id, arg_min(constructor_id, position) AS winner_constructor_id,
        min(total_time_ms) FILTER (position = 1) AS winner_time_ms, max(laps) AS laps,
        arg_min(driver_id, fastest_lap_ms) AS fastest_lap_driver_id, min(fastest_lap_ms) AS fastest_lap_ms,
        count(*) FILTER (outcome <> 'did_not_start') AS starts, count(*) FILTER (outcome = 'retired') AS retirements
    FROM fact_season_result WHERE session_code = 'R' GROUP BY event_id
),
qualifying AS (
    SELECT event_id, arg_min(driver_id, position) AS qualifying_first_id,
        min(least(q1_ms, q2_ms, q3_ms)) AS best_qualifying_ms,
        arg_min(driver_id, least(q1_ms, q2_ms, q3_ms)) AS best_qualifying_driver_id
    FROM fact_season_qualifying GROUP BY event_id
)
SELECT e.circuit_id, e.season, e.event_id, e.name, r.* EXCLUDE (event_id), q.* EXCLUDE (event_id),
    r.winner_id = q.qualifying_first_id AS won_from_first_qualifying_place,
    -- 0 = édition la plus rapide parmi les saisons chargées. Météo et tracé peuvent différer.
    round(100.0 * (q.best_qualifying_ms / min(q.best_qualifying_ms) OVER circuit - 1), 3) AS qualifying_gap_to_record_pct,
    round(100.0 * (r.fastest_lap_ms / min(r.fastest_lap_ms) OVER circuit - 1), 3) AS race_lap_gap_to_record_pct
FROM dim_event e
JOIN race r USING (event_id)
LEFT JOIN qualifying q USING (event_id)
WINDOW circuit AS (PARTITION BY e.circuit_id);

-- Pilote sur un circuit : écarts en pourcentage, seuls comparables d'une année à l'autre.
CREATE TABLE mart_circuit AS
SELECT e.circuit_id, r.driver_id, count(*) FILTER (r.outcome <> 'did_not_start') AS events,
    min(e.season) AS first_season, max(e.season) AS last_season,
    count(*) FILTER (r.outcome = 'classified' AND r.position = 1) AS wins,
    min(r.position) FILTER (r.outcome = 'classified') AS best_finish,
    round(avg(q.gap_pct), 3) AS mean_qualifying_gap_pct,
    round(avg(r.grid - r.position) FILTER (r.outcome = 'classified' AND r.grid > 0), 2) AS mean_positions_gained,
    sum(r.points) AS points
FROM fact_season_result r
JOIN dim_event e USING (event_id)
LEFT JOIN fact_season_qualifying q USING (event_id, driver_id)
WHERE r.session_code = 'R'
GROUP BY ALL;

CREATE TABLE mart_constructor_circuit AS
SELECT e.circuit_id, r.constructor_id, count(DISTINCT e.event_id) AS events,
    count(*) FILTER (r.outcome = 'classified' AND r.position = 1) AS wins,
    count(*) FILTER (r.outcome = 'classified' AND r.position <= 3) AS podiums,
    count(*) FILTER (r.outcome = 'retired') AS retirements,
    min(r.position) FILTER (r.outcome = 'classified') AS best_finish,
    sum(r.points) AS points
FROM fact_season_result r JOIN dim_event e USING (event_id)
WHERE r.session_code = 'R'
GROUP BY ALL;
