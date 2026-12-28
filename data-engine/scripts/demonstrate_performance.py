"""Quatre analyses réelles, chacune recalculée par un second chemin.

    uv run python scripts/demonstrate_performance.py [--into <dossier>]

A : deux pilotes sur une saison. B : deux tours d'une séance. C : rythme et relais d'un Grand Prix. D : plusieurs
saisons. Le second calcul repart des fichiers Silver, en Python, sans Gold ni SQL. Aucune requête réseau.
Les résultats et le bilan vont par défaut dans `data/demonstrations/`, hors Git : ils contiennent des données dont les
droits de redistribution ne sont pas établis. Code 1 si un seul recoupement échoue.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import Any

from corde.analytics.clock import Track, coordinate_delta
from corde.config import Settings
from corde.performance import Analysis, PerformanceEngine
from corde.storage.files import write_atomic
from corde.storage.lake import Lake

RACE, SEASON = "2026-12-06", 2026
EVENT = "evt_20261206"
A, B = "antonelli", "russell"
VETERAN, SEASONS = "russell", [2023, 2024, 2025, 2026]
DRY = {"SOFT", "MEDIUM", "HARD"}
WET = {"INTERMEDIATE", "WET"}


@dataclass
class Demonstration:
    name: str
    question: str
    analysis: Analysis
    seconds: float
    checks: list[dict[str, Any]] = field(default_factory=list)

    def check(self, what: str, engine: Any, independent: Any, tolerance: float = 0.0) -> None:
        if isinstance(engine, float | int) and isinstance(independent, float | int):
            is_equal = abs(engine - independent) <= tolerance
        else:
            is_equal = engine == independent
        self.checks.append(
            {"check": what, "engine": engine, "independent": independent, "tolerance": tolerance, "passed": is_equal}
        )


class Silver:
    """Second calcul : mêmes règles écrites, autre code. Rien n'est lu dans Gold."""

    def __init__(self, settings: Settings) -> None:
        self.lake, self.settings = Lake(settings.silver_dir), settings
        self._laps: dict[str, dict[str, dict[int, dict[str, Any]]]] = {}

    def results(self, season: int) -> list[dict[str, Any]]:
        rows = self.lake.read("season_result", season=season).to_dicts()
        return [row for row in rows if row["session_code"] == "R"]

    def retained(self, event: str) -> dict[str, dict[int, dict[str, Any]]]:
        """Tours retenus par pilote, avec leur état de piste."""
        if event in self._laps:
            return self._laps[event]
        slow = self.settings.pipeline["quality"]["slow_lap_ratio"]
        by_driver: dict[str, list[dict[str, Any]]] = defaultdict(list)
        received = self.lake.read("lap", season=int(event[4:8]), event=event).to_dicts()
        if not self._confirmed(event, received):
            received = []
        for lap in received:
            if (
                lap["session_id"].endswith("_R") and lap["lap_time_ms"] is not None and lap["lap_number"] > 1
                and lap["track_status"] == "green" and not lap["is_in_lap"] and not lap["is_out_lap"]
            ):  # fmt: skip
                compound = lap["compound"]
                lap["condition"] = "dry" if compound in DRY else "wet" if compound in WET else "unknown"
                by_driver[lap["driver_id"]].append(lap)
        found = {}
        for driver, laps in by_driver.items():
            usual = {
                condition: median(lap["lap_time_ms"] for lap in laps if lap["condition"] == condition)
                for condition in {lap["condition"] for lap in laps}
            }
            found[driver] = {
                lap["lap_number"]: lap for lap in laps if lap["lap_time_ms"] <= slow * usual[lap["condition"]]
            }
        self._laps[event] = found
        return found

    def _confirmed(self, event: str, received: list[dict[str, Any]]) -> bool:
        """Au moins 99 % des tours de Jolpica, premier exclu, retrouvés chez OpenF1 à 1 ms près."""
        times = {(lap["session_id"], lap["driver_id"], lap["lap_number"]): lap["lap_time_ms"] for lap in received}
        found = []
        for lap in self.lake.read("lap_reference", season=int(event[4:8]), event=event).to_dicts():
            if lap["lap_number"] > 1:
                time_ms = times.get((lap["session_id"], lap["driver_id"], lap["lap_number"]))
                found.append(time_ms is not None and abs(time_ms - lap["lap_time_ms"]) <= 1)
        return sum(found) >= 0.99 * len(found)

    def paired_delta(self, event: str, a: str, b: str) -> list[float]:
        laps = self.retained(event)
        first, second = laps.get(a, {}), laps.get(b, {})
        return [
            100 * (second[lap]["lap_time_ms"] / first[lap]["lap_time_ms"] - 1)
            for lap in sorted(first.keys() & second.keys())
            if first[lap]["condition"] == second[lap]["condition"]
        ]

    def relative(self, event: str) -> dict[str, list[tuple[int, float]]]:
        """Écart de chaque tour à la médiane du peloton, au même numéro de tour et sur le même état de piste."""
        field_laps: dict[tuple[int, str], list[int]] = defaultdict(list)
        laps = self.retained(event)
        for rows in laps.values():
            for lap in rows.values():
                field_laps[lap["lap_number"], lap["condition"]].append(lap["lap_time_ms"])
        minimum = self.settings.pipeline["comparison"]["field_min_cars"]
        return {
            driver: [
                (number, 100 * (lap["lap_time_ms"] / median(times) - 1))
                for number, lap in sorted(rows.items())
                if len(times := field_laps[number, lap["condition"]]) >= minimum
            ]
            for driver, rows in laps.items()
        }


def timed(name: str, question: str, call: Any) -> Demonstration:
    start = time.perf_counter()
    analysis = call()
    return Demonstration(name, question, analysis, round(time.perf_counter() - start, 2))


def two_drivers(engine: PerformanceEngine, silver: Silver) -> Demonstration:
    done = timed("A_deux_pilotes", f"{A} et {B} sur la saison {SEASON}", lambda: engine.compare_drivers(SEASON, A, B))
    found = done.analysis.results
    by_event: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in silver.results(SEASON):
        by_event[row["event_id"]][row["driver_id"].removeprefix("drv_")] = row
    both = [rows for rows in by_event.values() if A in rows and B in rows]
    ranks = [
        (rows[A]["position"], rows[B]["position"]) for rows in both
        if rows[A]["position_text"].isdigit() and rows[B]["position_text"].isdigit()
    ]  # fmt: skip
    duel = found["head_to_head"]["race"]
    done.check("courses devant, pilote A", duel["a_ahead"], sum(a < b for a, b in ranks))
    done.check("courses devant, pilote B", duel["b_ahead"], sum(b < a for a, b in ranks))
    for side, driver in (("a", A), ("b", B)):
        done.check(
            f"points en course, {driver}", found["summary"][side]["points"], sum(r[driver]["points"] for r in both)
        )
    grid = [
        (rows[A], rows[B])
        for rows in _qualifying(silver, SEASON).values() if A in rows and B in rows
    ]  # fmt: skip
    done.check("qualifications devant, pilote A", found["head_to_head"]["qualifying"]["a_ahead"],
               sum(a["position"] < b["position"] for a, b in grid))  # fmt: skip
    minimum = silver.settings.pipeline["quality"]["min_laps_for_pace"]
    paces = []
    for row in found["events"]:
        deltas = silver.paired_delta(row["event_id"], f"drv_{A}", f"drv_{B}")
        if len(deltas) >= minimum:
            paces.append(round(median(deltas), 3))
            done.check(f"écart de rythme, {row['event_id']}", row["race_pace_delta_pct"], paces[-1], 0.0011)
    if found["race_pace_delta_pct"]:
        done.check("écart de rythme de la saison", found["race_pace_delta_pct"]["estimate"], median(paces), 0.0011)
    return done


def two_laps(engine: PerformanceEngine, silver: Silver) -> Demonstration:
    done = timed("B_deux_tours", f"Meilleurs tours de {A} et {B}, qualifications du {RACE}",
                 lambda: engine.compare_laps(RACE, "Q", A, B))  # fmt: skip
    found = done.analysis.results
    telemetry, series = found["telemetry"], found["telemetry"]["series"]
    laps = silver.lake.read("lap", season=SEASON, event=EVENT).to_dicts()
    best = [
        min((lap for lap in laps if lap["session_id"] == f"{EVENT}_Q" and lap["driver_id"] == f"drv_{driver}"
             and lap["lap_time_ms"] and not lap["is_deleted"]), key=lambda lap: lap["lap_time_ms"])
        for driver in (A, B)
    ]  # fmt: skip
    done.check("écart au tour, ms", found["lap_time_delta_ms"], best[1]["lap_time_ms"] - best[0]["lap_time_ms"])
    for number, row in enumerate(found["sectors"], 1):
        done.check(f"écart au secteur {number}, ms", row["delta_ms"],
                   best[1][f"sector{number}_ms"] - best[0][f"sector{number}_ms"])  # fmt: skip
    done.check("écart progressif à l'arrivée, ms", series["delta_ms"][-1], found["lap_time_delta_ms"], 1)
    # Le tracé des coordonnées ne connaît ni vitesse ni intégration : c'est une seconde mesure de l'écart.
    positions = silver.lake.read("telemetry_position", season=SEASON, event=EVENT).to_dicts()
    tracks = []
    for lap, clock in zip(best, telemetry["clocks"], strict=True):
        late = clock["offset_ms"] if clock else 0.0
        rows = sorted(
            (row["recorded_at"], row["x"], row["y"]) for row in positions
            if (row["session_id"], row["driver_id"], row["lap_number"])
            == (lap["session_id"], lap["driver_id"], lap["lap_number"])
        )  # fmt: skip
        tracks.append(Track([(at - lap["started_at"]).total_seconds() * 1000 - late for at, _, _ in rows],
                            [x for _, x, _ in rows], [y for _, _, y in rows]))  # fmt: skip
    gaps = sorted(
        abs(one - other)
        for one, other in zip(coordinate_delta(*tracks, series["a"]["elapsed_ms"]), series["delta_ms"], strict=True)
        if one is not None and other is not None
    )
    p90 = gaps[int(0.9 * len(gaps))]
    announced = telemetry["uncertainty"]["coordinate_gap_p90_ms"]
    done.checks.append({
        "check": "désaccord avec les coordonnées seules, P90 en ms, sous 1,5 fois l'incertitude de la séance",
        "engine": announced, "independent": round(p90, 1), "tolerance": round(0.5 * announced, 1),
        "passed": p90 <= 1.5 * announced,
    })  # fmt: skip
    return done


def one_race(engine: PerformanceEngine, silver: Silver) -> list[Demonstration]:
    pace = timed("C_rythme", f"Rythme de course du {RACE}", lambda: engine.analyze_race_pace(RACE))
    relative = silver.relative(EVENT)
    for row in pace.analysis.results["drivers"]:
        values = [value for _, value in relative[row["driver_id"]]]
        pace.check(f"rythme relatif, {row['driver_id']}", row["relative_pace_pct"], round(median(values), 3), 0.0011)
    pace.check("tours retenus", pace.analysis.observations["retained_laps"], sum(map(len, relative.values())))
    stints = timed("C_relais", f"Relais du {RACE}", lambda: engine.analyze_stints(RACE))
    known = silver.lake.read("stint", season=SEASON, event=EVENT).to_dicts()
    race = {(row["driver_id"], row["stint_number"]): row for row in known if row["session_id"].endswith("_R")}
    stints.check("relais", stints.analysis.observations["stints"], len(race))
    for row in stints.analysis.results["stints"]:
        source = race[row["driver_id"], row["stint_number"]]
        inside = [value for lap, value in relative.get(row["driver_id"], [])
                  if source["first_lap"] <= lap <= source["last_lap"]]  # fmt: skip
        if inside:
            stints.check(f"relais {row['stint_number']} de {row['driver_id']}", row["relative_pace_pct"],
                         round(median(inside), 3), 0.0011)  # fmt: skip
    strategies = timed("C_strategies", f"Stratégies du {RACE}", lambda: engine.compare_strategies(RACE))
    results = {row["driver_id"]: row for row in silver.results(SEASON) if row["event_id"] == EVENT}
    for row in strategies.analysis.results["drivers"]:
        strategies.check(f"arrivée, {row['driver_id']}", row["rank"], results[row["driver_id"]]["position"])
    return [pace, stints, strategies]


def several_seasons(engine: PerformanceEngine, silver: Silver) -> list[Demonstration]:
    scale = silver.settings.pipeline["comparison"]["points_scale"]

    def points(row: dict[str, Any]) -> int:
        rank = row["position"]
        return scale[rank - 1] if row["position_text"].isdigit() and rank <= len(scale) else 0

    one = timed("D_un_pilote", f"{VETERAN} de {SEASONS[0]} à {SEASONS[-1]}",
                lambda: engine.compare_driver_seasons(VETERAN, SEASONS))  # fmt: skip
    for row in one.analysis.results["seasons"]:
        mine = [item for item in silver.results(row["season"]) if item["driver_id"] == f"drv_{VETERAN}"]
        one.check(f"points au barème commun, {row['season']}", row["common_points"], sum(map(points, mine)))
        medians = []
        for item in mine:
            values = [value for _, value in silver.relative(item["event_id"]).get(f"drv_{VETERAN}", [])]
            if len(values) >= silver.settings.pipeline["quality"]["min_laps_for_pace"]:
                medians.append(round(median(values), 3))
        if medians:
            one.check(
                f"rythme relatif médian, {row['season']}", row["median_relative_pace_pct"], median(medians), 0.0011
            )
    every = timed("D_historique", f"Trajectoires de {SEASONS[0]} à {SEASONS[-1]}", engine.analyze_history)
    for constructor in every.analysis.results["constructors"]:
        for row in constructor["seasons"]:
            mine = [r for r in silver.results(row["season"]) if r["constructor_id"] == constructor["constructor_id"]]
            every.check(f"points au barème commun, {constructor['constructor_id']} {row['season']}",
                        row["common_points"], sum(map(points, mine)))  # fmt: skip
    return [one, every]


def _qualifying(silver: Silver, season: int) -> dict[str, dict[str, dict[str, Any]]]:
    """Qualifications des seules courses où le pilote a pris le départ, comme le moteur."""
    started = {(row["event_id"], row["driver_id"]) for row in silver.results(season) if row["position_text"] != "W"}
    found: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in silver.lake.read("season_qualifying", season=season).to_dicts():
        if (row["event_id"], row["driver_id"]) in started:
            found[row["event_id"]][row["driver_id"].removeprefix("drv_")] = row
    return found


def demonstrations(settings: Settings) -> Iterator[Demonstration]:
    silver = Silver(settings)
    with PerformanceEngine.open(settings) as engine:
        yield two_drivers(engine, silver)
        yield two_laps(engine, silver)
        yield from one_race(engine, silver)
        yield from several_seasons(engine, silver)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--into", type=Path)
    settings = Settings.load()
    folder = parser.parse_args().into or settings.data_dir / "demonstrations"
    summary = []
    for done in demonstrations(settings):
        content = done.analysis.model_dump_json(indent=1).encode()
        write_atomic(folder / f"{done.name}.json", content)
        failed = [check for check in done.checks if not check["passed"]]
        summary.append(
            {
                "name": done.name, "question": done.question, "seconds": done.seconds,
                "sha256": hashlib.sha256(content).hexdigest(), "calculation_version": done.analysis.calculation_version,
                "observations": done.analysis.observations, "checks": done.checks,
            }
        )  # fmt: skip
        verdict = "OK" if not failed else f"{len(failed)} ÉCHEC(S)"
        print(f"{done.name:16} {done.seconds:5.2f} s  {len(done.checks):4} recoupements  {verdict}  {done.question}")
        for check in failed:
            print(f"    {check['check']} : moteur {check['engine']}, second calcul {check['independent']}")
    write_atomic(folder / "summary.json", json.dumps(summary, ensure_ascii=False, indent=1).encode())
    print(folder / "summary.json")
    return int(any(not check["passed"] for item in summary for check in item["checks"]))


if __name__ == "__main__":
    sys.exit(main())
