import { memo, useEffect, useRef, useState } from 'react'
import { ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react'
import './timing.css'

// Trois tours fictifs, un échantillon tous les 100 m. La même abscisse
// pilote les deux courbes, le plan du circuit et la sélection du secteur.
const speed = [
  259, 271, 282, 290, 297, 303, 310, 315, 309, 207, 118, 90, 121, 168, 201, 223,
  243, 259, 263, 204, 161, 182, 206, 233, 251, 268, 277, 284, 229, 157, 127,
  158, 183, 197, 173, 189, 214, 238, 257, 268, 279, 288, 295, 280, 185, 115,
  131, 170, 207, 237, 259,
]
const channels = [
  { name: 'Vitesse', unit: 'km/h', min: 0, max: 320 },
  { name: 'Accélérateur', unit: '%', min: 0, max: 100 },
  { name: 'Freinage', unit: 'bar', min: 0, max: 120 },
]
const clamp = (v: number, lo: number, hi: number) =>
  Math.min(hi, Math.max(lo, v))
const signed = (ms: number) =>
  (ms < 0 ? '−' : ms > 0 ? '+' : '') +
  (Math.abs(ms) / 1000).toFixed(3).replace('.', ',')
const duration = (ms: number) =>
  Math.floor(ms / 60000) +
  ':' +
  ((ms % 60000) / 1000).toFixed(3).replace('.', ',')
const sum = (values: number[]) => values.reduce((a, b) => a + b, 0)
const course =
  'M 138,154 L 288,154 Q 322,154 321,132 Q 320,116 293,114 L 261,111 Q 247,110 241,97 L 213,32 C 206,13 192,12 180,24 L 143,64 Q 133,74 121,67 L 81,41 Q 70,33 55,42 L 27,60 C 12,70 13,85 25,92 L 64,111 Q 76,115 84,132 L 89,142 Q 96,154 109,154 Z'
function makeSeries(delta: number[]) {
  const pace = speed.map((v, i) => clamp(v + (delta[i] ?? 0), 0, 320))
  const slope = pace.map((v, i) => pace[(i + 1) % 50] - v)
  return [
    pace,
    slope.map((a, i) =>
      a < -5 ? 0 : clamp(64 + a * 2 + (pace[i] - 171) * 0.28, 8, 100),
    ),
    slope.map((a) => clamp(-a * 1.12, 0, 120)),
  ]
}
const laps = [
  {
    id: '07',
    times: [28463, 32214, 25731],
    series: makeSeries([
      0, 2, 0, -1, 1, 1, 0, 1, -29, -14, 8, 6, -5, -9, -6, -2, 2, 5, -11, -6,
      -1, 4, 0, 0, -1, -1, 0, -4, -23, -10, 14, 10, 5, 0, -7, -4, -3, 1, 2, 1,
      -1, -3, -5, -29, -17, 9, 5, 0, -5, -4, 0,
    ]),
  },
  {
    id: '08',
    times: [28332, 32270, 25590],
    series: makeSeries([
      0, 0, 0, 0, -2, -1, -2, 0, -10, -15, 6, 6, -4, -3, -4, -2, 1, 3, -15, 4,
      8, -9, -5, -8, 0, 4, 2, 5, -17, -8, 15, 2, -1, 6, -15, -9, -5, -8, 0, 4,
      3, 4, 3, -6, 9, 2, 4, 7, 5, 3, 0,
    ]),
  },
  { id: '09', times: [28150, 32172, 25408], series: makeSeries([]) },
]
const baseline = laps[0]
// Hermite monotone. Tangentes nulles aux extrema de chaque trace.
function slopeAt(v: number[], i: number) {
  if (i === 0) return v[1] - v[0]
  if (i === v.length - 1) return v[i] - v[i - 1]
  const left = v[i] - v[i - 1],
    right = v[i + 1] - v[i]
  return left * right > 0 ? (2 * left * right) / (left + right) : 0
}
function read(values: number[], position: number) {
  const i = Math.min(49, Math.floor(position / 100)),
    fraction = (position - i * 100) / 100
  const t = fraction,
    u = 1 - t
  return (
    values[i] * u * u * (1 + 2 * t) +
    values[i + 1] * t * t * (1 + 2 * u) +
    slopeAt(values, i) * u * u * t -
    slopeAt(values, i + 1) * u * t * t
  )
}
function line(values: number[], max: number) {
  return values
    .map((value, i) => {
      const y = 240 - (240 * value) / max
      if (i === 0) return 'M0 ' + y
      const x = i * 18
      return (
        'C' +
        (x - 12) +
        ' ' +
        (240 - (240 * (values[i - 1] + slopeAt(values, i - 1) / 3)) / max) +
        ' ' +
        (x - 6) +
        ' ' +
        (240 - (240 * (values[i] - slopeAt(values, i) / 3)) / max) +
        ' ' +
        x +
        ' ' +
        y
      )
    })
    .join(' ')
}
export default memo(Timing)
function Timing() {
  const [lapIndex, changeLap] = useState(2)
  const [channel, changeChannel] = useState(0)
  const [distance, seek] = useState(2900)
  const lap = laps[lapIndex],
    { max, unit } = channels[channel],
    sector = Math.min(2, Math.floor(distance / (5000 / 3)))
  const path = useRef<SVGPathElement>(null)
  const marker = useRef<SVGGElement>(null)

  const chartPoint = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    const circuit = path.current!,
      point = circuit.getPointAtLength(
        (circuit.getTotalLength() * distance) / 5000,
      )
    marker.current!.setAttribute(
      'transform',
      'translate(' + point.x + ',' + point.y + ')',
    )
    chartPoint.current!.style.top =
      100 - (100 * read(lap.series[channel], distance)) / max + '%'
  }, [distance, channel, lap, max])
  const actual = read(lap.series[channel], distance)
  const delta = sum(lap.times) - sum(baseline.times)
  const x = distance / 50 + '%'
  return (
    <>
      <div className="eyeline">
        Chronométrie <i /> Données simulées
      </div>
      <div className="time-top">
        <h2>
          Un tour à la loupe<span>.</span>
        </h2>
        <div className="pick-lap">
          <label>
            Tour {lap.id}
            <ChevronDown size={16} />
            <select
              aria-label="Tour étudié"
              value={lapIndex}
              onChange={(e) => changeLap(+e.target.value)}
            >
              <option value="1">Tour 08</option>
              <option value="2">Tour 09</option>
            </select>
          </label>
          <span>contre</span>
          <strong>Tour 07</strong>
        </div>
      </div>
      <div className="chrono-layout">
        <div className="telemetry">
          <div className="channels" role="group" aria-label="Mesure">
            {channels.map((c, i) => (
              <button
                key={c.name}
                aria-pressed={i === channel}
                onClick={() => changeChannel(i)}
              >
                {c.name}
              </button>
            ))}
          </div>
          <div className="time-values">
            <div>
              <small>Tour {lap.id}</small>
              <strong>{Math.round(actual)}</strong> {unit}
            </div>
            <div>
              <small>Tour 07</small>
              <strong>
                {Math.round(read(baseline.series[channel], distance))}
              </strong>{' '}
              {unit}
            </div>
            <div className="distance">
              <button
                onClick={() => seek(Math.max(0, distance - 100))}
                aria-label="Reculer de 100 mètres"
                disabled={!distance}
              >
                <ChevronLeft size={16} />
              </button>
              <span>{distance.toLocaleString('fr-FR')} m</span>
              <button
                aria-label="Avancer de 100 mètres"
                disabled={distance === 5000}
                onClick={() => seek(Math.min(5000, distance + 100))}
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
          <div className="trace">
            {[0, 1, 2, 3, 4].map((t) => (
              <div key={t} className="ruler" style={{ bottom: t * 25 + '%' }}>
                <span>{(max * t) / 4}</span>
              </div>
            ))}
            {[0, 1, 2, 3, 4, 5].map((k) => (
              <span key={k} className="tick" style={{ left: k * 20 + '%' }}>
                {k} km
              </span>
            ))}
            <svg
              viewBox="0 0 900 240"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              <defs>
                <linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
                  <stop stopColor="#3055ab" stopOpacity=".14" />
                  <stop offset="1" stopColor="#3055ab" stopOpacity="0" />
                </linearGradient>
              </defs>
              <path
                d={line(lap.series[channel], max) + 'L900 240H0Z'}
                fill="url(#wash)"
              />
              <path
                d={line(baseline.series[channel], max)}
                stroke="#8390a0"
                strokeDasharray="5 5"
                vectorEffect="non-scaling-stroke"
                fill="none"
              />
              <path
                d={line(lap.series[channel], max)}
                stroke="var(--blue)"
                vectorEffect="non-scaling-stroke"
                fill="none"
                strokeWidth="2.3"
              />
            </svg>
            <div className="tracer" style={{ left: x }}>
              <span ref={chartPoint} />
            </div>
            <input
              type="range"
              min={0}
              max={5000}
              step={10}
              value={distance}
              aria-label="Position sur le circuit"
              aria-valuetext={
                distance + ' m, ' + Math.round(actual) + ' ' + unit
              }
              onChange={(e) => seek(+e.target.value)}
              onPointerMove={(e) => {
                if (e.pointerType === 'mouse' && !e.buttons) {
                  const r = e.currentTarget.getBoundingClientRect()
                  seek(
                    clamp(
                      Math.round((500 * (e.clientX - r.left)) / r.width) * 10,
                      0,
                      5000,
                    ),
                  )
                }
              }}
            />
          </div>
          <div className="trace-help">
            Parcourez la courbe pour situer la monoplace sur le circuit.
          </div>
        </div>
        <aside className="track-map">
          <div className="lap-result">
            <div>
              <small>Temps du tour</small>
              <strong>{duration(sum(lap.times))}</strong>
            </div>
            <div>
              <small>Écart au 07</small>
              <strong>{signed(delta)} s</strong>
            </div>
          </div>
          <svg
            viewBox="0 0 340 177"
            role="img"
            aria-label={
              'Circuit fictif de cinq kilomètres, secteur ' + (sector + 1)
            }
          >
            <path
              ref={path}
              d={course}
              fill="none"
              stroke="#c6cfd9"
              strokeWidth="6"
            />
            <path
              d={course}
              fill="none"
              stroke="var(--blue)"
              strokeWidth="6"
              strokeLinecap="round"
              pathLength="300"
              strokeDasharray="100 200"
              strokeDashoffset={-sector * 100}
            />
            <path d="M138 144V165" stroke="#111a24" strokeWidth="3" />
            <g ref={marker}>
              <circle r="13" fill="#3055ab" opacity=".14" />
              <circle r="6" fill="#3055ab" stroke="#fff" strokeWidth="2" />
            </g>
          </svg>
          <div className="split-list">
            {lap.times.map((ms, i) => (
              <button
                key={i}
                aria-pressed={sector === i}
                onClick={() => seek([830, 2500, 4170][i])}
              >
                <span>Secteur {i + 1}</span>
                <b>{(ms / 1000).toFixed(3).replace('.', ',')} s</b>
                <em>{signed(ms - baseline.times[i])} s</em>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </>
  )
}
