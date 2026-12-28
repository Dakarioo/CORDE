import { scaleLinear } from 'd3-scale'
import { MISSING } from '../utils/format'
import { useWidth } from './useWidth'

export interface Delta {
  readonly id: string
  readonly label: string
  readonly title: string
  readonly value: number | null
}
interface Props {
  deltas: readonly Delta[]
  label: string
  format: (value: number) => string
  sides: [string, string]
  height?: number
  /** Vrai quand les deux sens ont la même nature : aucun pilote A ou B. */
  isPlain?: boolean
}

/** Un écart signé par course. Au-dessus de zéro : A devant, en bleu plein ; en dessous : B devant, contour gris. */
export function DeltaBars({ deltas, label, format, sides, height = 230, isPlain }: Props) {
  const [box, width] = useWidth(560)
  const left = 54
  const reach = Math.max(0.05, ...deltas.map((delta) => Math.abs(delta.value ?? 0))) * 1.12
  const toY = scaleLinear([-reach, reach], [height - 30, 8])
  const step = (width - left) / Math.max(1, deltas.length)
  const bar = Math.min(22, step - 5)
  const every = Math.ceil(46 / step)
  return (
    <div className="plot" ref={box} style={{ height }}>
      <svg width={width} height={height} role="img" aria-label={label}>
        {toY.ticks(4).map((tick) => (
          <g key={tick} transform={`translate(${left},${toY(tick)})`}>
            <line className={tick === 0 ? 'zero' : 'rule'} x2={width - left} />
            <text className="tick" x={-10} dy=".32em" textAnchor="end">
              {format(tick)}
            </text>
          </g>
        ))}
        <text className="side" x={left + 4} y={16}>
          {sides[0]}
        </text>
        <text className="side" x={left + 4} y={height - 36}>
          {sides[1]}
        </text>
        {deltas.map((delta, index) => {
          const x = left + index * step + (step - bar) / 2
          return (
            <g key={delta.id}>
              <title>{`${delta.title} : ${delta.value === null ? MISSING : format(delta.value)}`}</title>
              <rect className="hit" x={left + index * step} width={step} height={height} />
              {delta.value === null ? (
                <text className="absent" x={x + bar / 2} y={toY(0) + 4} textAnchor="middle">
                  ×
                </text>
              ) : (
                <rect
                  className={isPlain || delta.value >= 0 ? 'delta a' : 'delta b'}
                  x={x}
                  width={bar}
                  y={Math.min(toY(0), toY(delta.value))}
                  height={Math.max(1.5, Math.abs(toY(delta.value) - toY(0)))}
                  rx={3}
                />
              )}
              {index % every === 0 && (
                <text className="tick" x={x + bar / 2} y={height - 8} textAnchor="middle">
                  {delta.label}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}
