"""Analyses accessibles par nom, avec des options écrites en texte : ligne de commande et scripts."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from corde.performance.analysis import Analysis, UnknownSubject
from corde.performance.engine import PerformanceEngine


def _years(text: str) -> list[int]:
    """`2024,2026` ou `2023-2026`."""
    first, _, last = text.partition("-")
    return list(range(int(first), int(last) + 1)) if last else [int(year) for year in text.split(",")]


Option = tuple[str, Callable[[str], Any]]
# Nom de l'analyse, méthode, options obligatoires, options facultatives.
ANALYSES: dict[str, tuple[str, list[Option], list[Option]]] = {
    "drivers": (
        "compare_drivers",
        [("season", int), ("driver_a", str), ("driver_b", str)],
        [("event", str), ("circuit", str), ("until", int)],
    ),
    "teammates": ("compare_teammates", [("season", int), ("constructor", str)], []),
    "driver-seasons": ("compare_driver_seasons", [("driver", str), ("seasons", _years)], []),
    "constructors": (
        "compare_constructors",
        [("constructor_a", str), ("constructor_b", str), ("seasons", _years)],
        [],
    ),
    "laps": (
        "compare_laps",
        [("event", str), ("session", str), ("driver_a", str), ("driver_b", str)],
        [("lap_a", int), ("lap_b", int), ("points", int)],
    ),
    "race-pace": ("analyze_race_pace", [("event", str)], []),
    "stints": ("analyze_stints", [("event", str)], [("driver", str)]),
    "strategies": ("compare_strategies", [("event", str)], []),
    "circuit": ("analyze_circuit", [("circuit", str)], []),
    "season": ("analyze_season", [("season", int)], []),
    "history": ("analyze_history", [], [("seasons", _years)]),
}
ANALYSES_HELP = " ; ".join(
    f"{name} : " + ", ".join([option for option, _ in needed] + [f"[{option}]" for option, _ in extra])
    for name, (_, needed, extra) in ANALYSES.items()
)


def run_analysis(performance: PerformanceEngine, name: str, options: dict[str, str]) -> Analysis:
    method, needed, extra = ANALYSES[name]
    known = dict(needed + extra)
    missing = [option for option, _ in needed if option not in options]
    if missing or options.keys() - known.keys():
        unknown = ", ".join(sorted(options.keys() - known.keys())) or "aucune"
        raise UnknownSubject(f"{name} : options manquantes : {', '.join(missing) or 'aucune'} ; inconnues : {unknown}")
    try:
        values = {option: known[option](text) for option, text in options.items()}
    except ValueError as error:
        raise UnknownSubject(f"{name} : {error}") from None
    return getattr(performance, method)(**values)
