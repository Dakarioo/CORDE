"""Contrats des réponses brutes et détection des changements de schéma.

Les modèles listent les champs dont le moteur dépend. Un champ ajouté est signalé, un champ manquant ou
d'un autre type bloque : mieux vaut s'arrêter que remplir Silver de valeurs nulles sans explication.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from functools import cache
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError


class Raw(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)


# --- OpenF1 -----------------------------------------------------------------------------------------


class OpenF1Session(Raw):
    session_key: int
    meeting_key: int
    session_name: str
    session_type: str
    date_start: str
    date_end: str
    gmt_offset: str
    circuit_key: int
    circuit_short_name: str
    year: int
    is_cancelled: bool


class OpenF1Meeting(Raw):
    meeting_key: int
    meeting_name: str
    circuit_key: int
    circuit_short_name: str
    date_start: str
    is_cancelled: bool


class OpenF1Driver(Raw):
    session_key: int
    driver_number: int
    name_acronym: str
    full_name: str
    team_name: str | None
    team_colour: str | None


class OpenF1Lap(Raw):
    session_key: int
    driver_number: int
    lap_number: int
    date_start: str | None
    lap_duration: float | None
    duration_sector_1: float | None
    duration_sector_2: float | None
    duration_sector_3: float | None
    i1_speed: int | None
    i2_speed: int | None
    st_speed: int | None
    is_pit_out_lap: bool


class OpenF1Stint(Raw):
    session_key: int
    driver_number: int
    stint_number: int
    lap_start: int | None
    lap_end: int | None
    compound: str | None
    tyre_age_at_start: int | None


class OpenF1Pit(Raw):
    session_key: int
    driver_number: int
    lap_number: int
    date: str
    lane_duration: float | None
    stop_duration: float | None


class OpenF1Weather(Raw):
    session_key: int
    date: str
    air_temperature: float | None
    track_temperature: float | None
    humidity: float | None
    pressure: float | None
    rainfall: int | None
    wind_speed: float | None
    wind_direction: int | None


class OpenF1RaceControl(Raw):
    session_key: int
    date: str
    category: str | None
    flag: str | None
    scope: str | None
    sector: int | None
    driver_number: int | None
    lap_number: int | None
    qualifying_phase: int | None
    message: str | None


class OpenF1SessionResult(Raw):
    session_key: int
    driver_number: int
    position: int | Literal["RT"] | None  # « RT » : abandon en qualifications, vu à Singapour 2026
    number_of_laps: int | None
    dnf: bool
    dns: bool
    dsq: bool


class OpenF1CarData(Raw):
    session_key: int
    driver_number: int
    date: str
    speed: int | None
    rpm: int | None
    n_gear: int | None
    throttle: int | None
    brake: int | None
    drs: int | None


class OpenF1Location(Raw):
    session_key: int
    driver_number: int
    date: str
    x: int | None
    y: int | None
    z: int | None


# --- Jolpica : toutes les valeurs arrivent sous forme de texte ----------------------------------------


class JolpicaLocation(Raw):
    lat: str
    long: str
    locality: str
    country: str


class JolpicaCircuit(Raw):
    circuitId: str
    circuitName: str
    Location: JolpicaLocation


class JolpicaRace(Raw):
    season: str
    round: str
    raceName: str
    Circuit: JolpicaCircuit
    date: str


class JolpicaDriver(Raw):
    driverId: str
    givenName: str
    familyName: str


class JolpicaConstructor(Raw):
    constructorId: str
    name: str


class JolpicaResult(Raw):
    number: str
    position: str
    positionText: str
    points: str
    grid: str
    laps: str
    status: str
    Driver: JolpicaDriver
    Constructor: JolpicaConstructor


class JolpicaQualifying(Raw):
    number: str
    position: str
    Driver: JolpicaDriver
    Constructor: JolpicaConstructor


class JolpicaSeasonResult(JolpicaResult):
    race_date: str  # ajouté par le connecteur, comme `race_time`


class JolpicaSeasonQualifying(JolpicaQualifying):
    race_date: str


class JolpicaLap(Raw):
    number: str
    driverId: str
    position: str
    time: str


class JolpicaPitStop(Raw):
    driverId: str
    lap: str
    stop: str
    duration: str | None = None


class JolpicaDriverStanding(Raw):
    points: str
    wins: str
    Driver: JolpicaDriver
    Constructors: list[JolpicaConstructor]


class JolpicaConstructorStanding(Raw):
    points: str
    wins: str
    Constructor: JolpicaConstructor


CONTRACTS: dict[tuple[str, str], type[Raw]] = {
    ("openf1", "sessions"): OpenF1Session,
    ("openf1", "meetings"): OpenF1Meeting,
    ("openf1", "drivers"): OpenF1Driver,
    ("openf1", "laps"): OpenF1Lap,
    ("openf1", "stints"): OpenF1Stint,
    ("openf1", "pit"): OpenF1Pit,
    ("openf1", "weather"): OpenF1Weather,
    ("openf1", "race_control"): OpenF1RaceControl,
    ("openf1", "session_result"): OpenF1SessionResult,
    ("openf1", "car_data"): OpenF1CarData,
    ("openf1", "location"): OpenF1Location,
    ("jolpica", "races"): JolpicaRace,
    ("jolpica", "drivers"): JolpicaDriver,
    ("jolpica", "constructors"): JolpicaConstructor,
    ("jolpica", "season_results"): JolpicaSeasonResult,
    ("jolpica", "season_sprints"): JolpicaSeasonResult,
    ("jolpica", "season_qualifying"): JolpicaSeasonQualifying,
    ("jolpica", "results"): JolpicaResult,
    ("jolpica", "qualifying"): JolpicaQualifying,
    ("jolpica", "laps"): JolpicaLap,
    ("jolpica", "pitstops"): JolpicaPitStop,
    ("jolpica", "driver_standings"): JolpicaDriverStanding,
    ("jolpica", "constructor_standings"): JolpicaConstructorStanding,
}

# Champs connus lors de l'audit du 28/12/2026 mais inutilisés : leur présence n'est pas une nouveauté.
KNOWN_UNUSED: dict[tuple[str, str], set[str]] = {
    ("openf1", "sessions"): {"country_key", "country_code", "country_name", "location"},
    ("openf1", "meetings"): {
        "circuit_image", "circuit_info_url", "circuit_type", "country_code", "country_flag", "country_key",
        "country_name", "date_end", "gmt_offset", "location", "meeting_official_name", "year",
    },
    ("openf1", "drivers"): {
        "meeting_key", "broadcast_name", "first_name", "last_name", "headshot_url", "country_code",
    },
    ("openf1", "laps"): {"meeting_key", "segments_sector_1", "segments_sector_2", "segments_sector_3"},
    ("openf1", "stints"): {"meeting_key"},
    ("openf1", "pit"): {"meeting_key", "pit_duration"},
    ("openf1", "weather"): {"meeting_key"},
    ("openf1", "race_control"): {"meeting_key"},
    ("openf1", "session_result"): {"meeting_key", "points", "duration", "gap_to_leader"},
    ("openf1", "car_data"): {"meeting_key"},
    ("openf1", "location"): {"meeting_key"},
    ("jolpica", "races"): {
        "url", "time", "FirstPractice", "SecondPractice", "ThirdPractice", "Qualifying", "Sprint",
        "SprintQualifying", "SprintShootout",
    },
    ("jolpica", "drivers"): {"permanentNumber", "code", "url", "dateOfBirth", "nationality"},
    ("jolpica", "constructors"): {"url", "nationality"},
    ("jolpica", "season_results"): {"Time", "FastestLap", "race_time"},
    ("jolpica", "season_sprints"): {"Time", "FastestLap", "race_time"},
    ("jolpica", "season_qualifying"): {"Q1", "Q2", "Q3", "race_time"},
    ("jolpica", "results"): {"Time", "FastestLap"},
    ("jolpica", "qualifying"): {"Q1", "Q2", "Q3"},
    ("jolpica", "pitstops"): {"time"},
    ("jolpica", "driver_standings"): {"position", "positionText"},
    ("jolpica", "constructor_standings"): {"position", "positionText"},
}  # fmt: skip


class SchemaChanged(Exception):
    """Un champ nécessaire a disparu ou changé de type."""


@dataclass
class SchemaReport:
    added: set[str] = field(default_factory=set)
    broken: dict[str, str] = field(default_factory=dict)

    @property
    def notes(self) -> list[str]:
        return [f"champ ajouté : {name}" for name in sorted(self.added)] + [
            f"champ rompu : {name} ({reason})" for name, reason in sorted(self.broken.items())
        ]


@cache
def contract_version(provider: str, resource: str) -> str:
    """Version du contrat appliqué : elle change dès qu'un champ attendu, son type ou un champ connu change."""
    definition = {
        "fields": CONTRACTS[(provider, resource)].model_json_schema(),
        "known": sorted(KNOWN_UNUSED.get((provider, resource), ())),
    }
    return hashlib.sha256(json.dumps(definition, sort_keys=True).encode()).hexdigest()[:8]


def inspect_schema(provider: str, resource: str, records: list[dict[str, Any]]) -> SchemaReport:
    contract = CONTRACTS[(provider, resource)]
    known = set(contract.model_fields) | KNOWN_UNUSED.get((provider, resource), set())
    report = SchemaReport()
    for record in records:
        report.added |= record.keys() - known
        try:
            contract.model_validate(record)
        except ValidationError as error:
            for problem in error.errors():
                name = ".".join(str(part) for part in problem["loc"])
                report.broken.setdefault(name, problem["msg"])
    return report
