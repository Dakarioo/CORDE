/* Généré par scripts/make-types.mjs depuis data-engine/contracts/v1. Ne pas modifier. */

export interface Contracts {
  circuit: CircuitKind
  circuits_index: CircuitsIndexKind
  constructors_index: ConstructorsIndexKind
  drivers_index: DriversIndexKind
  event: EventKind
  lap_trace: LapTraceKind
  laps: LapsKind
  manifest: ManifestKind
  metrics: MetricsKind
  qualifying_results: QualifyingResultsKind
  race_pace: RacePaceKind
  race_results: RaceResultsKind
  season: SeasonKind
  season_constructors: SeasonConstructorsKind
  season_drivers: SeasonDriversKind
  season_performance: SeasonPerformanceKind
  season_results: SeasonResultsKind
  season_strategies: SeasonStrategiesKind
  season_teammates: SeasonTeammatesKind
  seasons_index: SeasonsIndexKind
  sectors: SectorsKind
  stint_evolution: StintEvolutionKind
  strategy: StrategyKind
  telemetry_comparison: TelemetryComparisonKind
  telemetry_index: TelemetryIndexKind
  trends: TrendsKind
}
export interface CircuitKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'circuit'
  circuit: Circuit
  loaded_seasons: number[]
  editions: CircuitEdition[]
  drivers: CircuitDriver[]
  constructors: CircuitConstructor[]
  profiles?: CircuitProfile[]
}
export interface Provenance {
  sources: SourceRef[]
  licence: string
  licence_url: string
  attribution: string[]
  /**
   * Modifications apportées par CORDE aux données d'origine
   */
  changes?: string[]
}
export interface SourceRef {
  provider: string
  resource: string
  /**
   * Première collecte du contenu utilisé (UTC)
   */
  collected_at: string
  /**
   * Version publiée par le fournisseur, s'il en publie
   */
  version?: string | null
  /**
   * Adresse de cette version
   */
  url?: string | null
}
export interface Circuit {
  circuit_id: string
  name: string
  locality: string
  country: string
  latitude: number
  longitude: number
}
export interface CircuitEdition {
  season: number
  event_id: string
  name: string
  laps: number
  starts: number
  retirements: number
  winner_id: string
  winner_constructor_id: string
  winner_time_ms: number | null
  qualifying_first_id: string | null
  won_from_first_qualifying_place: boolean | null
  best_qualifying_ms: number | null
  best_qualifying_driver_id: string | null
  qualifying_gap_to_record_pct: number | null
  fastest_lap_ms: number | null
  fastest_lap_driver_id: string | null
  race_lap_gap_to_record_pct: number | null
}
export interface CircuitDriver {
  driver_id: string
  events: number
  first_season: number
  last_season: number
  wins: number
  best_finish: number | null
  mean_qualifying_gap_pct: number | null
  mean_positions_gained: number | null
  points: number
}
export interface CircuitConstructor {
  constructor_id: string
  events: number
  wins: number
  podiums: number
  retirements: number
  best_finish: number | null
  points: number
}
/**
 * Édition chargée en détail : ce qui caractérise la course et le tour de qualifications.
 */
export interface CircuitProfile {
  season: number
  event_id: string
  neutralised_laps_pct: number
  green_stops: number | null
  median_pit_lane_ms: number | null
  median_stationary_ms: number | null
  mean_stops: number | null
  had_wet_tyres: boolean | null
  grid_finish_correlation: number | null
  telemetry_laps: number | null
  median_full_throttle_pct: number | null
  median_braking_pct: number | null
  median_top_speed_kmh: number | null
}
export interface CircuitsIndexKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'circuits_index'
  loaded_seasons: number[]
  circuits: CircuitEntry[]
}
export interface CircuitEntry {
  circuit_id: string
  name: string
  locality: string
  country: string
  latitude: number
  longitude: number
  editions: number
  last_season: number | null
}
export interface ConstructorsIndexKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'constructors_index'
  loaded_seasons: number[]
  constructors: ConstructorHistory[]
}
export interface ConstructorHistory {
  constructor_id: string
  name: string
  nationality: string | null
  seasons: ConstructorSeason[]
}
export interface ConstructorSeason {
  season: number
  constructor_id: string
  position: number | null
  points: number
  points_share_pct: number | null
  wins: number
  podiums: number
  qualifying_first_places: number
  starts: number
  retirements: number
  retirement_rate_pct: number | null
  disqualifications: number
  best_finish: number | null
  median_qualifying_gap_pct: number | null
  places_gained_on_previous_season: number | null
}
export interface DriversIndexKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'drivers_index'
  loaded_seasons: number[]
  drivers: DriverCareer[]
}
/**
 * Totaux des seules saisons chargées : ce n'est pas le palmarès d'une carrière.
 */
export interface DriverCareer {
  driver_id: string
  given_name: string
  family_name: string
  code: string | null
  nationality: string | null
  first_season: number
  last_season: number
  seasons: number
  starts: number
  wins: number
  podiums: number
  qualifying_first_places: number
  sprint_wins: number
  retirements: number
  points: number
  best_finish: number | null
  best_championship_position: number | null
}
export interface EventKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'event'
  season: number
  event_id: string
  name: string
  circuit_id: string
  sessions: SessionInfo[]
  weekend: WeekendRow[]
  teammates: TeammateRow[]
  quality: QualitySummary
}
export interface SessionInfo {
  code: 'Q' | 'R'
  starts_at: string
  ends_at: string
  utc_offset_min: number
  entries: Entry[]
  weather: WeatherSummary
}
export interface Entry {
  driver_id: string
  constructor_id: string
  /**
   * Valable pour cette séance seulement
   */
  car_number: number
  code: string
  team_colour: string | null
}
export interface WeatherSummary {
  readings: number
  /**
   * Minimum, moyenne, maximum
   */
  air_temperature_c: [number, number, number] | null
  /**
   * Minimum, moyenne, maximum
   */
  track_temperature_c: [number, number, number] | null
  /**
   * Part des relevés avec pluie, de 0 à 1
   */
  rain_share: number | null
}
export interface WeekendRow {
  driver_id: string
  constructor_id: string
  qualifying_position: number | null
  grid: number
  finish: string
  status: string
  points: number
  positions_gained: number | null
  implied_time_penalty_ms: number | null
}
export interface TeammateRow {
  session: 'Q' | 'R'
  constructor_id: string
  driver_a: string
  driver_b: string
  basis: 'qualifying_last_common_phase' | 'race_median_pace'
  phase: number | null
  laps_a: number | null
  laps_b: number | null
  /**
   * Durée en millisecondes
   */
  value_a_ms: number
  /**
   * Durée en millisecondes
   */
  value_b_ms: number
  /**
   * B moins A ; positif = B plus lent
   */
  delta_ms: number
  delta_pct: number
}
export interface QualitySummary {
  passed: number
  not_tested: number
  warnings: string[]
  /**
   * Part des valeurs attendues réellement reçues
   */
  completeness_pct?: number | null
}
/**
 * Un tour, en colonnes parallèles. Frein et rapport valent jusqu'au point suivant ; le reste s'interpole.
 */
export interface LapTraceKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'lap_trace'
  season: number
  event_id: string
  session?: 'Q' | 'R'
  driver_id: string
  lap: number
  /**
   * Durée en millisecondes
   */
  lap_time_ms: number
  /**
   * Items: Durée en millisecondes
   */
  sector_ends_ms: number[]
  profile: LapProfile
  reduction: Reduction
  at_ms: number[]
  /**
   * Position sur le tour, commune à tous les pilotes, de 0 à 1
   */
  position: number[]
  /**
   * Distance estimée en intégrant la vitesse
   */
  distance_m: number[]
  speed_kmh: number[]
  throttle_pct: (number | null)[]
  brake_pct: (number | null)[]
  gear: (number | null)[]
  rpm: (number | null)[]
  x: (number | null)[]
  y: (number | null)[]
  /**
   * Trous de mesure [début, fin] en ms : ne pas relier
   */
  gaps: [number, number][]
}
/**
 * Profil calculé sur toutes les mesures du tour, avant réduction du tracé.
 */
export interface LapProfile {
  /**
   * Part du tour couverte par des mesures
   */
  measured_pct: number
  median_interval_ms: number
  top_speed_kmh: number
  min_speed_kmh: number
  mean_speed_kmh: number
  full_throttle_pct: number | null
  braking_pct: number | null
  coasting_pct: number | null
  gear_changes: number
  max_rpm: number | null
}
/**
 * Ce que la réduction du tracé a coûté.
 */
export interface Reduction {
  received: number
  kept: number
  /**
   * Points imposés : freinages, rapports, extrêmes, bords de trou
   */
  critical: number
  /**
   * Écart maximal après interpolation linéaire
   */
  max_speed_error_kmh: number
  /**
   * Écart maximal sur l'instant de passage à une position : borne l'erreur d'un delta
   */
  max_time_error_ms?: number | null
}
export interface LapsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'laps'
  season: number
  event_id: string
  session: 'Q' | 'R'
  drivers: DriverLaps[]
}
/**
 * Colonnes parallèles : l'indice i décrit le même tour partout.
 */
export interface DriverLaps {
  driver_id: string
  lap: number[]
  time_ms: (number | null)[]
  sector1_ms: (number | null)[]
  sector2_ms: (number | null)[]
  sector3_ms: (number | null)[]
  speed_trap_kmh: (number | null)[]
  compound: (string | null)[]
  tyre_age_laps: (number | null)[]
  /**
   * Phase de qualifications ; vide en course
   */
  phase: (number | null)[]
  track_status: ('green' | 'vsc' | 'sc' | 'red')[]
  in_lap: boolean[]
  out_lap: boolean[]
  deleted: boolean[]
  /**
   * Motif d'exclusion du rythme ; null = tour retenu
   */
  pace_exclusion: (string | null)[]
}
export interface ManifestKind {
  kind?: 'manifest'
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  publication_id: string
  published_at: string
  engine_version: string
  /**
   * Publication remplacée
   */
  previous_publication_id?: string | null
  /**
   * Saisons couvertes par les index
   */
  seasons?: number[]
  licence: string
  licence_url: string
  attribution: string[]
  sources?: ManifestSource[]
  disclaimer: string
  partitions: Partition[]
  files: FileEntry[]
}
/**
 * Une source réellement utilisée par la publication, avec ce que sa licence demande d'indiquer.
 */
export interface ManifestSource {
  provider: string
  /**
   * Page du projet
   */
  documentation: string
  licence: string
  licence_url: string
  attribution: string
  changes: string[]
  version: string | null
  /**
   * Adresse de la version utilisée
   */
  url: string | null
  /**
   * Collecte la plus récente (UTC)
   */
  collected_at: string
}
export interface Partition {
  event_id: string
  season: number
  race_start_utc: string
  sessions: ('Q' | 'R')[]
  status: 'provisional' | 'final'
  data_updated_at: string
  checked_at: string
}
export interface FileEntry {
  /**
   * Relatif au dossier `v1`
   */
  path: string
  kind: string
  sha256: string
  /**
   * À ajouter à l'URL (`?v=`) pour contourner le cache de 10 minutes
   */
  version: string
  bytes: number
  gzip_bytes: number
  data_updated_at: string
}
export interface MetricsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'metrics'
  metrics: MetricDefinition[]
}
export interface MetricDefinition {
  id: string
  title: string
  unit: string
  definition: string
  exclusions: string
  /**
   * Fournisseurs dont l'indicateur a besoin. Si `provenance` n'en cite pas un, la part qui en dépend manque à cette publication
   */
  sources: string[]
  limits: string
  /**
   * Colonnes Gold décrites, sous la forme table.colonne
   */
  fields: string[]
}
export interface QualifyingResultsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'qualifying_results'
  season: number
  event_id: string
  session?: 'Q'
  results: QualifyingRow[]
}
export interface QualifyingRow {
  position: number
  driver_id: string
  constructor_id: string
  /**
   * @minItems 3
   * @maxItems 3
   */
  phases_ms: [number | null, number | null, number | null]
  /**
   * @minItems 3
   * @maxItems 3
   */
  gaps_pct: [number | null, number | null, number | null]
  /**
   * Motif de chaque temps vide, par phase
   */
  missing: {
    [k: string]: 'absent' | 'not_applicable' | 'not_provided' | 'invalid'
  }
  deleted_laps: number
}
export interface RacePaceKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'race_pace'
  season: number
  event_id: string
  session?: 'R'
  drivers: RelativePace[]
  teammates: TeammatePace[]
  excluded_laps: ExcludedLaps[]
}
export interface RelativePace {
  driver_id: string
  constructor_id: string
  relative_laps: number
  /**
   * Négatif : plus rapide que la voiture médiane au même tour
   */
  relative_pace_pct: number
  relative_iqr_pct: number
  gap_to_best_pace_pct: number
  qualifying_gap_pct: number | null
  /**
   * Tours indépendants équivalents
   */
  effective_observations: number | null
  detrended_stddev_ms: number | null
  /**
   * Même pilote avant et après chaque étape de filtrage
   */
  filters: PaceFilters
  lap: number[]
  /**
   * Par tour ; vide si le tour est écarté
   */
  relative_pct: (number | null)[]
  exclusion: (string | null)[]
}
export interface PaceFilters {
  timed?: PaceStep | null
  structural?: PaceStep | null
  representative?: PaceStep | null
}
export interface PaceStep {
  laps: number
  /**
   * Durée en millisecondes
   */
  mean_ms: number
  /**
   * Durée en millisecondes
   */
  median_ms: number
  stddev_ms: number | null
  /**
   * Durée en millisecondes
   */
  iqr_ms: number
}
export interface TeammatePace {
  constructor_id: string
  driver_a: string
  driver_b: string
  paired_laps: number
  delta_pct: Estimate
}
/**
 * Écart B moins A. Sans intervalle, les groupes indépendants sont trop peu nombreux pour en donner un.
 */
export interface Estimate {
  estimate: number
  low: number | null
  high: number | null
  excludes_zero: boolean | null
  observations: number
  /**
   * Grands Prix, ou blocs de tours, rééchantillonnés ensemble
   */
  groups: number
}
export interface ExcludedLaps {
  reason: string
  count: number
}
export interface RaceResultsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'race_results'
  season: number
  event_id: string
  session?: 'R'
  results: RaceRow[]
}
export interface RaceRow {
  position: number
  finish: string
  driver_id: string
  constructor_id: string
  grid: number
  laps: number
  status: string
  points: number
  total_time_ms: number | null
  pace: Pace
  stints: Stint[]
  pit_stops: PitStop[]
}
export interface Pace {
  /**
   * Tours retenus après exclusions
   */
  laps: number
  is_reliable: boolean
  best_ms: number | null
  gap_to_best_ms: number | null
  mean_ms: number | null
  median_ms: number | null
  iqr_ms: number | null
  /**
   * Régularité, tendance de relais retirée
   */
  detrended_stddev_ms: number | null
}
export interface Stint {
  number: number
  compound: string | null
  first_lap: number
  last_lap: number
  tyre_age_at_start_laps: number | null
  pace_laps: number
  median_ms: number | null
  /**
   * Carburant et piste compris : pas l'usure seule
   */
  trend_ms_per_lap: number | null
  trend_r2: number | null
}
export interface PitStop {
  lap: number
  pit_lane_ms: number | null
  stationary_ms: number | null
  /**
   * `red` : attente pendant une suspension
   */
  track_status?: 'green' | 'vsc' | 'sc' | 'red' | null
}
export interface SeasonKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'season'
  season: number
  events: CalendarEvent[]
  circuits: Circuit[]
  drivers: Driver[]
  constructors: Constructor[]
  driver_standings: DriverStanding[]
  constructor_standings: ConstructorStanding[]
}
export interface CalendarEvent {
  event_id: string
  /**
   * Peut changer si une manche est annulée : ne pas s'en servir de clé
   */
  round: number
  name: string
  circuit_id: string
  /**
   * Minuit UTC : la source donne le jour, pas l'heure
   */
  race_start_utc: string
  has_sprint: boolean
  qualifying_start_utc?: string | null
  /**
   * Séances publiées ; vide = pas encore de données
   */
  sessions: ('Q' | 'R')[]
}
export interface Driver {
  driver_id: string
  given_name: string
  family_name: string
  code: string | null
  date_of_birth: string | null
  nationality: string | null
}
export interface Constructor {
  constructor_id: string
  name: string
  nationality: string | null
}
export interface DriverStanding {
  driver_id: string
  position: number | null
  points: number
  wins: number
}
export interface ConstructorStanding {
  constructor_id: string
  position: number | null
  points: number
  wins: number
  points_share_pct: number | null
}
export interface SeasonConstructorsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'season_constructors'
  season: number
  constructors: ConstructorSeason[]
}
export interface SeasonDriversKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'season_drivers'
  season: number
  drivers: DriverSeason[]
  teammates: TeammateSeason[]
}
export interface DriverSeason {
  driver_id: string
  constructors: string[]
  championship_position: number | null
  championship_points: number | null
  race_points: number
  sprint_points: number
  starts: number
  wins: number
  podiums: number
  points_finishes: number
  sprint_wins: number
  best_finish: number | null
  mean_finish: number | null
  mean_positions_gained: number | null
  retirements: number
  disqualifications: number
  did_not_start: number
  qualifyings: number
  /**
   * Premier des qualifications, avant pénalités de grille
   */
  qualifying_first_places: number
  q3_appearances: number
  mean_qualifying_position: number | null
  median_qualifying_gap_pct: number | null
}
export interface TeammateSeason {
  constructor_id: string
  driver_a: string
  driver_b: string
  qualifyings: number
  qualifying_a_ahead: number
  /**
   * B par rapport à A ; positif = B plus lent
   */
  median_qualifying_delta_pct: number | null
  races: number
  both_classified: number
  /**
   * Courses où les deux sont classés et A devance B
   */
  race_a_ahead: number
  points_a: number
  points_b: number
}
/**
 * Données atomiques : elles suffisent à comparer deux pilotes quelconques, sans fichier par paire.
 */
export interface SeasonPerformanceKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'season_performance'
  season: number
  events: string[]
  points_scale: number[]
  drivers: DriverEvents[]
}
/**
 * Colonnes parallèles à `events` ; vide partout où le pilote était absent.
 */
export interface DriverEvents {
  driver_id: string
  constructor_id: (string | null)[]
  qualifying_position: (number | null)[]
  qualifying_gap_pct: (number | null)[]
  grid: (number | null)[]
  rank: (number | null)[]
  outcome: ('classified' | 'retired' | 'disqualified' | 'did_not_start' | null)[]
  /**
   * Même barème pour toutes les saisons, sprints exclus
   */
  common_points: (number | null)[]
  relative_pace_pct: (number | null)[]
}
export interface SeasonResultsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'season_results'
  season: number
  sessions: SessionResults[]
  qualifying?: EventQualifying[]
  /**
   * Vide si la source de la saison n'en donne pas
   */
  pit_stops?: EventPitStops[]
}
export interface SessionResults {
  event_id: string
  session: 'R' | 'S'
  results: ResultLine[]
}
export interface ResultLine {
  driver_id: string
  constructor_id: string
  /**
   * 0 : départ des stands ; vide : aucune place sur la grille
   */
  grid: number | null
  finish: string
  outcome: 'classified' | 'retired' | 'disqualified' | 'did_not_start'
  points: number
  /**
   * Libellé de la source, dont le motif d'abandon
   */
  status?: string | null
  /**
   * Vide : la source ne le donne pas
   */
  laps?: number | null
  total_time_ms?: number | null
  fastest_lap_ms?: number | null
}
export interface EventQualifying {
  event_id: string
  results: QualifyingLine[]
}
export interface QualifyingLine {
  position: number
  driver_id: string
  constructor_id: string
  /**
   * @minItems 3
   * @maxItems 3
   */
  phases_ms: [number | null, number | null, number | null]
  /**
   * Écart au meilleur temps de la dernière phase disputée
   */
  gap_pct: number | null
}
export interface EventPitStops {
  event_id: string
  stops: PitLanePass[]
}
export interface PitLanePass {
  driver_id: string
  stop: number
  lap: number
  /**
   * Voie des stands ; comprend l'attente si la course est suspendue
   */
  pit_lane_ms: number | null
}
export interface SeasonStrategiesKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'season_strategies'
  season: number
  by_stops: StopGroup[]
  grid_expectation: GridExpectation | null
}
export interface StopGroup {
  stops: number
  drivers: number
  events: number
  median_finish: number
  mean_places_vs_expected: number | null
  relative_pace_pct: number | null
  with_neutralised_stop_pct: number
}
export interface GridExpectation {
  classified: number
  slope: number
  intercept: number
  r2: number
}
export interface SeasonTeammatesKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'season_teammates'
  season: number
  duels: TeammateDuel[]
}
export interface TeammateDuel {
  constructor_id: string
  driver_a: string
  driver_b: string
  races: number
  qualifying_a_ahead: number
  qualifying_b_ahead: number
  race_a_ahead: number
  race_b_ahead: number
  qualifying_delta_pct: Estimate | null
  race_pace_delta_pct: Estimate | null
}
export interface SeasonsIndexKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'seasons_index'
  seasons: SeasonEntry[]
}
export interface SeasonEntry {
  season: number
  events: number
  /**
   * Courses disposant d'un résultat
   */
  finished: number
  /**
   * Grands Prix publiés avec tours, pneus et télémétrie
   */
  detailed: number
  first_race_utc: string
  last_race_utc: string
  leading_driver_id: string | null
  leading_constructor_id: string | null
  is_complete: boolean
}
export interface SectorsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'sectors'
  season: number
  event_id: string
  session: 'Q' | 'R'
  results: SectorRow[]
}
export interface SectorRow {
  driver_id: string
  /**
   * @minItems 3
   * @maxItems 3
   */
  sectors_ms: [number | null, number | null, number | null]
  /**
   * @minItems 3
   * @maxItems 3
   */
  gaps_ms: [number | null, number | null, number | null]
  speed_trap_kmh: number | null
  best_lap_ms: number | null
  /**
   * Somme des trois meilleurs secteurs
   */
  theoretical_best_ms: number | null
  /**
   * Meilleur tour moins tour théorique
   */
  unrealised_ms: number | null
}
export interface StintEvolutionKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'stint_evolution'
  season: number
  event_id: string
  session?: 'R'
  stints: StintEvolution[]
  compounds: CompoundPace[]
  compound_pairs: CompoundPair[]
}
export interface StintEvolution {
  driver_id: string
  stint_number: number
  compound: string | null
  first_lap: number
  last_lap: number
  tyre_age_at_start_laps: number | null
  pace_laps: number
  median_ms: number | null
  trend_ms_per_lap: number | null
  trend_r2: number | null
  relative_laps: number | null
  relative_pace_pct: number | null
  /**
   * Dernier tiers moins premier tiers du relais
   */
  early_to_late_pct: number | null
  relative_trend_pct_per_lap: number | null
  change_from_previous_stint_pct: number | null
}
export interface CompoundPace {
  compound: string
  condition: 'dry' | 'wet' | 'unknown'
  drivers: number
  laps: number
  /**
   * Durée en millisecondes
   */
  median_ms: number
  relative_pace_pct: number | null
  median_tyre_age_laps: number | null
}
/**
 * Pilotes ayant roulé avec les deux gommes. Le moment de la course et l'âge des gommes restent mêlés à l'écart.
 */
export interface CompoundPair {
  compound_a: string
  compound_b: string
  drivers: number
  /**
   * B moins A ; positif = B plus lente
   */
  delta_pct: number
  drivers_slower_on_b: number
  tyre_age_difference_laps: number | null
}
export interface StrategyKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'strategy'
  season: number
  event_id: string
  session?: 'R'
  groups: StrategyGroup[]
  drivers: DriverStrategy[]
}
export interface StrategyGroup {
  sequence: string
  /**
   * Pilotes classés
   */
  drivers: number
  best_finish: number
  median_finish: number
  mean_positions_gained: number | null
  mean_pit_lane_ms: number | null
}
export interface DriverStrategy {
  driver_id: string
  constructor_id: string
  /**
   * Gommes dans l'ordre, séparées par un tiret
   */
  sequence: string
  stint_laps: number[]
  stops: number
  first_stop_lap: number | null
  pit_lane_total_ms: number | null
  fastest_stationary_ms: number | null
  finish: string
  positions_gained: number | null
  stop_laps?: number[]
  /**
   * Arrêts sous voiture de sécurité, réelle ou virtuelle
   */
  neutralised_stops?: number | null
  /**
   * Places gagnées face à l'arrivée attendue depuis la grille ; pas un effet
   */
  places_vs_expected?: number | null
  relative_pace_pct?: number | null
}
export interface TelemetryComparisonKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'telemetry_comparison'
  season: number
  event_id: string
  session?: 'Q'
  is_estimate?: true
  is_anchored_on_sectors: boolean
  drift_before_anchoring_ms: number | null
  /**
   * Position commune sur le tour, de 0 à 1
   */
  position: number[]
  traces: TelemetryTrace[]
}
export interface TelemetryTrace {
  driver_id: string
  lap: number
  /**
   * Durée en millisecondes
   */
  lap_time_ms: number
  /**
   * Items: Durée en millisecondes
   */
  sector_ends_ms: number[]
  elapsed_ms: number[]
  speed_kmh: (number | null)[]
  throttle_pct: (number | null)[]
  brake_pct: (number | null)[]
  gear: (number | null)[]
  x: number[]
  y: number[]
  /**
   * Écart au premier tour ; positif = plus lent
   */
  delta_ms: (number | null)[]
}
/**
 * Tours comparables d'une séance. Deux tracés se comparent à même `position` : l'écart est la différence des
 * `at_ms` interpolés.
 */
export interface TelemetryIndexKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  kind?: 'telemetry_index'
  season: number
  event_id: string
  session: 'Q' | 'R'
  uncertainty: TelemetryUncertainty | null
  laps: TelemetryLapEntry[]
}
/**
 * Erreur probable de l'écart entre deux repères, estimée de deux façons indépendantes.
 */
export interface TelemetryUncertainty {
  landmark_checks: number
  landmark_error_median_ms: number | null
  landmark_error_p90_ms: number | null
  coordinate_checks: number
  coordinate_gap_median_ms: number | null
  coordinate_gap_p90_ms: number | null
  /**
   * À diviser par la vitesse locale pour obtenir l'incertitude en un point du tour
   */
  coordinate_gap_p90_m?: number | null
}
export interface TelemetryLapEntry {
  driver_id: string
  lap: number
  /**
   * Durée en millisecondes
   */
  lap_time_ms: number
  /**
   * Tracé du tour, relatif au dossier du Grand Prix
   */
  path: string
  /**
   * Tour ajouté à la demande, et non meilleur tour du pilote
   */
  is_requested: boolean
  /**
   * Correction d'horloge appliquée ; vide : non vérifiée
   */
  clock_offset_ms: number | null
  clock_spread_ms: number | null
  /**
   * Faux : un secteur estimé trop court ou trop long, écart sans valeur entre les repères
   */
  is_distance_consistent?: boolean | null
  profile: DrivingProfile
  braking_zones: BrakingZone[]
  /**
   * Part du temps par rapport
   */
  gear_share_pct: {
    [k: string]: number
  }
  /**
   * Part du temps par tranche, borne basse en km/h
   */
  speed_share_pct: {
    [k: string]: number
  }
}
export interface DrivingProfile {
  mean_throttle_pct: number | null
  throttle_stddev_pct: number | null
  partial_throttle_pct: number | null
  throttle_brake_overlap_pct: number | null
  full_throttle_releases: number
  braking_phases: number
  median_braking_ms: number | null
  largest_speed_drop_kmh: number | null
  speed_p10_kmh: number
  speed_p50_kmh: number
  speed_p90_kmh: number
}
export interface BrakingZone {
  zone: number
  start_ms: number
  duration_ms: number
  /**
   * Temps écoulé depuis la dernière mesure sans frein
   */
  onset_uncertainty_ms: number | null
  start_position: number
  /**
   * Début le plus précoce possible
   */
  earliest_position: number | null
  start_distance_m: number
  entry_speed_kmh: number
  min_speed_kmh: number
  /**
   * Un trou de mesure touche la phase : valeurs peu sûres
   */
  touches_gap: boolean
}
export interface TrendsKind {
  schema_version?: '1.0.0' | '1.1.0' | '1.2.0' | '1.3.0'
  /**
   * Dernier changement constaté chez un fournisseur (UTC)
   */
  data_updated_at: string
  provenance: Provenance
  /**
   * Limites à afficher près des chiffres
   */
  notes?: string[]
  calculation_version: string
  method: string[]
  kind?: 'trends'
  seasons: number[]
  /**
   * Saisons en cours ou chargées en partie
   */
  incomplete: string[]
  drivers: DriverTrend[]
  constructors: ConstructorTrend[]
}
export interface DriverTrend {
  season: number
  driver_id: string
  constructors: string[]
  starts: number
  common_points: number
  common_points_per_start: number | null
  classified_rate_pct: number | null
  median_finish: number | null
  median_qualifying_gap_pct: number | null
  median_relative_pace_pct: number | null
  events_with_pace: number
}
export interface ConstructorTrend {
  season: number
  constructor_id: string
  events: number
  starts: number
  common_points: number
  common_points_share_pct: number
  retirement_rate_pct: number | null
  median_best_qualifying_gap_pct: number | null
  median_best_relative_pace_pct: number | null
  median_teammate_pace_gap_pct: number | null
  events_with_pace: number
}
