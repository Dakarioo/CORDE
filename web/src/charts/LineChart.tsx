import { extent } from 'd3-array'
import { scaleLinear } from 'd3-scale'
import { area, line } from 'd3-shape'
import { useMemo, useState, type ReactNode } from 'react'
import { MISSING } from '../utils/format'
import { useWidth } from './useWidth'

export interface Point {
  readonly x: number
  readonly y: number | null
}
export interface Line {
  readonly id: string
  readonly label: string
  readonly points: readonly Point[]
  /** `a` et `b` : les deux séries comparées. `context` : le reste, discret et absent de l'infobulle. */
  readonly role: 'a' | 'b' | 'context'
  readonly dots?: boolean
}
/** Marge d'incertitude autour d'une courbe. */
export interface Margin {
  readonly x: number
  readonly low: number | null
  readonly high: number | null
}
export interface Band {
  readonly from: number
  readonly to: number
  readonly label: string
}
interface Props {
  /** Ce que montre le graphique, pour un lecteur d'écran. */
  label: string
  lines: readonly Line[]
  x: { label: string; format: (x: number) => string; ticks?: readonly number[]; short?: (x: number) => string }
  y: {
    format: (y: number) => string
    domain?: [number, number]
    ticks?: readonly number[]
    invert?: boolean
    zero?: boolean
  }
  height?: number
  bands?: readonly Band[]
  /** Droite de référence horizontale, par exemple zéro ou la médiane du peloton. */
  reference?: { value: number; label: string }
  /** Repères verticaux, par exemple les fins de secteur. */
  marks?: readonly { x: number; label: string }[]
  margin?: readonly Margin[]
  cursor?: number | null
  onCursor?: (index: number) => void
}

const MARGIN = { top: 14, right: 18, bottom: 34, left: 54 }

/** Courbes comparées. Une valeur absente coupe la ligne : elle n'est ni reliée ni ramenée à zéro. */
export function LineChart({
  label,
  lines,
  x,
  y,
  height = 280,
  bands,
  reference,
  marks,
  margin,
  cursor,
  onCursor,
}: Props) {
  const [box, width] = useWidth()
  const [own, setOwn] = useState<number | null>(null)
  const active = cursor === undefined ? own : cursor
  const move = onCursor ?? setOwn
  const inner = { width: width - MARGIN.left - MARGIN.right, height: height - MARGIN.top - MARGIN.bottom }

  const { xs, toX, toY, yTicks, paths, shade } = useMemo(() => {
    const xs = [...new Set(lines.flatMap((series) => series.points.map((point) => point.x)))].sort((a, b) => a - b)
    const values = [
      ...lines.flatMap((series) => series.points.map((point) => point.y)),
      ...(margin ?? []).flatMap(({ low, high }) => [low, high]),
    ].filter((value) => value !== null)
    let [low = 0, high = 1] = y.domain ?? (extent(values) as [number, number])
    if (!y.domain) {
      if (y.zero) [low, high] = [Math.min(0, low), Math.max(0, high)]
      if (reference) [low, high] = [Math.min(low, reference.value), Math.max(high, reference.value)]
      const room = (high - low || 1) * 0.06
      if (!y.zero || low < 0) low -= room
      high += room
    }
    const toX = scaleLinear([xs[0] ?? 0, xs.at(-1) === xs[0] ? (xs[0] ?? 0) + 1 : (xs.at(-1) ?? 1)], [0, inner.width])
    const toY = scaleLinear([low, high], y.invert ? [0, inner.height] : [inner.height, 0])
    const spread = area<Margin>()
      .defined(({ low, high }) => low !== null && high !== null)
      .x((point) => toX(point.x))
      .y0((point) => toY(point.low!))
      .y1((point) => toY(point.high!))
    const draw = line<Point>()
      .defined((point) => point.y !== null)
      .x((point) => toX(point.x))
      .y((point) => toY(point.y!))
    return {
      xs,
      toX,
      toY,
      yTicks: y.ticks ?? toY.ticks(5),
      paths: lines.map((series) => draw(series.points as Point[]) ?? ''),
      shade: margin && spread(margin as Margin[]),
    }
  }, [lines, y, reference, margin, inner.width, inner.height])

  // Tout ce qui ne dépend pas du curseur. Le déplacer ne redessine donc qu'un trait, deux points et l'infobulle.
  const still = useMemo(() => {
    const xTicks = x.ticks ?? toX.ticks(Math.max(2, Math.floor(inner.width / 58))).filter(Number.isInteger)
    return (
      <>
        {bands?.map((band) => (
          <g key={`${band.from}${band.label}`}>
            <rect
              className="band"
              x={toX(band.from - 0.5)}
              width={Math.max(2, toX(band.to + 0.5) - toX(band.from - 0.5))}
              height={inner.height}
            />
            <text className="band-label" x={toX(band.from - 0.5) + 5} y={11}>
              {band.label}
            </text>
          </g>
        ))}
        {yTicks.map((tick) => (
          <g key={tick} transform={`translate(0,${toY(tick)})`}>
            <line className="rule" x2={inner.width} />
            <text className="tick" x={-10} dy=".32em" textAnchor="end">
              {y.format(tick)}
            </text>
          </g>
        ))}
        {xTicks.map((tick) => (
          <text key={tick} className="tick" x={toX(tick)} y={inner.height + 20} textAnchor="middle">
            {(x.short ?? x.format)(tick)}
          </text>
        ))}
        {reference && (
          <g transform={`translate(0,${toY(reference.value)})`}>
            <line className="reference" x2={inner.width} />
            <text className="reference-label" x={inner.width} y={-6} textAnchor="end">
              {reference.label}
            </text>
          </g>
        )}
        {marks?.map((mark) => (
          <g key={mark.label} transform={`translate(${toX(mark.x)},0)`}>
            <line className="mark" y2={inner.height} />
            <text className="band-label" x={-5} y={11} textAnchor="end">
              {mark.label}
            </text>
          </g>
        ))}
        {shade && <path className="margin" d={shade} />}
        {lines.map((series, index) => (
          <g key={series.id} className={`series ${series.role}`}>
            <path d={paths[index]} />
            {series.dots &&
              series.points.map(
                (point) => point.y !== null && <circle key={point.x} cx={toX(point.x)} cy={toY(point.y)} r={4} />,
              )}
          </g>
        ))}
      </>
    )
  }, [lines, x, y, bands, reference, marks, toX, toY, yTicks, paths, shade, inner.width, inner.height])

  const compared = lines.filter((series) => series.role !== 'context')
  const at = active === null ? null : xs[Math.min(active, xs.length - 1)]
  const read = (series: Line) => series.points.find((point) => point.x === at)?.y ?? null
  const said = (series: Line) => {
    const value = read(series)
    return value === null ? MISSING : y.format(value)
  }
  return (
    <div className="plot" ref={box} style={{ height }}>
      <svg width={width} height={height} role="img" aria-label={label}>
        <g transform={`translate(${MARGIN.left},${MARGIN.top})`}>
          {still}
          {at !== null && (
            <g className={cursor === undefined ? 'cursor free' : 'cursor'} transform={`translate(${toX(at)},0)`}>
              <line y2={inner.height} />
              {compared.map((series) => {
                const value = read(series)
                return value === null ? null : <circle key={series.id} className={series.role} cy={toY(value)} r={5} />
              })}
            </g>
          )}
        </g>
      </svg>
      {xs.length > 1 && (
        <Probe
          left={MARGIN.left}
          right={MARGIN.right}
          top={MARGIN.top}
          height={inner.height}
          max={xs.length - 1}
          value={active ?? 0}
          label={`${x.label}, ${label}`}
          text={
            at === null
              ? x.format(xs[0])
              : `${x.format(at)} : ${compared.map((s) => `${s.label} ${said(s)}`).join(', ')}`
          }
          locate={(ratio) => {
            const target = toX.invert(ratio * inner.width)
            return xs.reduce((best, value, i) => (Math.abs(value - target) < Math.abs(xs[best] - target) ? i : best), 0)
          }}
          onMove={move}
        />
      )}
      {at !== null && (
        <Tooltip x={MARGIN.left + toX(at)} width={width} title={x.format(at)}>
          {compared.map((series) => (
            <li key={series.id}>
              <i data-swatch={series.role} aria-hidden="true" />
              <span>{series.label}</span>
              <b>{said(series)}</b>
            </li>
          ))}
        </Tooltip>
      )}
    </div>
  )
}

interface ProbeProps {
  left: number
  right: number
  top: number
  height: number
  max: number
  value: number
  label: string
  text: string
  locate: (ratio: number) => number
  onMove: (index: number) => void
}
/** Curseur de lecture. Un vrai curseur HTML : souris, doigt, flèches du clavier et lecteur d'écran, sans code à part. */
export const Probe = ({ left, right, top, height, max, value, label, text, locate, onMove }: ProbeProps) => (
  <input
    className="probe"
    type="range"
    min={0}
    max={max}
    value={value}
    aria-label={label}
    aria-valuetext={text}
    style={{ left, top, height, width: `calc(100% - ${left + right}px)` }}
    onFocus={() => onMove(value)}
    onChange={(event) => onMove(Number(event.target.value))}
    onPointerMove={(event) => {
      const area = event.currentTarget.getBoundingClientRect()
      onMove(locate(Math.min(1, Math.max(0, (event.clientX - area.left) / area.width))))
    }}
  />
)

export const Tooltip = ({
  x,
  width,
  title,
  children,
}: {
  x: number
  width: number
  title: ReactNode
  children: ReactNode
}) => (
  <div className="tooltip" aria-hidden="true" style={x > width * 0.62 ? { right: width - x + 14 } : { left: x + 14 }}>
    <strong>{title}</strong>
    <ul>{children}</ul>
  </div>
)
