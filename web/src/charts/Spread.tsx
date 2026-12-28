import { scaleLinear } from 'd3-scale'
import { useWidth } from './useWidth'

export interface SpreadRow {
  readonly id: string
  readonly label: string
  readonly center: number
  /** Étendue interquartile : la moitié des tours tient dedans. */
  readonly spread: number
  readonly points: readonly number[]
  readonly role: 'a' | 'b' | 'context'
}
interface Props {
  rows: readonly SpreadRow[]
  label: string
  format: (value: number) => string
  onSelect?: (id: string) => void
}

/** Répartition des tours de chaque pilote autour de sa médiane. Les tours sont montrés, pas seulement résumés. */
export function Spread({ rows, label, format, onSelect }: Props) {
  const [box, width] = useWidth(640)
  const left = width < 520 ? 82 : 132
  const right = 64
  const values = rows.flatMap((row) => [...row.points, row.center])
  const low = Math.min(0, ...values)
  const high = Math.max(0.1, ...values)
  const toX = scaleLinear([low, high], [left, width - right]).nice()
  const line = 28
  const height = rows.length * line + 30
  return (
    <div className="plot" ref={box} style={{ height }}>
      <svg width={width} height={height} role="img" aria-label={label}>
        {toX.ticks(width < 520 ? 4 : 7).map((tick) => (
          <g key={tick}>
            <line className={tick === 0 ? 'zero' : 'rule'} x1={toX(tick)} x2={toX(tick)} y2={height - 24} />
            <text className="tick" x={toX(tick)} y={height - 7} textAnchor="middle">
              {format(tick)}
            </text>
          </g>
        ))}
        {rows.map((row, index) => (
          <g
            key={row.id}
            className={`spread ${row.role}`}
            transform={`translate(0,${index * line + line / 2})`}
            onClick={() => onSelect?.(row.id)}
          >
            <title>{`${row.label} : médiane ${format(row.center)}, ${row.points.length} tours`}</title>
            <rect className="hit" y={-line / 2} width={width} height={line} />
            <text className="name" x={left - 12} dy=".32em" textAnchor="end">
              {row.label}
            </text>
            {row.points.map((value, i) => (
              <circle key={i} className="lap" cx={toX(value)} r={2.6} />
            ))}
            <rect
              className="box"
              x={toX(row.center - row.spread / 2)}
              width={Math.max(2, toX(row.center + row.spread / 2) - toX(row.center - row.spread / 2))}
              y={-6}
              height={12}
              rx={6}
            />
            <line className="center" x1={toX(row.center)} x2={toX(row.center)} y1={-9} y2={9} />
            <text className="value" x={width - right + 10} dy=".32em">
              {format(row.center)}
            </text>
          </g>
        ))}
      </svg>
    </div>
  )
}
