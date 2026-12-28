import { bisectRight } from 'd3-array'
import type { LapTraceKind, TelemetryIndexKind, TelemetryLapEntry } from '../../types/contracts'

/**
 * Comparaison de deux tours à même position, selon data-engine/reports/phase_03/07_ANALYTICS_CONTRACTS.md :
 * interpoler l'instant de passage dans les deux tracés, soustraire, ne rien tracer dans un trou de mesure, et donner
 * l'incertitude de l'endroit. Signe : B moins A, positif = B en retard.
 */
export const GRID = 400
type Series = (number | null)[]

export interface LapSide {
  readonly at: number[]
  readonly speed: Series
  readonly throttle: Series
  readonly brake: Series
  readonly gear: Series
  readonly rpm: Series
  readonly x: Series
  readonly y: Series
}
export interface LapComparison {
  readonly position: number[]
  readonly distance: number[]
  readonly a: LapSide
  readonly b: LapSide
  /** Vide quand la distance de l'un des tours n'est pas crédible : seuls les secteurs se comparent alors. */
  readonly delta: Series
  readonly uncertainty: Series
  readonly isAligned: boolean
  /** Erreur ajoutée au plus par la réduction des deux tracés, en ms. */
  readonly reductionMs: number
}

const between = (xs: readonly number[], x: number) => Math.min(Math.max(bisectRight(xs, x), 1), xs.length - 1)

/** Valeurs d'un tour sur une grille commune. Vitesse et position : interpolées. Pédales, rapport, régime : maintenus. */
export function resample(trace: LapTraceKind, grid: readonly number[]): LapSide {
  const xs = trace.position
  const side = { at: [] as number[], speed: [] as Series, throttle: [] as Series, brake: [] as Series, gear: [] as Series, rpm: [] as Series, x: [] as Series, y: [] as Series } // prettier-ignore
  for (const position of grid) {
    const i = between(xs, position)
    const span = xs[i] - xs[i - 1]
    const t = span > 0 ? Math.min(1, Math.max(0, (position - xs[i - 1]) / span)) : 0
    const at = trace.at_ms[i - 1] + (trace.at_ms[i] - trace.at_ms[i - 1]) * t
    const inGap = trace.gaps.some(([from, to]) => at > from && at < to)
    const linear = (values: Series) => {
      const [p, q] = [values[i - 1], values[i]]
      return inGap || p === null || q === null ? null : p + (q - p) * t
    }
    const held = (values: Series) => (inGap ? null : t >= 1 ? values[i] : values[i - 1])
    side.at.push(at)
    side.speed.push(linear(trace.speed_kmh))
    side.throttle.push(held(trace.throttle_pct))
    side.brake.push(held(trace.brake_pct))
    side.gear.push(held(trace.gear))
    side.rpm.push(held(trace.rpm))
    side.x.push(linear(trace.x))
    side.y.push(linear(trace.y))
  }
  return side
}

export function compareLaps(
  a: LapTraceKind,
  b: LapTraceKind,
  index: TelemetryIndexKind,
  grid: readonly number[] = Array.from({ length: GRID }, (_, i) => i / (GRID - 1)),
): LapComparison {
  const entry = (trace: LapTraceKind) =>
    index.laps.find((lap) => lap.driver_id === trace.driver_id && lap.lap === trace.lap)
  const isAligned = [a, b].every((trace) => entry(trace)?.is_distance_consistent !== false)
  const [first, second] = [resample(a, grid), resample(b, grid)]
  const metres = index.uncertainty?.coordinate_gap_p90_m ?? null
  const known = grid.map((_, i) => isAligned && first.speed[i] !== null && second.speed[i] !== null)
  const length = a.distance_m.at(-1) ?? 0
  return {
    position: [...grid],
    distance: grid.map((position) => position * length),
    a: first,
    b: second,
    isAligned,
    delta: grid.map((_, i) => (known[i] ? second.at[i] - first.at[i] : null)),
    uncertainty: grid.map((_, i) => {
      const slowest = Math.min(first.speed[i] ?? 0, second.speed[i] ?? 0)
      return known[i] && metres !== null && slowest > 0 ? (metres * 3600) / slowest : null
    }),
    reductionMs: (a.reduction.max_time_error_ms ?? 0) + (b.reduction.max_time_error_ms ?? 0),
  }
}

export interface SectorGap {
  readonly sector: number
  readonly a: number
  readonly b: number
  readonly delta: number
}
/** Secteurs chronométrés : exacts, contrairement à l'écart progressif. */
export function sectorGaps(a: LapTraceKind, b: LapTraceKind): SectorGap[] {
  if (a.sector_ends_ms.length !== 2 || b.sector_ends_ms.length !== 2) return []
  const cut = (trace: LapTraceKind) => {
    const [first, second] = trace.sector_ends_ms
    return [first, second - first, trace.lap_time_ms - second]
  }
  const [x, y] = [cut(a), cut(b)]
  return x.map((value, i) => ({ sector: i + 1, a: value, b: y[i], delta: y[i] - value }))
}

/** Limites propres à deux tours, à afficher avec le graphique. */
export function lapWarnings(entries: TelemetryLapEntry[], traces: LapTraceKind[], label: (id: string) => string) {
  const warnings: string[] = []
  entries.forEach((entry, i) => {
    const name = `${label(entry.driver_id)}, tour ${entry.lap}`
    if (entry.clock_offset_ms === null)
      warnings.push(`${name} : horloge non vérifiée, un décalage de 0,1 à 1 s reste possible.`)
    else if (Math.abs(entry.clock_offset_ms) >= 100)
      warnings.push(`${name} : mesures décalées de ${Math.round(Math.abs(entry.clock_offset_ms))} ms, corrigées par le moteur.`) // prettier-ignore
    if (entry.is_distance_consistent === false)
      warnings.push(`${name} : distance incohérente avec les autres tours. Seuls les secteurs sont comparés.`)
    const { gaps, profile } = traces[i]
    if (gaps.length)
      warnings.push(`${name} : ${gaps.length} trou(s) de mesure, laissé(s) vide(s). Tour mesuré à ${Math.round(profile.measured_pct)} %.`) // prettier-ignore
  })
  return warnings
}

/** Position des deux fins de secteur sur le tour, lue dans le tracé. */
export function sectorPositions(trace: LapTraceKind): number[] {
  return trace.sector_ends_ms.map((end) => {
    const i = between(trace.at_ms, end)
    const span = trace.at_ms[i] - trace.at_ms[i - 1]
    const t = span > 0 ? (end - trace.at_ms[i - 1]) / span : 0
    return trace.position[i - 1] + (trace.position[i] - trace.position[i - 1]) * t
  })
}

/** Portions du tour sans mesure, en position, pour les signaler sur les courbes. */
export function gapPositions(trace: LapTraceKind): [number, number][] {
  const at = (ms: number) => {
    const i = between(trace.at_ms, ms)
    const span = trace.at_ms[i] - trace.at_ms[i - 1]
    return (
      trace.position[i - 1] +
      (trace.position[i] - trace.position[i - 1]) * (span > 0 ? (ms - trace.at_ms[i - 1]) / span : 0)
    )
  }
  return trace.gaps.map(([from, to]) => [at(from), at(to)])
}
