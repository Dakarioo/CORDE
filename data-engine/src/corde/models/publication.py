"""Contrats des fichiers publiés pour le web, version 1.

Ces modèles valident chaque fichier avant publication et produisent les JSON Schema de `contracts/v1`.
Un ajout de fichier ou de champ facultatif augmente la version mineure. Tout autre changement ouvre un dossier `v2`.
Un fichier écrit par une version mineure précédente reste valable : une publication peut donc en réunir plusieurs.

    1.0.0   saison, Grand Prix, résultats, tours, tracé comparé
    1.1.0   index, statistiques de saison, circuits, secteurs, stratégies, tracés par pilote, définitions
    1.2.0   comparaisons : index de télémétrie, rythme, relais, pilotes, coéquipiers et stratégies de saison, tendances
    1.3.0   provenance : version, adresse et transformations de chaque source, liste des sources au manifeste ;
            résultats de saison : qualifications, arrêts, tours, temps et motif d'abandon ; `grid` peut être vide
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.3.0"
SchemaVersion = Literal["1.0.0", "1.1.0", "1.2.0", "1.3.0"]

Milliseconds = Annotated[int, Field(description="Durée en millisecondes")]
MissingReason = Literal["absent", "not_applicable", "not_provided", "invalid"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceRef(Contract):
    provider: str
    resource: str
    collected_at: Annotated[datetime, Field(description="Première collecte du contenu utilisé (UTC)")]
    version: Annotated[str | None, Field(description="Version publiée par le fournisseur, s'il en publie")] = None
    url: Annotated[str | None, Field(description="Adresse de cette version")] = None


class Provenance(Contract):
    sources: list[SourceRef]
    licence: str
    licence_url: str
    attribution: list[str]
    changes: Annotated[list[str], Field(description="Modifications apportées par CORDE aux données d'origine")] = []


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
    race_start_utc: Annotated[datetime, Field(description="Minuit UTC : la source donne le jour, pas l'heure")]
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
    stop_laps: list[int] = []
    neutralised_stops: Annotated[
        int | None, Field(description="Arrêts sous voiture de sécurité, réelle ou virtuelle")
    ] = None
    places_vs_expected: Annotated[
        float | None, Field(description="Places gagnées face à l'arrivée attendue depuis la grille ; pas un effet")
    ] = None
    relative_pace_pct: float | None = None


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
    max_time_error_ms: Annotated[
        float | None,
        Field(description="Écart maximal sur l'instant de passage à une position : borne l'erreur d'un delta"),
    ] = None


class LapTraceFile(PublishedFile):
    """Un tour, en colonnes parallèles. Frein et rapport valent jusqu'au point suivant ; le reste s'interpole."""

    kind: Literal["lap_trace"] = "lap_trace"
    season: int
    event_id: str
    session: Literal["Q", "R"] = "Q"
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
    grid: Annotated[int | None, Field(description="0 : départ des stands ; vide : aucune place sur la grille")]
    finish: str
    outcome: Literal["classified", "retired", "disqualified", "did_not_start"]
    points: float
    status: Annotated[str | None, Field(description="Libellé de la source, dont le motif d'abandon")] = None
    laps: Annotated[int | None, Field(description="Vide : la source ne le donne pas")] = None
    total_time_ms: Milliseconds | None = None
    fastest_lap_ms: Milliseconds | None = None


class SessionResults(Contract):
    event_id: str
    session: Literal["R", "S"]
    results: list[ResultLine]


class QualifyingLine(Contract):
    position: int
    driver_id: str
    constructor_id: str
    phases_ms: tuple[Milliseconds | None, Milliseconds | None, Milliseconds | None]
    gap_pct: Annotated[float | None, Field(description="Écart au meilleur temps de la dernière phase disputée")]


class EventQualifying(Contract):
    event_id: str
    results: list[QualifyingLine]


class PitLanePass(Contract):
    driver_id: str
    stop: int
    lap: int
    pit_lane_ms: Annotated[
        Milliseconds | None, Field(description="Voie des stands ; comprend l'attente si la course est suspendue")
    ]


class EventPitStops(Contract):
    event_id: str
    stops: list[PitLanePass]


class SeasonResultsFile(PublishedFile):
    kind: Literal["season_results"] = "season_results"
    season: int
    sessions: list[SessionResults]
    qualifying: list[EventQualifying] = []
    pit_stops: Annotated[list[EventPitStops], Field(description="Vide si la source de la saison n'en donne pas")] = []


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


class CircuitProfile(Contract):
    """Édition chargée en détail : ce qui caractérise la course et le tour de qualifications."""

    season: int
    event_id: str
    neutralised_laps_pct: float
    green_stops: int | None
    median_pit_lane_ms: Milliseconds | None
    median_stationary_ms: Milliseconds | None
    mean_stops: float | None
    had_wet_tyres: bool | None
    grid_finish_correlation: float | None
    telemetry_laps: int | None
    median_full_throttle_pct: float | None
    median_braking_pct: float | None
    median_top_speed_kmh: int | None


class CircuitFile(PublishedFile):
    kind: Literal["circuit"] = "circuit"
    circuit: Circuit
    loaded_seasons: list[int]
    editions: list[CircuitEdition]
    drivers: list[CircuitDriver]
    constructors: list[CircuitConstructor]
    profiles: list[CircuitProfile] = []


# --- Comparaisons ---------------------------------------------------------------------------------------


class Estimate(Contract):
    """Écart B moins A. Sans intervalle, les groupes indépendants sont trop peu nombreux pour en donner un."""

    estimate: float
    low: float | None
    high: float | None
    excludes_zero: bool | None
    observations: int
    groups: Annotated[int, Field(description="Grands Prix, ou blocs de tours, rééchantillonnés ensemble")]


class ComparisonFile(PublishedFile):
    """Fichier issu d'une analyse : `method` dit comment, `calculation_version` change avec les formules."""

    calculation_version: str
    method: list[str]


class TelemetryUncertainty(Contract):
    """Erreur probable de l'écart entre deux repères, estimée de deux façons indépendantes."""

    landmark_checks: int
    landmark_error_median_ms: float | None
    landmark_error_p90_ms: float | None
    coordinate_checks: int
    coordinate_gap_median_ms: float | None
    coordinate_gap_p90_ms: float | None
    coordinate_gap_p90_m: Annotated[
        float | None,
        Field(description="À diviser par la vitesse locale pour obtenir l'incertitude en un point du tour"),
    ] = None


class BrakingZone(Contract):
    zone: int
    start_ms: int
    duration_ms: int
    onset_uncertainty_ms: Annotated[int | None, Field(description="Temps écoulé depuis la dernière mesure sans frein")]
    start_position: float
    earliest_position: Annotated[float | None, Field(description="Début le plus précoce possible")]
    start_distance_m: int
    entry_speed_kmh: int
    min_speed_kmh: int
    touches_gap: Annotated[bool, Field(description="Un trou de mesure touche la phase : valeurs peu sûres")]


class DrivingProfile(Contract):
    mean_throttle_pct: float | None
    throttle_stddev_pct: float | None
    partial_throttle_pct: float | None
    throttle_brake_overlap_pct: float | None
    full_throttle_releases: int
    braking_phases: int
    median_braking_ms: int | None
    largest_speed_drop_kmh: int | None
    speed_p10_kmh: int
    speed_p50_kmh: int
    speed_p90_kmh: int


class TelemetryLapEntry(Contract):
    driver_id: str
    lap: int
    lap_time_ms: Milliseconds
    path: Annotated[str, Field(description="Tracé du tour, relatif au dossier du Grand Prix")]
    is_requested: Annotated[bool, Field(description="Tour ajouté à la demande, et non meilleur tour du pilote")]
    clock_offset_ms: Annotated[float | None, Field(description="Correction d'horloge appliquée ; vide : non vérifiée")]
    clock_spread_ms: float | None
    is_distance_consistent: Annotated[
        bool | None,
        Field(description="Faux : un secteur estimé trop court ou trop long, écart sans valeur entre les repères"),
    ] = None
    profile: DrivingProfile
    braking_zones: list[BrakingZone]
    gear_share_pct: Annotated[dict[str, float], Field(description="Part du temps par rapport")]
    speed_share_pct: Annotated[dict[str, float], Field(description="Part du temps par tranche, borne basse en km/h")]


class TelemetryIndexFile(PublishedFile):
    """Tours comparables d'une séance. Deux tracés se comparent à même `position` : l'écart est la différence des
    `at_ms` interpolés."""

    kind: Literal["telemetry_index"] = "telemetry_index"
    season: int
    event_id: str
    session: Literal["Q", "R"]
    uncertainty: TelemetryUncertainty | None
    laps: list[TelemetryLapEntry]


class PaceStep(Contract):
    laps: int
    mean_ms: Milliseconds
    median_ms: Milliseconds
    stddev_ms: Milliseconds | None
    iqr_ms: Milliseconds


class PaceFilters(Contract):
    timed: PaceStep | None = None
    structural: PaceStep | None = None
    representative: PaceStep | None = None


class RelativePace(Contract):
    driver_id: str
    constructor_id: str
    relative_laps: int
    relative_pace_pct: Annotated[float, Field(description="Négatif : plus rapide que la voiture médiane au même tour")]
    relative_iqr_pct: float
    gap_to_best_pace_pct: float
    qualifying_gap_pct: float | None
    effective_observations: Annotated[float | None, Field(description="Tours indépendants équivalents")]
    detrended_stddev_ms: Milliseconds | None
    filters: Annotated[PaceFilters, Field(description="Même pilote avant et après chaque étape de filtrage")]
    lap: list[int]
    relative_pct: Annotated[list[float | None], Field(description="Par tour ; vide si le tour est écarté")]
    exclusion: list[str | None]


class TeammatePace(Contract):
    constructor_id: str
    driver_a: str
    driver_b: str
    paired_laps: int
    delta_pct: Estimate


class ExcludedLaps(Contract):
    reason: str
    count: int


class RacePaceFile(ComparisonFile):
    kind: Literal["race_pace"] = "race_pace"
    season: int
    event_id: str
    session: Literal["R"] = "R"
    drivers: list[RelativePace]
    teammates: list[TeammatePace]
    excluded_laps: list[ExcludedLaps]


class StintEvolution(Contract):
    driver_id: str
    stint_number: int
    compound: str | None
    first_lap: int
    last_lap: int
    tyre_age_at_start_laps: int | None
    pace_laps: int
    median_ms: Milliseconds | None
    trend_ms_per_lap: float | None
    trend_r2: float | None
    relative_laps: int | None
    relative_pace_pct: float | None
    early_to_late_pct: Annotated[float | None, Field(description="Dernier tiers moins premier tiers du relais")]
    relative_trend_pct_per_lap: float | None
    change_from_previous_stint_pct: float | None


class CompoundPace(Contract):
    compound: str
    condition: Literal["dry", "wet", "unknown"]
    drivers: int
    laps: int
    median_ms: Milliseconds
    relative_pace_pct: float | None
    median_tyre_age_laps: float | None


class CompoundPair(Contract):
    """Pilotes ayant roulé avec les deux gommes. Le moment de la course et l'âge des gommes restent mêlés à l'écart."""

    compound_a: str
    compound_b: str
    drivers: int
    delta_pct: Annotated[float, Field(description="B moins A ; positif = B plus lente")]
    drivers_slower_on_b: int
    tyre_age_difference_laps: float | None


class StintsFile(ComparisonFile):
    kind: Literal["stint_evolution"] = "stint_evolution"
    season: int
    event_id: str
    session: Literal["R"] = "R"
    stints: list[StintEvolution]
    compounds: list[CompoundPace]
    compound_pairs: list[CompoundPair]


class DriverEvents(Contract):
    """Colonnes parallèles à `events` ; vide partout où le pilote était absent."""

    driver_id: str
    constructor_id: list[str | None]
    qualifying_position: list[int | None]
    qualifying_gap_pct: list[float | None]
    grid: list[int | None]
    rank: list[int | None]
    outcome: list[Literal["classified", "retired", "disqualified", "did_not_start"] | None]
    common_points: Annotated[list[int | None], Field(description="Même barème pour toutes les saisons, sprints exclus")]
    relative_pace_pct: list[float | None]


class SeasonPerformanceFile(ComparisonFile):
    """Données atomiques : elles suffisent à comparer deux pilotes quelconques, sans fichier par paire."""

    kind: Literal["season_performance"] = "season_performance"
    season: int
    events: list[str]
    points_scale: list[int]
    drivers: list[DriverEvents]


class TeammateDuel(Contract):
    constructor_id: str
    driver_a: str
    driver_b: str
    races: int
    qualifying_a_ahead: int
    qualifying_b_ahead: int
    race_a_ahead: int
    race_b_ahead: int
    qualifying_delta_pct: Estimate | None
    race_pace_delta_pct: Estimate | None


class SeasonTeammatesFile(ComparisonFile):
    kind: Literal["season_teammates"] = "season_teammates"
    season: int
    duels: list[TeammateDuel]


class StopGroup(Contract):
    stops: int
    drivers: int
    events: int
    median_finish: float
    mean_places_vs_expected: float | None
    relative_pace_pct: float | None
    with_neutralised_stop_pct: float


class GridExpectation(Contract):
    classified: int
    slope: float
    intercept: float
    r2: float


class SeasonStrategiesFile(ComparisonFile):
    kind: Literal["season_strategies"] = "season_strategies"
    season: int
    by_stops: list[StopGroup]
    grid_expectation: GridExpectation | None


class DriverTrend(Contract):
    season: int
    driver_id: str
    constructors: list[str]
    starts: int
    common_points: int
    common_points_per_start: float | None
    classified_rate_pct: float | None
    median_finish: float | None
    median_qualifying_gap_pct: float | None
    median_relative_pace_pct: float | None
    events_with_pace: int


class ConstructorTrend(Contract):
    season: int
    constructor_id: str
    events: int
    starts: int
    common_points: int
    common_points_share_pct: float
    retirement_rate_pct: float | None
    median_best_qualifying_gap_pct: float | None
    median_best_relative_pace_pct: float | None
    median_teammate_pace_gap_pct: float | None
    events_with_pace: int


class TrendsFile(ComparisonFile):
    kind: Literal["trends"] = "trends"
    seasons: list[int]
    incomplete: Annotated[list[str], Field(description="Saisons en cours ou chargées en partie")]
    drivers: list[DriverTrend]
    constructors: list[ConstructorTrend]


# --- Définitions ----------------------------------------------------------------------------------------


class MetricDefinition(Contract):
    id: str
    title: str
    unit: str
    definition: str
    exclusions: str
    sources: Annotated[
        list[str],
        Field(
            description="Fournisseurs dont l'indicateur a besoin. Si `provenance` n'en cite pas un, la part qui en "
            "dépend manque à cette publication"
        ),
    ]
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


class ManifestSource(Contract):
    """Une source réellement utilisée par la publication, avec ce que sa licence demande d'indiquer."""

    provider: str
    documentation: Annotated[str, Field(description="Page du projet")]
    licence: str
    licence_url: str
    attribution: str
    changes: list[str]
    version: str | None
    url: Annotated[str | None, Field(description="Adresse de la version utilisée")]
    collected_at: Annotated[datetime, Field(description="Collecte la plus récente (UTC)")]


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
    sources: list[ManifestSource] = []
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
    "telemetry_index": TelemetryIndexFile,
    "race_pace": RacePaceFile,
    "stint_evolution": StintsFile,
    "season_performance": SeasonPerformanceFile,
    "season_teammates": SeasonTeammatesFile,
    "season_strategies": SeasonStrategiesFile,
    "trends": TrendsFile,
}
