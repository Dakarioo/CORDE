import { useState, useRef, useEffect } from 'react'
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  ArrowUpRight,
  LayoutGrid,
  Smartphone,
  Monitor,
  Plus,
} from 'lucide-react'
import { tokens, type Props } from '../../identity-lab/src/data'
import { Logo, Stage, Identity } from '../../identity-lab/src/Prototype'
import { Favorite } from '../../identity-lab/src/shared'
import Timing from './Timing'
import './pure.css'

const motion = matchMedia('(prefers-reduced-motion: reduce)')
const sections = ['Monoplace', 'Chronométrie', 'Identité']
const views = ['Trois-quarts', 'Profil', 'Dessus']
const chapters = [
  {
    title: ['La précision', 'en mouvement'],
    part: 'Monoplace',
    detail: 'Le sport automobile, à la donnée près.',
    pos: 0,
    tag: '',
    pivot: '',
    value: '',
    unit: '',
    metric: '',
  },
  {
    title: ['Au contact', 'du sol'],
    part: 'Pneumatiques',
    detail:
      'Dans la courbe, le pneu avant gauche porte la charge. Sa température donne un indice sur son niveau d’adhérence.',
    pos: 0.4,
    tag: '^(AV|AR)[DG]$',
    pivot: 'AVG',
    value: '94',
    unit: '°C',
    metric: 'Pneu avant gauche',
  },
  {
    title: ['Le travail', 'de l’air'],
    part: 'Aérodynamique',
    detail:
      'Les ailerons plaquent la monoplace au sol. À grande vitesse, cet appui aide à tenir la trajectoire.',
    pos: 0.67,
    tag: '^Aile',
    pivot: 'AileAV',
    value: '248',
    unit: 'km/h',
    metric: 'Vitesse en courbe',
  },
  {
    title: ['Sous', 'le capot'],
    part: 'Motorisation',
    detail:
      'À la sortie du virage, le pilote ouvre les gaz. Le régime grimpe jusqu’au prochain changement de rapport.',
    pos: 1,
    tag: 'Moteur',
    pivot: 'Capot',
    value: '11 840',
    unit: 'tr/min',
    metric: 'Régime moteur',
  },
]
export default function Experience({ d, lab }: Props) {
  const [reduced, reduce] = useState(motion.matches)
  const [phone, preview] = useState(false)
  const [p, progress] = useState(0)
  const [section, select] = useState(0)
  const [shot, changeView] = useState({ index: 0 })
  const head = useRef<HTMLElement>(null)
  const track = useRef<HTMLDivElement>(null)
  const time = useRef<HTMLElement>(null)
  const bar = () => head.current!.offsetHeight
  const origin = () =>
    track.current!.getBoundingClientRect().top + scrollY - bar()
  const length = () =>
    track.current!.offsetHeight - track.current!.firstElementChild!.clientHeight
  const step = p < 0.23 ? 0 : p < 0.54 ? 1 : p < 0.84 ? 2 : 3
  const current = chapters[step]
  const go = (next: number, smooth = true) => {
    if (
      smooth &&
      document.activeElement instanceof HTMLElement &&
      track.current?.contains(document.activeElement)
    )
      track.current
        .querySelector<HTMLInputElement>('input')
        ?.focus({ preventScroll: true })
    if (reduced) progress(next)
    else
      window.scrollTo({
        top: origin() + length() * next,
        behavior: smooth ? 'smooth' : 'instant',
      })
  }
  function navigate(i: number) {
    if (i === 0) {
      progress(0)
      changeView({ index: 0 })
    }
    const target =
      i === 1
        ? time.current
        : i === 2
          ? document.getElementById('identite')
          : null
    window.scrollTo({
      top: target ? target.getBoundingClientRect().top + scrollY - bar() : 0,
      behavior: reduced ? 'instant' : 'smooth',
    })
  }
  useEffect(() => {
    let raf = 0
    function read() {
      raf = 0
      if (!reduced)
        progress(
          Math.max(
            0,
            Math.min(1, (scrollY - origin()) / Math.max(1, length())),
          ),
        )
      const y = bar() + innerHeight * 0.28
      select(
        document.getElementById('identite')!.getBoundingClientRect().top < y
          ? 2
          : time.current!.getBoundingClientRect().top < y
            ? 1
            : 0,
      )
    }
    const queue = () => {
      if (!raf) raf = requestAnimationFrame(read)
    }
    const pref = () => reduce(motion.matches)
    const observer = new ResizeObserver(queue)
    observer.observe(track.current!)
    observer.observe(head.current!)
    window.addEventListener('scroll', queue, { passive: true })
    motion.addEventListener('change', pref)
    read()
    return () => {
      cancelAnimationFrame(raf)
      observer.disconnect()
      window.removeEventListener('scroll', queue)
      motion.removeEventListener('change', pref)
    }
  }, [reduced, phone])
  return (
    <main
      className={
        'ligne-page' + (phone ? ' narrow' : '') + (reduced ? ' still' : '')
      }
      style={tokens(d)}
    >
      <div className="ligne-frame">
        <header className="ligne-top" ref={head}>
          <button
            onClick={() => navigate(0)}
            aria-label="CORDE · Retour à la monoplace"
          >
            <Logo d={d} />
          </button>
          <nav aria-label="Ligne Pure">
            {sections.map((s, i) => (
              <button
                key={s}
                onClick={() => navigate(i)}
                aria-current={section === i ? 'location' : undefined}
              >
                {s}
              </button>
            ))}
          </nav>
          <aside>
            <button
              className="device"
              aria-label={phone ? 'Aperçu bureau' : 'Aperçu mobile'}
              title={phone ? 'Aperçu bureau' : 'Aperçu mobile'}
              onClick={() => preview(!phone)}
            >
              {phone ? <Monitor size={18} /> : <Smartphone size={18} />}
            </button>
            <Favorite d={d} lab={lab} />
            <a href="#directions" title="Retour au laboratoire">
              <LayoutGrid size={15} />
              Laboratoire
            </a>
          </aside>
        </header>
        <div ref={track} className="ligne-track">
          <section className="ligne-scene" aria-label="Monoplace C–01">
            <div className="ligne-light" aria-hidden="true" />
            <div className="ligne-intro">
              <div className="eyeline">
                C–01 <i /> {current.part}
              </div>
              <div className="ligne-story" key={step}>
                <h1>
                  {current.title[0]}
                  <br />
                  {current.title[1]}
                  <span>.</span>
                </h1>
                <p>{current.detail}</p>
                {step > 0 && (
                  <div className="reading">
                    <strong>{current.value}</strong> {current.unit}
                    <small>{current.metric} · Démo</small>
                  </div>
                )}
                <button
                  className="discover"
                  onClick={() =>
                    step === 3 ? navigate(1) : go(chapters[step + 1].pos)
                  }
                >
                  {step === 0
                    ? 'Explorer la monoplace'
                    : step === 3
                      ? 'Voir la chronométrie'
                      : chapters[step + 1].part}
                  {step === 0 ? (
                    <ArrowDown size={17} />
                  ) : (
                    <ArrowRight size={17} />
                  )}
                </button>
              </div>
            </div>
            <Stage d={d} p={p} focus={current.tag} shot={shot}>
              {chapters.slice(1).map((ch) => (
                <button
                  key={ch.pivot}
                  className="pin"
                  data-pivot={ch.pivot}
                  aria-label={'Explorer · ' + ch.part}
                  hidden={step !== 0}
                  onClick={() => go(ch.pos)}
                >
                  <Plus size={16} />
                  <span>{ch.part}</span>
                </button>
              ))}
            </Stage>
            <div className="ligne-deck">
              <div className="sequence">
                <div className="seq-title">
                  <span>Décomposition</span>
                  <output>{Math.round(p * 100)} %</output>
                </div>
                <div className="scrub">
                  <button onClick={() => go(0, false)}>Assemblée</button>
                  <input
                    aria-label="Décomposition"
                    type="range"
                    min={0}
                    max={1000}
                    value={Math.round(1000 * p)}
                    aria-valuetext={Math.round(p * 100) + ' %'}
                    style={{ backgroundSize: p * 100 + '% 2px, 100% 2px' }}
                    onChange={(e) => go(+e.target.value / 1000, false)}
                  />
                  <button onClick={() => go(1, false)}>Éclatée</button>
                </div>
              </div>
              <div className="angles" role="group" aria-label="Angle de vue">
                {views.map((v, index) => (
                  <button
                    key={v}
                    onClick={() => changeView({ index })}
                    aria-pressed={shot.index === index}
                  >
                    <img src={'/pure-' + index + '.webp'} alt="" />
                    {v}
                  </button>
                ))}
              </div>
              <button className="timelink" onClick={() => navigate(1)}>
                <span>Chronométrie</span>
                <ArrowDown size={18} />
              </button>
            </div>
          </section>
        </div>
        <section className="ligne-chrono" ref={time} aria-label="Chronométrie">
          <Timing />
        </section>
        <Identity d={d} lab={lab} />
        <footer className="ligne-footer">
          <a href="#D-original">
            Première esquisse <ArrowUpRight size={16} />
          </a>
          <button onClick={() => navigate(0)}>
            Monoplace <ArrowUp size={16} />
          </button>
        </footer>
      </div>
    </main>
  )
}
