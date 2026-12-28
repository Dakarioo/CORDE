"""Contrôles de qualité d'un Grand Prix ou d'une saison.

Les contrôles structurels (clés, vides, plages, références) découlent du modèle Silver. Les contrôles métier
s'écrivent en SQL et renvoient toujours une ligne : éléments testés, éléments en défaut, exemple.
Une erreur bloque la publication ; un avertissement l'accompagne.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import duckdb

from corde.models.silver import TABLES, Table

CLASSIFIED = r"regexp_full_match(position_text, '\d+')"
FILTERED = ("stint", "lap_reference", "telemetry_car", "telemetry_position", "weather")  # tables où l'on écarte


@dataclass(frozen=True)
class Check:
    id: str
    category: str
    severity: str  # "error", "warn" ou "info"
    description: str
    sql: str
    # Part d'éléments en défaut tolérée avant qu'une erreur ne bloque ; en dessous, c'est un avertissement.
    tolerance: float = 0.0


@dataclass(frozen=True)
class CheckResult:
    id: str
    category: str
    status: str  # "pass", "info", "warn", "fail" ou "not_tested"
    tested: int
    failed: int
    description: str
    sample: str | None


@dataclass(frozen=True)
class QualityReport:
    subject: str  # `evt_…` ou `season_…`
    results: list[CheckResult]
    completeness_pct: float | None = None  # part des valeurs attendues réellement reçues

    @property
    def blocking(self) -> list[CheckResult]:
        return [result for result in self.results if result.status == "fail"]

    def status_of(self, check_id: str) -> str:
        return next(result.status for result in self.results if result.id == check_id)

    def counts(self) -> dict[str, int]:
        counts = dict.fromkeys(("pass", "info", "warn", "fail", "not_tested"), 0)
        for result in self.results:
            counts[result.status] += 1
        return counts

    def as_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "completeness_pct": self.completeness_pct,
            "counts": self.counts(),
            "results": [asdict(result) for result in self.results],
        }


def run_checks(gold: duckdb.DuckDBPyConnection, event_id: str, thresholds: dict[str, Any]) -> QualityReport:
    _scope(gold, int(event_id.removeprefix("evt_")[:4]), event_id)
    checks = [*structural_checks("event"), *business_checks(thresholds)]
    return QualityReport(event_id, _run(gold, checks), _completeness(gold))


def run_season_checks(gold: duckdb.DuckDBPyConnection, season: int) -> QualityReport:
    _scope(gold, season)
    return QualityReport(f"season_{season}", _run(gold, [*structural_checks("season"), *season_checks()]))


def _run(gold: duckdb.DuckDBPyConnection, checks: list[Check]) -> list[CheckResult]:
    results = []
    for check in checks:
        tested, failed, sample = gold.execute(check.sql).fetchone()
        results.append(_judge(check, int(tested or 0), int(failed or 0), sample))
    return results


def _completeness(gold: duckdb.DuckDBPyConnection) -> float | None:
    """Une valeur sans objet (tour non terminé, Q2 d'un éliminé en Q1) n'était pas attendue : elle ne compte pas."""
    expected = missing = 0
    for table in TABLES.values():
        names = [name for name, column in table.columns.items() if column.explain_nulls]
        if table.scope == "season" or not names:
            continue
        empty = " UNION ALL ".join(
            f"SELECT '{name}' AS c, {_key(table)} AS k FROM t_{table.name} WHERE \"{name}\" IS NULL" for name in names
        )
        rows, void, absent = gold.execute(
            f"""WITH e AS ({empty}), m AS (SELECT * FROM t_missing_value WHERE table_name = '{table.name}'),
                r AS (SELECT c, k, (SELECT any_value(reason) FROM m WHERE column_name = c AND record_key IN (k, '*')) AS why
                    FROM e)
                SELECT (SELECT count(*) FROM t_{table.name}), count(*) FILTER (why = 'not_applicable'),
                    count(*) FILTER (why IS DISTINCT FROM 'not_applicable') FROM r"""
        ).fetchone()
        expected += rows * len(names) - void
        missing += absent
    return round(100 * (1 - missing / expected), 2) if expected else None


def _judge(check: Check, tested: int, failed: int, sample: str | None) -> CheckResult:
    if tested == 0:
        status = "not_tested"  # jamais compté comme un succès
    elif failed == 0:
        status = "pass"
    elif check.severity == "error":
        status = "fail" if failed / tested > check.tolerance else "warn"
    else:
        status = check.severity
    return CheckResult(check.id, check.category, status, tested, failed, check.description, sample if failed else None)


def _scope(gold: duckdb.DuckDBPyConnection, season: int, event_id: str | None = None) -> None:
    """Vues temporaires `t_<table>` limitées à la saison, et au Grand Prix contrôlé s'il y en a un."""
    for table in TABLES.values():
        if table.scope == "season":
            where = f"season = {season}"
        elif event_id is None:
            continue
        elif "event_id" in table.columns:
            where = f"event_id = '{event_id}'"
        else:
            where = f"starts_with(session_id, '{event_id}_')"
        gold.execute(f"CREATE OR REPLACE TEMP VIEW t_{table.name} AS SELECT * FROM silver.{table.name} WHERE {where}")


# --- Contrôles déduits du modèle ----------------------------------------------------------------------


def structural_checks(scope: str) -> list[Check]:
    checks = []
    for table in TABLES.values():
        if table.scope != scope:
            continue
        checks += [_unique(table), _required(table)]
        checks += [_reference(table, *reference) for reference in table.references]
        if any(column.bounds for column in table.columns.values()):
            checks.append(_bounds(table))
        if any(column.explain_nulls for column in table.columns.values()):
            checks.append(_explained(table))
    return checks


def _key(table: Table, alias: str = "") -> str:
    parts = []
    for name in table.key:
        column = f"{alias}{name}"
        if str(table.columns[name].dtype).startswith("Datetime"):
            # Même écriture que Python : `2026-12-06T13:00:00.123000+00:00`, sans microsecondes si elles sont nulles.
            column = (
                f"strftime({column}, CASE WHEN microsecond({column}) % 1000000 = 0 "
                f"THEN '%Y-%m-%dT%H:%M:%S+00:00' ELSE '%Y-%m-%dT%H:%M:%S.%f+00:00' END)"
            )
        parts.append(column)
    return f"concat_ws('|', {', '.join(parts)})"


def _unique(table: Table) -> Check:
    return Check(
        f"unique_{table.name}", "unicité", "error", f"Clé unique : {', '.join(table.key)}",
        f"""SELECT count(*), count(*) - count(DISTINCT k), (SELECT k FROM (SELECT {_key(table)} AS k FROM t_{table.name})
            GROUP BY k HAVING count(*) > 1 LIMIT 1) FROM (SELECT {_key(table)} AS k FROM t_{table.name})""",
    )  # fmt: skip


def _required(table: Table) -> Check:
    names = [name for name, column in table.columns.items() if not column.nullable]
    empty = " OR ".join(f'"{name}" IS NULL' for name in names)
    return Check(
        f"required_{table.name}", "complétude", "error", "Colonnes obligatoires renseignées",
        f"SELECT count(*), count(*) FILTER ({empty}), any_value({_key(table)}) FILTER ({empty}) FROM t_{table.name}",
    )  # fmt: skip


def _reference(table: Table, columns: tuple[str, ...], target: str, target_columns: tuple[str, ...]) -> Check:
    joined = " AND ".join(f"r.{b} = t.{a}" for a, b in zip(columns, target_columns, strict=True))
    missing = f"NOT EXISTS (SELECT 1 FROM t_{target} r WHERE {joined})"
    return Check(
        f"reference_{table.name}_{target}", "intégrité", "error", f"{', '.join(columns)} existe dans {target}",
        f"""SELECT count(*), count(*) FILTER (absent), any_value(k) FILTER (absent)
            FROM (SELECT {missing} AS absent, {_key(table, 't.')} AS k FROM t_{table.name} t)""",
    )  # fmt: skip


def _bounds(table: Table) -> Check:
    outside = " OR ".join(
        f'("{name}" NOT BETWEEN {column.bounds[0]} AND {column.bounds[1]})'
        for name, column in table.columns.items()
        if column.bounds
    )
    return Check(
        f"bounds_{table.name}", "plages", "error", "Mesures dans leur plage plausible",
        f"SELECT count(*), count(*) FILTER ({outside}), any_value({_key(table)}) FILTER ({outside}) FROM t_{table.name}",
    )  # fmt: skip


def _explained(table: Table) -> Check:
    names = [name for name, column in table.columns.items() if column.explain_nulls]
    empties = " UNION ALL ".join(
        f"SELECT {_key(table)} AS k, '{name}' AS c FROM t_{table.name} WHERE \"{name}\" IS NULL" for name in names
    )
    return Check(
        f"explained_{table.name}", "valeurs vides", "error", "Chaque valeur vide a un motif",
        f"""WITH e AS ({empties}), m AS (SELECT * FROM t_missing_value WHERE table_name = '{table.name}')
            SELECT (SELECT count(*) FROM t_{table.name}), count(*), any_value(k || ' ' || c) FROM e
            WHERE NOT EXISTS (SELECT 1 FROM m WHERE column_name = c AND record_key IN (k, '*'))""",
    )  # fmt: skip


# --- Contrôles métier -------------------------------------------------------------------------------


def business_checks(t: dict[str, Any]) -> list[Check]:
    race = "session_id IN (SELECT session_id FROM t_session WHERE code = 'R')"
    return [
        Check(
            "session_complete", "complétude", "error", "Résultats, engagés, tours, relais et météo présents par séance",
            """WITH present AS (
                SELECT s.session_id, s.code,
                    (SELECT count(*) FROM t_entry e WHERE e.session_id = s.session_id) AS entries,
                    (SELECT count(*) FROM t_lap l WHERE l.session_id = s.session_id) AS laps,
                    (SELECT count(*) FROM t_stint x WHERE x.session_id = s.session_id) AS stints,
                    (SELECT count(*) FROM t_weather w WHERE w.session_id = s.session_id) AS weather,
                    -- Un forfait connu avant la course reste au classement, sans être engagé dans la séance.
                    (SELECT count(*) FROM t_race_result r WHERE r.session_id = s.session_id AND NOT (position_text = 'W'
                        AND NOT EXISTS (FROM t_entry e WHERE (e.session_id, e.driver_id) = (r.session_id, r.driver_id))))
                    + (SELECT count(*) FROM t_qualifying_result q WHERE q.session_id = s.session_id) AS results
                FROM t_session s)
            SELECT count(*), count(*) FILTER (wrong), any_value(k) FILTER (wrong) FROM (
                SELECT least(entries, laps, stints, weather, results) = 0 OR entries < results
                    OR (code = 'R' AND entries <> results) AS wrong, present::VARCHAR AS k FROM present)""",
        ),
        Check(
            "qualifying_listed", "complétude", "warn", "Chaque pilote des qualifications figure au classement officiel",
            """SELECT count(*), count(*) FILTER (absent), string_agg(driver_id, ', ') FILTER (absent) FROM (
                SELECT driver_id, NOT EXISTS (SELECT 1 FROM t_qualifying_result q WHERE q.session_id = e.session_id
                    AND q.driver_id = e.driver_id) AS absent
                FROM t_entry e JOIN t_session s USING (session_id) WHERE s.code = 'Q')""",
        ),
        Check(
            "lap_sequence", "complétude", "error", "Tours numérotés sans trou à partir de 1",
            """SELECT count(*), count(*) FILTER (n <> last OR first <> 1), any_value(k) FILTER (n <> last OR first <> 1)
            FROM (SELECT session_id || '|' || driver_id AS k, count(*) AS n, min(lap_number) AS first,
                max(lap_number) AS last FROM t_lap GROUP BY ALL)""",
        ),
        Check(
            "lap_window", "dates", "error", "Départ de chaque tour entre l'ouverture de la séance et sa fin plus 3 h",
            """SELECT count(*), count(*) FILTER (outside), any_value(k) FILTER (outside) FROM (
                SELECT l.started_at NOT BETWEEN s.starts_at - INTERVAL 10 MINUTE AND s.ends_at + INTERVAL 3 HOUR AS outside,
                    concat_ws('|', session_id, driver_id, lap_number, l.started_at) AS k
                FROM t_lap l JOIN t_session s USING (session_id) WHERE l.started_at IS NOT NULL)""",
        ),
        Check(
            "lap_chronology", "dates", "warn", "Un tour commence quand le précédent finit, à 1 s près (course)",
            f"""SELECT count(*), count(*) FILTER (gap > 1000), any_value(k || ' : ' || gap || ' ms') FILTER (gap > 1000)
            FROM (SELECT concat_ws('|', driver_id, lap_number) AS k, abs(epoch_ms(lead(started_at) OVER w - started_at)
                - lap_time_ms) AS gap FROM t_lap WHERE {race}
                WINDOW w AS (PARTITION BY session_id, driver_id ORDER BY lap_number)) WHERE gap IS NOT NULL""",
        ),
        Check(
            "sector_sum", "cohérence", "error", "Somme des trois secteurs égale au temps du tour",
            f"""SELECT count(*), count(*) FILTER (gap > {t['sector_sum_tolerance_ms']}),
                any_value(k) FILTER (gap > {t['sector_sum_tolerance_ms']})
            FROM (SELECT concat_ws('|', session_id, driver_id, lap_number) AS k,
                abs(sector1_ms + sector2_ms + sector3_ms - lap_time_ms) AS gap FROM t_lap) WHERE gap IS NOT NULL""",
            tolerance=0.01,  # `mart_sector` écarte ces tours : quelques-uns ne faussent rien
        ),
        Check(
            "official_laps", "réconciliation", "error", "Tours terminés chez OpenF1 égaux aux tours officiels",
            # Un tour est terminé s'il a un temps, ou si un autre le suit : le premier tour de Monaco 2024, coupé par un
            # drapeau rouge, n'a pas de temps. 0 tour pour un disqualifié : valeur non renseignée par Jolpica.
            """WITH finished AS (
                SELECT session_id, driver_id, count(*) FILTER (lap_time_ms IS NOT NULL OR lap_number < last_lap) AS n
                FROM (SELECT *, max(lap_number) OVER (PARTITION BY session_id, driver_id) AS last_lap FROM t_lap)
                GROUP BY ALL)
            SELECT count(*), count(*) FILTER (n <> laps), any_value(driver_id || ' ' || n || '/' || laps)
                FILTER (n <> laps)
            FROM (SELECT driver_id, laps, coalesce(n, 0) AS n FROM t_race_result LEFT JOIN finished
                USING (session_id, driver_id) WHERE NOT (position_text = 'D' AND laps = 0))""",
            tolerance=0.1,
        ),
        Check(
            "lap_time_reference", "réconciliation", "error", "Temps OpenF1 et Jolpica identiques, tour 1 exclu",
            f"""SELECT count(*), count(*) FILTER (gap IS NULL OR gap > {t['lap_reference_tolerance_ms']}),
                any_value(k) FILTER (gap IS NULL OR gap > {t['lap_reference_tolerance_ms']})
            FROM (SELECT concat_ws('|', driver_id, lap_number) AS k, abs(l.lap_time_ms - r.lap_time_ms) AS gap
                FROM t_lap_reference r LEFT JOIN t_lap l USING (session_id, driver_id, lap_number)
                WHERE lap_number > 1 AND l.correction IS NULL)""",
            tolerance=0.01,
        ),
        Check(
            "corrected_laps", "réconciliation", "warn", "Tours confondus par OpenF1, rétablis grâce à Jolpica",
            """SELECT count(*), count(correction), any_value(concat_ws('|', session_id, driver_id, lap_number))
                FILTER (correction IS NOT NULL) FROM t_lap""",
        ),
        Check(
            "first_lap_reference", "réconciliation", "info", "Écart connu au tour 1 : OpenF1 le mesure plus long",
            f"""SELECT count(*), count(*) FILTER (gap > {t['lap_reference_tolerance_ms']}),
                'écart de ' || min(gap) || ' à ' || max(gap) || ' ms'
            FROM (SELECT abs(l.lap_time_ms - r.lap_time_ms) AS gap FROM t_lap l
                JOIN t_lap_reference r USING (session_id, driver_id, lap_number) WHERE lap_number = 1)""",
        ),
        Check(
            "race_total", "réconciliation", "warn", "Temps total = somme des tours + pénalités en secondes entières",
            """SELECT count(*), count(*) FILTER (gap < 0 OR gap % 1000 <> 0), any_value(driver_id || ' ' || gap || ' ms')
                FILTER (gap < 0 OR gap % 1000 <> 0)
            FROM (SELECT r.driver_id, r.total_time_ms - sum(l.lap_time_ms) AS gap FROM t_race_result r
                JOIN t_lap_reference l USING (session_id, driver_id) WHERE r.total_time_ms IS NOT NULL
                GROUP BY r.driver_id, r.total_time_ms)""",
        ),
        Check(
            "result_reference", "réconciliation", "error", "Position, tours, points et temps identiques chez OpenF1",
            # Austin 2023 : OpenF1 donne 0 point à des pilotes qu'il classe de la 2e à la 10e place. Ce zéro n'apprend rien.
            """SELECT count(*), count(*) FILTER (differs), any_value(k) FILTER (differs) FROM (
                SELECT concat_ws('|', session_id, driver_id) AS k,
                    (o.position IS NOT NULL AND o.position <> coalesce(r.position, q.position))
                    OR (r.laps IS NOT NULL AND o.laps <> r.laps)
                    OR (o.points <> r.points AND NOT (o.points = 0 AND o.position <= 10))
                    OR (o.total_time_ms <> r.total_time_ms) IS TRUE AS differs
                FROM t_result_reference o LEFT JOIN t_race_result r USING (session_id, driver_id)
                LEFT JOIN t_qualifying_result q USING (session_id, driver_id))""",
            tolerance=0.1,
        ),
        Check(
            "points_reference", "réconciliation", "warn", "Points de la course identiques chez OpenF1",
            """SELECT count(o.points), count(*) FILTER (o.points <> r.points),
                any_value(driver_id || ' ' || o.points || '/' || r.points) FILTER (o.points <> r.points)
            FROM t_result_reference o JOIN t_race_result r USING (session_id, driver_id)""",
        ),
        Check(
            "outcome_reference", "réconciliation", "warn", "Disqualifications et forfaits identiques chez OpenF1",
            """SELECT count(*), count(*) FILTER (differs), any_value(k) FILTER (differs) FROM (
                SELECT driver_id || ' ' || position_text || ' / ' || coalesce(o.outcome, 'classé') AS k,
                    (coalesce(o.outcome, '') = 'dsq') <> (position_text = 'D')
                    OR (coalesce(o.outcome, '') = 'dns') <> (position_text IN ('W', 'F')) AS differs
                FROM t_result_reference o JOIN t_race_result USING (session_id, driver_id))""",
        ),
        Check(
            "classification_order", "cohérence", "error", "Classement ordonné par tours puis par temps, rangs uniques",
            f"""SELECT count(*), count(*) FILTER (wrong), any_value(k) FILTER (wrong) FROM (
                SELECT session_id || '|' || position AS k, position = lag(position) OVER w
                    OR ({CLASSIFIED} AND (laps > lag(laps) OVER w OR (laps = lag(laps) OVER w
                    AND total_time_ms < lag(total_time_ms) OVER w))) IS TRUE AS wrong
                FROM t_race_result WINDOW w AS (PARTITION BY session_id ORDER BY position))""",
        ),
        Check(
            "season_reference", "réconciliation", "warn", "Résultats du Grand Prix identiques à ceux de la saison",
            """SELECT count(*), count(*) FILTER (differs), any_value(k) FILTER (differs) FROM (
                SELECT r.driver_id || ' ' || s.code AS k, y.driver_id IS NULL
                    OR (r.position_text, r.grid, r.laps, r.status, r.points, r.constructor_id) IS DISTINCT FROM
                       (y.position_text, y.grid, y.laps, y.status, y.points, y.constructor_id) AS differs
                FROM t_race_result r JOIN t_session s USING (session_id)
                LEFT JOIN t_season_result y ON y.event_id = s.event_id AND y.session_code = 'R'
                    AND y.driver_id = r.driver_id
                UNION ALL
                SELECT q.driver_id || ' ' || s.code, y.driver_id IS NULL
                    OR (q.position, q.q1_ms, q.q2_ms, q.q3_ms) IS DISTINCT FROM (y.position, y.q1_ms, y.q2_ms, y.q3_ms)
                FROM t_qualifying_result q JOIN t_session s USING (session_id)
                LEFT JOIN t_season_qualifying y ON y.event_id = s.event_id AND y.driver_id = q.driver_id)""",
        ),
        Check(
            "stint_continuity", "cohérence", "warn", "Relais de course sans trou ni recouvrement",
            f"""SELECT count(*), count(*) FILTER (wrong), any_value(k) FILTER (wrong) FROM (
                SELECT concat_ws('|', driver_id, stint_number) AS k, last_lap < first_lap
                    OR first_lap <> coalesce(lag(last_lap) OVER w + 1, 1) AS wrong
                FROM t_stint WHERE {race} WINDOW w AS (PARTITION BY session_id, driver_id ORDER BY stint_number))""",
        ),
        Check(
            "stops_match_stints", "cohérence", "info", "Autant de changements de relais que de passages aux stands",
            f"""SELECT count(*), count(*) FILTER (stints - 1 <> stops), any_value(driver_id || ' : ' || stints
                || ' relais, ' || stops || ' arrêts') FILTER (stints - 1 <> stops)
            FROM (SELECT session_id, driver_id, count(*) AS stints, (SELECT count(*) FROM t_pit_stop p
                WHERE p.session_id = t.session_id AND p.driver_id = t.driver_id) AS stops
                FROM t_stint t WHERE {race} GROUP BY ALL)""",
        ),
        Check(
            "qualifying_best", "réconciliation", "error", "Meilleur tour valide recalculé égal au temps officiel",
            """SELECT count(*), count(*) FILTER (recomputed_ms IS DISTINCT FROM official_ms),
                any_value(driver_id || ' Q' || phase || ' ' || coalesce(recomputed_ms, 0) || '/' || official_ms)
                FILTER (recomputed_ms IS DISTINCT FROM official_ms)
            FROM mart_qualifying SEMI JOIN t_session USING (session_id)""",
            tolerance=0.1,
        ),
        Check(
            "fastest_lap", "réconciliation", "error", "Meilleur tour valide en course égal au meilleur tour officiel",
            """SELECT count(*), count(*) FILTER (best_ms IS DISTINCT FROM fastest_lap_ms),
                any_value(driver_id || ' ' || best_ms || '/' || fastest_lap_ms)
                FILTER (best_ms IS DISTINCT FROM fastest_lap_ms)
            FROM mart_race_pace JOIN t_race_result USING (session_id, driver_id) WHERE fastest_lap_ms IS NOT NULL""",
            tolerance=0.1,
        ),
        # OpenF1 tronque souvent ces temps au dixième de seconde.
        Check(
            "pit_lane_reference", "réconciliation", "warn", "Temps dans la voie des stands identique chez Jolpica à 0,1 s près",
            """SELECT count(*), count(*) FILTER (gap), any_value(k) FILTER (gap) FROM (
                SELECT concat_ws('|', driver_id, lap_number) AS k,
                    reference_pit_lane_ms IS NULL OR abs(pit_lane_ms - reference_pit_lane_ms) >= 100 AS gap FROM t_pit_stop
                    WHERE source = 'openf1')""",
        ),
        Check(
            "pit_stop_source", "complétude", "warn", "Arrêts aux stands fournis par OpenF1",
            """SELECT count(*), count(*) FILTER (sources IS DISTINCT FROM 'openf1'), any_value(session_id || ' : '
                || coalesce('arrêts repris de ' || sources, 'aucun arrêt connu')) FILTER (sources IS DISTINCT FROM 'openf1')
            FROM (SELECT session_id, (SELECT string_agg(DISTINCT source) FROM t_pit_stop p
                WHERE p.session_id = s.session_id) AS sources FROM t_session s WHERE code = 'R')""",
        ),
        Check(
            "deletion_resolved", "cohérence", "warn", "Chaque temps annulé est rattaché à un tour",
            """SELECT count(*), count(*) FILTER (method = 'unresolved'),
                any_value((SELECT message FROM t_race_control c WHERE c.session_id = d.session_id
                    AND c.message_number = d.message_number)) FILTER (method = 'unresolved') FROM t_deleted_lap d""",
        ),
        Check(
            "deletions_read", "cohérence", "warn", "Chaque message d'annulation ou de rétablissement est compris",
            """WITH m AS (SELECT *, message LIKE '%REINSTATED%' AS back FROM t_race_control
                WHERE message LIKE '%REINSTATED%' OR message LIKE '%DELETED%'),
            u AS (SELECT * FROM m WHERE NOT back AND NOT EXISTS (SELECT 1 FROM t_deleted_lap d
                WHERE d.session_id = m.session_id AND d.message_number = m.message_number)),
            r AS (SELECT count(*) FILTER (back) - (SELECT count(*) FROM t_deleted_lap WHERE method = 'reinstated') AS n
                FROM m)
            SELECT (SELECT count(*) FROM m), (SELECT count(*) FROM u) + (SELECT greatest(n, 0) FROM r),
                coalesce((SELECT any_value(message) FROM u), (SELECT any_value(message) FROM m WHERE back))""",
        ),
        Check(
            "neutralised_share", "cohérence", "warn", "Moins de la moitié des tours de course neutralisés",
            f"""SELECT count(DISTINCT session_id), (count(*) FILTER (track_status <> 'green') > count(*) / 2)::INTEGER,
                count(*) FILTER (track_status <> 'green') || ' tours sur ' || count(*) FROM t_lap WHERE {race}""",
        ),
        Check(
            "weather_cadence", "complétude", "warn", "Jamais plus de 5 minutes sans relevé météo",
            """SELECT count(*), count(*) FILTER (gap > 300), any_value(k || ' : ' || gap || ' s') FILTER (gap > 300)
            FROM (SELECT session_id AS k, epoch(lead(recorded_at) OVER (PARTITION BY session_id ORDER BY recorded_at)
                - recorded_at) AS gap FROM t_weather) WHERE gap IS NOT NULL""",
        ),
        Check(
            "telemetry_available", "complétude", "warn", "Comparaison de télémétrie disponible en qualifications",
            """SELECT count(*), count(*) FILTER (absent), any_value(session_id) FILTER (absent) FROM (
                SELECT session_id, NOT EXISTS (SELECT 1 FROM mart_telemetry_comparison m
                    WHERE m.session_id = s.session_id) AS absent FROM t_session s WHERE code = 'Q')""",
        ),
        Check(
            "telemetry_gap", "complétude", "warn", f"Jamais plus de {t['max_telemetry_gap_ms']} ms sans mesure voiture",
            f"""SELECT count(*), count(*) FILTER (gap > {t['max_telemetry_gap_ms']}), any_value(k || ' : ' || gap || ' ms')
                FILTER (gap > {t['max_telemetry_gap_ms']})
            FROM (SELECT concat_ws('|', session_id, driver_id) AS k, epoch_ms(lead(recorded_at) OVER
                (PARTITION BY session_id, driver_id, lap_number ORDER BY recorded_at) - recorded_at) AS gap
                FROM t_telemetry_car) WHERE gap IS NOT NULL""",
        ),
        Check(
            "telemetry_frozen", "cohérence", "warn",
            f"Aucune mesure voiture figée plus de {t['max_telemetry_gap_ms']} ms (cinq canaux identiques) ni muette",
            f"""WITH marked AS (
                SELECT *, row_number() OVER (PARTITION BY session_id, driver_id, lap_number ORDER BY recorded_at)
                    - row_number() OVER (PARTITION BY session_id, driver_id, lap_number, speed_kmh, engine_rpm,
                        throttle_pct, brake_pct, gear ORDER BY recorded_at) AS island
                FROM t_telemetry_car),
            repeated AS (
                SELECT session_id, driver_id, lap_number, epoch_ms(max(recorded_at) - min(recorded_at)) AS ms
                FROM marked WHERE engine_rpm > 0
                GROUP BY session_id, driver_id, lap_number, speed_kmh, engine_rpm, throttle_pct, brake_pct, gear, island),
            lap AS (SELECT session_id, driver_id, max(ms) AS ms FROM repeated GROUP BY session_id, driver_id, lap_number
                UNION ALL SELECT session_id, driver_id, epoch_ms(max(recorded_at) - min(recorded_at))
                FROM t_telemetry_car GROUP BY session_id, driver_id, lap_number HAVING max(speed_kmh) = 0)
            SELECT count(*), count(*) FILTER (ms > {t['max_telemetry_gap_ms']}),
                arg_max(concat_ws('|', session_id, driver_id) || ' : ' || ms || ' ms', ms)
                    FILTER (ms > {t['max_telemetry_gap_ms']}) FROM lap""",
        ),
        Check(
            "telemetry_cadence", "complétude", "info", "Intervalle entre mesures voiture sous 600 ms (médiane : 240 ms)",
            """SELECT count(*), count(*) FILTER (gap > 600), 'médiane ' || median(gap)::INTEGER || ' ms, maximum '
                || max(gap) || ' ms'
            FROM (SELECT epoch_ms(lead(recorded_at) OVER (PARTITION BY session_id, driver_id, lap_number
                ORDER BY recorded_at) - recorded_at) AS gap FROM t_telemetry_car) WHERE gap IS NOT NULL""",
        ),
        Check(
            "telemetry_distance", "cohérence", "warn", "Longueurs de tour estimées à moins de 1 % les unes des autres",
            """SELECT count(*), count(*) FILTER (spread > 0.01), any_value(session_id) FILTER (spread > 0.01) FROM (
                SELECT session_id, max(d) / min(d) - 1 AS spread FROM (SELECT session_id, driver_id,
                    max(estimated_distance_m) AS d FROM fact_telemetry_trace SEMI JOIN t_session USING (session_id)
                    GROUP BY ALL) GROUP BY session_id HAVING count(*) > 1)""",
        ),
        Check(
            "telemetry_sector_length", "cohérence", "warn", "Longueur estimée de chaque secteur proche de la médiane",
            """SELECT count(is_consistent), count(*) FILTER (NOT is_consistent), arg_max(concat_ws('|', session_id,
                driver_id, 'tour ' || lap_number, 'secteur ' || sector) || ' : ' || length_gap_pct || ' %',
                abs(length_gap_pct)) FILTER (NOT is_consistent)
            FROM mart_telemetry_sector SEMI JOIN t_session USING (session_id)""",
        ),
        Check(
            "invalid_values", "plages", "info", "Mesures reçues hors de leur domaine, retirées et consignées",
            """SELECT (SELECT count(*) FROM t_lap) + (SELECT count(*) FROM t_telemetry_car),
                count(*), any_value(table_name || '.' || column_name || ' = ' || raw_value)
            FROM t_missing_value WHERE reason = 'invalid'""",
        ),
        Check(
            "rejected_records", "unicité", "info", "Enregistrements écartés de Silver, conservés avec leur motif",
            f"""SELECT ({" + ".join(f"(SELECT count(*) FROM t_{name})" for name in FILTERED)}) + coalesce(sum(occurrences), 0),
                coalesce(sum(occurrences), 0), any_value(table_name || ' : ' || reason || ' ' || record_key)
            FROM t_rejected_record""",
        ),
        Check(
            "pace_outliers", "distribution", "info", "Tours de rythme à plus de 5 écarts absolus médians du pilote",
            """WITH m AS (SELECT session_id, driver_id, median(lap_time_ms) AS med, mad(lap_time_ms) AS mad
                FROM fact_lap SEMI JOIN t_session USING (session_id) WHERE pace_exclusion IS NULL GROUP BY ALL)
            SELECT count(*), count(*) FILTER (abs(lap_time_ms - med) > 5 * 1.4826 * mad),
                any_value(concat_ws('|', driver_id, lap_number, lap_time_ms))
                FILTER (abs(lap_time_ms - med) > 5 * 1.4826 * mad)
            FROM fact_lap JOIN m USING (session_id, driver_id) WHERE pace_exclusion IS NULL""",
        ),
    ]  # fmt: skip


def season_checks() -> list[Check]:
    """Les résultats de chaque course, additionnés, doivent redonner le classement officiel."""

    def totals(entity: str) -> str:
        key = f"{entity}_id"
        return f"""SELECT {key} AS k, s.points, s.wins, coalesce(r.points, 0) AS found_points, coalesce(r.wins, 0) AS found_wins
            FROM t_{entity}_standing s LEFT JOIN (SELECT {key}, sum(points) AS points, count(*) FILTER (session_code = 'R'
                AND position_text = '1') AS wins FROM t_season_result GROUP BY ALL) r USING ({key})"""

    both = f"({totals('driver')} UNION ALL {totals('constructor')})"
    return [
        Check(
            "season_points", "réconciliation", "error", "Points additionnés égaux au classement officiel",
            f"""SELECT count(*), count(*) FILTER (abs(points - found_points) > 0.001),
                any_value(k || ' ' || found_points || '/' || points) FILTER (abs(points - found_points) > 0.001)
            FROM {both}""",
            tolerance=0.1,
        ),
        Check(
            "season_wins", "réconciliation", "error", "Victoires comptées égales au classement officiel",
            f"""SELECT count(*), count(*) FILTER (wins <> found_wins), any_value(k || ' ' || found_wins || '/' || wins)
                FILTER (wins <> found_wins) FROM {both}""",
            tolerance=0.1,
        ),
        Check(
            "season_coverage", "complétude", "warn", "Aucune course sans résultat avant la dernière connue",
            """WITH e AS (SELECT event_id, race_start_utc, EXISTS (SELECT 1 FROM t_season_result r
                WHERE r.event_id = e.event_id AND r.session_code = 'R') AS known FROM t_event e)
            SELECT count(*), count(*) FILTER (NOT known), any_value(event_id) FILTER (NOT known) FROM e
            WHERE race_start_utc <= (SELECT max(race_start_utc) FROM e WHERE known)""",
        ),
        Check(
            "season_positions", "unicité", "error", "Un seul pilote par rang en course et en sprint",
            """SELECT count(*), count(*) FILTER (n > 1), any_value(k) FILTER (n > 1) FROM (
                SELECT concat_ws('|', event_id, session_code, position) AS k, count(*) AS n FROM t_season_result
                GROUP BY ALL)""",
        ),
        # Défaut connu de la source : après une exclusion des qualifications, deux pilotes portent parfois le même rang.
        Check(
            "season_qualifying_ranks", "unicité", "warn", "Un seul pilote par rang en qualifications",
            """SELECT count(*), count(*) FILTER (n > 1), any_value(k) FILTER (n > 1) FROM (
                SELECT event_id || ' rang ' || position AS k, count(*) AS n FROM t_season_qualifying GROUP BY ALL)""",
        ),
        Check(
            "season_ranks", "complétude", "warn", "Aucun rang manquant dans les résultats",
            """SELECT count(*), count(*) FILTER (n <> last), any_value(k || ' : ' || n || ' pilotes, dernier rang ' || last)
                FILTER (n <> last) FROM (
                SELECT event_id || ' ' || session_code AS k, count(*) AS n, max(position) AS last
                FROM t_season_result GROUP BY ALL
                UNION ALL SELECT event_id || ' Q', count(*), max(position) FROM t_season_qualifying GROUP BY ALL)""",
        ),
        Check(
            "season_order", "cohérence", "error", "Classement des pilotes et des écuries trié par points",
            """SELECT count(*), count(*) FILTER (wrong), any_value(k) FILTER (wrong) FROM (
                SELECT driver_id AS k, points > lag(points) OVER (ORDER BY position) AS wrong FROM t_driver_standing
                WHERE position IS NOT NULL
                UNION ALL
                SELECT constructor_id, points > lag(points) OVER (ORDER BY position) FROM t_constructor_standing
                WHERE position IS NOT NULL)""",
        ),
    ]  # fmt: skip
