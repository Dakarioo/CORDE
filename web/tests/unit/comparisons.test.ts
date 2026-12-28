import { describe, expect, it } from 'vitest'
import { duel, median, pairedPace, qualifyingDelta, signProbability } from '../../src/experiences/comparisons/duel'
import { compareLaps, sectorGaps } from '../../src/experiences/telemetry/compare'
import type { SeasonPerformanceKind } from '../../src/types/contracts'
import { demo, json } from './read'

/** Réponses du moteur Python (`corde compare`) sur les données de démonstration. Le navigateur doit retrouver les mêmes. */
interface Score {
  events: number
  a_ahead: number
  b_ahead: number
  sign_probability: number | null
}
interface DriversAnswer {
  head_to_head: { qualifying: Score; race: Score }
  events: {
    event_id: string
    qualifying_delta_pct: number | null
    paired_laps: number
    race_pace_delta_pct: number | null
  }[]
}
interface LapsAnswer {
  lap_time_delta_ms: number
  sectors: { delta_ms: number }[]
  telemetry: {
    series: { position: number[]; delta_ms: (number | null)[] }
    extremes: { position: number; delta_ms: number; uncertainty_ms: number }[]
  }
}
interface Fixture<Name, Options, Results> {
  name: Name
  options: Options
  result: { results: Results }
}
type Fixtures = (
  | Fixture<'drivers', { season: string; driver_a: string; driver_b: string }, DriversAnswer>
  | Fixture<'teammates', { season: string }, { pairs: (DriversAnswer & { driver_a: string; driver_b: string })[] }>
  | Fixture<'laps', { event: string; session: string; driver_a: string; driver_b: string }, LapsAnswer>
)[]
const fixtures = json<Fixtures>('tests/fixtures/analyses.json')
const duels = fixtures.flatMap((entry) =>
  entry.name === 'drivers' ? [{ season: entry.options.season, a: entry.options.driver_a, b: entry.options.driver_b, answer: entry.result.results }]
  : entry.name === 'teammates' ? entry.result.results.pairs.map((pair) => ({ season: entry.options.season, a: pair.driver_a, b: pair.driver_b, answer: pair as DriversAnswer }))
  : []) // prettier-ignore

describe.each(duels)('duel $a, $b en $season : concordance avec le moteur', ({ season, a, b, answer }) => {
  const found = duel(demo('season_performance', `seasons/${season}/performance.json`), a, b)!
  it('donne le même score et la même probabilité', () => {
    for (const side of ['qualifying', 'race'] as const) {
      const { events, a_ahead, b_ahead, sign_probability } = answer.head_to_head[side]
      const { probability, ...score } = found[side]
      expect(score).toEqual({ events, a: a_ahead, b: b_ahead })
      expect(probability).toBeCloseTo(sign_probability!, 3)
    }
  })
  it('retient les mêmes courses', () => {
    expect(found.meetings.map((row) => row.event)).toEqual(answer.events.map((row) => row.event_id))
  })
  it.each(answer.events)('retrouve les écarts de temps de $event_id', (event) => {
    const root = `seasons/${season}/${event.event_id}`
    const pace = pairedPace(demo('race_pace', `${root}/R/pace.json`), a, b)
    expect(pace.laps).toBe(event.paired_laps)
    if (event.race_pace_delta_pct === null) expect(pace.delta).toBeNull()
    // Les rythmes publiés sont arrondis au millième : le recalcul peut différer d'autant de chaque côté.
    else expect(Math.abs(pace.delta! - event.race_pace_delta_pct)).toBeLessThanOrEqual(0.0021)
    const qualifying = qualifyingDelta(demo('qualifying_results', `${root}/Q/results.json`), a, b)
    expect(qualifying).toBeCloseTo(event.qualifying_delta_pct!, 2)
  })
  it('s’inverse quand on échange les deux pilotes', () => {
    const swapped = duel(demo('season_performance', `seasons/${season}/performance.json`), b, a)!
    expect([swapped.race.a, swapped.race.b]).toEqual([found.race.b, found.race.a])
    expect(swapped.race.probability).toBe(found.race.probability)
  })
})

describe('règles du duel', () => {
  const season = {
    events: ['e1', 'e2', 'e3', 'e4'],
    drivers: [
      { driver_id: 'a', constructor_id: ['x', 'x', 'x', null], qualifying_position: [1, null, 2, null], grid: [1, 2, 3, null], rank: [1, 18, 4, null], outcome: ['classified', 'retired', 'did_not_start', null], common_points: [25, 0, 0, null], qualifying_gap_pct: [], relative_pace_pct: [] },
      { driver_id: 'b', constructor_id: ['x', 'y', 'x', 'x'], qualifying_position: [2, 3, 1, 1], grid: [2, 3, 1, 1], rank: [2, 5, 1, 1], outcome: ['classified', 'classified', 'classified', 'classified'], common_points: [18, 10, 25, 25], qualifying_gap_pct: [], relative_pace_pct: [] },
    ],
  } as unknown as SeasonPerformanceKind // prettier-ignore
  const found = duel(season, 'a', 'b')!
  it('ne compte que les départs communs', () => {
    expect(found.meetings.map((row) => row.event)).toEqual(['e1', 'e2'])
    expect(found.alone).toBe(2)
  })
  it('n’attribue pas une victoire sur abandon', () => expect(found.race).toMatchObject({ events: 1, a: 1, b: 0 }))
  it('ignore une qualification inconnue au lieu de la compter perdue', () => expect(found.qualifying.events).toBe(1))
  it('signale deux voitures différentes', () => expect(found.sameCar).toBe(false))
  it('refuse un pilote absent ou comparé à lui-même', () => {
    expect(duel(season, 'a', 'a')).toBeNull()
    expect(duel(season, 'a', 'inconnu')).toBeNull()
  })
  it('calcule la probabilité exacte d’un partage', () => {
    expect(signProbability(0, 0)).toBeNull()
    expect(signProbability(3, 3)).toBe(1)
    expect(signProbability(6, 0)).toBe(0.03125)
    expect(signProbability(17, 5)).toBeCloseTo(0.0169, 4)
  })
  it('calcule une médiane', () => expect([median([]), median([3, 1, 2]), median([4, 1])]).toEqual([null, 2, 2.5]))
})

describe.each(fixtures.flatMap((entry) => (entry.name === 'laps' ? [entry] : [])))(
  'tours $options.driver_a, $options.driver_b : concordance avec le moteur',
  ({ options, result }) => {
    const root = `seasons/${options.event.slice(4, 8)}/${options.event}`
    const index = demo('telemetry_index', `${root}/${options.session}/telemetry/index.json`)
    const [a, b] = [options.driver_a, options.driver_b].map((id) => demo('lap_trace', `${root}/${index.laps.find((lap) => lap.driver_id === id)!.path}`)) // prettier-ignore
    const { series, extremes } = result.results.telemetry
    const found = compareLaps(a, b, index, series.position)
    it('retrouve l’écart en chaque point, à l’allègement des tracés près', () => {
      const errors = series.delta_ms.flatMap((expected, i) =>
        expected === null || found.delta[i] === null ? [] : [Math.abs(found.delta[i] - expected)],
      )
      expect(errors.length).toBeGreaterThan(series.position.length * 0.9)
      // Même tolérance que le moteur envers ses propres lecteurs : tests/test_requested_laps.py.
      expect(Math.max(...errors)).toBeLessThanOrEqual(found.reductionMs + 12)
    })
    it('ne trace rien là où le moteur ne donne rien', () => {
      const invented = series.delta_ms.filter((expected, i) => expected === null && found.delta[i] !== null)
      expect(invented.length).toBeLessThanOrEqual(2)
    })
    it('annonce la même incertitude aux extrêmes', () => {
      for (const extreme of extremes) {
        const i = series.position.findIndex((position) => position >= extreme.position - 1e-4)
        expect(Math.abs(found.uncertainty[i]! - extreme.uncertainty_ms)).toBeLessThanOrEqual(3)
      }
    })
    it('part de zéro et finit sur l’écart officiel', () => {
      expect(found.delta[0]).toBeCloseTo(0, 0)
      expect(Math.abs(found.delta.at(-1)! - result.results.lap_time_delta_ms)).toBeLessThanOrEqual(1)
    })
    it('donne les écarts exacts par secteur', () => {
      expect(sectorGaps(a, b).map((row) => row.delta)).toEqual(result.results.sectors.map((row) => row.delta_ms))
    })
  },
)

describe('limites de mesure', () => {
  const root = 'seasons/2043/evt_20430802'
  const index = demo('telemetry_index', `${root}/Q/telemetry/index.json`)
  const trace = (i: number) => demo('lap_trace', `${root}/${index.laps[i].path}`)
  it('ne calcule aucun écart quand une distance est incohérente', () => {
    const bad = index.laps.findIndex((lap) => lap.is_distance_consistent === false)
    const good = index.laps.findIndex((lap) => lap.is_distance_consistent !== false)
    const found = compareLaps(trace(good), trace(bad), index)
    expect(found.isAligned).toBe(false)
    expect(found.delta.every((value) => value === null)).toBe(true)
    expect(sectorGaps(trace(good), trace(bad))).toHaveLength(3)
  })
  it('laisse vide un trou de mesure', () => {
    const holed = index.laps.findIndex((_, i) => trace(i).gaps.length > 0)
    const { speed, at } = compareLaps(trace(holed), trace(holed), index).a
    const [from, to] = trace(holed).gaps[0]
    const inside = speed.filter((_, i) => at[i] > from && at[i] < to)
    expect(inside.length).toBeGreaterThan(5)
    expect(inside.every((value) => value === null)).toBe(true)
  })
})
