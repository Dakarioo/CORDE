import type { QualifyingLine, RacePaceKind, SeasonPerformanceKind } from '../../types/contracts'

/**
 * Duel de deux pilotes, recalculé dans le navigateur à partir des colonnes publiées par le moteur.
 * Règles de `compare_drivers` (data-engine/src/corde/performance/drivers.py). Signe : B moins A, positif = A devant.
 */
export function median(values: readonly number[]): number | null {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const middle = sorted.length >> 1
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2
}

/**
 * Probabilité d'un partage au moins aussi déséquilibré si chaque course se jouait à pile ou face. Test des signes
 * bilatéral, sur des Grands Prix entiers : jamais sur des tours, qui ne sont pas indépendants.
 */
export function signProbability(aAhead: number, bAhead: number): number | null {
  const count = aAhead + bAhead
  if (!count) return null
  let tail = 0
  for (let k = Math.max(aAhead, bAhead); k <= count; k++) {
    let ways = 1
    for (let i = 0; i < k; i++) ways = (ways * (count - i)) / (i + 1)
    tail += ways
  }
  return Math.min(1, (2 * tail) / 2 ** count)
}

export interface Tally {
  readonly events: number
  readonly a: number
  readonly b: number
  readonly probability: number | null
}
const tally = (gaps: number[]): Tally => {
  const a = gaps.filter((gap) => gap > 0).length
  const b = gaps.filter((gap) => gap < 0).length
  return { events: gaps.length, a, b, probability: signProbability(a, b) }
}

export interface Meeting {
  readonly event: string
  readonly teamA: string | null
  readonly teamB: string | null
  readonly gridA: number | null
  readonly gridB: number | null
  readonly rankA: number | null
  readonly rankB: number | null
  readonly pointsA: number | null
  readonly pointsB: number | null
  readonly bothClassified: boolean
  readonly qualifyingA: number | null
  readonly qualifyingB: number | null
}
export interface Duel {
  /** Courses où les deux pilotes ont pris le départ. */
  readonly meetings: Meeting[]
  /** Courses où un seul des deux était au départ. */
  readonly alone: number
  readonly qualifying: Tally
  readonly race: Tally
  /** Vrai si les deux partageaient la même écurie à chaque rencontre. */
  readonly sameCar: boolean
}

export function duel(season: SeasonPerformanceKind, a: string, b: string): Duel | null {
  const first = season.drivers.find((driver) => driver.driver_id === a)
  const second = season.drivers.find((driver) => driver.driver_id === b)
  if (!first || !second || a === b) return null
  const started = (outcome: string | null) => outcome !== null && outcome !== 'did_not_start'
  let alone = 0
  const meetings = season.events.flatMap((event, i): Meeting[] => {
    const both = started(first.outcome[i]) && started(second.outcome[i])
    if (!both) {
      if (first.outcome[i] !== null || second.outcome[i] !== null) alone++
      return []
    }
    return [
      {
        event,
        teamA: first.constructor_id[i],
        teamB: second.constructor_id[i],
        gridA: first.grid[i],
        gridB: second.grid[i],
        rankA: first.rank[i],
        rankB: second.rank[i],
        pointsA: first.common_points[i],
        pointsB: second.common_points[i],
        bothClassified: first.outcome[i] === 'classified' && second.outcome[i] === 'classified',
        qualifyingA: first.qualifying_position[i],
        qualifyingB: second.qualifying_position[i],
      },
    ]
  })
  if (!meetings.length) return null
  const difference = (x: number | null, y: number | null) => (x === null || y === null ? [] : [y - x])
  return {
    meetings,
    alone,
    qualifying: tally(meetings.flatMap((m) => difference(m.qualifyingA, m.qualifyingB))),
    race: tally(meetings.filter((m) => m.bothClassified).flatMap((m) => difference(m.rankA, m.rankB))),
    sameCar: meetings.every((m) => m.teamA === m.teamB),
  }
}

type Phases = Pick<QualifyingLine, 'driver_id' | 'phases_ms'>
/** Écart de qualifications en %, sur la dernière phase où les deux pilotes ont un temps. */
export function qualifyingDelta(file: { results: readonly Phases[] }, a: string, b: string): number | null {
  const of = (id: string) => file.results.find((row) => row.driver_id === id)?.phases_ms
  const [first, second] = [of(a), of(b)]
  if (!first || !second) return null
  for (const phase of [2, 1, 0]) {
    const [x, y] = [first[phase], second[phase]]
    if (x !== null && y !== null) return 100 * (y / x - 1)
  }
  return null
}

/** Nombre minimal de tours appariés pour parler d'un rythme (`min_laps_for_pace`). */
export const MIN_PAIRED_LAPS = 5

/**
 * Rythme de course apparié : médiane des écarts entre les deux pilotes au même numéro de tour, tours retenus des deux
 * côtés. Le rythme publié est relatif à la même médiane du peloton pour les deux : leur rapport rend l'écart exact.
 */
export function pairedPace(file: RacePaceKind, a: string, b: string): { laps: number; delta: number | null } {
  const of = (id: string) => file.drivers.find((driver) => driver.driver_id === id)
  const [first, second] = [of(a), of(b)]
  if (!first || !second) return { laps: 0, delta: null }
  const other = new Map(second.lap.map((lap, i) => [lap, i]))
  const gaps = first.lap.flatMap((lap, i) => {
    const j = other.get(lap)
    if (j === undefined || first.exclusion[i] !== null || second.exclusion[j] !== null) return []
    const [x, y] = [first.relative_pct[i], second.relative_pct[j]]
    return x === null || y === null ? [] : [100 * ((1 + y / 100) / (1 + x / 100) - 1)]
  })
  return { laps: gaps.length, delta: gaps.length >= MIN_PAIRED_LAPS ? median(gaps) : null }
}
