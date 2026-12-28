import type { Band } from '../charts/LineChart'
import type { LapsKind, ResultLine, SeasonKind, SeasonResultsKind, SessionResults } from '../types/contracts'

/** Mises en forme des exports pour l'affichage : trier, cumuler, regrouper. Aucune statistique n'est recalculée ici. */

export type Kind = 'driver' | 'team'
const idOf = (kind: Kind, row: ResultLine) => (kind === 'driver' ? row.driver_id : row.constructor_id)

/** Courses de la saison dont le résultat est publié, dans l'ordre du calendrier. */
export function finishedEvents(season: SeasonKind, results: SeasonResultsKind) {
  const raced = new Set(results.sessions.filter((entry) => entry.session === 'R').map((entry) => entry.event_id))
  return season.events.filter((event) => raced.has(event.event_id)).sort((a, b) => a.round - b.round)
}

export const raceOf = (results: SeasonResultsKind, event: string): SessionResults | undefined =>
  results.sessions.find((entry) => entry.event_id === event && entry.session === 'R')

export const winnerOf = (results: SeasonResultsKind, event: string) =>
  raceOf(results, event)?.results.find((row) => row.finish === '1')

/** Total de points après chaque course, sprints compris. `null` avant la première participation, pas zéro. */
export function cumulativePoints(season: SeasonKind, results: SeasonResultsKind, kind: Kind) {
  const events = finishedEvents(season, results)
  const totals = new Map<string, (number | null)[]>()
  events.forEach((event, index) => {
    for (const session of results.sessions.filter((entry) => entry.event_id === event.event_id))
      for (const row of session.results) {
        const id = idOf(kind, row)
        const series = totals.get(id) ?? events.map(() => null)
        series[index] = (series[index] ?? 0) + row.points
        totals.set(id, series)
      }
    for (const series of totals.values()) {
      const before = index ? series[index - 1] : null
      if (before !== null) series[index] = before + (series[index] ?? 0)
    }
  })
  return { events, totals }
}

/** Nombre d'arrivées à chaque place, puis abandons et autres cas. */
export function finishCounts(finishes: readonly string[]) {
  const places = finishes.filter((finish) => /^\d+$/.test(finish)).map(Number)
  const top = Math.max(10, ...places)
  return {
    places: Array.from({ length: top }, (_, i) => places.filter((place) => place === i + 1).length),
    unclassified: finishes.length - places.length,
  }
}

const STATUS = { sc: 'SC', vsc: 'VSC', red: 'Drapeau rouge' } as const
/** Tours neutralisés, regroupés en plages : statut de la plupart des pilotes au même numéro de tour. */
export function neutralisedBands(file: LapsKind): Band[] {
  const votes = new Map<number, Record<string, number>>()
  for (const driver of file.drivers)
    driver.lap.forEach((lap, i) => {
      const vote = votes.get(lap) ?? {}
      vote[driver.track_status[i]] = (vote[driver.track_status[i]] ?? 0) + 1
      votes.set(lap, vote)
    })
  const bands: { from: number; to: number; label: string }[] = []
  for (const [lap, vote] of [...votes].sort(([a], [b]) => a - b)) {
    const [status] = Object.entries(vote).sort(([, a], [, b]) => b - a)[0]
    if (status === 'green') continue
    const label = STATUS[status as keyof typeof STATUS] ?? status
    const last = bands.at(-1)
    if (last && last.label === label && last.to === lap - 1) last.to = lap
    else bands.push({ from: lap, to: lap, label })
  }
  return bands
}
