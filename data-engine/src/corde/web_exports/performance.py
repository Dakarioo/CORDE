"""Exports des comparaisons. Les mêmes calculs que `PerformanceEngine`, sans aucune formule propre à l'export.

On publie des données atomiques et un index : n'importe quelle comparaison de deux pilotes ou de deux tours se fait à
partir de là. Seuls les intervalles, coûteux, sont calculés d'avance, pour les coéquipiers.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from corde.models.publication import (
    PublishedFile,
    RacePaceFile,
    SeasonPerformanceFile,
    SeasonStrategiesFile,
    SeasonTeammatesFile,
    StintsFile,
    TelemetryIndexFile,
    TrendsFile,
)
from corde.performance import Analysis, NoData, PerformanceEngine

PER_EVENT = (
    "constructor_id", "qualifying_position", "qualifying_gap_pct", "grid", "rank", "outcome", "common_points",
    "relative_pace_pct",
)  # fmt: skip


class PerformanceExporter(PerformanceEngine):
    # Grand Prix

    def event_files(
        self, season: int, event_id: str, session: str, paths: dict[tuple[str, int], str]
    ) -> dict[str, Any]:
        """Fichiers d'une séance, par chemin relatif à son dossier. `paths` : tracé publié de chaque tour."""
        files: dict[str, PublishedFile] = {}
        if paths:
            files["telemetry/index.json"] = self._telemetry_index(season, event_id, session, paths)
        if session == "R":
            files["pace.json"] = self._pace(season, event_id)
            files["stints.json"] = self._stints(season, event_id)
        return files

    def _telemetry_index(
        self, season: int, event_id: str, session: str, paths: dict[tuple[str, int], str]
    ) -> TelemetryIndexFile:
        session_id = f"{event_id}_{session}"
        clocks = {
            (row["driver_id"], row["lap_number"]): row
            for row in self.rows("SELECT * FROM fact_telemetry_clock WHERE session_id = ?", session_id)
        }
        laps = []
        for row in self.rows(
            """SELECT driver_id, lap_number, m.lap_time_ms, coalesce(t.is_requested, false) AS is_requested,
                (SELECT bool_and(is_consistent) FROM mart_telemetry_sector s WHERE (s.session_id, s.driver_id,
                    s.lap_number) = (m.session_id, m.driver_id, m.lap_number)) AS is_distance_consistent
            FROM mart_telemetry_lap m JOIN silver.telemetry_lap t USING (session_id, driver_id, lap_number)
            WHERE session_id = ? ORDER BY m.lap_time_ms, driver_id""", session_id,
        ):  # fmt: skip
            key = (row["driver_id"], row["lap_number"])
            clock = clocks.get(key)
            zones, shares, profile = self.driving(session_id, *key)
            laps.append(
                {
                    "driver_id": key[0], "lap": key[1], "lap_time_ms": row["lap_time_ms"], "path": paths[key],
                    "is_requested": row["is_requested"], "is_distance_consistent": row["is_distance_consistent"],
                    "clock_offset_ms": clock and round(clock["offset_ms"], 1),
                    "clock_spread_ms": clock and round(clock["spread_ms"], 1),
                    "profile": profile, "braking_zones": zones,
                    "gear_share_pct": _shares(shares, "gear"), "speed_share_pct": _shares(shares, "speed_band"),
                }
            )  # fmt: skip
        return TelemetryIndexFile(
            **self.event_origin(event_id, f"{session}%"),
            notes=[
                "Un écart entre deux tours est mesuré aux fins de secteur et à l'arrivée, estimé entre elles : lire "
                "`uncertainty` avant de commenter une différence de quelques centièmes.",
                "Le début d'un freinage n'est connu qu'à une mesure près, soit environ un quart de seconde.",
            ],
            season=season,
            event_id=event_id,
            session=session,
            uncertainty=self.uncertainty(session_id),
            laps=laps,
        )

    def _pace(self, season: int, event_id: str) -> RacePaceFile:
        analysis = self.analyze_race_pace(event_id)
        laps = {
            row.pop("driver_id"): row
            for row in self.rows(
                """SELECT driver_id, list(lap_number ORDER BY lap_number) AS lap,
                    list(round(relative_pct, 3) ORDER BY lap_number) AS relative_pct,
                    list(exclusion ORDER BY lap_number) AS exclusion
                FROM fact_pace_lap WHERE session_id = ? GROUP BY driver_id""", f"{event_id}_R",
            )
        }  # fmt: skip
        hidden = {"is_reliable", "conditions", "best_ms", "race_pace_rank", "qualifying_position", "autocorrelation"}
        return RacePaceFile(
            **self.event_origin(event_id, "R"), **_method(analysis), season=season, event_id=event_id,
            drivers=[
                {name: value for name, value in row.items() if name not in hidden} | laps[row["driver_id"]]
                for row in analysis.results["drivers"]
            ],
            teammates=analysis.results["teammates"],
            excluded_laps=[{"reason": item.reason, "count": item.count} for item in analysis.exclusions],
        )  # fmt: skip

    def _stints(self, season: int, event_id: str) -> StintsFile:
        analysis = self.analyze_stints(event_id)
        stints = [{name: value for name, value in row.items() if name != "laps"} for row in analysis.results["stints"]]
        return StintsFile(
            **self.event_origin(event_id, "R"), **_method(analysis), season=season, event_id=event_id,
            **analysis.results | {"stints": stints},
        )  # fmt: skip

    # Saisons

    def season_files(self, season: int) -> dict[str, PublishedFile]:
        origin = self.season_origin([season], self.detailed_events([season]))
        try:
            analysis = self.analyze_season(season)
        except NoData:  # aucune course disputée
            return {}
        common = {**origin, **_method(analysis), "season": season}
        expectation = self.rows("SELECT * EXCLUDE (season) FROM mart_grid_expectation WHERE season = ?", season)
        return {
            "performance.json": self._performance(common, season),
            "teammates.json": self._teammates(common, season),
            "strategies.json": SeasonStrategiesFile(
                **common, by_stops=analysis.results["strategies_by_stops"],
                grid_expectation=expectation[0] if expectation else None,
            ),
        }  # fmt: skip

    def _performance(self, common: dict[str, Any], season: int) -> SeasonPerformanceFile:
        rows = self.rows("SELECT * FROM mart_driver_event WHERE season = ? ORDER BY event_id, driver_id", season)
        events = list(dict.fromkeys(row["event_id"] for row in rows))
        by_driver: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
        for row in rows:
            by_driver[row["driver_id"]][row["event_id"]] = row
        return SeasonPerformanceFile(
            **common,
            events=events,
            points_scale=self._settings.pipeline["comparison"]["points_scale"],
            drivers=[
                {"driver_id": driver}
                | {name: [found[event][name] if event in found else None for event in events] for name in PER_EVENT}
                for driver, found in sorted(by_driver.items())
            ],
        )

    def _teammates(self, common: dict[str, Any], season: int) -> SeasonTeammatesFile:
        duels = []
        for row in self.rows(
            "SELECT DISTINCT constructor_id FROM mart_teammate_season WHERE season = ? ORDER BY 1", season
        ):
            try:
                analysis = self.compare_teammates(season, row["constructor_id"])
            except NoData:  # l'un des deux n'a jamais pris le départ avec l'autre
                continue
            for pair in analysis.results["pairs"]:
                duel = pair["head_to_head"]
                duels.append(
                    row | {
                        "driver_a": pair["driver_a"], "driver_b": pair["driver_b"], "races": pair["summary"]["a"]["races"],
                        **{f"{name}_{side}_ahead": duel[name][f"{side}_ahead"] for name in duel for side in ("a", "b")},
                        "qualifying_delta_pct": pair["qualifying_delta_pct"],
                        "race_pace_delta_pct": pair["race_pace_delta_pct"],
                    }
                )  # fmt: skip
        return SeasonTeammatesFile(**common, duels=duels)

    def trends(self) -> TrendsFile:
        analysis = self.analyze_history()
        seasons = analysis.scope["seasons"]
        return TrendsFile(
            **self.season_origin(seasons, self.detailed_events(seasons)), **_method(analysis), seasons=seasons,
            incomplete=[text for text in analysis.warnings if text.startswith("Saison")],
            **{
                f"{name}s": self.rows(f"SELECT * FROM mart_{name}_trend ORDER BY season, {name}_id")
                for name in ("driver", "constructor")
            },
        )  # fmt: skip


def _method(analysis: Analysis) -> dict[str, Any]:
    return {
        "notes": analysis.warnings, "method": analysis.method, "calculation_version": analysis.calculation_version,
    }  # fmt: skip


def _shares(rows: list[dict[str, Any]], dimension: str) -> dict[str, float]:
    return {str(row["bucket"]): row["share_pct"] for row in rows if row["dimension"] == dimension}
