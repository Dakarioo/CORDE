"""Construction de Gold : une base DuckDB reconstruite entièrement depuis Silver, puis échangée d'un bloc."""

from __future__ import annotations

import os
from importlib import resources
from itertools import groupby
from pathlib import Path
from typing import Any

import duckdb
import polars as pl

from corde.analytics.telemetry import NotEnoughSamples, Sample, SampledLap, align, compare, interpolate
from corde.config import Settings
from corde.models.silver import TABLES
from corde.storage.lake import Lake

SQL_FILES = ("01_dimensions.sql", "02_facts.sql", "03_marts.sql", "04_season_marts.sql")
AFTER_TELEMETRY = "05_telemetry_marts.sql"
# Seuils copiés dans la table `setting`, que les requêtes lisent.
SETTINGS = ("slow_lap_ratio", "min_laps_for_pace", "max_telemetry_gap_ms", "sector_sum_tolerance_ms")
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


def build_gold(settings: Settings) -> Path:
    target = settings.gold_path
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_name(f"{target.stem}.{os.getpid()}.building.duckdb")
    draft.unlink(missing_ok=True)
    try:
        with connect(draft) as gold:
            _load_silver(gold, Lake(settings.silver_dir))
            quality = settings.pipeline["quality"]
            gold.execute(
                "CREATE TABLE setting AS SELECT ?::DOUBLE AS slow_lap_ratio, ?::INTEGER AS min_laps_for_pace, "
                "?::INTEGER AS max_telemetry_gap_ms, ?::INTEGER AS sector_sum_tolerance_ms",
                [quality[name] for name in SETTINGS],
            )
            for name in SQL_FILES:
                gold.execute(_sql(name))
            _telemetry(gold, settings.pipeline["telemetry"]["grid_points"], quality["max_telemetry_gap_ms"])
            gold.execute(_sql(AFTER_TELEMETRY))
        os.replace(draft, target)
    finally:
        draft.unlink(missing_ok=True)
    return target


def _sql(name: str) -> str:
    return resources.files("corde.analytics.sql").joinpath(name).read_text(encoding="utf-8")


def _load_silver(gold: duckdb.DuckDBPyConnection, lake: Lake) -> None:
    gold.execute("CREATE SCHEMA silver")
    for name, table in TABLES.items():
        columns = ", ".join(
            f'"{column}" {SQL_TYPES.get(spec.dtype, "TIMESTAMPTZ")}' for column, spec in table.columns.items()
        )
        gold.execute(f"CREATE TABLE silver.{name} ({columns})")
        if files := [str(path) for path in lake.files(name)]:
            gold.execute(
                f"INSERT INTO silver.{name} BY NAME SELECT * FROM "
                "read_parquet($files, hive_partitioning = false, union_by_name = true)",
                {"files": files},
            )


def _telemetry(gold: duckdb.DuckDBPyConnection, points: int, max_gap_ms: int) -> None:
    """Mesures situées sur le tour pour chaque pilote échantillonné ; tracé et écarts pour les tours comparés.

    Dans une comparaison, le tour le plus rapide sert de référence.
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
        CREATE TABLE mart_telemetry_comparison (
            session_id VARCHAR, driver_a VARCHAR, driver_b VARCHAR, lap_time_delta_ms INTEGER,
            is_anchored_on_sectors BOOLEAN, drift_before_anchoring_ms DOUBLE
        );
        CREATE TABLE mart_telemetry_delta (
            session_id VARCHAR, driver_a VARCHAR, driver_b VARCHAR, point INTEGER, position DOUBLE, delta_ms DOUBLE
        );
        """
    )
    laps = gold.execute(
        """
        SELECT session_id, driver_id, lap_number, lap_time_ms, sector1_ms, sector2_ms,
            coalesce(t.is_featured, true) AS is_featured
        FROM silver.lap SEMI JOIN silver.telemetry_car USING (session_id, driver_id, lap_number)
        LEFT JOIN silver.telemetry_lap t USING (session_id, driver_id, lap_number)
        ORDER BY session_id, lap_time_ms, driver_id
        """
    ).fetchall()
    for session_id, group in groupby(laps, key=lambda row: row[0]):
        runs, sampled, tracks = [], [], []
        for run in group:
            _, driver_id, lap_number, lap_time_ms, sector1, sector2, _ = run
            key = [session_id, driver_id, lap_number]
            car = _samples(gold, "telemetry_car", "speed_kmh, throttle_pct, brake_pct, gear, engine_rpm", key)
            ends = (sector1, sector1 + sector2) if sector1 and sector2 else ()
            lap = SampledLap([Sample(*row) for row in car if row[1] is not None], lap_time_ms, ends)
            track = list(zip(*_samples(gold, "telemetry_position", "x, y", key), strict=True))
            runs.append(run)
            sampled.append(lap)
            tracks.append(track)
        _aligned_samples(gold, session_id, runs, sampled, tracks, max_gap_ms)
        featured = [number for number, run in enumerate(runs) if run[6]]
        runs, sampled, tracks = ([items[number] for number in featured] for items in (runs, sampled, tracks))
        try:
            if not all(tracks):
                raise NotEnoughSamples("aucune position")
            comparison = compare(sampled, points, max_gap_ms)
            rows = [
                (
                    session_id, driver_id, lap_number, index, point.position, point.distance_m, point.elapsed_ms,
                    point.in_gap, point.speed_kmh, point.throttle_pct, point.brake_pct, point.gear,
                    interpolate(moments, xs, point.elapsed_ms), interpolate(moments, ys, point.elapsed_ms),
                )
                for (_, driver_id, lap_number, *_), trace, (moments, xs, ys) in zip(
                    runs, comparison.traces, tracks, strict=True
                )
                for index, point in enumerate(trace)
            ]  # fmt: skip
        except NotEnoughSamples:
            continue  # pas de tracé pour cette séance : le contrôle `telemetry_available` le signale
        _insert(gold, "fact_telemetry_trace", rows)
        for number in range(1, len(runs)):
            pair = (session_id, runs[0][1], runs[number][1])
            drift = comparison.drift_before_anchoring_ms
            gap = runs[number][3] - runs[0][3]
            _insert(gold, "mart_telemetry_comparison", [(*pair, gap, drift is not None, drift)])
            grid = enumerate(zip(comparison.traces[0], comparison.delta(number), strict=True))
            _insert(gold, "mart_telemetry_delta", [(*pair, index, point.position, gap) for index, (point, gap) in grid])


def _aligned_samples(
    gold: duckdb.DuckDBPyConnection,
    session_id: str,
    runs: list[tuple[Any, ...]],
    sampled: list[SampledLap],
    tracks: list[list[tuple[Any, ...]]],
    max_gap_ms: int,
) -> None:
    covered = [number for number, lap in enumerate(sampled) if _covers(lap)]
    # Un tour sans temps de secteur ne peut pas être calé : le mêler aux autres les priverait tous de repères.
    for is_anchored in (True, False):
        usable = [number for number in covered if bool(sampled[number].sector_ends_ms) == is_anchored]
        if usable:
            _insert(gold, "fact_telemetry_sample", _sample_rows(session_id, usable, runs, sampled, tracks, max_gap_ms))


def _sample_rows(
    session_id: str,
    usable: list[int],
    runs: list[tuple[Any, ...]],
    sampled: list[SampledLap],
    tracks: list[list[tuple[Any, ...]]],
    max_gap_ms: int,
) -> list[tuple[Any, ...]]:
    return [
        (
            session_id, runs[number][1], runs[number][2], index, sample.at_ms, sample.position, sample.distance_m,
            sample.speed_kmh, sample.throttle_pct, sample.brake_pct, sample.gear, sample.rpm,
            _located(tracks[number], 1, sample.at_ms), _located(tracks[number], 2, sample.at_ms),
        )
        for number, samples in zip(usable, align([sampled[number] for number in usable], max_gap_ms), strict=True)
        for index, sample in enumerate(samples)
    ]  # fmt: skip


def _covers(lap: SampledLap) -> bool:
    moments = [sample.at_ms for sample in lap.samples]
    return len(moments) > 1 and min(moments) <= 0 and max(moments) >= lap.lap_time_ms


def _located(track: list[tuple[Any, ...]], axis: int, moment: float) -> float | None:
    """Coordonnée à un instant donné ; vide si les positions ne le couvrent pas."""
    if not track or not track[0][0] <= moment <= track[0][-1]:
        return None
    return interpolate(track[0], track[axis], moment)


def _samples(gold: duckdb.DuckDBPyConnection, table: str, columns: str, key: list[Any]) -> list[tuple[Any, ...]]:
    return gold.execute(
        f"""
        SELECT epoch_us(t.recorded_at - l.started_at) / 1000.0 AS at_ms, {columns}
        FROM silver.{table} t JOIN silver.lap l USING (session_id, driver_id, lap_number)
        WHERE session_id = ? AND driver_id = ? AND lap_number = ? ORDER BY at_ms
        """,
        key,
    ).fetchall()


def _insert(gold: duckdb.DuckDBPyConnection, table: str, rows: list[tuple[Any, ...]]) -> None:
    """Insertion par colonnes : `executemany` traite les lignes une à une."""
    columns = [list(column) for column in zip(*rows, strict=True)]
    gold.execute(f"INSERT INTO {table} SELECT {', '.join(['unnest(?)'] * len(columns))}", columns)
