import { scaleLinear } from 'd3-scale'
import { useId } from 'react'
import { compound } from './compounds'
import type { Band } from './LineChart'
import { useWidth } from './useWidth'

export interface StintBlock {
  readonly compound: string | null
  readonly first: number
  readonly last: number
  readonly title: string
}
export interface StintRow {
  readonly id: string
  readonly label: string
  readonly note?: string
  readonly blocks: readonly StintBlock[]
}

/** Relais de chaque pilote, tour par tour. La lettre de la gomme double toujours la teinte. */
export function StintTimeline({
  rows,
  laps,
  bands,
  label,
}: {
  rows: readonly StintRow[]
  laps: number
  bands?: readonly Band[]
  label: string
}) {
  const [box, width] = useWidth()
  const hatch = useId()
  const left = width < 560 ? 82 : 128
  const line = 26
  const toX = scaleLinear([0.5, laps + 0.5], [left, width - 8])
  const height = rows.length * line + 48
  return (
    <div className="plot" ref={box} style={{ height }}>
      <svg width={width} height={height} role="img" aria-label={label}>
        <defs>
          {(['intermediate', 'wet', 'unknown'] as const).map((name) => (
            <pattern
              key={name}
              id={`${hatch}-${name}`}
              width="6"
              height="6"
              patternUnits="userSpaceOnUse"
              patternTransform={`rotate(${name === 'wet' ? 135 : 45})`}
            >
              <rect width="6" height="6" className={`tyre-ground ${name}`} />
              <line y2="6" className={`tyre-hatch ${name}`} />
            </pattern>
          ))}
        </defs>
        {bands?.map((band) => (
          <g key={`${band.from}${band.label}`}>
            <rect
              className="band"
              x={toX(band.from - 0.5)}
              y={18}
              width={toX(band.to + 0.5) - toX(band.from - 0.5)}
              height={height - 46}
            />
            <text className="band-label" x={toX(band.from - 0.5)} y={12}>
              {band.label}
            </text>
          </g>
        ))}
        {rows.map((row, index) => (
          <g key={row.id} transform={`translate(0,${index * line + 20})`}>
            <text className="name" x={left - 12} y={line / 2 - 2} dy=".32em" textAnchor="end">
              {row.label}
            </text>
            {row.blocks.map((block) => {
              const tyre = compound(block.compound)
              const x = toX(block.first - 0.5)
              const size = Math.max(2, toX(block.last + 0.5) - x - 2)
              const isHatched = ['intermediate', 'wet', 'unknown'].includes(tyre.swatch)
              return (
                <g key={block.first}>
                  <title>{block.title}</title>
                  <rect
                    className={`tyre ${tyre.swatch}`}
                    x={x}
                    width={size}
                    height={line - 6}
                    rx={4}
                    style={isHatched ? { fill: `url(#${hatch}-${tyre.swatch})` } : undefined}
                  />
                  {size > 18 && (
                    <text className={`tyre-letter ${tyre.swatch}`} x={x + 8} y={line / 2 - 3} dy=".34em">
                      {tyre.letter}
                      {size > 46 && <tspan dx="5">{block.last - block.first + 1}</tspan>}
                    </text>
                  )}
                </g>
              )
            })}
            {row.note && (
              <text className="tick" x={toX((row.blocks.at(-1)?.last ?? 0) + 0.5) + 6} y={line / 2 - 2} dy=".32em">
                {row.note}
              </text>
            )}
          </g>
        ))}
        {toX
          .ticks(width < 560 ? 5 : 10)
          .filter((tick) => tick >= 1)
          .map((tick) => (
            <text key={tick} className="tick" x={toX(tick)} y={height - 8} textAnchor="middle">
              {tick}
            </text>
          ))}
      </svg>
    </div>
  )
}
