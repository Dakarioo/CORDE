import { memo, useMemo } from 'react'
import type { LapSide } from './compare'

interface Props {
  side: LapSide
  /** Indices de la grille où finissent les secteurs 1 et 2. */
  sectors: readonly number[]
  cursor: number
}
const SIZE = 420
const PAD = 26

/** Tracé du circuit reconstruit depuis les coordonnées mesurées : sans échelle ni orientation géographique. */
export const TrackMap = memo(function TrackMap({ side, sectors, cursor }: Props) {
  const { points, paths, box } = useMemo(() => {
    const known = side.x.flatMap((x, i) => (x === null || side.y[i] === null ? [] : [[x, side.y[i]!] as const]))
    if (known.length < 10) return { points: [], paths: [], box: [0, 0] }
    const [xs, ys] = [known.map(([x]) => x), known.map(([, y]) => y)]
    const [left, bottom] = [Math.min(...xs), Math.min(...ys)]
    const [width, height] = [Math.max(...xs) - left, Math.max(...ys) - bottom]
    const scale = (SIZE - 2 * PAD) / Math.max(width, height)
    const box = [width * scale + 2 * PAD, height * scale + 2 * PAD]
    const points = side.x.map((x, i) => {
      const y = side.y[i]
      return x === null || y === null
        ? null
        : ([(x - left) * scale + PAD, box[1] - PAD - (y - bottom) * scale] as const)
    })
    const cuts = [0, ...sectors, points.length - 1]
    const paths = cuts.slice(1).map((end, i) => {
      let open = false
      return points
        .slice(cuts[i], end + 1)
        .map((point) => {
          if (!point) return ((open = false), '')
          const command = `${open ? 'L' : 'M'}${point[0].toFixed(1)},${point[1].toFixed(1)}`
          open = true
          return command
        })
        .join('')
    })
    return { points, paths, box }
  }, [side, sectors])
  if (!points.length) return <p className="note">Aucune position mesurée sur ce tour.</p>
  const active = sectors.filter((end) => cursor > end).length
  const marker = points[cursor]
  const start = points.find((point) => point !== null)!
  return (
    <svg
      className="track"
      viewBox={`0 0 ${box[0]} ${box[1]}`}
      role="img"
      aria-label={`Tracé du circuit, secteur ${active + 1} sélectionné`}
    >
      {paths.map((path, i) => (
        <path key={i} d={path} className={i === active ? 'on' : undefined} />
      ))}
      <circle className="start" cx={start[0]} cy={start[1]} r={4.5} />
      {marker && (
        <g className="car" transform={`translate(${marker[0]},${marker[1]})`}>
          <circle r={15} />
          <circle r={6.5} />
        </g>
      )}
    </svg>
  )
})
