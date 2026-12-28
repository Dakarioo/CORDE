-- Dimensions : la version la plus récente de chaque entité, toutes saisons chargées confondues.

CREATE TABLE dim_season AS
SELECT season, count(*) AS events, min(race_start_utc) AS first_race_utc, max(race_start_utc) AS last_race_utc
FROM silver.event GROUP BY season;

CREATE TABLE dim_circuit AS
SELECT circuit_id, name, locality, country, latitude, longitude
FROM silver.circuit
QUALIFY row_number() OVER (PARTITION BY circuit_id ORDER BY season DESC) = 1;

CREATE TABLE dim_driver AS
SELECT driver_id, given_name, family_name, code, date_of_birth, nationality
FROM silver.driver
QUALIFY row_number() OVER (PARTITION BY driver_id ORDER BY season DESC) = 1;

CREATE TABLE dim_constructor AS
SELECT constructor_id, name, nationality
FROM silver.constructor
QUALIFY row_number() OVER (PARTITION BY constructor_id ORDER BY season DESC) = 1;

CREATE TABLE dim_event AS SELECT * FROM silver.event;

CREATE TABLE dim_session AS SELECT * FROM silver.session;
