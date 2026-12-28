"""Contrats des fichiers publiés pour le web, version 1.

Ces modèles valident chaque fichier avant publication et produisent les JSON Schema de `contracts/v1`.
Un ajout de fichier ou de champ facultatif augmente la version mineure. Tout autre changement ouvre un dossier `v2`.
Un fichier écrit par une version mineure précédente reste valable : une publication peut donc en réunir plusieurs.

    1.0.0   saison, Grand Prix, résultats, tours, tracé comparé
    1.1.0   index, statistiques de saison, circuits, secteurs, stratégies, tracés par pilote, définitions
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.1.0"
SchemaVersion = Literal["1.0.0", "1.1.0"]

Milliseconds = Annotated[int, Field(description="Durée en millisecondes")]
MissingReason = Literal["absent", "not_applicable", "not_provided", "invalid"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceRef(Contract):
    provider: str
    resource: str
    collected_at: Annotated[datetime, Field(description="Première collecte du contenu utilisé (UTC)")]


class Provenance(Contract):
    sources: list[SourceRef]
    licence: str
    licence_url: str
    attribution: list[str]


class PublishedFile(Contract):
    schema_version: SchemaVersion = SCHEMA_VERSION
    data_updated_at: Annotated[datetime, Field(description="Dernier changement constaté chez un fournisseur (UTC)")]
    provenance: Provenance
    notes: Annotated[list[str], Field(description="Limites à afficher près des chiffres")] = []


# --- Saison -----------------------------------------------------------------------------------------


class Circuit(Contract):
    circuit_id: str
    name: str
    locality: str
    country: str
    latitude: float
    longitude: float


class CalendarEvent(Contract):
    event_id: str
    round: Annotated[int, Field(description="Peut changer si une manche est annulée : ne pas s'en servir de clé")]
    name: str
    circuit_id: str
    race_start_utc: datetime
    has_sprint: bool
    qualifying_start_utc: datetime | None = None
    sessions: Annotated[list[Literal["Q", "R"]], Field(description="Séances publiées ; vide = pas encore de données")]


class Driver(Contract):
    driver_id: str
    given_name: str
    family_name: str
    code: str | None
    date_of_birth: date | None
    nationality: str | None


class Constructor(Contract):
    constructor_id: str
    name: str
    nationality: str | None


class DriverStanding(Contract):
    driver_id: str
    position: int | None
    points: float
    wins: int


class ConstructorStanding(Contract):
    constructor_id: str
    position: int | None
    points: float
    wins: int
    points_share_pct: float | None


class SeasonFile(PublishedFile):
    kind: Literal["season"] = "season"
    season: int
    events: list[CalendarEvent]
    circuits: list[Circuit]
    drivers: list[Driver]
    constructors: list[Constructor]
    driver_standings: list[DriverStanding]
    constructor_standings: list[ConstructorStanding]


# --- Grand Prix -------------------------------------------------------------------------------------


class Entry(Contract):
    driver_id: str
    constructor_id: str
    car_number: Annotated[int, Field(description="Valable pour cette séance seulement")]
    code: str
    team_colour: str | None


class WeatherSummary(Contract):
    readings: int
    air_temperature_c: tuple[float, float, float] | None = Field(description="Minimum, moyenne, maximum")
    track_temperature_c: tuple[float, float, float] | None = Field(description="Minimum, moyenne, maximum")
    rain_share: float | None = Field(description="Part des relevés avec pluie, de 0 à 1")


class SessionInfo(Contract):
    code: Literal["Q", "R"]
    starts_at: datetime
    ends_at: datetime
    utc_offset_min: int
    entries: list[Entry]
    weather: WeatherSummary


class WeekendRow(Contract):
    driver_id: str
    constructor_id: str
    qualifying_position: int | None
    grid: int
    finish: str
    status: str
    points: float
    positions_gained: int | None
    implied_time_penalty_ms: Milliseconds | None


class TeammateRow(Contract):
    session: Literal["Q", "R"]
    constructor_id: str
    driver_a: str
    driver_b: str
    basis: Literal["qualifying_last_common_phase", "race_median_pace"]
    phase: int | None
    laps_a: int | None
    laps_b: int | None
    value_a_ms: Milliseconds
    value_b_ms: Milliseconds
    delta_ms: Annotated[int, Field(description="B moins A ; positif = B plus lent")]
    delta_pct: float


class QualitySummary(Contract):
    passed: int
    not_tested: int
    warnings: list[str]
    completeness_pct: Annotated[float | None, Field(description="Part des valeurs attendues réellement reçues")] = None


class EventFile(PublishedFile):
    kind: Literal["event"] = "event"
    season: int
    event_id: str
    name: str
    circuit_id: str
    sessions: list[SessionInfo]
    weekend: list[WeekendRow]
    teammates: list[TeammateRow]
    quality: QualitySummary


# --- Séances ----------------------------------------------------------------------------------------


class QualifyingRow(Contract):
    position: int
    driver_id: str
    constructor_id: str
    phases_ms: tuple[Milliseconds | None, Milliseconds | None, Milliseconds | None]
    gaps_pct: tuple[float | None, float | None, float | None]
    missing: Annotated[dict[str, MissingReason], Field(description="Motif de chaque temps vide, par phase")]
    deleted_laps: int


class QualifyingFile(PublishedFile):
    kind: Literal["qualifying_results"] = "qualifying_results"
    season: int
    event_id: str
    session: Literal["Q"] = "Q"
    results: list[QualifyingRow]


class Pace(Contract):
    laps: Annotated[int, Field(description="Tours retenus après exclusions")]
    is_reliable: bool
    best_ms: Milliseconds | None
    gap_to_best_ms: Milliseconds | None
    mean_ms: Milliseconds | None
    median_ms: Milliseconds | None
    iqr_ms: Milliseconds | None
    detrended_stddev_ms: Annotated[Milliseconds | None, Field(description="Régularité, tendance de relais retirée")]


class Stint(Contract):
    number: int
    compound: str | None
    first_lap: int
    last_lap: int
    tyre_age_at_start_laps: int | None
    pace_laps: int
    median_ms: Milliseconds | None
    trend_ms_per_lap: Annotated[float | None, Field(description="Carburant et piste compris : pas l'usure seule")]
    trend_r2: float | None


class PitStop(Contract):
    lap: int
    pit_lane_ms: Milliseconds | None
    stationary_ms: Milliseconds | None
    track_status: Annotated[
        Literal["green", "vsc", "sc", "red"] | None, Field(description="`red` : attente pendant une suspension")
    ] = None


class RaceRow(Contract):
    position: int
    finish: str
    driver_id: str
    constructor_id: str
    grid: int
    laps: int
    status: str
    points: float
    total_time_ms: Milliseconds | None
    pace: Pace
    stints: list[Stint]
    pit_stops: list[PitStop]


class RaceFile(PublishedFile):
    kind: Literal["race_results"] = "race_results"
    season: int
    event_id: str
    session: Literal["R"] = "R"
    results: list[RaceRow]


class DriverLaps(Contract):
    """Colonnes parallèles : l'indice i décrit le même tour partout."""

    driver_id: str
    lap: list[int]
    time_ms: list[int | None]
    sector1_ms: list[int | None]
    sector2_ms: list[int | None]
    sector3_ms: list[int | None]
    speed_trap_kmh: list[int | None]
    compound: list[str | None]
    tyre_age_laps: list[int | None]
    phase: Annotated[list[int | None], Field(description="Phase de qualifications ; vide en course")]
    track_status: list[Literal["green", "vsc", "sc", "red"]]
    in_lap: list[bool]
    out_lap: list[bool]
    deleted: list[bool]
    pace_exclusion: Annotated[list[str | None], Field(description="Motif d'exclusion du rythme ; null = tour retenu")]


class LapsFile(PublishedFile):
    kind: Literal["laps"] = "laps"
    season: int
    event_id: str
    session: Literal["Q", "R"]
    drivers: list[DriverLaps]


class TelemetryTrace(Contract):
    driver_id: str
    lap: int
    lap_time_ms: Milliseconds
    sector_ends_ms: list[Milliseconds]
    elapsed_ms: list[int]
    speed_kmh: list[float | None]
    throttle_pct: list[int | None]
    brake_pct: list[int | None]
    gear: list[int | None]
    x: list[int]
    y: list[int]
    delta_ms: Annotated[list[int | None], Field(description="Écart au premier tour ; positif = plus lent")]


class TelemetryFile(PublishedFile):
    kind: Literal["telemetry_comparison"] = "telemetry_comparison"
    season: int
    event_id: str
    session: Literal["Q"] = "Q"
    is_estimate: Literal[True] = True
    is_anchored_on_sectors: bool
    drift_before_anchoring_ms: float | None
    position: Annotated[list[float], Field(description="Position commune sur le tour, de 0 à 1")]
    traces: list[TelemetryTrace]


class SectorRow(Contract):
    driver_id: str
    sectors_ms: tuple[Milliseconds | None, Milliseconds | None, Milliseconds | None]
    gaps_ms: tuple[Milliseconds | None, Milliseconds | None, Milliseconds | None]
    speed_trap_kmh: int | None
    best_lap_ms: Milliseconds | None
    theoretical_best_ms: Annotated[Milliseconds | None, Field(description="Somme des trois meilleurs secteurs")]
    unrealised_ms: Annotated[int | None, Field(description="Meilleur tour moins tour théorique")]


class SectorsFile(PublishedFile):
    kind: Literal["sectors"] = "sectors"
    season: int
    event_id: str
    session: Literal["Q", "R"]
    results: list[SectorRow]


class DriverStrategy(Contract):
    driver_id: str
    constructor_id: str
    sequence: Annotated[str, Field(description="Gommes dans l'ordre, séparées par un tiret")]
    stint_laps: list[int]
    stops: int
    first_stop_lap: int | None
    pit_lane_total_ms: Milliseconds | None
    fastest_stationary_ms: Milliseconds | None
    finish: str
    positions_gained: int | None


class StrategyGroup(Contract):
    sequence: str
    drivers: Annotated[int, Field(description="Pilotes classés")]
    best_finish: int
    median_finish: float
    mean_positions_gained: float | None
    mean_pit_lane_ms: Milliseconds | None


class StrategyFile(PublishedFile):
    kind: Literal["strategy"] = "strategy"
    season: int
    event_id: str
    session: Literal["R"] = "R"
    groups: list[StrategyGroup]
    drivers: list[DriverStrategy]


class LapProfile(Contract):
    """Profil calculé sur toutes les mesures du tour, avant réduction du tracé."""

    measured_pct: Annotated[float, Field(description="Part du tour couverte par des mesures")]
    median_interval_ms: int
    top_speed_kmh: int
    min_speed_kmh: int
    mean_speed_kmh: float
    full_throttle_pct: float | None
    braking_pct: float | None
    coasting_pct: float | None
    gear_changes: int
    max_rpm: int | None


class Reduction(Contract):
    """Ce que la réduction du tracé a coûté."""

    received: int
    kept: int
    critical: Annotated[int, Field(description="Points imposés : freinages, rapports, extrêmes, bords de trou")]
    max_speed_error_kmh: Annotated[float, Field(description="Écart maximal après interpolation linéaire")]


class LapTraceFile(PublishedFile):
    """Un tour, en colonnes parallèles. Frein et rapport valent jusqu'au point suivant ; le reste s'interpole."""

    kind: Literal["lap_trace"] = "lap_trace"
    season: int
    event_id: str
    session: Literal["Q"] = "Q"
    driver_id: str
    lap: int
    lap_time_ms: Milliseconds
    sector_ends_ms: list[Milliseconds]
    profile: LapProfile
    reduction: Reduction
    at_ms: list[int]
    position: Annotated[list[float], Field(description="Position sur le tour, commune à tous les pilotes, de 0 à 1")]
    distance_m: Annotated[list[int], Field(description="Distance estimée en intégrant la vitesse")]
    speed_kmh: list[float]
    throttle_pct: list[int | None]
    brake_pct: list[int | None]
    gear: list[int | None]
    rpm: list[int | None]
    x: list[int | None]
    y: list[int | None]
    gaps: Annotated[list[tuple[int, int]], Field(description="Trous de mesure [début, fin] en ms : ne pas relier")]


# --- Statistiques de saison ---------------------------------------------------------------------------


class DriverSeason(Contract):
    driver_id: str
    constructors: list[str]
    championship_position: int | None
    championship_points: float | None
    race_points: float
    sprint_points: float
    starts: int
    wins: int
    podiums: int
    points_finishes: int
    sprint_wins: int
    best_finish: int | None
    mean_finish: float | None
    mean_positions_gained: float | None
    retirements: int
    disqualifications: int
    did_not_start: int
    qualifyings: int
    qualifying_first_places: Annotated[int, Field(description="Premier des qualifications, avant pénalités de grille")]
    q3_appearances: int
    mean_qualifying_position: float | None
    median_qualifying_gap_pct: float | None


class TeammateSeason(Contract):
    constructor_id: str
    driver_a: str
    driver_b: str
    qualifyings: int
    qualifying_a_ahead: int
    median_qualifying_delta_pct: Annotated[float | None, Field(description="B par rapport à A ; positif = B plus lent")]
    races: int
    both_classified: int
    race_a_ahead: Annotated[int, Field(description="Courses où les deux sont classés et A devance B")]
    points_a: float
    points_b: float


class SeasonDriversFile(PublishedFile):
    kind: Literal["season_drivers"] = "season_drivers"
    season: int
    drivers: list[DriverSeason]
    teammates: list[TeammateSeason]


class ConstructorSeason(Contract):
    season: int
    constructor_id: str
    position: int | None
    points: float
    points_share_pct: float | None
    wins: int
    podiums: int
    qualifying_first_places: int
    starts: int
    retirements: int
    retirement_rate_pct: float | None
    disqualifications: int
    best_finish: int | None
    median_qualifying_gap_pct: float | None
    places_gained_on_previous_season: int | None


class SeasonConstructorsFile(PublishedFile):
    kind: Literal["season_constructors"] = "season_constructors"
    season: int
    constructors: list[ConstructorSeason]


class ResultLine(Contract):
    driver_id: str
    constructor_id: str
    grid: int
    finish: str
    outcome: Literal["classified", "retired", "disqualified", "did_not_start"]
    points: float


class SessionResults(Contract):
    event_id: str
    session: Literal["R", "S"]
    results: list[ResultLine]


class SeasonResultsFile(PublishedFile):
    kind: Literal["season_results"] = "season_results"
    season: int
    sessions: list[SessionResults]


# --- Index --------------------------------------------------------------------------------------------


class SeasonEntry(Contract):
    season: int
    events: int
    finished: Annotated[int, Field(description="Courses disposant d'un résultat")]
    detailed: Annotated[int, Field(description="Grands Prix publiés avec tours, pneus et télémétrie")]
    first_race_utc: datetime
    last_race_utc: datetime
    leading_driver_id: str | None
    leading_constructor_id: str | None
    is_complete: bool


class SeasonsIndex(PublishedFile):
    kind: Literal["seasons_index"] = "seasons_index"
    seasons: list[SeasonEntry]


class DriverCareer(Contract):
    """Totaux des seules saisons chargées : ce n'est pas le palmarès d'une carrière."""

    driver_id: str
    given_name: str
    family_name: str
    code: str | None
    nationality: str | None
    first_season: int
    last_season: int
    seasons: int
    starts: int
    wins: int
    podiums: int
    qualifying_first_places: int
    sprint_wins: int
    retirements: int
    points: float
    best_finish: int | None
    best_championship_position: int | None


class DriversIndex(PublishedFile):
    kind: Literal["drivers_index"] = "drivers_index"
    loaded_seasons: list[int]
    drivers: list[DriverCareer]


class ConstructorHistory(Contract):
    constructor_id: str
    name: str
    nationality: str | None
    seasons: list[ConstructorSeason]


class ConstructorsIndex(PublishedFile):
    kind: Literal["constructors_index"] = "constructors_index"
    loaded_seasons: list[int]
    constructors: list[ConstructorHistory]


class CircuitEntry(Circuit):
    editions: int
    last_season: int | None


class CircuitsIndex(PublishedFile):
    kind: Literal["circuits_index"] = "circuits_index"
    loaded_seasons: list[int]
    circuits: list[CircuitEntry]


class CircuitEdition(Contract):
    season: int
    event_id: str
    name: str
    laps: int
    starts: int
    retirements: int
    winner_id: str
    winner_constructor_id: str
    winner_time_ms: Milliseconds | None
    qualifying_first_id: str | None
    won_from_first_qualifying_place: bool | None
    best_qualifying_ms: Milliseconds | None
    best_qualifying_driver_id: str | None
    qualifying_gap_to_record_pct: float | None
    fastest_lap_ms: Milliseconds | None
    fastest_lap_driver_id: str | None
    race_lap_gap_to_record_pct: float | None


class CircuitDriver(Contract):
    driver_id: str
    events: int
    first_season: int
    last_season: int
    wins: int
    best_finish: int | None
    mean_qualifying_gap_pct: float | None
    mean_positions_gained: float | None
    points: float


class CircuitConstructor(Contract):
    constructor_id: str
    events: int
    wins: int
    podiums: int
    retirements: int
    best_finish: int | None
    points: float


class CircuitFile(PublishedFile):
    kind: Literal["circuit"] = "circuit"
    circuit: Circuit
    loaded_seasons: list[int]
    editions: list[CircuitEdition]
    drivers: list[CircuitDriver]
    constructors: list[CircuitConstructor]


class MetricDefinition(Contract):
    id: str
    title: str
    unit: str
    definition: str
    exclusions: str
    sources: list[str]
    limits: str
    fields: Annotated[list[str], Field(description="Colonnes Gold décrites, sous la forme table.colonne")]


class MetricsFile(PublishedFile):
    kind: Literal["metrics"] = "metrics"
    metrics: list[MetricDefinition]


# --- Manifeste --------------------------------------------------------------------------------------


class FileEntry(Contract):
    path: Annotated[str, Field(description="Relatif au dossier `v1`")]
    kind: str
    sha256: str
    version: Annotated[str, Field(description="À ajouter à l'URL (`?v=`) pour contourner le cache de 10 minutes")]
    bytes: int
    gzip_bytes: int
    data_updated_at: datetime


class Partition(Contract):
    event_id: str
    season: int
    race_start_utc: datetime
    sessions: list[Literal["Q", "R"]]
    status: Literal["provisional", "final"]
    data_updated_at: datetime
    checked_at: datetime


class Manifest(Contract):
    kind: Literal["manifest"] = "manifest"
    schema_version: SchemaVersion = SCHEMA_VERSION
    publication_id: str
    published_at: datetime
    engine_version: str
    previous_publication_id: Annotated[str | None, Field(description="Publication remplacée")] = None
    seasons: Annotated[list[int], Field(description="Saisons couvertes par les index")] = []
    licence: str
    licence_url: str
    attribution: list[str]
    disclaimer: str
    partitions: list[Partition]
    files: list[FileEntry]


FILE_KINDS: dict[str, type[PublishedFile]] = {
    "season": SeasonFile,
    "event": EventFile,
    "qualifying_results": QualifyingFile,
    "race_results": RaceFile,
    "laps": LapsFile,
    "telemetry_comparison": TelemetryFile,
    "sectors": SectorsFile,
    "strategy": StrategyFile,
    "lap_trace": LapTraceFile,
    "season_drivers": SeasonDriversFile,
    "season_constructors": SeasonConstructorsFile,
    "season_results": SeasonResultsFile,
    "seasons_index": SeasonsIndex,
    "drivers_index": DriversIndex,
    "constructors_index": ConstructorsIndex,
    "circuits_index": CircuitsIndex,
    "circuit": CircuitFile,
    "metrics": MetricsFile,
}
