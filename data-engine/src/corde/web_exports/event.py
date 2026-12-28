"""Export d'un Grand Prix vers les fichiers web. Seuls des agrégats et des tracés réduits sortent d'ici."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Any

from corde.analytics.telemetry import AlignedSample
from corde.models.publication import (
    EventFile,
    LapsFile,
    LapTraceFile,
    Partition,
    PublishedFile,
    QualifyingFile,
    RaceFile,
    SectorsFile,
    StrategyFile,
    TelemetryFile,
)
from corde.quality.checks import QualityReport
from corde.web_exports.downsample import select, time_error
from corde.web_exports.performance import PerformanceExporter
from corde.web_exports.reader import GoldReader

PACE_NOTES = [
    "Rythme : tours sous drapeau vert, hors premier tour, entrées et sorties des stands, et tours très lents.",
    "Le trafic, le carburant et les consignes d'équipe ne sont pas connus : un écart de rythme n'est pas un écart "
    "de talent.",
]
TELEMETRY_NOTES = [
    "Tracés estimés à partir de mesures à environ 4 Hz. L'écart est mesuré aux fins de secteur et à l'arrivée, "
    "indicatif entre les deux.",
    "Un point vide signale un trou de mesure, jamais comblé.",
]
TRACE_NOTES = [
    "Mesures d'origine à environ 4 Hz, réduites sans lissage. Distance et position sont estimées.",
    "Frein : 0 ou 100, pas une pression.",
]
STRATEGY_NOTES = [
    "Une association n'est pas un effet : chaque groupe réunit des voitures de niveaux différents, parfois une seule.",
]
SECTOR_NOTES = ["Le tour théorique additionne des secteurs réalisés à des moments différents."]


class EventExporter(GoldReader):
    # Partitions

    def partition(self, event_id: str) -> Partition:
        event = self.rows("SELECT season, race_start_utc FROM dim_event WHERE event_id = ?", event_id)[0]
        sessions = self.rows("SELECT code, ends_at FROM dim_session WHERE event_id = ? ORDER BY code", event_id)
        checks = self.rows(
            """
            SELECT max(collected_at) AS updated, min(checked_at) FILTER (scope <> 'season') AS checked
            FROM silver.provenance WHERE event_id = ?
            """,
            event_id,
        )[0]
        codes = [row["code"] for row in sessions]
        settled = sessions[-1]["ends_at"] + timedelta(days=self._settings.pipeline["cache"]["final_after_days"])
        return Partition(
            event_id=event_id,
            season=event["season"],
            race_start_utc=event["race_start_utc"],
            sessions=codes,
            status="final" if codes == ["Q", "R"] and checks["checked"] > settled else "provisional",
            data_updated_at=checks["updated"],
            checked_at=checks["checked"],
        )

    # Fichiers

    def event_files(self, event_id: str, report: QualityReport) -> dict[str, PublishedFile]:
        season = int(event_id.removeprefix("evt_")[:4])
        folder = f"seasons/{season}/{event_id}"
        files: dict[str, PublishedFile] = {f"{folder}/event.json": self._event(season, event_id, report)}
        for session in self.rows("SELECT session_id, code FROM dim_session WHERE event_id = ?", event_id):
            code, session_id = session["code"], session["session_id"]
            build = self._qualifying if code == "Q" else self._race
            files[f"{folder}/{code}/results.json"] = build(season, event_id, session_id)
            files[f"{folder}/{code}/laps.json"] = self._laps(season, event_id, session_id, code)
            files[f"{folder}/{code}/sectors.json"] = self._sectors(season, event_id, session_id, code)
            if code == "R":
                files[f"{folder}/R/strategy.json"] = self._strategy(season, event_id, session_id)
            if telemetry := self._telemetry(season, event_id, session_id):
                files[f"{folder}/{code}/telemetry.json"] = telemetry
            paths = {}
            for trace, is_requested in self._traces(season, event_id, code):
                name = f"{trace.driver_id}-{trace.lap}" if is_requested else trace.driver_id
                paths[trace.driver_id, trace.lap] = f"{code}/telemetry/{name}.json"
                files[f"{folder}/{paths[trace.driver_id, trace.lap]}"] = trace
            compared = PerformanceExporter(self._gold, self._settings).event_files(season, event_id, code, paths)
            files |= {f"{folder}/{code}/{name}": file for name, file in compared.items()}
        return files

    def _event(self, season: int, event_id: str, report: QualityReport) -> EventFile:
        event = self.rows("SELECT name, circuit_id FROM dim_event WHERE event_id = ?", event_id)[0]
        sessions = []
        for session in self.rows("SELECT * FROM dim_session WHERE event_id = ? ORDER BY starts_at", event_id):
            entries = self.rows(
                "SELECT * EXCLUDE (session_id) FROM fact_entry WHERE session_id = ? ORDER BY car_number",
                session["session_id"],
            )
            names = ("code", "starts_at", "ends_at", "utc_offset_min")
            sessions.append(
                {name: session[name] for name in names} | {"entries": entries, "weather": self._weather(session)}
            )
        counts = report.counts()
        return EventFile(
            **self.event_origin(event_id, "%"),
            notes=PACE_NOTES,
            season=season,
            event_id=event_id,
            **event,
            sessions=sessions,
            weekend=self.rows(
                "SELECT * EXCLUDE (event_id) FROM mart_weekend WHERE event_id = ? ORDER BY grid, driver_id", event_id
            ),
            teammates=self.rows(
                """
                SELECT s.code AS session, t.* EXCLUDE (session_id)
                FROM mart_teammates t JOIN dim_session s USING (session_id)
                WHERE s.event_id = ? ORDER BY session, constructor_id
                """,
                event_id,
            ),
            quality={
                "passed": counts["pass"],
                "not_tested": counts["not_tested"],
                "completeness_pct": report.completeness_pct,
                "warnings": [
                    f"{result.description} : {result.failed} écart(s) sur {result.tested}"
                    for result in report.results
                    if result.status == "warn"
                ],
            },
        )

    def _weather(self, session: dict[str, Any]) -> dict[str, Any]:
        """Relevés compris entre le début et la fin prévus de la séance."""
        row = self.rows(
            """
            SELECT count(*) AS readings, avg(is_raining::INTEGER) AS rain_share,
                [min(air_temperature_c), round(avg(air_temperature_c), 1), max(air_temperature_c)] AS air_temperature_c,
                [min(track_temperature_c), round(avg(track_temperature_c), 1), max(track_temperature_c)]
                    AS track_temperature_c
            FROM fact_weather WHERE session_id = ? AND recorded_at BETWEEN ? AND ?
            """,
            session["session_id"],
            session["starts_at"],
            session["ends_at"],
        )[0]
        for name in ("air_temperature_c", "track_temperature_c"):
            row[name] = None if None in row[name] else tuple(row[name])
        return row

    def _qualifying(self, season: int, event_id: str, session_id: str) -> QualifyingFile:
        gaps: dict[str, list[float | None]] = defaultdict(lambda: [None, None, None])
        deleted: dict[str, int] = defaultdict(int)
        for row in self.rows("SELECT * FROM mart_qualifying WHERE session_id = ?", session_id):
            gaps[row["driver_id"]][row["phase"] - 1] = row["gap_to_phase_best_pct"]
        for row in self.rows(
            "SELECT driver_id, count(*) AS n FROM fact_lap WHERE session_id = ? AND is_deleted GROUP BY ALL", session_id
        ):
            deleted[row["driver_id"]] = row["n"]
        reasons: dict[str, dict[str, str]] = defaultdict(dict)
        for row in self.rows(
            """SELECT split_part(record_key, '|', 2) AS driver_id, column_name, reason FROM silver.missing_value
            WHERE table_name = 'qualifying_result' AND starts_with(record_key, ?)""",
            session_id,
        ):
            reasons[row["driver_id"]][row["column_name"].removesuffix("_ms")] = row["reason"]
        results = [
            {
                "position": row["position"],
                "driver_id": row["driver_id"],
                "constructor_id": row["constructor_id"],
                "phases_ms": (row["q1_ms"], row["q2_ms"], row["q3_ms"]),
                "gaps_pct": tuple(gaps[row["driver_id"]]),
                "missing": reasons[row["driver_id"]],
                "deleted_laps": deleted[row["driver_id"]],
            }
            for row in self.rows(
                "SELECT * FROM fact_qualifying_result WHERE session_id = ? ORDER BY position", session_id
            )
        ]
        return QualifyingFile(**self.event_origin(event_id, "Q"), season=season, event_id=event_id, results=results)

    def _race(self, season: int, event_id: str, session_id: str) -> RaceFile:
        paces, stints, stops = {}, defaultdict(list), defaultdict(list)
        for row in self.rows(
            """SELECT driver_id, pace_laps AS laps, is_reliable, best_ms, gap_to_best_ms, mean_ms, median_ms, iqr_ms,
                detrended_stddev_ms FROM mart_race_pace WHERE session_id = ?""",
            session_id,
        ):
            paces[row.pop("driver_id")] = row
        for row in self.rows(
            """SELECT driver_id, stint_number AS number, compound, first_lap, last_lap, tyre_age_at_start_laps, pace_laps,
                median_ms, trend_ms_per_lap, trend_r2 FROM mart_stint WHERE session_id = ? ORDER BY number""",
            session_id,
        ):
            stints[row.pop("driver_id")].append(row)
        for row in self.rows(
            """SELECT driver_id, lap_number AS lap, pit_lane_ms, stationary_ms, track_status FROM fact_pit_stop
            WHERE session_id = ? ORDER BY lap""",
            session_id,
        ):
            stops[row.pop("driver_id")].append(row)
        results = [
            row | {"pace": paces[key], "stints": stints[key], "pit_stops": stops[key]}
            for row in self.rows(
                """SELECT position, position_text AS finish, driver_id, constructor_id, grid, laps, status, points,
                    total_time_ms FROM fact_race_result WHERE session_id = ? ORDER BY position""",
                session_id,
            )
            for key in [row["driver_id"]]
        ]
        origin = self.event_origin(event_id, "R")
        return RaceFile(**origin, notes=PACE_NOTES, season=season, event_id=event_id, results=results)

    def _laps(self, season: int, event_id: str, session_id: str, code: str) -> LapsFile:
        drivers = self.rows(
            """
            SELECT driver_id, list(lap_number ORDER BY lap_number) AS lap,
                list(lap_time_ms ORDER BY lap_number) AS time_ms, list(sector1_ms ORDER BY lap_number) AS sector1_ms,
                list(sector2_ms ORDER BY lap_number) AS sector2_ms, list(sector3_ms ORDER BY lap_number) AS sector3_ms,
                list(speed_trap_kmh ORDER BY lap_number) AS speed_trap_kmh,
                list(compound ORDER BY lap_number) AS compound,
                list(tyre_age_laps ORDER BY lap_number) AS tyre_age_laps,
                list(qualifying_phase ORDER BY lap_number) AS phase,
                list(track_status ORDER BY lap_number) AS track_status, list(is_in_lap ORDER BY lap_number) AS in_lap,
                list(is_out_lap ORDER BY lap_number) AS out_lap, list(is_deleted ORDER BY lap_number) AS deleted,
                list(pace_exclusion ORDER BY lap_number) AS pace_exclusion
            FROM fact_lap WHERE session_id = ? GROUP BY driver_id ORDER BY driver_id
            """,
            session_id,
        )
        notes = ["En course, OpenF1 surestime le premier tour de quelques dixièmes."] if code == "R" else []
        return LapsFile(
            **self.event_origin(event_id, code),
            notes=notes,
            season=season,
            event_id=event_id,
            session=code,
            drivers=drivers,
        )

    def _telemetry(self, season: int, event_id: str, session_id: str) -> TelemetryFile | None:
        comparison = self.rows("SELECT * FROM mart_telemetry_comparison WHERE session_id = ?", session_id)
        if not comparison:
            return None
        traces = self.rows(
            """
            SELECT t.driver_id, any_value(t.lap_number) AS lap, any_value(l.lap_time_ms) AS lap_time_ms,
                [any_value(l.sector1_ms), any_value(l.sector1_ms + l.sector2_ms)] AS sector_ends_ms,
                list(t.position ORDER BY t.point) AS position,
                list(round(t.elapsed_ms)::INTEGER ORDER BY t.point) AS elapsed_ms,
                list(round(t.speed_kmh, 1) ORDER BY t.point) AS speed_kmh,
                list(t.throttle_pct ORDER BY t.point) AS throttle_pct, list(t.brake_pct ORDER BY t.point) AS brake_pct,
                list(t.gear ORDER BY t.point) AS gear, list(round(t.x)::INTEGER ORDER BY t.point) AS x,
                list(round(t.y)::INTEGER ORDER BY t.point) AS y,
                list(CASE WHEN d.driver_b IS NULL THEN CASE WHEN t.in_gap THEN NULL ELSE 0 END
                    ELSE round(d.delta_ms)::INTEGER END ORDER BY t.point) AS delta_ms
            FROM fact_telemetry_trace t
            JOIN fact_lap l USING (session_id, driver_id, lap_number)
            LEFT JOIN mart_telemetry_delta d
                ON d.session_id = t.session_id AND d.driver_b = t.driver_id AND d.point = t.point
            WHERE t.session_id = ? GROUP BY t.driver_id ORDER BY lap_time_ms, t.driver_id
            """,
            session_id,
        )
        position = [round(value, 4) for value in traces[0]["position"]]
        for trace in traces:
            del trace["position"]
            trace["sector_ends_ms"] = [value for value in trace["sector_ends_ms"] if value is not None]
        drift = comparison[0]["drift_before_anchoring_ms"]
        return TelemetryFile(
            **self.event_origin(event_id, "Q%"),
            notes=TELEMETRY_NOTES,
            season=season,
            event_id=event_id,
            is_anchored_on_sectors=comparison[0]["is_anchored_on_sectors"],
            drift_before_anchoring_ms=None if drift is None else round(drift, 1),
            position=position,
            traces=traces,
        )

    def _sectors(self, season: int, event_id: str, session_id: str, code: str) -> SectorsFile:
        results = self.rows(
            """
            SELECT driver_id, [sector1_ms, sector2_ms, sector3_ms] AS sectors_ms,
                [sector1_gap_ms, sector2_gap_ms, sector3_gap_ms] AS gaps_ms, speed_trap_kmh, best_lap_ms,
                theoretical_best_ms, unrealised_ms
            FROM mart_sector WHERE session_id = ? ORDER BY best_lap_ms NULLS LAST, driver_id
            """,
            session_id,
        )
        origin = self.event_origin(event_id, code)
        return SectorsFile(
            **origin, notes=SECTOR_NOTES, season=season, event_id=event_id, session=code, results=results
        )

    def _strategy(self, season: int, event_id: str, session_id: str) -> StrategyFile:
        groups = self.rows(
            """SELECT * EXCLUDE (session_id) FROM mart_strategy_group WHERE session_id = ?
            ORDER BY drivers DESC, best_finish""",
            session_id,
        )
        drivers = self.rows(
            """SELECT s.* EXCLUDE (session_id, stints, position), d.stop_laps, d.neutralised_stops, d.places_vs_expected,
                d.relative_pace_pct
            FROM mart_strategy s JOIN mart_strategy_detail d USING (session_id, driver_id)
            WHERE session_id = ? ORDER BY s.position""",
            session_id,
        )
        origin = self.event_origin(event_id, "R")
        return StrategyFile(
            **origin, notes=STRATEGY_NOTES, season=season, event_id=event_id, groups=groups, drivers=drivers
        )

    def _traces(self, season: int, event_id: str, code: str) -> list[tuple[LapTraceFile, bool]]:
        """Un fichier par tour échantillonné, réduit aux mesures utiles. Le booléen signale un tour demandé."""
        limits, session_id = self._settings.pipeline, f"{event_id}_{code}"
        traces = []
        for lap in self.rows(
            """
            SELECT m.* EXCLUDE (session_id, intervals), [l.sector1_ms, l.sector1_ms + l.sector2_ms] AS sector_ends_ms,
                coalesce(t.is_requested, false) AS is_requested
            FROM mart_telemetry_lap m JOIN fact_lap l USING (session_id, driver_id, lap_number)
            JOIN silver.telemetry_lap t USING (session_id, driver_id, lap_number)
            WHERE session_id = ? ORDER BY m.lap_time_ms, driver_id
            """,
            session_id,
        ):
            rows = self.rows(
                """SELECT at_ms, position, estimated_distance_m AS distance_m, speed_kmh, throttle_pct, brake_pct, gear,
                    engine_rpm AS rpm, x, y FROM fact_telemetry_sample
                WHERE session_id = ? AND driver_id = ? AND lap_number = ? ORDER BY sample""",
                session_id,
                lap["driver_id"],
                lap["lap_number"],
            )
            places = [(row.pop("x"), row.pop("y")) for row in rows]
            samples = [AlignedSample(**row) for row in rows]
            chosen = select(
                samples,
                max_points=limits["telemetry"]["trace_max_points"],
                speed_tolerance_kmh=limits["telemetry"]["trace_speed_tolerance_kmh"],
                max_gap_ms=limits["quality"]["max_telemetry_gap_ms"],
            )
            kept = [samples[index] for index in chosen.indexes]
            driver_id, lap_number, lap_time_ms = (lap.pop(name) for name in ("driver_id", "lap_number", "lap_time_ms"))
            ends = [value for value in lap.pop("sector_ends_ms") if value is not None]
            is_requested = lap.pop("is_requested")
            scope = f"{code}:{driver_id}:{lap_number}" if is_requested else f"{code}:{driver_id}"
            traces.append(
                (
                    LapTraceFile(
                        **self.event_origin(event_id, scope),
                        notes=TRACE_NOTES,
                        season=season,
                        event_id=event_id,
                        session=code,
                        driver_id=driver_id,
                        lap=lap_number,
                        lap_time_ms=lap_time_ms,
                        sector_ends_ms=ends,
                        profile=lap,
                        reduction={
                            "received": len(samples),
                            "kept": len(kept),
                            "critical": chosen.critical,
                            "max_speed_error_kmh": round(chosen.max_speed_error_kmh, 2),
                            "max_time_error_ms": round(time_error(samples, chosen.indexes), 1),
                        },
                        at_ms=[round(sample.at_ms) for sample in kept],
                        position=[round(sample.position, 5) for sample in kept],
                        distance_m=[round(sample.distance_m) for sample in kept],
                        speed_kmh=[round(sample.speed_kmh, 1) for sample in kept],
                        **{
                            name: [getattr(sample, name) for sample in kept]
                            for name in ("throttle_pct", "brake_pct", "gear", "rpm")
                        },
                        x=[_whole(places[index][0]) for index in chosen.indexes],
                        y=[_whole(places[index][1]) for index in chosen.indexes],
                        gaps=[(round(start), round(end)) for start, end in chosen.gaps],
                    ),
                    is_requested,
                )
            )
        return traces


def _whole(value: float | None) -> int | None:
    return None if value is None else round(value)
