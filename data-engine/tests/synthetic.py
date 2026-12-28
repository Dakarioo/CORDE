"""Deux saisons synthétiques, écrites en Silver, dont chaque résultat attendu se calcule à la main.

Six pilotes, trois écuries. À chaque tour, un pilote met `base(tour) × (1 + écart / 100)`. Les écarts sont symétriques :
la médiane du peloton vaut donc exactement `base(tour)`, et le rythme relatif d'un pilote est son écart.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from math import cos, pi, sin

import polars as pl

from corde.analytics.gold import build_gold
from corde.config import Settings
from corde.models.silver import TABLES
from corde.storage.lake import Lake

OFFSETS = {"a1": -0.5, "a2": -0.3, "b1": -0.1, "b2": 0.1, "c1": 0.3, "c2": 0.5}
LAPS = 30
DRIFT = 0.02  # par tour, dernier relais de a2
# Décalage de a2 propre à chaque Grand Prix : l'écart entre a1 et a2 varie d'une course à l'autre.
SHIFTS = {
    "evt_20250601": 0.0,
    "evt_20260301": 0.0, "evt_20260401": 0.02, "evt_20260501": -0.02, "evt_20260601": 0.04, "evt_20260701": -0.04,
    "evt_20260801": 0.01,
}  # fmt: skip
OPENING = "evt_20260301"  # a2 y bat a1, et la grille n'y suit pas le rythme
WET = "evt_20260801"  # quatorze premiers tours sur pneus intermédiaires
ABSENT = {("evt_20260401", "c2")}  # forfait
RETIRED = {("evt_20260501", "b1")}
QUALIFYING_ONLY = "evt_20260915"  # au calendrier, pas encore disputé
STAMP = datetime(2026, 12, 1, tzinfo=UTC)
SLOW_LAP = ("b1", 25)


def base(lap: int) -> float:
    return 100_000 - 100 * lap


def pits(driver: str) -> list[int]:
    return [10, 20] if driver == "a2" else [15]


def lap_time(event: str, driver: str, lap: int) -> int:
    offset = OFFSETS[driver] + (SHIFTS[event] if driver == "a2" else 0)
    if driver == "a2" and lap >= 22:
        offset += DRIFT * (lap - 22)
    time = base(lap) * (1 + offset / 100)
    if event == WET and lap <= 14:
        time *= 1.15
    if lap == 1:
        time += 8_000
    if lap in (10, 11):
        time += 40_000
    if (driver, lap) == SLOW_LAP:
        time *= 1.2
    return round(time)


def order(event: str) -> list[str]:
    """Ordre d'arrivée des classés : celui du rythme, sauf le duel inversé chez A au premier Grand Prix de 2026."""
    names = [name for name in OFFSETS if (event, name) not in ABSENT | RETIRED]
    if event == OPENING:
        names[0], names[1] = names[1], names[0]
    return names


def grid(event: str, driver: str) -> int:
    """Grille : celle du rythme, avec b2 et c1 échangés au premier Grand Prix de 2026."""
    names = list(OFFSETS)
    if event == OPENING:
        names[3], names[4] = names[4], names[3]
    return names.index(driver) + 1


POINTS = [25, 18, 15, 12, 10, 8]


def write(settings: Settings) -> Settings:
    lake = Lake(settings.silver_dir)
    for season in (2025, 2026):
        events = [name for name in SHIFTS if name.startswith(f"evt_{season}")]
        calendar = [*events, QUALIFYING_ONLY] if season == 2026 else events
        _season(lake, season, events, calendar)
        for event in events:
            _event(lake, season, event)
    build_gold(settings)
    return settings


def _store(lake: Lake, name: str, rows: list[dict], season: int, event: str | None = None) -> None:
    lake.write(name, pl.DataFrame(rows, schema=TABLES[name].schema, orient="row"), season=season, event=event)


def result(event: str, driver: str) -> dict:
    ranked = order(event)
    line = {"driver_id": f"drv_{driver}", "constructor_id": f"con_{driver[0]}", "grid": grid(event, driver)}
    if (event, driver) in ABSENT:
        return line | {"position": 6, "position_text": "W", "laps": 0, "status": "Withdrew", "points": 0.0}
    if (event, driver) in RETIRED:
        return line | {"position": 6, "position_text": "R", "laps": 12, "status": "Retired", "points": 0.0}
    place = ranked.index(driver) + 1
    scale = float(POINTS[place - 1])
    return line | {
        "position": place, "position_text": str(place), "laps": LAPS, "status": "Finished", "points": scale,
    }  # fmt: skip


def qualifying(event: str, driver: str) -> dict:
    """a1 devance a2 de 0,1 % en Q3 ; les autres s'arrêtent en Q1, à leur écart de rythme."""
    names = list(OFFSETS)
    times = {"q1_ms": round(80_000 * (1 + OFFSETS[driver] / 100))}
    if driver[0] == "a":
        times |= {"q2_ms": 79_000, "q3_ms": 78_000 if driver == "a1" else 78_078}
    subject = {"driver_id": f"drv_{driver}", "constructor_id": f"con_{driver[0]}"}
    return {**subject, "position": names.index(driver) + 1, **times}


def _season(lake: Lake, season: int, events: list[str], calendar: list[str]) -> None:
    def start(event: str) -> datetime:
        return datetime.strptime(event[4:], "%Y%m%d").replace(hour=13, tzinfo=UTC)

    tables = {
        "circuit": [{"circuit_id": "cir_x", "name": "X", "locality": "Ville", "country": "Pays", "latitude": 0.0,
                     "longitude": 0.0}],
        "driver": [{"driver_id": f"drv_{d}", "given_name": d, "family_name": d, "code": d.upper()} for d in OFFSETS],
        "constructor": [{"constructor_id": f"con_{c}", "name": f"Écurie {c}"} for c in "abc"],
        "event": [{"event_id": e, "round": n, "name": "GP", "circuit_id": "cir_x", "has_sprint": False,
                   "race_start_utc": start(e)} for n, e in enumerate(calendar, 1)],
        "season_result": [{"event_id": e, "session_code": "R", **result(e, d)} for e in events for d in OFFSETS],
        "season_qualifying": [{"event_id": e, **qualifying(e, d)} for e in events for d in OFFSETS],
        "season_provenance": [{"provider": "jolpica", "resource": "results", "record_count": 1, "collected_at": STAMP,
                               "checked_at": STAMP}],
    }  # fmt: skip
    for name, rows in tables.items():
        _store(lake, name, [{"season": season} | row for row in rows], season)


def _event(lake: Lake, season: int, event: str) -> None:
    session, day = f"{event}_R", datetime.strptime(event[4:], "%Y%m%d").replace(hour=13, tzinfo=UTC)
    laps, stints, stops, results = [], [], [], []
    for driver in OFFSETS:
        results.append({"session_id": session, **result(event, driver)})
        if (event, driver) in ABSENT:
            continue
        last = 12 if (event, driver) in RETIRED else LAPS
        stopped = [lap for lap in pits(driver) if lap < last]
        clock, key = day, {"session_id": session, "driver_id": f"drv_{driver}"}
        bounds = [0, *stopped, last]
        dry = ["MEDIUM", "HARD", "MEDIUM"]
        for number in range(1, len(bounds)):
            compound = "INTERMEDIATE" if event == WET and number == 1 else dry[number - 1]
            stints.append(key | {"stint_number": number, "compound": compound, "first_lap": bounds[number - 1] + 1,
                                 "last_lap": bounds[number], "tyre_age_at_start_laps": 0})  # fmt: skip
        for lap in range(1, last + 1):
            number = sum(lap > stop for stop in stopped) + 1
            time = lap_time(event, driver, lap)
            third = time // 3
            laps.append(key | {
                "lap_number": lap, "started_at": clock, "lap_time_ms": time, "sector1_ms": third, "sector2_ms": third,
                "sector3_ms": time - 2 * third, "is_out_lap": lap - 1 in stopped, "is_in_lap": lap in stopped,
                "is_deleted": False, "track_status": "sc" if lap in (10, 11) else "green",
                "compound": stints[-(len(bounds) - 1) + number - 1]["compound"],
                "tyre_age_laps": lap - bounds[number - 1] - 1, "stint_number": number,
            })  # fmt: skip
            clock += timedelta(milliseconds=time)
        stops += [
            key | {"lap_number": lap, "recorded_at": day, "pit_lane_ms": 22_000, "stationary_ms": 2_500,
                   "track_status": "sc" if lap == 10 else "green", "source": "openf1"} for lap in stopped
        ]  # fmt: skip
    info = {"session_id": session, "event_id": event, "season": season, "code": "R", "openf1_session_key": 1,
            "starts_at": day, "ends_at": day + timedelta(hours=2), "utc_offset_min": 0}  # fmt: skip
    entries = [
        {"session_id": session, "driver_id": f"drv_{d}", "constructor_id": f"con_{d[0]}", "car_number": n,
         "code": d.upper()} for n, d in enumerate(OFFSETS, 1) if (event, d) not in ABSENT
    ]  # fmt: skip
    origin = {"event_id": event, "provider": "openf1", "resource": "laps", "scope": "R", "record_count": 1,
              "collected_at": STAMP, "checked_at": STAMP}  # fmt: skip
    tables = {"session": [info], "entry": entries, "lap": laps, "stint": stints, "pit_stop": stops,
              "race_result": results, "provenance": [origin]}  # fmt: skip
    for name, rows in tables.items():
        _store(lake, name, rows, season, event)


# --- Télémétrie : un circuit circulaire de 3 000 m, parcouru à des vitesses connues -----------------------------

LENGTH = 3000.0
SECTORS = (900.0, 2100.0)
RADIUS = LENGTH / (2 * pi) * 10  # décimètres


class Lap:
    """Tour dont l'instant de passage à chaque distance est connu exactement. `slow` : zone parcourue moins vite."""

    def __init__(self, slow_mps: float = 50.0, late_ms: float = 0.0, slow: tuple[float, float] = (1000.0, 2000.0)):
        self.slow_mps, self.late_ms, self.slow = slow_mps, late_ms, slow

    def moment(self, distance: float) -> float:
        """Instant de passage en ms, chronométrage exact."""
        first, last = self.slow
        inside = min(max(distance, first), last) - first
        return 1000 * ((distance - inside) / 50 + inside / self.slow_mps)

    def distance(self, moment: float) -> float:
        first, last = self.slow
        start, end = self.moment(first), self.moment(last)
        if moment <= start:
            return moment * 0.05
        if moment <= end:
            return first + (moment - start) / 1000 * self.slow_mps
        return last + (moment - end) * 0.05

    def speed(self, moment: float) -> float:
        first, last = self.slow
        return 3.6 * (self.slow_mps if self.moment(first) <= moment < self.moment(last) else 50.0)

    @property
    def time_ms(self) -> int:
        return round(self.moment(LENGTH))

    @property
    def sector_ends_ms(self) -> tuple[int, int]:
        return tuple(round(self.moment(place)) for place in SECTORS)

    def place(self, moment: float) -> tuple[float, float]:
        angle = 2 * pi * self.distance(moment) / LENGTH
        return RADIUS * cos(angle), RADIUS * sin(angle)

    def instants(self, step_ms: int = 100) -> list[int]:
        """Instants réels des mesures ; elles sont datées `late_ms` plus tard par une horloge en retard."""
        return list(range(-1000, self.time_ms + 1001, step_ms))
