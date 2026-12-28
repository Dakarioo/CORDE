import type { Direction } from './data'
export default function Chart({ d }: { d: Direction }) {
  const max = Math.max(...d.values),
    min = Math.min(...d.values)
  const points = d.values.map((n, i) => [
    12 + i * 32,
    97 - (78 * (n - min)) / (max - min),
  ])
  const line = points
    .map(([x, y], i) =>
      i === 0
        ? 'M' + x + ' ' + y
        : d.id === 'F'
          ? 'H' + x + 'V' + y
          : d.id === 'A'
            ? 'C' +
              (x - 16) +
              ' ' +
              points[i - 1][1] +
              ' ' +
              (x - 16) +
              ' ' +
              y +
              ' ' +
              x +
              ' ' +
              y
            : 'L' + x + ' ' + y,
    )
    .join(' ')
  return (
    <svg
      className="chart"
      viewBox="0 0 312 116"
      role="img"
      aria-label={
        'Démonstration · ' +
        d.metric +
        ' en ' +
        d.unit +
        ' : ' +
        d.values.join(', ')
      }
    >
      <path
        d="M8 19H306M8 58H306M8 97H306"
        stroke="currentColor"
        opacity=".22"
        strokeDasharray={d.id === 'C' ? '2 3' : '0'}
      />
      {d.id === 'E' ? (
        points.map(([x, y]) => (
          <rect
            key={x}
            x={x - 9}
            y={y}
            width="18"
            height={104 - y}
            fill="var(--accent)"
          />
        ))
      ) : (
        <>
          {d.id === 'B' && (
            <path d={line + 'V103H12Z'} fill="var(--accent)" opacity=".15" />
          )}
          <path
            d={line}
            fill="none"
            stroke={d.id === 'C' ? 'currentColor' : 'var(--accent)'}
            strokeWidth={d.id === 'D' ? 1 : 2.2}
          />
          {'ACD'.includes(d.id) &&
            points.map(([x, y]) => (
              <circle
                key={x}
                cx={x}
                cy={y}
                r={d.id === 'D' ? 4 : 3}
                fill="var(--bg)"
                stroke="var(--accent)"
                strokeWidth="2"
              />
            ))}
        </>
      )}
    </svg>
  )
}
