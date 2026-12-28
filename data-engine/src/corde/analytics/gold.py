"""Construction de Gold : une base DuckDB reconstruite entièrement depuis Silver, puis échangée d'un bloc."""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from importlib import resources
from itertools import groupby
from pathlib import Path
from statistics import median
from typing import Any

import duckdb
import polars as pl

from corde.analytics.clock import Track, clock_offsets, coordinate_delta, shift
from corde.analytics.statistics import quantile
from corde.analytics.telemetry import (
    KMH_TO_M_PER_MS,
    NotEnoughSamples,
    Sample,
    SampledLap,
    align,
    compare,
    held_out_errors,
    slower,
    without_frozen,
)
from corde.config import Settings
from corde.models.silver import TABLES
from corde.storage.lake import Lake

SQL_FILES = ("01_dimensions.sql", "02_facts.sql", "03_marts.sql", "04_season_marts.sql")
AFTER_TELEMETRY = ("05_telemetry_marts.sql", "06_performance_marts.sql")
# Seuils copiés dans la table `setting`, que les requêtes lisent.
SETTINGS = {
    "slow_lap_ratio": ("quality", "DOUBLE"),
    "min_laps_for_pace": ("quality", "INTEGER"),
    "max_telemetry_gap_ms": ("quality", "INTEGER"),
    "sector_sum_tolerance_ms": ("quality", "INTEGER"),
    "lap_reference_tolerance_ms": ("quality", "INTEGER"),
    "min_confirmed_laps_pct": ("quality", "DOUBLE"),
    "clock_min_laps": ("telemetry", "INTEGER"),
    "max_sector_length_gap_pct": ("telemetry", "DOUBLE"),
    "full_throttle_pct": ("driving", "INTEGER"),
    "closed_throttle_pct": ("driving", "INTEGER"),
    "brake_merge_ms": ("driving", "INTEGER"),
    "speed_bands_kmh": ("driving", "INTEGER[]"),
    "field_min_cars": ("comparison", "INTEGER"),
    "points_scale": ("comparison", "INTEGER[]"),
}
SQL_TYPES: dict[Any, str] = {
    pl.String: "VARCHAR", pl.Int32: "INTEGER", pl.Int64: "BIGINT", pl.Float64: "DOUBLE", pl.Boolean: "BOOLEAN",
    pl.Date: "DATE",
}  # fmt: skip


def connect(path: Path, *, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Toujours en UTC : par défaut DuckDB afficherait les instants dans le fuseau de la machine."""
    connection = duckdb.connect(str(path), read_only=read_only)
    connection.execute("SET TimeZone = 'UTC'")
    connection.execute("SET threads = 4")  # volumes modestes : au-delà, les fils se gênent plus qu'ils n'aident
    return connection


def build_gold(settings: Settings, *, target: Path | None = None, without_openf1: bool = False) -> Path:
    """`without_openf1` : ne lire que les tables de saison, qui viennent toutes de Jolpica."""
    target = target or settings.gold_path
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_name(f"{target.stem}.{os.getpid()}.building.duckdb")
    draft.unlink(missing_ok=True)
    try:
        with connect(draft) as gold:
            _load_silver(gold, Lake(settings.silver_dir), without_openf1=without_openf1)
            options = settings.pipeline
            gold.execute(
                f"CREATE TABLE setting AS SELECT {', '.join(f'?::{kind} AS {n}' for n, (_, kind) in SETTINGS.items())}",
                [options[section][name] for name, (section, _) in SETTINGS.items()],
            )
            for name in SQL_FILES:
                gold.execute(_sql(name))
            _telemetry(gold, options["telemetry"], options["quality"]["max_telemetry_gap_ms"])
            for name in AFTER_TELEMETRY:
                gold.execute(_sql(name))
        os.replace(draft, target)
    finally:
        draft.unlink(missing_ok=True)
    return target


def _sql(name: str) -> str:
    return resources.files("corde.analytics.sql").joinpath(name).read_text(encoding="utf-8")


def _load_silver(gold: duckdb.DuckDBPyConnection, lake: Lake, *, without_openf1: bool) -> None:
    gold.execute("CREATE SCHEMA silver")
    for name, table in TABLES.items():
        columns = ", ".join(
            f'"{column}" {SQL_TYPES.get(spec.dtype, "TIMESTAMPTZ")}' for column, spec in table.columns.items()
        )
        gold.execute(f"CREATE TABLE silver.{name} ({columns})")
        if without_openf1 and table.scope == "event":
            continue
        if files := [str(path) for path in lake.files(name)]:
            gold.execute(
                f"INSERT INTO silver.{name} BY NAME SELECT * FROM "
                "read_parquet($files, hive_partitioning = false, union_by_name = true)",
                {"files": files},
            )
            if without_openf1 and "provider" in table.columns:
                gold.execute(f"DELETE FROM silver.{name} WHERE provider = 'openf1'")


@dataclass(frozen=True)
class Run:
    """Un tour échantillonné et ses positions, dans le temps du chronométrage quand son horloge a pu être vérifiée."""

    session_id: str
    driver_id: str
    lap_number: int
    is_featured: bool
    lap: SampledLap
    track: Track


def _telemetry(gold: duckdb.DuckDBPyConnection, options: dict[str, Any], max_gap_ms: int) -> None:
    """Mesures situées sur le tour pour chaque tour échantillonné ; tracé et écarts pour les tours comparés.

    Dans une comparaison, le tour le plus rapide sert de référence. Les horloges se vérifient sur tout le Grand Prix :
    les lignes de chronométrage sont les mêmes en qualifications et en course.
    """
    gold.execute(
        """
        CREATE TABLE fact_telemetry_trace (
            session_id VARCHAR, driver_id VARCHAR, lap_number INTEGER, point INTEGER, position DOUBLE,
            estimated_distance_m DOUBLE, elapsed_ms DOUBLE, in_gap BOOLEAN, speed_kmh DOUBLE, throttle_pct INTEGER,
            brake_pct INTEGER, gear INTEGER, x DOUBLE, y DOUBLE
        );
        CREATE TABLE fact_telemetry_sample (
            session_id VARCHAR, driver_id VARCHAR, lap_number INTEGER, sample INTEGER, at_ms DOUBLE, position DOUBLE,
            estimated_distance_m DOUBLE, speed_kmh DOUBLE, throttle_pct INTEGER, brake_pct INTEGER, gear INTEGER,
            engine_rpm INTEGER, x DOUBLE, y DOUBLE
        );
        CREATE TABLE fact_telemetry_clock (
            session_id VARCHAR, driver_id VARCHAR, lap_number INTEGER, offset_ms DOUBLE, spread_ms DOUBLE, lines INTEGER
        );
        CREATE TABLE mart_telemetry_uncertainty (
            session_id VARCHAR, landmark_checks INTEGER, landmark_error_median_ms DOUBLE, landmark_error_p90_ms DOUBLE,
            coordinate_checks INTEGER, coordinate_gap_median_ms DOUBLE, coordinate_gap_p90_ms DOUBLE,
            coordinate_gap_p90_m DOUBLE
        );
        CREATE TABLE mart_telemetry_comparison (
            session_id VARCHAR, driver_a VARCHAR, driver_b VARCHAR, lap_time_delta_ms INTEGER,
            is_anchored_on_sectors BOOLEAN, drift_before_anchoring_ms DOUBLE
        );
        CREATE TABLE mart_telemetry_delta (
            session_id VARCHAR, driver_a VARCHAR, driver_b VARCHAR, point INTEGER, position DOUBLE, delta_ms DOUBLE
        );
        """
    )
    events = gold.execute(
        "SELECT DISTINCT event_id FROM silver.telemetry_lap JOIN silver.session USING (session_id) ORDER BY 1"
    ).fetchall()
    for (event_id,) in events:
        runs = _on_time(gold, load_runs(gold, event_id), options["clock_min_laps"])
        for session_id, group in groupby(runs, key=lambda run: run.session_id):
            laps = list(group)
            _aligned_samples(gold, laps, max_gap_ms)
            _uncertainty(gold, session_id, laps, options["grid_points"], max_gap_ms)
            _compared(gold, session_id, [run for run in laps if run.is_featured], options["grid_points"], max_gap_ms)


def load_runs(gold: duckdb.DuckDBPyConnection, event_id: str) -> list[Run]:
    """Tours échantillonnés d'un Grand Prix, du plus rapide au plus lent dans chaque séance."""
    car = _by_lap(gold, event_id, "telemetry_car", "speed_kmh, throttle_pct, brake_pct, gear, engine_rpm")
    places = _by_lap(gold, event_id, "telemetry_position", "x, y")
    rows = gold.execute(
        """
        SELECT session_id, driver_id, lap_number, lap_time_ms, sector1_ms, sector2_ms, t.is_featured
        FROM silver.telemetry_lap t JOIN silver.lap USING (session_id, driver_id, lap_number)
        JOIN silver.session s USING (session_id) WHERE s.event_id = ? ORDER BY session_id, lap_time_ms, driver_id
        """,
        [event_id],
    ).fetchall()
    runs = []
    for session_id, driver_id, lap_number, lap_time_ms, sector1, sector2, is_featured in rows:
        key = (session_id, driver_id, lap_number)
        if key not in car:
            continue
        ends = (sector1, sector1 + sector2) if sector1 and sector2 else ()
        times, xs, ys = (list(column) for column in zip(*places[key], strict=True)) if key in places else ([], [], [])
        track = Track(times, xs, ys)
        samples = without_frozen([Sample(*row) for row in car[key] if row[1] is not None])
        runs.append(Run(*key, is_featured, SampledLap(samples, lap_time_ms, ends, track.path()), track))
    return runs


def _by_lap(gold: duckdb.DuckDBPyConnection, event_id: str, table: str, columns: str) -> dict[Any, list[Any]]:
    rows = gold.execute(
        f"""
        SELECT session_id, driver_id, lap_number, epoch_us(t.recorded_at - l.started_at) / 1000.0 AS at_ms, {columns}
        FROM silver.{table} t JOIN silver.lap l USING (session_id, driver_id, lap_number)
        WHERE starts_with(session_id, ?) ORDER BY ALL
        """,
        [f"{event_id}_"],
    ).fetchall()
    return {key: [row[3:] for row in group] for key, group in groupby(rows, key=lambda row: row[:3])}


def _on_time(gold: duckdb.DuckDBPyConnection, runs: list[Run], min_laps: int) -> list[Run]:
    """Replace chaque tour dans le temps du chronométrage et consigne la correction appliquée."""
    corrected, rows = [], []
    for run, clock in zip(runs, clock_offsets([(run.lap, run.track) for run in runs], min_laps), strict=True):
        if clock is None:
            corrected.append(run)
            continue
        rows.append((run.session_id, run.driver_id, run.lap_number, clock.offset_ms, clock.spread_ms, clock.lines))
        corrected.append(replace(run, lap=shift(run.lap, clock.offset_ms), track=run.track.shifted(clock.offset_ms)))
    if rows:
        _insert(gold, "fact_telemetry_clock", rows)
    return corrected


def _compared(gold: duckdb.DuckDBPyConnection, session_id: str, runs: list[Run], points: int, max_gap_ms: int) -> None:
    try:
        if not runs or not all(run.track.times for run in runs):
            raise NotEnoughSamples("aucune position")
        comparison = compare([run.lap for run in runs], points, max_gap_ms)
        rows = [
            (
                session_id, run.driver_id, run.lap_number, index, point.position, point.distance_m, point.elapsed_ms,
                point.in_gap, point.speed_kmh, point.throttle_pct, point.brake_pct, point.gear,
                *run.track.at(point.elapsed_ms),
            )
            for run, trace in zip(runs, comparison.traces, strict=True)
            for index, point in enumerate(trace)
        ]  # fmt: skip
    except NotEnoughSamples:
        return  # pas de tracé pour cette séance : le contrôle `telemetry_available` le signale
    _insert(gold, "fact_telemetry_trace", rows)
    reference, *others = runs
    for number, run in enumerate(others, start=1):
        pair = (session_id, reference.driver_id, run.driver_id)
        drift = comparison.drift_before_anchoring_ms
        gap = run.lap.lap_time_ms - reference.lap.lap_time_ms
        _insert(gold, "mart_telemetry_comparison", [(*pair, gap, drift is not None, drift)])
        grid = enumerate(zip(comparison.traces[0], comparison.delta(number), strict=True))
        _insert(gold, "mart_telemetry_delta", [(*pair, index, point.position, gap) for index, (point, gap) in grid])


def _uncertainty(
    gold: duckdb.DuckDBPyConnection, session_id: str, runs: list[Run], points: int, max_gap_ms: int
) -> None:
    """Erreur probable d'un écart entre deux repères, par deux contrôles indépendants, face au tour le plus rapide."""
    usable = [run for run in runs if run.lap.sector_ends_ms and _covers(run.lap)]
    if len(usable) < 2:
        return
    laps = [run.lap for run in usable]
    landmarks = [abs(error) for error in held_out_errors(laps, max_gap_ms)]
    comparison = compare(laps, points, max_gap_ms)
    first = comparison.traces[0]
    moments = [point.elapsed_ms for point in first]
    gaps, metres = [], []
    for number, run in enumerate(usable[1:], start=1):
        measured = coordinate_delta(usable[0].track, run.track, moments)
        for a, b, found, expected in zip(
            first, comparison.traces[number], measured, comparison.delta(number), strict=True
        ):
            if found is not None and expected is not None:
                gaps.append(abs(found - expected))
                metres.append(gaps[-1] * slower(a, b) * KMH_TO_M_PER_MS)
    row = [session_id]
    for errors in (landmarks, gaps):
        row += [len(errors), median(errors) if errors else None, quantile(errors, 0.9) if errors else None]
    _insert(gold, "mart_telemetry_uncertainty", [(*row, quantile(metres, 0.9) if metres else None)])


def _aligned_samples(gold: duckdb.DuckDBPyConnection, runs: list[Run], max_gap_ms: int) -> None:
    covered = [run for run in runs if _covers(run.lap)]
    # Un tour sans temps de secteur ne peut pas être calé : le mêler aux autres les priverait tous de repères.
    for is_anchored in (True, False):
        usable = [run for run in covered if bool(run.lap.sector_ends_ms) == is_anchored]
        if usable:
            _insert(gold, "fact_telemetry_sample", _sample_rows(usable, max_gap_ms))


def _sample_rows(runs: list[Run], max_gap_ms: int) -> list[tuple[Any, ...]]:
    return [
        (
            run.session_id, run.driver_id, run.lap_number, index, sample.at_ms, sample.position, sample.distance_m,
            sample.speed_kmh, sample.throttle_pct, sample.brake_pct, sample.gear, sample.rpm,
            *(run.track.at(sample.at_ms) if run.track.covers(sample.at_ms) else (None, None)),
        )
        for run, samples in zip(runs, align([run.lap for run in runs], max_gap_ms), strict=True)
        for index, sample in enumerate(samples)
    ]  # fmt: skip


def _covers(lap: SampledLap) -> bool:
    """Mesures du départ à l'arrivée, par un capteur qui répond : tout à zéro le 04/05/2025, tour 19 de Russell."""
    moments = [sample.at_ms for sample in lap.samples]
    has_moved = any(sample.speed_kmh for sample in lap.samples)
    return has_moved and len(moments) > 1 and min(moments) <= 0 and max(moments) >= lap.lap_time_ms


def _insert(gold: duckdb.DuckDBPyConnection, table: str, rows: list[tuple[Any, ...]]) -> None:
    """Insertion par colonnes : `executemany` traite les lignes une à une."""
    columns = [list(column) for column in zip(*rows, strict=True)]
    gold.execute(f"INSERT INTO {table} SELECT {', '.join(['unnest(?)'] * len(columns))}", columns)
