import { useEffect, useRef, useState } from 'react'
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Monitor,
  Smartphone,
  RotateCcw,
  RotateCw,
  Layers,
  Mouse,
  Check,
} from 'lucide-react'
import { dirs, parts, tokens, type Direction, type Props } from './data'
import { Decor, Favorite, Rating } from './shared'
import Chart from './Chart'
import A from '../../directions/A_atelier_racing/Landing'
import B from '../../directions/B_paddock_technique/Landing'
import C from '../../directions/C_heritage_competition/Landing'
import D from '../../directions/D_ligne_pure/Landing'
import E from '../../directions/E_impact_course/Landing'
import F from '../../directions/F_anatomie_mecanique/Landing'
const logos = import.meta.glob('../../assets/logos/*.svg', {
  eager: true,
  query: '?raw',
  import: 'default',
})
const nav = [
  ['Carnet', 'Planches'],
  ['Session', 'Canaux'],
  ['Archives', 'Chroniques'],
  ['Modèle', 'Détails'],
  ['Course', 'Résultats'],
  ['Assemblage', 'Nomenclature'],
]
export function Logo({ d }: { d: Direction }) {
  return (
    <span className="marque">
      <span
        dangerouslySetInnerHTML={{
          __html: String(logos['../../assets/logos/' + d.id + '.svg']),
        }}
      />
      CORDE
    </span>
  )
}
const mm = matchMedia('(prefers-reduced-motion: reduce)')
export function Stage({
  d,
  p,
  focus,
  shot,
  children,
}: {
  d: Direction
  p: number
  focus: string
  shot?: { index: number }
  children?: React.ReactNode
}) {
  const ref = useRef<HTMLCanvasElement>(null)
  const api = useRef<ReturnType<typeof import('./studio').mount> | null>(null)
  const [status, set] = useState('loading')
  const [angle, turn] = useState(0)
  const drag = useRef<{ x: number; a: number } | null>(null)
  const [attempt, retry] = useState(0)
  useEffect(() => {
    let stopped = false
    const canvas = ref.current!
    set('loading')
    import('./studio')
      .then(({ mount }) => {
        if (stopped) return
        if (!canvas.getContext('webgl2', { alpha: true, antialias: true }))
          throw Error()
        api.current = mount(canvas, d, (s) => {
          if (s === 'restore') retry((i) => i + 1)
          else set(s)
        })
      })
      .catch(() => {
        if (!stopped) set('error')
      })
    return () => {
      stopped = true
      api.current?.dispose()
      api.current = null
    }
  }, [attempt, d])
  useEffect(() => {
    api.current?.update(p, angle, focus, shot?.index)
  }, [p, angle, focus, status, shot])
  useEffect(() => {
    if (shot) turn(0)
  }, [shot])
  return (
    <div className="stage" data-status={status}>
      {status !== 'live' && (
        <img
          src={
            '/' +
            d.id +
            (status !== 'loading' && p >= 0.5
              ? '-open'
              : d.id === 'F'
                ? '-closed'
                : '') +
            '.webp'
          }
          alt={'Rendu studio de la monoplace ' + d.name}
        />
      )}
      <canvas
        key={attempt}
        ref={ref}
        aria-label="Monoplace C01 en 3D. Glissez horizontalement pour tourner ou utilisez les flèches."
        tabIndex={0}
        onKeyDown={(e) => {
          if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
            e.preventDefault()
            turn((a) => a + (e.key === 'ArrowRight' ? 0.2 : -0.2))
          }
        }}
        onPointerDown={(e) => {
          drag.current = { x: e.clientX, a: angle }
          e.currentTarget.setPointerCapture(e.pointerId)
        }}
        onPointerMove={(e) => {
          if (drag.current)
            turn(drag.current.a + (e.clientX - drag.current.x) * 0.009)
        }}
        onLostPointerCapture={() => (drag.current = null)}
      />
      {children}
      {status === 'live' ? (
        <div className="orbit">
          <button
            aria-label="Rotation à gauche"
            onClick={() => turn((a) => a - 0.32)}
          >
            <RotateCcw size={15} />
          </button>
          <button title="Recentrer" onClick={() => turn(0)}>
            360°
          </button>
          <button
            aria-label="Rotation à droite"
            onClick={() => turn((a) => a + 0.32)}
          >
            <RotateCw size={15} />
          </button>
        </div>
      ) : (
        <button
          className="retry"
          disabled={status === 'loading'}
          onClick={() => retry((i) => i + 1)}
        >
          {status === 'loading'
            ? 'Chargement 3D…'
            : 'Vue fixe · Relancer la 3D'}
        </button>
      )}
    </div>
  )
}
export function Identity({ d, lab }: Props) {
  const [sample, choose] = useState(0)
  const [copied, mark] = useState('')
  const copy = async (c: string) => {
    try {
      await navigator.clipboard.writeText(c)
      mark(c)
      setTimeout(() => mark(''), 1300)
    } catch {
      mark('')
    }
  }
  const cards = [
    <Logo d={d} />,
    <div className="palette">
      {d.colors.map((c) => (
        <button key={c} title={'Copier ' + c} onClick={() => copy(c)}>
          <i style={{ background: c }} />
          {copied === c ? <Check size={14} /> : c}
        </button>
      ))}
    </div>,
    <div className="type">
      <b>Aa 01</b>
      <p>
        {d.display} · {d.font}
      </p>
    </div>,
    <div className="examples">
      <div>
        {['Tour 01', 'Tour 02', 'Tour 03'].map((l, i) => (
          <button key={i} aria-pressed={i === sample} onClick={() => choose(i)}>
            {l}
          </button>
        ))}
      </div>
      <strong>{['1:26.408', '1:26.192', '1:25.730'][sample]}</strong>
      <small>Chrono de démonstration</small>
    </div>,
    <div className="metric">
      <p>
        {d.metric} ({d.unit})
      </p>
      <Chart d={d} />
      <small>
        Démo · 10 relevés · {Math.min(...d.values)} à {Math.max(...d.values)}{' '}
        {d.unit}
      </small>
    </div>,
    <div className="mini">
      <img loading="lazy" src={'/' + d.id + '.webp'} alt="C01" />
      <button
        onClick={() =>
          window.scrollTo({
            top: 0,
            behavior: mm.matches ? 'instant' : 'smooth',
          })
        }
      >
        Revoir la scène ↑
      </button>
    </div>,
  ]
  return (
    <section className={'system ' + d.id} id="identite">
      <div className="sysIntro">
        <div>
          <small>DIRECTION {d.id} / IDENTITÉ VISUELLE</small>
          <h2>{d.name}</h2>
          <p>{d.concept}</p>
        </div>
        <div className="eval">
          Mon évaluation
          <Rating lab={lab} d={d} />
          <a href="#comparer">
            Comparer et annoter <ArrowRight size={14} />
          </a>
        </div>
      </div>
      <div className="samples">
        {cards.map((v, i) => (
          <article key={i}>
            <header>
              {parts[i + 1]}
              <Favorite d={d} lab={lab} part={parts[i + 1]} />
            </header>
            {v}
          </article>
        ))}
      </div>
    </section>
  )
}
export default function Prototype({ d, lab }: Props) {
  const i = dirs.indexOf(d),
    Landing = [A, B, C, D, E, F][i]
  const [phone, preview] = useState(false),
    [focus, highlight] = useState(''),
    [p, progress] = useState(0),
    [reduced, reduce] = useState(mm.matches)
  const track = useRef<HTMLDivElement>(null)
  const bar = useRef<HTMLDivElement>(null)
  const start = () =>
    track.current!.getBoundingClientRect().top +
    scrollY -
    bar.current!.offsetHeight
  const length = () =>
    track.current!.offsetHeight - track.current!.firstElementChild!.clientHeight
  function jump(v: number) {
    if (v === 0) highlight('')
    if (reduced) {
      progress(v)
      return
    }
    window.scrollTo({ top: start() + v * length(), behavior: 'instant' })
  }
  const system = () =>
    document
      .getElementById('identite')!
      .scrollIntoView({ behavior: reduced ? 'instant' : 'smooth' })
  useEffect(() => {
    let id = 0
    function read() {
      id = 0
      if (!reduced)
        progress(
          Math.max(0, Math.min(1, (scrollY - start()) / Math.max(1, length()))),
        )
    }
    const change = () => reduce(mm.matches)
    function scroll() {
      if (!id) id = requestAnimationFrame(read)
    }
    const ro = new ResizeObserver(scroll)
    ro.observe(track.current!)
    mm.addEventListener('change', change)
    window.addEventListener('scroll', scroll)
    read()
    return () => {
      cancelAnimationFrame(id)
      ro.disconnect()
      mm.removeEventListener('change', change)
      window.removeEventListener('scroll', scroll)
    }
  }, [reduced, phone])
  const chapter =
    p < 0.16
      ? 'Monoplace'
      : p < 0.42
        ? 'Roues · Adhérence'
        : p < 0.7
          ? 'Ailerons · Appui'
          : p < 0.9
            ? 'Cockpit · Pilotage'
            : 'Moteur · Puissance'
  return (
    <main
      className={
        'studioPage ' + (phone ? 'phone ' : '') + (reduced ? 'reduce' : '')
      }
      style={tokens(d)}
    >
      <div className="tools" ref={bar}>
        <div>
          <a href="#directions" aria-label="Retour aux directions">
            <ArrowLeft size={18} />
          </a>
          <strong>
            {d.id} <span>/</span> {d.name}
          </strong>
        </div>
        <div className="switch">
          <button
            title="Bureau"
            aria-label="Bureau"
            aria-pressed={!phone}
            onClick={() => preview(false)}
          >
            <Monitor size={17} />
          </button>
          <button
            title="Mobile"
            aria-label="Mobile"
            aria-pressed={phone}
            onClick={() => preview(true)}
          >
            <Smartphone size={17} />
          </button>
        </div>
        <div>
          <button onClick={system}>
            <Layers size={16} />
            Identité
          </button>
          <Favorite lab={lab} d={d} />
          <a
            aria-label="Direction précédente"
            href={'#' + dirs[(i + 5) % 6].id}
          >
            <ChevronLeft size={18} />
          </a>
          <a aria-label="Direction suivante" href={'#' + dirs[(i + 1) % 6].id}>
            <ChevronRight size={18} />
          </a>
        </div>
      </div>
      <div className="preview">
        <div ref={track} className="track">
          <section className={'art scene ' + d.id}>
            <Decor d={d} />
            <div className="sceneHead">
              <Logo d={d} />
              <nav>
                <button onClick={() => jump(0)}>{nav[i][0]}</button>
                <button onClick={system}>{nav[i][1]}</button>
              </nav>
            </div>
            <Landing
              signature="Le sport automobile, à la donnée près."
              d={d}
              focus={focus}
              highlight={(pattern) => {
                highlight(pattern)
                if (pattern) jump(1)
              }}
              cta={
                <button className="cta" onClick={system}>
                  {d.cta}
                  <ArrowRight size={16} />
                </button>
              }
            />
            <Stage d={d} p={p} focus={focus} />
            <div className="scrub">
              <span>
                {(focus &&
                  (
                    {
                      '^Aile': 'Ailerons · Appui',
                      '^(AV|AR|Train)': 'Trains · Adhérence',
                      'Ponton|Capot|Nez': 'Coque · Traînée',
                      Moteur: 'Moteur · Puissance',
                    } as Record<string, string>
                  )[focus]) ||
                  chapter}
              </span>
              <div>
                <button onClick={() => jump(0)}>Assemblée</button>
                <input
                  type="range"
                  min="0"
                  max="1000"
                  value={Math.round(p * 1000)}
                  aria-label="Décomposition"
                  aria-valuetext={Math.round(100 * p) + ' %'}
                  onChange={(e) => jump(Number(e.target.value) / 1000)}
                />
                <button onClick={() => jump(1)}>Éclatée</button>
              </div>
              <button
                onClick={() =>
                  reduced || p > 0.98
                    ? system()
                    : window.scrollTo({
                        top: start() + length(),
                        behavior: 'smooth',
                      })
                }
              >
                {reduced ? <Layers size={15} /> : <Mouse size={15} />}
                {reduced || p > 0.98 ? 'Identité' : 'Défiler'}{' '}
                <ArrowDown size={14} />
              </button>
            </div>
          </section>
        </div>
        <Identity lab={lab} d={d} />
      </div>
    </main>
  )
}
