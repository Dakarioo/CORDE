import { useWidth } from './useWidth'

export interface Bucket {
  readonly label: string
  readonly count: number
  readonly title: string
  readonly isMuted?: boolean
}

/** Effectifs par catégorie. Chaque colonne porte son nombre : aucun axe vertical n'est nécessaire. */
export function Histogram({
  buckets,
  label,
  height = 210,
}: {
  buckets: readonly Bucket[]
  label: string
  height?: number
}) {
  const [box, width] = useWidth(480)
  const top = Math.max(1, ...buckets.map((bucket) => bucket.count))
  const step = width / buckets.length
  const bar = Math.min(24, step - 4)
  const inner = height - 46
  return (
    <div className="plot" ref={box} style={{ height }}>
      <svg width={width} height={height} role="img" aria-label={label}>
        <line className="rule strong" x2={width} y1={height - 26} y2={height - 26} />
        {buckets.map((bucket, index) => {
          const size = (inner * bucket.count) / top
          const x = index * step + (step - bar) / 2
          return (
            <g key={bucket.label}>
              <title>{bucket.title}</title>
              <rect className="hit" x={index * step} width={step} height={height} />
              {bucket.count > 0 && (
                <path
                  className={bucket.isMuted ? 'column muted' : 'column'}
                  d={`M${x},${height - 26}v${-Math.max(0, size - 4)}q0,-4 4,-4h${bar - 8}q4,0 4,4v${Math.max(0, size - 4)}z`}
                />
              )}
              {bucket.count > 0 && (
                <text className="value" x={x + bar / 2} y={height - 34 - size} textAnchor="middle">
                  {bucket.count}
                </text>
              )}
              <text className="tick" x={x + bar / 2} y={height - 8} textAnchor="middle">
                {bucket.label}
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}
