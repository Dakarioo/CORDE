"""Export des saisons, des index et des circuits.

Ces fichiers se recalculent tous ensemble à chaque publication : ils portent sur toutes les saisons chargées, donc une
nouvelle course peut en modifier plusieurs. Un contenu identique garde les mêmes octets et ne crée pas de version.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from corde.models.publication import (
    CircuitFile,
    CircuitsIndex,
    ConstructorsIndex,
    DriversIndex,
    MetricsFile,
    PublishedFile,
    SeasonConstructorsFile,
    SeasonDriversFile,
    SeasonFile,
    SeasonResultsFile,
    SeasonsIndex,
)
from corde.web_exports.performance import PerformanceExporter
from corde.web_exports.reader import GoldReader

SCOPE_NOTE = "Totaux des seules saisons chargées, indiquées dans `loaded_seasons` : ce n'est pas un palmarès complet."
TEAMMATE_NOTE = "Peu de courses communes : aucun écart entre coéquipiers ne se généralise."
CIRCUIT_NOTE = (
    "Les changements de tracé ne sont pas pris en compte : une évolution des temps n'est pas une mesure de progrès."
)
TEAM_NOTE = "Une écurie renommée reste une entité distincte : ses résultats ne s'ajoutent pas à ceux de l'ancienne."


class CatalogExporter(GoldReader):
    @property
    def seasons(self) -> list[int]:
        """Saisons dont le calendrier est connu."""
        return [row["season"] for row in self.rows("SELECT season FROM dim_season ORDER BY season")]

    def files(self, published: dict[str, list[str]]) -> dict[str, PublishedFile]:
        """`published` : séances publiées en détail, par Grand Prix."""
        seasons = self.seasons
        origin = self.season_origin(seasons)
        performance = PerformanceExporter(self._gold, self._settings)
        files: dict[str, PublishedFile] = {
            "metrics.json": self._metrics(origin),
            "seasons/index.json": self._seasons(origin, published),
            "drivers/index.json": self._drivers(origin, seasons),
            "constructors/index.json": self._constructors(origin, seasons),
            "circuits/index.json": self._circuits(origin, seasons),
        }
        if any(season["finished"] for season in files["seasons/index.json"].model_dump()["seasons"]):
            files["history/trends.json"] = performance.trends()
        for season in seasons:
            folder, season_origin = f"seasons/{season}", self.season_origin([season])
            files[f"{folder}/season.json"] = self._season(season_origin, season, published)
            files[f"{folder}/drivers.json"] = self._season_drivers(season_origin, season)
            files[f"{folder}/constructors.json"] = self._season_constructors(season_origin, season)
            files[f"{folder}/results.json"] = self._season_results(season_origin, season)
            files |= {f"{folder}/{name}": file for name, file in performance.season_files(season).items()}
        for circuit in self.rows("SELECT * FROM dim_circuit ORDER BY circuit_id"):
            files[f"circuits/{circuit['circuit_id']}.json"] = self._circuit(seasons, circuit)
        return files

    # Saisons

    def _season(self, origin: dict[str, Any], season: int, published: dict[str, list[str]]) -> SeasonFile:
        events = self.rows("SELECT * EXCLUDE (season) FROM dim_event WHERE season = ? ORDER BY race_start_utc", season)
        return SeasonFile(
            **origin,
            season=season,
            events=[event | {"sessions": published.get(event["event_id"], [])} for event in events],
            circuits=self.rows("SELECT * EXCLUDE (season) FROM silver.circuit WHERE season = ? ORDER BY 1", season),
            drivers=self.rows("SELECT * EXCLUDE (season) FROM silver.driver WHERE season = ? ORDER BY 1", season),
            constructors=self.rows(
                "SELECT * EXCLUDE (season) FROM silver.constructor WHERE season = ? ORDER BY 1", season
            ),
            driver_standings=self.rows(
                "SELECT * EXCLUDE (season) FROM silver.driver_standing WHERE season = ? ORDER BY position, driver_id",
                season,
            ),
            constructor_standings=self.rows(
                """SELECT constructor_id, position, points, wins, points_share_pct FROM mart_constructor_season
                WHERE season = ? ORDER BY position, constructor_id""",
                season,
            ),
        )

    def _season_drivers(self, origin: dict[str, Any], season: int) -> SeasonDriversFile:
        return SeasonDriversFile(
            **origin,
            notes=[TEAMMATE_NOTE],
            season=season,
            drivers=self.rows(
                """SELECT * EXCLUDE (season) FROM mart_driver_season WHERE season = ?
                ORDER BY championship_position NULLS LAST, driver_id""",
                season,
            ),
            teammates=self.rows(
                """SELECT * EXCLUDE (season) FROM mart_teammate_season WHERE season = ?
                ORDER BY constructor_id, races DESC, driver_a, driver_b""",
                season,
            ),
        )

    def _season_constructors(self, origin: dict[str, Any], season: int) -> SeasonConstructorsFile:
        rows = self.rows(
            "SELECT * FROM mart_constructor_season WHERE season = ? ORDER BY position NULLS LAST, constructor_id",
            season,
        )
        return SeasonConstructorsFile(**origin, season=season, constructors=rows)

    def _season_results(self, origin: dict[str, Any], season: int) -> SeasonResultsFile:
        sessions: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in self.rows(
            """SELECT event_id, session_code, driver_id, constructor_id, grid, position_text AS finish, outcome, points,
                status, laps, total_time_ms, fastest_lap_ms
            FROM fact_season_result WHERE season = ? ORDER BY event_id, session_code, position, driver_id""",
            season,
        ):
            sessions[row.pop("event_id"), row.pop("session_code")].append(row)
        listed = [{"event_id": key[0], "session": key[1], "results": rows} for key, rows in sessions.items()]
        qualifying, stops = defaultdict(list), defaultdict(list)
        for row in self.rows(
            """SELECT event_id, position, driver_id, constructor_id, [q1_ms, q2_ms, q3_ms] AS phases_ms, gap_pct
            FROM fact_season_qualifying WHERE season = ? ORDER BY event_id, position, driver_id""",
            season,
        ):
            qualifying[row.pop("event_id")].append(row)
        for row in self.rows(
            """SELECT event_id, driver_id, stop, lap, pit_lane_ms FROM silver.season_pit_stop WHERE season = ?
            ORDER BY event_id, lap, driver_id, stop""",
            season,
        ):
            stops[row.pop("event_id")].append(row)
        return SeasonResultsFile(
            **origin,
            season=season,
            sessions=listed,
            qualifying=[{"event_id": event, "results": rows} for event, rows in qualifying.items()],
            pit_stops=[{"event_id": event, "stops": rows} for event, rows in stops.items()],
        )

    # Index

    def _seasons(self, origin: dict[str, Any], published: dict[str, list[str]]) -> SeasonsIndex:
        rows = self.rows(
            """
            SELECT s.season, s.events, count(DISTINCT r.event_id) AS finished, s.first_race_utc, s.last_race_utc,
                (SELECT arg_min(driver_id, position) FROM silver.driver_standing d WHERE d.season = s.season)
                    AS leading_driver_id,
                (SELECT arg_min(constructor_id, position) FROM silver.constructor_standing c WHERE c.season = s.season)
                    AS leading_constructor_id
            FROM dim_season s LEFT JOIN fact_season_result r ON r.season = s.season AND r.session_code = 'R'
            GROUP BY ALL ORDER BY s.season
            """
        )
        for row in rows:
            row["detailed"] = sum(event.startswith(f"evt_{row['season']}") for event in published)
            row["is_complete"] = row["finished"] == row["events"]
        return SeasonsIndex(**origin, seasons=rows)

    def _drivers(self, origin: dict[str, Any], seasons: list[int]) -> DriversIndex:
        rows = self.rows(
            """
            SELECT d.driver_id, d.given_name, d.family_name, d.code, d.nationality, c.* EXCLUDE (driver_id)
            FROM mart_driver_career c JOIN dim_driver d USING (driver_id) ORDER BY d.family_name, d.driver_id
            """
        )
        return DriversIndex(**origin, notes=[SCOPE_NOTE], loaded_seasons=seasons, drivers=rows)

    def _constructors(self, origin: dict[str, Any], seasons: list[int]) -> ConstructorsIndex:
        history: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in self.rows("SELECT * FROM mart_constructor_season ORDER BY season, constructor_id"):
            history[row["constructor_id"]].append(row)
        rows = [
            row | {"seasons": history[row["constructor_id"]]}
            for row in self.rows("SELECT * FROM dim_constructor ORDER BY name, constructor_id")
        ]
        return ConstructorsIndex(**origin, notes=[SCOPE_NOTE, TEAM_NOTE], loaded_seasons=seasons, constructors=rows)

    def _circuits(self, origin: dict[str, Any], seasons: list[int]) -> CircuitsIndex:
        rows = self.rows(
            """
            SELECT c.*, count(m.event_id) AS editions, max(m.season) AS last_season
            FROM dim_circuit c LEFT JOIN mart_circuit_event m USING (circuit_id)
            GROUP BY ALL ORDER BY c.name, c.circuit_id
            """
        )
        return CircuitsIndex(**origin, loaded_seasons=seasons, circuits=rows)

    def _circuit(self, seasons: list[int], circuit: dict[str, Any]) -> CircuitFile:
        key = circuit["circuit_id"]

        def table(name: str, order: str) -> list[dict[str, Any]]:
            return self.rows(f"SELECT * EXCLUDE (circuit_id) FROM {name} WHERE circuit_id = ? ORDER BY {order}", key)

        profiles = table("mart_circuit_profile", "season, event_id")
        return CircuitFile(
            **self.season_origin(seasons, [row["event_id"] for row in profiles]),
            notes=[SCOPE_NOTE, CIRCUIT_NOTE],
            circuit=circuit,
            loaded_seasons=seasons,
            editions=table("mart_circuit_event", "season, event_id"),
            drivers=table("mart_circuit", "points DESC, driver_id"),
            constructors=table("mart_constructor_circuit", "points DESC, constructor_id"),
            profiles=profiles,
        )

    def _metrics(self, origin: dict[str, Any]) -> MetricsFile:
        """Dans la chaîne historique, F1DB tient la place que `config/metrics.toml` donne à Jolpica."""
        is_history = {source.provider for source in origin["provenance"].sources} == {"f1db"}
        stands_for = {"jolpica": "f1db"} if is_history else {}
        return MetricsFile(
            **origin,
            metrics=[
                {"id": name, **text, "sources": [stands_for.get(source, source) for source in text["sources"]]}
                for name, text in self._settings.metrics.items()
            ],
        )
