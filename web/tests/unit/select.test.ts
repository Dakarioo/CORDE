import { describe, expect, it } from 'vitest'
import { cumulativePoints, finishCounts, finishedEvents, neutralisedBands, winnerOf } from '../../src/data/select'
import type { LapsKind } from '../../src/types/contracts'
import { demo } from './read'

describe.each([2041, 2042, 2043])('saison %i', (year) => {
  const season = demo('season', `seasons/${year}/season.json`)
  const results = demo('season_results', `seasons/${year}/results.json`)
  it('retrouve les totaux officiels des pilotes et des écuries', () => {
    const drivers = cumulativePoints(season, results, 'driver').totals
    for (const row of season.driver_standings)
      expect(drivers.get(row.driver_id)?.at(-1) ?? 0, row.driver_id).toBe(row.points)
    const teams = cumulativePoints(season, results, 'team').totals
    for (const row of season.constructor_standings) expect(teams.get(row.constructor_id)?.at(-1) ?? 0).toBe(row.points)
  })
  it('n’affiche que des courses terminées, dans l’ordre', () => {
    const events = finishedEvents(season, results)
    expect(events.map((event) => event.round)).toEqual(events.map((_, i) => i + 1))
    for (const event of events) expect(winnerOf(results, event.event_id)?.finish).toBe('1')
  })
})

it('laisse vide la période avant la première participation', () => {
  const { totals, events } = cumulativePoints(demo('season', 'seasons/2042/season.json'), demo('season_results', 'seasons/2042/results.json'), 'driver') // prettier-ignore
  // Novakova remplace Grantham à partir de la quatrième manche.
  expect(events).toHaveLength(6)
  expect(totals.get('drv_novakova')!.slice(0, 3)).toEqual([null, null, null])
  expect(totals.get('drv_novakova')![3]).not.toBeNull()
  expect(totals.get('drv_grantham')!.at(-1)).not.toBeNull()
})

it('compte à part les courses sans classement', () => {
  expect(finishCounts(['1', '1', '3', 'R', 'D'])).toEqual({ places: [2, 0, 1, 0, 0, 0, 0, 0, 0, 0], unclassified: 2 })
})

it('regroupe les tours neutralisés', () => {
  const file = { drivers: [{ lap: [1, 2, 3, 4, 5], track_status: ['green', 'sc', 'sc', 'green', 'vsc'] }, { lap: [1, 2, 3], track_status: ['green', 'sc', 'sc'] }] } as unknown as LapsKind // prettier-ignore
  expect(neutralisedBands(file)).toEqual([
    { from: 2, to: 3, label: 'SC' },
    { from: 5, to: 5, label: 'VSC' },
  ])
})
