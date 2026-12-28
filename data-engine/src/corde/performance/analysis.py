"""Enveloppe commune à toutes les analyses : un résultat ne circule jamais sans son unité, sa source ni ses limites."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from corde.models.publication import SourceRef

# À augmenter dès qu'une formule, un seuil par défaut ou une règle d'exclusion change le résultat d'une analyse.
CALCULATION_VERSION = "1.0.0"

SUFFIXES = {
    "_pct_per_lap": "% par tour",
    "_ms_per_lap": "ms par tour",
    "_ms": "ms",
    "_pct": "%",
    "_kmh": "km/h",
    "_laps": "tours",
    "_m": "m",
    "_checks": "nombre",
}
NAMES = {
    "nombre": (
        "a_ahead", "b_ahead", "both_classified", "braking_phases", "cars", "checks", "classified", "conditions",
        "disqualifications", "drivers", "drivers_slower_on_b", "editions", "events", "events_with_pace",
        "full_throttle_releases", "gear_changes", "green_stops", "groups", "neutralised_stops", "observations",
        "podiums", "qualifyings", "races", "retirements", "seasons", "starts", "stints", "stops", "wins",
        "effective_observations", "telemetry_laps", "races_known", "races_planned", "events_detailed",
    ),
    "numéro": (
        "laps", "lap", "lap_a", "lap_b", "first_lap", "last_lap", "stint_number", "season", "phase",
        "qualifying_phase", "zone", "gear", "stop_lap", "first_stop_lap", "first_season", "last_season",
    ),
    "rang": (
        "best_finish", "finish_median", "grid", "median_finish", "qualifying_position", "rank", "championship_position",
        "position_rank", "race_pace_rank", "qualifying_rank",
    ),
    "places": ("places_vs_expected", "mean_places_vs_expected", "positions_gained", "mean_positions_gained"),
    "places par place": ("slope",),
    "points": ("points", "common_points"),
    "points par départ": ("common_points_per_start",),
    "arrêts par pilote": ("mean_stops",),
    "part du tour, de 0 à 1": ("position", "start_position", "end_position", "earliest_position"),
    "tr/min": ("max_rpm",),
    "sans unité, de -1 à 1": ("autocorrelation", "grid_finish_correlation", "spearman"),
    "sans unité, de 0 à 1": ("r2", "sign_probability", "trend_r2"),
    "rapport ou borne basse en km/h": ("bucket",),
    "unité de l'écart estimé": ("estimate", "low", "high"),
}  # fmt: skip
UNITS = {name: unit for unit, names in NAMES.items() for name in names} | {
    "laps": "tours", "tyre_age_laps": "tours", "intercept": "rang",
}  # fmt: skip


class UnknownSubject(Exception):
    """Pilote, écurie, circuit, Grand Prix ou tour introuvable dans les données chargées."""


class NoData(Exception):
    """Le sujet existe, mais les données nécessaires à l'analyse ne sont pas chargées."""


class Exclusion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str
    count: int
    subject: str | None = None  # pilote, Grand Prix ; vide si l'exclusion porte sur toute l'analyse


class Analysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    calculation_version: str = CALCULATION_VERSION
    engine_version: str
    data_updated_at: Annotated[datetime | None, Field(description="Dernier changement constaté des données lues")]
    scope: Annotated[dict[str, Any], Field(description="Saison, Grands Prix, séance")]
    subjects: Annotated[list[dict[str, Any]], Field(description="Identifiants internes et noms")]
    parameters: Annotated[dict[str, Any], Field(description="Seuils et réglages qui changent le résultat")]
    results: dict[str, Any]
    units: Annotated[dict[str, str], Field(description="Unité de chaque mesure de `results`, par nom de champ")]
    method: list[str]
    observations: dict[str, int]
    exclusions: list[Exclusion]
    warnings: list[str]
    sources: list[SourceRef]


def units_of(results: Any) -> dict[str, str]:
    """Unité de chaque nombre. Un champ sans unité connue lève une erreur : il ne doit pas sortir sans explication."""
    found: dict[str, str] = {}

    def visit(value: Any, name: str) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                visit(item, key)
        elif isinstance(value, list | tuple):
            for item in value:
                visit(item, name)
        elif isinstance(value, int | float) and not isinstance(value, bool):
            found[name] = unit(name)

    visit(results, "")
    return dict(sorted(found.items()))


def unit(name: str) -> str:
    if name in UNITS:
        return UNITS[name]
    for suffix, text in SUFFIXES.items():
        if name.endswith(suffix):
            return text
    raise KeyError(f"unité inconnue pour `{name}`")


def day_of(event_id: str) -> date:
    return date.fromisoformat(event_id.removeprefix("evt_"))
