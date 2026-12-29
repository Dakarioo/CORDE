"""Rapproche deux jeux Silver de saison issus de fournisseurs différents, sans jamais en corriger un par l'autre.

Deux usages : prouver que deux clés désignent la même entité, et dresser la liste des valeurs qui diffèrent.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import polars as pl

from corde.models.silver import TABLES
from corde.storage.lake import Lake

MAX_SAMPLES = 200
# F1DB situe Djeddah et Las Vegas au centre-ville : 12 et 8 km. Deux circuits du calendrier sont toujours plus éloignés.
CIRCUIT_TOLERANCE_KM = 25.0
# Ce qui identifie une ligne, et ce qui se compare.
COMPARED: dict[str, tuple[str, ...]] = {
    "event": ("round", "name", "circuit_id", "race_start_utc", "has_sprint", "qualifying_start_utc"),
    "driver": ("given_name", "family_name", "code", "date_of_birth", "nationality"),
    "constructor": ("name", "nationality"),
    "circuit": ("name", "locality", "country"),
    "season_result": (
        "constructor_id", "position", "position_text", "grid", "laps", "status", "points", "total_time_ms",
        "fastest_lap_ms",
    ),
    "season_qualifying": ("constructor_id", "position", "q1_ms", "q2_ms", "q3_ms"),
    "driver_standing": ("position", "points", "wins"),
    "constructor_standing": ("position", "points", "wins"),
}  # fmt: skip


@dataclass(frozen=True)
class Match:
    """Entité du candidat rapprochée de celle de la référence, avec ses preuves."""

    entity: str
    reference_id: str
    candidate_ids: tuple[str, ...]
    evidence: str
    is_proven: bool


@dataclass
class FieldComparison:
    table: str
    column: str
    compared: int = 0
    equal: int = 0
    different: int = 0
    only_reference: int = 0  # renseignée par la référence seule
    only_candidate: int = 0
    samples: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class TableComparison:
    table: str
    season: int
    common: int
    missing: list[str]  # lignes de la référence absentes chez le candidat
    extra: list[str]


def read(lake: Lake, table: str, seasons: Iterable[int]) -> pl.DataFrame:
    return pl.concat([lake.read(table, season=season) for season in seasons], how="diagonal")


# --- Identités ----------------------------------------------------------------------------------------


def match_identities(reference: Lake, candidate: Lake, seasons: Iterable[int]) -> list[Match]:
    """Le nom ne sert jamais de preuve.

    Pilote : même date de naissance, même code et mêmes rangs à l'arrivée. Écurie : mêmes voitures, saison par saison.
    Circuit : mêmes Grands Prix, et des coordonnées à moins de 25 km.
    """
    seasons = list(seasons)
    drivers = _drivers(reference, candidate, seasons)
    known = {match.candidate_ids[0]: match.reference_id for match in drivers if match.is_proven}
    return [*drivers, *_constructors(reference, candidate, seasons, known), *_circuits(reference, candidate, seasons)]


def _drivers(reference: Lake, candidate: Lake, seasons: list[int]) -> list[Match]:
    def described(lake: Lake) -> dict[str, tuple[Any, Any]]:
        rows = read(lake, "driver", seasons).select("driver_id", "date_of_birth", "code").unique()
        return {driver: (born, code) for driver, born, code in rows.iter_rows()}

    def finishes(lake: Lake) -> dict[str, dict[tuple[str, str], int]]:
        found: dict[str, dict[tuple[str, str], int]] = defaultdict(dict)
        rows = read(lake, "season_result", seasons).select("driver_id", "event_id", "session_code", "position")
        for driver, event, code, position in rows.iter_rows():
            found[driver][event, code] = position
        return found

    theirs, ours = described(candidate), described(reference)
    raced, races = finishes(candidate), finishes(reference)
    matches = []
    for driver, (born, code) in sorted(ours.items()):
        same = sorted(name for name, person in theirs.items() if person == (born, code) and born)
        if len(same) != 1:
            matches.append(
                Match("driver", driver, tuple(same), f"né le {born}, code {code} : {len(same)} candidat", False)
            )
            continue
        shared = races[driver].keys() & raced[same[0]].keys()
        agreed = sum(races[driver][key] == raced[same[0]][key] for key in shared)
        text = f"né le {born}, code {code}, {agreed} arrivées identiques sur {len(shared)}"
        matches.append(Match("driver", driver, tuple(same), text, bool(shared) and agreed >= 0.9 * len(shared)))
    return matches


def _constructors(reference: Lake, candidate: Lake, seasons: list[int], drivers: dict[str, str]) -> list[Match]:
    cars = {
        (event, code, driver): team
        for event, code, driver, team in read(reference, "season_result", seasons)
        .select("event_id", "session_code", "driver_id", "constructor_id")
        .iter_rows()
    }
    pairs: Counter[tuple[int, str, str]] = Counter()
    rows = read(candidate, "season_result", seasons)
    for season, event, code, driver, team in rows.select(
        "season", "event_id", "session_code", "driver_id", "constructor_id"
    ).iter_rows():
        if other := cars.get((event, code, drivers.get(driver, ""))):
            pairs[season, other, team] += 1
    matches = []
    for team in sorted(set(cars.values())):
        by_season = {season: {theirs for s, ours, theirs in pairs if (s, ours) == (season, team)} for season in seasons}
        found = sorted(set().union(*by_season.values()))
        # Réciproque : cette écurie du candidat ne court pour personne d'autre la même saison.
        exclusive = all(
            len({ours for s, ours, theirs in pairs if (s, theirs) == (season, name)}) == 1
            for season, names in by_season.items()
            for name in names
        )
        proven = bool(found) and exclusive and all(len(names) <= 1 for names in by_season.values())
        count = sum(number for (_, ours, _), number in pairs.items() if ours == team)
        years = ", ".join(f"{season} : {'/'.join(sorted(names))}" for season, names in by_season.items() if names)
        matches.append(Match("constructor", team, tuple(found), f"{count} engagements communs ({years})", proven))
    return matches


def _circuits(reference: Lake, candidate: Lake, seasons: list[int]) -> list[Match]:
    def hosts(lake: Lake) -> dict[str, str]:
        return dict(read(lake, "event", seasons).select("event_id", "circuit_id").iter_rows())

    def places(lake: Lake) -> dict[str, tuple[float, float]]:
        rows = read(lake, "circuit", seasons).select("circuit_id", "latitude", "longitude")
        return {name: (latitude, longitude) for name, latitude, longitude in rows.iter_rows()}

    ours, theirs, here, there = hosts(reference), hosts(candidate), places(reference), places(candidate)
    matches = []
    for circuit in sorted(set(ours.values())):
        events = [event for event, name in ours.items() if name == circuit and event in theirs]
        found = sorted({theirs[event] for event in events})
        distance = max((_kilometres(here[circuit], there[name]) for name in found), default=math.inf)
        text = f"{len(events)} Grands Prix communs, {distance:.1f} km entre les coordonnées"
        matches.append(
            Match("circuit", circuit, tuple(found), text, len(found) == 1 and distance <= CIRCUIT_TOLERANCE_KM)
        )
    return matches


def _kilometres(a: tuple[float, float], b: tuple[float, float]) -> float:
    (lat1, lon1), (lat2, lon2) = (tuple(math.radians(value) for value in point) for point in (a, b))
    half = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(half))


# --- Valeurs ------------------------------------------------------------------------------------------


def compare_values(
    reference: Lake, candidate: Lake, seasons: Iterable[int]
) -> tuple[list[TableComparison], list[FieldComparison]]:
    tables, fields = [], []
    for table, columns in COMPARED.items():
        key = list(TABLES[table].key)
        found = {column: FieldComparison(table, column) for column in columns}
        for season in seasons:
            left = {row_key: row for row_key, row in _rows(reference.read(table, season=season), key)}
            right = {row_key: row for row_key, row in _rows(candidate.read(table, season=season), key)}
            common = sorted(left.keys() & right.keys())
            tables.append(
                TableComparison(
                    table, season, len(common), sorted(left.keys() - right.keys()), sorted(right.keys() - left.keys())
                )
            )
            for row_key in common:
                for column in columns:
                    _compare(found[column], row_key, left[row_key][column], right[row_key][column])
        fields += found.values()
    return tables, fields


def _rows(frame: pl.DataFrame, key: list[str]) -> Iterable[tuple[str, dict[str, Any]]]:
    for row in frame.iter_rows(named=True):
        yield "|".join(str(row[name]) for name in key), row


def _compare(result: FieldComparison, key: str, reference: Any, candidate: Any) -> None:
    if reference is None and candidate is None:
        return
    result.compared += 1
    if reference is None:
        result.only_candidate += 1
    elif candidate is None:
        result.only_reference += 1
    elif reference == candidate:
        result.equal += 1
        return
    else:
        result.different += 1
    if len(result.samples) < MAX_SAMPLES:
        result.samples.append({"key": key, "reference": _text(reference), "candidate": _text(candidate)})


def _text(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value
