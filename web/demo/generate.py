"""Fabrique le jeu de démonstration du site : championnat simulé, puis moteur réel.

La simulation écrit des tables Silver au schéma exact du moteur. Gold, contrôles de qualité, exports et publication sont
ensuite ceux de `data-engine`, sans modification : le site lit donc de vrais contrats, avec de vraies incertitudes,
calculés sur des données inventées.

    ../data-engine/.venv/Scripts/python.exe demo/generate.py

Même graine, mêmes fichiers : une seconde exécution ne change rien.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from datetime import UTC, date, datetime, timedelta
from functools import cached_property
from pathlib import Path
from random import Random

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "data-engine" / "src")]

from race import Car, Qualifier, form, qualify, run  # noqa: E402
from track import SECTORS, Lap, Style, Track, measure, solve  # noqa: E402
from world import CALENDAR, CIRCUITS, DRIVERS, LINE_UPS, POINTS, SEED, SPRINT_POINTS, SWAP, TEAMS, Race  # noqa: E402

from corde.analytics.gold import build_gold, connect  # noqa: E402
from corde.config import Settings  # noqa: E402
from corde.models.silver import TABLES  # noqa: E402
from corde.performance.commands import run_analysis  # noqa: E402
from corde.performance.engine import PerformanceEngine  # noqa: E402
from corde.quality.checks import run_checks, run_season_checks  # noqa: E402
from corde.storage.lake import Lake  # noqa: E402
from corde.web_exports import release  # noqa: E402
from corde.web_exports.catalog import CatalogExporter  # noqa: E402
from corde.web_exports.event import EventExporter  # noqa: E402

WORK = Path(tempfile.gettempdir()) / "corde-demo"  # hors du site : Vite surveille le sien
TARGET = HERE.parent / "public" / "data" / "demo" / "v1"
FIXTURES = HERE.parent / "tests" / "fixtures" / "analyses.json"
STAMP = datetime(2043, 9, 14, 6, tzinfo=UTC)
TELEMETRY_DRIVERS = 6
ATTRIBUTION = "Données synthétiques CORDE : championnat fictif, simulé pour la démonstration"
DISCLAIMER = (
    "Championnat fictif. Les pilotes, les écuries, les circuits, les années et les résultats sont inventés ; toute "
    "ressemblance serait fortuite. Projet personnel, sans lien avec un championnat ou une écurie existants."
)
SOURCE = f"""[demo]
base_url = "https://github.com/Dakarioo/CORDE"
documentation = "https://github.com/Dakarioo/CORDE/tree/main/web/demo"
rate_limits = [[1, 1.0]]
timeout_s = 1.0
licence = "CC0 1.0"
licence_url = "https://creativecommons.org/publicdomain/zero/1.0/deed.fr"
attribution = "{ATTRIBUTION}"
public_redistribution = true
redistribution = "Données inventées par le projet, sans fournisseur."
"""


def prepare() -> Settings:
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.copytree(HERE.parents[1] / "data-engine" / "config", WORK / "config")
    (WORK / "config" / "sources.toml").write_text(SOURCE, encoding="utf-8", newline="\n")
    pipeline = WORK / "config" / "pipeline.toml"
    text = pipeline.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^first_season = \d+", f"first_season = {min(CALENDAR)}", text)
    pipeline.write_text(text, encoding="utf-8", newline="\n")
    return Settings(root=WORK, data_dir=WORK / "data", publication_dir=WORK / "publication")


class Writer:
    def __init__(self, settings: Settings) -> None:
        self.lake = Lake(settings.silver_dir)

    def __call__(self, name: str, rows: list[dict], season: int, event: str | None = None) -> None:
        frame = pl.DataFrame(rows, schema=TABLES[name].schema, orient="row")
        self.lake.write(name, frame, season=season, event=event)


def line_up(season: int, manche: int) -> list[tuple[str, str]]:
    entries = [(driver, team) for team, drivers in LINE_UPS[season].items() for driver in drivers]
    year, team, before, after, since = SWAP
    if season == year and manche >= since:
        entries = [(after if driver == before else driver, name) for driver, name in entries]
    return entries


def start_of(season: int, race: Race) -> datetime:
    return datetime.strptime(f"{season}{race.day}", "%Y%m%d").replace(hour=13, tzinfo=UTC)


def ids(driver: str, team: str) -> dict[str, str]:
    return {"driver_id": f"drv_{driver}", "constructor_id": f"con_{team}"}


def main() -> None:
    if "--reuse" in sys.argv:  # mise au point des exports : garde la simulation et Gold de l'exécution précédente
        shutil.rmtree(WORK / "publication", ignore_errors=True)
        settings = Settings(root=WORK, data_dir=WORK / "data", publication_dir=WORK / "publication")
        return publish(settings, [f"evt_{y}{race.day}" for y, races in CALENDAR.items() for race in races if race.is_run])
    settings = prepare()
    write = Writer(settings)
    tracks = {name: Track.build(circuit) for name, circuit in CIRCUITS.items()}
    published: list[str] = []
    for season, races in CALENDAR.items():
        results, qualifyings, points = [], [], {}
        for manche, race in enumerate(races, 1):
            if not race.is_run:
                continue
            event = f"evt_{season}{race.day}"
            weekend = Weekend(write, season, manche, race, tracks[race.circuit])
            results += weekend.season_results
            qualifyings += weekend.season_qualifying
            published.append(event)
        for line in results:
            for key in (line["driver_id"], line["constructor_id"]):
                score, wins = points.get(key, (0.0, 0))
                won = line["session_code"] == "R" and line["position_text"] == "1"
                points[key] = (score + line["points"], wins + won)
        write_season(write, season, races, results, qualifyings, points)
    build_gold(settings)
    publish(settings, published)


def write_season(write: Writer, season: int, races: list[Race], results: list, qualifyings: list, points: dict) -> None:
    drivers = sorted({name for manche in range(1, len(races) + 1) for name, _ in line_up(season, manche)})
    circuits = sorted({race.circuit for race in races})

    def standing(prefix: str, key: str) -> list[dict]:
        ranked = sorted((name for name in points if name.startswith(prefix)), key=lambda n: (-points[n][0], -points[n][1]))
        return [
            {"season": season, key: name, "position": rank, "points": points[name][0], "wins": points[name][1]}
            for rank, name in enumerate(ranked, 1)
        ]

    write("circuit", [
        {"season": season, "circuit_id": f"cir_{name}", "name": c.name, "locality": c.locality, "country": c.country,
         "latitude": c.place[0], "longitude": c.place[1]} for name in circuits for c in [CIRCUITS[name]]], season)
    write("driver", [
        {"season": season, "driver_id": f"drv_{name}", "given_name": d.given, "family_name": d.family, "code": d.code,
         "date_of_birth": date.fromisoformat(d.born), "nationality": d.country}
        for name in drivers for d in [DRIVERS[name]]], season)
    write("constructor", [
        {"season": season, "constructor_id": f"con_{name}", "name": TEAMS[name][0], "nationality": TEAMS[name][1]}
        for name in sorted(LINE_UPS[season])], season)
    write("event", [
        {"event_id": f"evt_{season}{race.day}", "season": season, "round": manche, "name": CIRCUITS[race.circuit].event,
         "circuit_id": f"cir_{race.circuit}", "race_start_utc": start_of(season, race), "has_sprint": race.sprint,
         "qualifying_start_utc": start_of(season, race) - timedelta(hours=22)} for manche, race in enumerate(races, 1)],
        season)
    write("season_result", results, season)
    write("season_qualifying", qualifyings, season)
    write("driver_standing", standing("drv_", "driver_id"), season)
    write("constructor_standing", standing("con_", "constructor_id"), season)
    write("season_provenance", [
        {"season": season, "provider": "demo", "resource": "championnat", "record_count": len(results),
         "collected_at": STAMP, "checked_at": STAMP}], season)  # fmt: skip


class Weekend:
    """Un Grand Prix : simulation, puis écriture de toutes ses tables."""

    def __init__(self, write: Writer, season: int, manche: int, race: Race, track: Track) -> None:
        self.write, self.season, self.race, self.track = write, season, race, track
        self.circuit = CIRCUITS[race.circuit]
        self.event = f"evt_{season}{race.day}"
        self.rng = Random(f"{SEED}-{self.event}")
        self.missing: list[dict] = []
        self.tables: dict[str, list[dict]] = {name: [] for name, table in TABLES.items() if table.scope == "event"}
        entries = line_up(season, manche)
        level = form(season, entries, self.rng)
        best = min(level.values())
        level = {driver: value - best for driver, value in level.items()}
        # Les voitures progressent un peu d'une saison à l'autre.
        base = solve(track, Style()).time_ms * (1 - 0.003 * (season - 2041)) * (1.13 if race.wet else 1)
        self.season_results: list[dict] = []
        self.season_qualifying: list[dict] = []
        ranking = qualify(entries, level, base, self.rng)
        if race.has_qualifying:
            self._qualifying(ranking, base)
        grid = [(car.driver, car.team) for car in ranking]
        if self.rng.random() < 0.5:  # pénalité sur la grille : trois places
            index = self.rng.randrange(2, 9)
            grid.insert(index + 3, grid.pop(index))
        if race.sprint:
            self._sprint(grid, level)
        absent = grid.pop() if race.day == "0922" else None  # forfait avant le départ
        dry = base / 1.13 if race.wet else base
        self._race(run(race, self.circuit, grid, level, dry, SECTORS, self.rng), absent)
        if race.has_qualifying:
            self._telemetry(ranking)
        self._sessions()
        for name, rows in self.tables.items():
            if name == "missing_value":
                rows = [{"event_id": self.event, "rule": "simulation", **row} for row in self.missing]
            write(name, rows, season, self.event)

    def _explain(self, table: str, key: str, column: str, reason: str) -> None:
        self.missing.append({"table_name": table, "record_key": key, "column_name": column, "reason": reason})

    def _entries(self, session: str, crew: list[tuple[str, str]]) -> None:
        self.tables["entry"] += [
            {"session_id": session, **ids(driver, team), "car_number": DRIVERS[driver].number,
             "code": DRIVERS[driver].code} for driver, team in crew
        ]  # fmt: skip

    def _qualifying(self, ranking: list[Qualifier], base: float) -> None:
        session, start = f"{self.event}_Q", start_of(self.season, self.race) - timedelta(hours=22)
        self._entries(session, [(car.driver, car.team) for car in ranking])
        message = 0
        for car in ranking:
            times = {f"q{phase}_ms": car.best[phase - 1] for phase in (1, 2, 3)}
            row = {**ids(car.driver, car.team), "position": car.position, **times}
            self.season_qualifying.append({"season": self.season, "event_id": self.event, **row})
            self.tables["qualifying_result"].append({"session_id": session, **row})
            for column, value in times.items():
                if value is None:
                    self._explain("qualifying_result", f"{session}|drv_{car.driver}", column, "not_applicable")
            clock, phase, stint, age = start + timedelta(seconds=self.rng.uniform(40, 300)), 1, 1, 0
            first = 1
            for number, lap in enumerate(car.laps, 1):
                if lap.is_out and number > 1:  # nouveau train à chaque sortie
                    self._stint(session, car.driver, stint, "SOFT", first, number - 1, 0)
                    stint, age, first = stint + 1, 0, number
                    clock += timedelta(seconds=self.rng.uniform(150, 260))
                if lap.phase != phase:
                    phase = lap.phase
                    clock = max(clock, start + timedelta(minutes=23 * (phase - 1), seconds=self.rng.uniform(30, 200)))
                self._lap(session, car.driver, number, clock, lap.time_ms, self._split(lap.time_ms), "SOFT", age, stint,
                          phase=phase, is_out=lap.is_out, is_in=lap.is_in, is_deleted=lap.is_deleted,
                          trap=lap.is_out or lap.is_in)  # fmt: skip
                if lap.is_deleted:
                    message += 1
                    info = DRIVERS[car.driver]
                    at = clock + timedelta(milliseconds=lap.time_ms + 20_000)
                    text = f"CAR {info.number} ({info.code}) LAP TIME DELETED - TRACK LIMITS LAP {number}"
                    self._message(session, message, at, "Other", text)
                    self.tables["deleted_lap"].append(
                        {"session_id": session, "message_number": message, "driver_id": f"drv_{car.driver}",
                         "fia_lap_number": number, "lap_number": number, "method": "time"})  # fmt: skip
                clock += timedelta(milliseconds=lap.time_ms)
                age += 1
            self._stint(session, car.driver, stint, "SOFT", first, len(car.laps), 0)

    def _split(self, time_ms: int) -> tuple[int, int, int]:
        first = round(time_ms * self.shares[0] * (1 + self.rng.gauss(0, 0.0014)))
        second = round(time_ms * (self.shares[1] - self.shares[0]) * (1 + self.rng.gauss(0, 0.0014)))
        return first, second, time_ms - first - second

    @cached_property
    def shares(self) -> tuple[float, float]:
        """Part du temps écoulée à chaque ligne de chronométrage, pour une voiture de référence."""
        reference = solve(self.track, Style())
        ends = reference.sector_ends_ms
        return ends[0] / reference.time_ms, ends[1] / reference.time_ms

    def _stint(self, session: str, driver: str, number: int, compound: str, first: int, last: int, age: int) -> None:
        self.tables["stint"].append(
            {"session_id": session, "driver_id": f"drv_{driver}", "stint_number": number, "compound": compound,
             "first_lap": first, "last_lap": last, "tyre_age_at_start_laps": age})  # fmt: skip

    def _message(self, session: str, number: int, at: datetime, category: str, text: str, lap: int | None = None) -> None:
        self.tables["race_control"].append(
            {"session_id": session, "message_number": number, "recorded_at": at, "category": category,
             "scope": "Track", "lap_number": lap, "message": text})  # fmt: skip

    def _lap(self, session: str, driver: str, number: int, clock: datetime, time_ms: int, sectors: tuple, compound: str,
             age: int, stint: int, *, phase: int | None = None, is_out: bool = False, is_in: bool = False,
             is_deleted: bool = False, status: str = "green", trap: bool = False) -> None:  # fmt: skip
        key = f"{session}|drv_{driver}|{number}"
        slow = trap or status != "green"
        self.tables["lap"].append({
            "session_id": session, "driver_id": f"drv_{driver}", "lap_number": number, "started_at": clock,
            "lap_time_ms": time_ms, "sector1_ms": sectors[0], "sector2_ms": sectors[1], "sector3_ms": sectors[2],
            "speed_trap_kmh": None if slow else round(self.rng.gauss(318, 4)), "is_out_lap": is_out, "is_in_lap": is_in,
            "is_deleted": is_deleted, "track_status": status, "qualifying_phase": phase, "compound": compound,
            "tyre_age_laps": age, "stint_number": stint,
        })  # fmt: skip
        if slow:
            self._explain("lap", key, "speed_trap_kmh", "absent")

    def _sprint(self, grid: list[tuple[str, str]], level: dict[str, float]) -> None:
        order = sorted(grid, key=lambda entry: level[entry[0]] + self.rng.gauss(0, 0.22))
        for place, (driver, team) in enumerate(order, 1):
            self.season_results.append({
                "season": self.season, "event_id": self.event, "session_code": "S", **ids(driver, team),
                "position": place, "position_text": str(place), "grid": grid.index((driver, team)) + 1, "laps": 12,
                "status": "Finished", "points": float(SPRINT_POINTS[place - 1] if place <= 8 else 0),
            })  # fmt: skip

    def _race(self, cars: list[Car], absent: tuple[str, str] | None) -> None:
        session, start = f"{self.event}_R", start_of(self.season, self.race)
        self._entries(session, [(car.driver, car.team) for car in cars])
        order = sorted(cars, key=lambda car: car.position)
        fastest = {car.driver: min(car.laps[1:] or car.laps, key=lambda lap: lap.time_ms) for car in cars}
        for car in order:
            points = float(POINTS[car.position - 1]) if car.position_text.isdigit() and car.position <= 10 else 0.0
            line = {**ids(car.driver, car.team), "position": car.position, "position_text": car.position_text,
                    "grid": car.grid, "laps": len(car.laps), "status": car.status, "points": points,
                    "total_time_ms": car.total_ms, "fastest_lap_ms": fastest[car.driver].time_ms}  # fmt: skip
            self.season_results.append({"season": self.season, "event_id": self.event, "session_code": "R", **line})
            self.tables["race_result"].append(
                {"session_id": session, **line, "fastest_lap_number": fastest[car.driver].number})
            if car.total_ms is None:
                self._explain("race_result", f"{session}|drv_{car.driver}", "total_time_ms", "not_applicable")
            clock = start
            for lap in car.laps:
                self._lap(session, car.driver, lap.number, clock, lap.time_ms, lap.sectors, lap.compound, lap.age,
                          lap.stint, status=lap.status, is_out=lap.is_out, is_in=lap.is_in)  # fmt: skip
                clock += timedelta(milliseconds=lap.time_ms)
                for stop in car.stops:
                    if stop.lap == lap.number:
                        # `source` désigne la voie de collecte imitée : les contrôles du moteur n'en connaissent que deux.
                        self.tables["pit_stop"].append(
                            {"session_id": session, "driver_id": f"drv_{car.driver}", "lap_number": stop.lap,
                             "recorded_at": clock + timedelta(milliseconds=round(0.66 * stop.lane_ms)),
                             "pit_lane_ms": stop.lane_ms, "stationary_ms": stop.still_ms,
                             "reference_pit_lane_ms": stop.lane_ms, "track_status": stop.status, "source": "openf1"})  # fmt: skip
            for number, (compound, first, last, age) in enumerate(car.stints, 1):
                self._stint(session, car.driver, number, compound, first, last, age)
        if absent:
            line = {**ids(*absent), "position": len(cars) + 1, "position_text": "W", "grid": len(cars) + 1, "laps": 0,
                    "status": "Withdrew", "points": 0.0}  # fmt: skip
            self.season_results.append({"season": self.season, "event_id": self.event, "session_code": "R", **line})
            self.tables["race_result"].append({"session_id": session, **line})
            for column in ("total_time_ms", "fastest_lap_number", "fastest_lap_ms"):
                self._explain("race_result", f"{session}|drv_{absent[0]}", column, "not_applicable")
        clocks = {car.driver: 0 for car in cars}
        for number in range(1, max(len(car.laps) for car in cars) + 1):
            running = [car for car in cars if len(car.laps) >= number]
            for car in running:
                clocks[car.driver] += car.laps[number - 1].time_ms
            for place, car in enumerate(sorted(running, key=lambda car: clocks[car.driver]), 1):
                self.tables["lap_reference"].append(
                    {"session_id": session, "driver_id": f"drv_{car.driver}", "lap_number": number,
                     "lap_time_ms": car.laps[number - 1].time_ms, "position": place})  # fmt: skip
        leader = order[0]
        clock, message = start, 0
        for lap in leader.laps:
            before = leader.laps[lap.number - 2].status if lap.number > 1 else "green"
            if lap.status != before:
                message += 1
                label = {"sc": "SAFETY CAR DEPLOYED", "vsc": "VSC DEPLOYED", "green": "GREEN LIGHT"}[lap.status]
                self._message(session, message, clock, "SafetyCar", label, lap.number)
            clock += timedelta(milliseconds=lap.time_ms)

    def _telemetry(self, ranking: list[Qualifier]) -> None:
        """Meilleur tour des six premiers, plus deux tours de course du premier et du deuxième."""
        fastest = {row["driver_id"]: row for row in self.tables["qualifying_result"]}
        featured = [f"drv_{car.driver}" for car in sorted(ranking, key=lambda car: car.position)[:TELEMETRY_DRIVERS]]
        jobs = []
        for driver in featured:
            row = fastest[driver]
            best = min(value for value in (row["q1_ms"], row["q2_ms"], row["q3_ms"]) if value)
            jobs.append((f"{self.event}_Q", driver, best, True))
        winners = [row["driver_id"] for row in self.tables["race_result"][:2]]
        for driver in winners:
            laps = [row for row in self.tables["lap"] if row["session_id"].endswith("_R") and row["driver_id"] == driver]
            clean = [row for row in laps if row["lap_number"] > 1 and row["track_status"] == "green"
                     and not row["is_in_lap"] and not row["is_out_lap"]]  # fmt: skip
            for place in (0.3, 0.8):
                row = clean[int(place * len(clean))]
                jobs.append((f"{self.event}_R", driver, row["lap_time_ms"], False))
        for index, (session, driver, time_ms, is_featured) in enumerate(jobs):
            row = next(row for row in self.tables["lap"] if row["session_id"] == session and row["driver_id"] == driver
                       and row["lap_time_ms"] == time_ms)  # fmt: skip
            self._trace(row, driver, is_featured, index)

    def _style(self, driver: str) -> Style:
        """Caractère stable d'un pilote d'un Grand Prix à l'autre ; petites différences virage par virage."""
        habit, day = Random(f"{SEED}-{driver}"), self.rng
        count = len(self.circuit.corners)
        return Style(
            grip=1 + habit.gauss(0, 0.010) + day.gauss(0, 0.004),
            power=1 + habit.gauss(0, 0.012) + day.gauss(0, 0.004),
            braking=1 + habit.gauss(0, 0.045) + day.gauss(0, 0.015),
            corners=[1 + day.gauss(0, 0.030) for _ in range(count)],
        )

    def _trace(self, row: dict, driver: str, is_featured: bool, index: int) -> None:
        lap: Lap = solve(self.track, self._style(driver), row["lap_time_ms"])
        first, second = lap.sector_ends_ms
        # Les secteurs du chronométrage sont ceux du tour simulé : télémétrie et chronos racontent la même histoire.
        row |= {"sector1_ms": first, "sector2_ms": second - first, "sector3_ms": row["lap_time_ms"] - second}
        kmh = max(lap.speeds) * 3.6
        row["speed_trap_kmh"] = round(kmh - self.rng.uniform(2, 8))
        self.missing = [item for item in self.missing
                        if item["record_key"] != f"{row['session_id']}|{driver}|{row['lap_number']}"]  # fmt: skip
        options: dict = {"late_ms": self.rng.gauss(0, 90)}
        time_ms = row["lap_time_ms"]
        if is_featured and index == 2:
            options["gap"] = (0.43 * time_ms, 0.43 * time_ms + 2400)
        if is_featured and index == 3:
            options["frozen"] = (0.62 * time_ms, 0.62 * time_ms + 1100)
        if is_featured and index == 5 and self.race.sprint:  # capteur mal étalonné sur le deuxième secteur
            options["bias"] = (first, second, 0.955)
        car, places = measure(lap, self.rng, **options)
        key = {"session_id": row["session_id"], "driver_id": driver, "lap_number": row["lap_number"]}
        self.tables["telemetry_lap"].append({**key, "is_featured": is_featured, "is_requested": not is_featured})
        scope = f"{row['session_id'][-1]}:{driver}" + ("" if is_featured else f":{row['lap_number']}")
        self.tables["provenance"].append(self._origin(scope, len(car)))
        for at, (speed, rpm, gear, throttle, brake) in car:
            self.tables["telemetry_car"].append(
                {**key, "recorded_at": row["started_at"] + timedelta(milliseconds=at), "speed_kmh": speed,
                 "engine_rpm": rpm, "gear": gear, "throttle_pct": throttle, "brake_pct": brake, "drs_code": 0})  # fmt: skip
        for at, (x, y, z) in places:
            self.tables["telemetry_position"].append(
                {**key, "recorded_at": row["started_at"] + timedelta(milliseconds=at), "x": x, "y": y, "z": z})  # fmt: skip

    def _sessions(self) -> None:
        race_start = start_of(self.season, self.race)
        sessions = [("Q", race_start - timedelta(hours=22), 75)] if self.race.has_qualifying else []
        for code, start, minutes in [*sessions, ("R", race_start, 90)]:
            session = f"{self.event}_{code}"
            self.tables["session"].append(
                {"session_id": session, "event_id": self.event, "season": self.season, "code": code,
                 "openf1_session_key": 0, "starts_at": start, "ends_at": start + timedelta(minutes=minutes),
                 "utc_offset_min": 120})  # fmt: skip
            air, ground = self.rng.uniform(17, 29), self.rng.uniform(6, 17)
            for minute in range(0, minutes, 5):
                wet = self.race.wet and (code == "Q" or minute < 30)
                self.tables["weather"].append(
                    {"session_id": session, "recorded_at": start + timedelta(minutes=minute),
                     "air_temperature_c": round(air + self.rng.gauss(0, 0.3) - 5 * self.race.wet, 1),
                     "track_temperature_c": round(air + ground + self.rng.gauss(0, 0.5) - 14 * self.race.wet, 1),
                     "humidity_pct": 88.0 if wet else 48.0, "pressure_mbar": 1012.0,
                     "wind_speed_ms": round(self.rng.uniform(0.5, 4), 1), "wind_direction_deg": self.rng.randint(0, 359),
                     "is_raining": wet})  # fmt: skip
            self.tables["provenance"].append(self._origin(code, len(self.tables["lap"])))
            for column in ("speed_i1_kmh", "speed_i2_kmh"):
                self._wildcard("lap", column)

    def _origin(self, scope: str, records: int) -> dict:
        return {"event_id": self.event, "provider": "demo", "resource": "simulation", "scope": scope,
                "record_count": records, "collected_at": STAMP, "checked_at": STAMP}  # fmt: skip

    def _wildcard(self, table: str, column: str) -> None:
        if not any(row["record_key"] == "*" and row["column_name"] == column for row in self.missing):
            self._explain(table, "*", column, "not_provided")


def publish(settings: Settings, events: list[str]) -> None:
    release.DISCLAIMER = DISCLAIMER
    with connect(settings.gold_path, read_only=True) as gold:
        catalog = CatalogExporter(gold, settings)
        reports = {event: run_checks(gold, event, settings.pipeline["quality"]) for event in events}
        for name, report in [*reports.items(), *((year, run_season_checks(gold, year)) for year in catalog.seasons)]:
            if report.blocking:
                raise SystemExit(f"{name} : {[(item.id, item.sample) for item in report.blocking]}")
        exporter = EventExporter(gold, settings)
        partitions = [exporter.partition(event) for event in events]
        files = {}
        for event in events:
            files |= exporter.event_files(event, reports[event])
        files |= catalog.files({item.event_id: list(item.sessions) for item in partitions})
        analyses = expected_analyses(PerformanceEngine(gold, settings), events[-1])
    store = release.ReleaseStore(settings, now=lambda: STAMP)
    store._sources = {"jolpica": settings.sources["demo"]}  # le moteur lit la licence du manifeste sous ce nom
    result = store.publish(files, partitions)
    shutil.rmtree(TARGET, ignore_errors=True)
    shutil.copytree(result.folder / "v1", TARGET)
    FIXTURES.parent.mkdir(parents=True, exist_ok=True)
    for entry in analyses:  # les tests ne lisent que l'écart : le reste des séries figure déjà dans les tracés publiés
        if telemetry := entry["result"]["results"].get("telemetry"):
            telemetry["series"] = {key: telemetry["series"][key] for key in ("position", "delta_ms")}
            telemetry.pop("profiles", None)
    FIXTURES.write_text(json.dumps(analyses, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    warnings = sorted({(item.id, item.sample) for report in reports.values() for item in report.results if item.status == "warn"},
                      key=str)  # fmt: skip
    size = sum(path.stat().st_size for path in TARGET.rglob("*.json"))
    print(f"{len(result.manifest.files)} fichiers, {size / 1e6:.2f} Mo, {len(events)} Grands Prix")
    print("Avertissements :", *warnings[:12], sep="\n  ")


def expected_analyses(performance: PerformanceEngine, event: str) -> list[dict]:
    """Réponses du moteur que les tests du site doivent retrouver dans le navigateur."""
    pair = {"driver_a": "drv_marchetti", "driver_b": "drv_benkacem"}
    mates = {"driver_a": "drv_halvorsen", "driver_b": "drv_morisaki"}
    asked = [
        ("drivers", {"season": "2043", **pair}), ("drivers", {"season": "2042", **mates}),
        ("teammates", {"season": "2043", "constructor": "con_halcyon"}),
    ]  # fmt: skip
    rows = performance.rows(
        "SELECT session_id, driver_id, lap_number FROM silver.telemetry_lap WHERE starts_with(session_id, ?) "
        "AND is_featured ORDER BY session_id, driver_id", f"{event}_Q")  # fmt: skip
    drivers = [row["driver_id"] for row in rows]
    for a, b in ((0, 1), (2, 4), (1, 5)):
        asked.append(("laps", {"event": event, "session": "Q", "driver_a": drivers[a], "driver_b": drivers[b]}))
    return [{"name": name, "options": options, "result": run_analysis(performance, name, options).model_dump(mode="json")}
            for name, options in asked]  # fmt: skip


if __name__ == "__main__":
    main()
