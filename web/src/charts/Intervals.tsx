import { scaleLinear } from 'd3-scale'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { MISSING } from '../utils/format'
import { useWidth } from './useWidth'

export interface IntervalRow {
  readonly id: string
  readonly label: ReactNode
  readonly detail?: ReactNode
  readonly to?: string
  readonly estimate: number | null
  readonly low: number | null
  readonly high: number | null
}
interface Props {
  rows: readonly IntervalRow[]
  label: string
  format: (value: number) => string
  /** Lecture de chaque côté de zéro, écrite au-dessus du graphique. */
  sides: [string, string]
}

/** Estimations et intervalles de confiance autour de zéro. Un intervalle qui touche zéro ne permet pas de conclure. */
export function Intervals({ rows, label, format, sides }: Props) {
  const [box, width] = useWidth(520)
  const reach =
    Math.max(0.05, ...rows.flatMap((row) => [row.low, row.high, row.estimate].map((v) => Math.abs(v ?? 0)))) * 1.08
  const plot = Math.max(150, width - (width < 560 ? 0 : 300))
  const toX = scaleLinear([-reach, reach], [8, plot - 8])
  const ticks = toX.ticks(plot < 260 ? 3 : 5)
  return (
    <div ref={box} className="intervals" role="group" aria-label={label} data-narrow={width < 560}>
      <div className="intervals-row head" aria-hidden="true">
        <span />
        <span className="sides" style={{ width: plot }}>
          <em>{sides[0]}</em>
          <em>{sides[1]}</em>
        </span>
        <span />
      </div>
      {rows.map((row) => {
        const isClear = row.low !== null && row.high !== null && (row.low > 0 || row.high < 0)
        return (
          <div className="intervals-row" key={row.id}>
            <span className="bars-label">
              {row.to ? <Link to={row.to}>{row.label}</Link> : row.label}
              {row.detail && <small>{row.detail}</small>}
            </span>
            <svg width={plot} height={34} aria-hidden="true">
              {ticks.map((tick) => (
                <line key={tick} className={tick === 0 ? 'zero' : 'rule'} x1={toX(tick)} x2={toX(tick)} y2={34} />
              ))}
              {row.low !== null && row.high !== null && (
                <path className="whisker" d={`M${toX(row.low)},11v12m0,-6H${toX(row.high)}m0,-6v12`} />
              )}
              {row.estimate !== null && (
                <circle className={isClear ? 'estimate' : 'estimate open'} cx={toX(row.estimate)} cy={17} r={5.5} />
              )}
            </svg>
            <b>
              {row.estimate === null ? MISSING : format(row.estimate)}
              <small>
                {row.low === null || row.high === null ? 'sans intervalle' : `${format(row.low)} à ${format(row.high)}`}
              </small>
            </b>
          </div>
        )
      })}
      <div className="intervals-row axis" aria-hidden="true">
        <span />
        <svg width={plot} height={20}>
          {ticks.map((tick) => (
            <text key={tick} className="tick" x={toX(tick)} y={14} textAnchor="middle">
              {format(tick)}
            </text>
          ))}
        </svg>
        <span />
      </div>
    </div>
  )
}
