import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUpRight,
  Columns2,
  Heart,
  LayoutGrid,
  List,
  Download,
  ArrowRight,
  Check,
  X,
} from 'lucide-react'
import {
  dirs,
  parts,
  tokens,
  type Direction,
  type Lab,
  type Marks,
  type Props,
} from './data'
import { Decor, Favorite, Rating } from './shared'
import Prototype from './Prototype'
import './lab.css'
import './prototype.css'
import PureExperience from '../../directions/D_ligne_pure/Experience'

const key = 'corde-lab-v1'
function read(): Marks {
  try {
    const data = JSON.parse(localStorage.getItem(key) || 'null')
    if (data?.notes && data.ratings && Array.isArray(data.hearts)) return data
  } catch {}
  return { hearts: [], ratings: {}, notes: {} }
}
function App() {
  const [page, go] = useState(location.hash.slice(1))
  const [marks, save] = useState(read)
  const [error, warn] = useState(false)
  const [list, layout] = useState(false)
  useEffect(() => {
    const change = () => {
      go(location.hash.slice(1))
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(marks))
    } catch {
      warn(true)
    }
  }, [marks])
  const lab: Lab = {
    marks,
    toggle(k) {
      save((m) => ({
        ...m,
        hearts: m.hearts.includes(k)
          ? m.hearts.filter((x) => x !== k)
          : [...m.hearts, k],
      }))
    },
    rate(k, v) {
      save((m) => ({ ...m, ratings: { ...m.ratings, [k]: v } }))
    },
    note(k, v) {
      save((m) => ({ ...m, notes: { ...m.notes, [k]: v } }))
    },
  }
  const d = dirs.find((x) => x.id === (page === 'D-original' ? 'D' : page))
  const view = page === 'comparer' ? 1 : page === 'favoris' ? 2 : 0
  const titles = ['Directions artistiques', 'Comparatif', 'Mes favoris']
  useEffect(() => {
    document.title = (d?.name || titles[view]) + ' · CORDE Identity Lab'
  }, [page])
  return (
    <>
      {page !== 'D' && (
        <header className="labhead">
          <div className="wrap">
            <a href="#directions" className="brand">
              <img src="/mark.svg" alt="" /> <strong>CORDE</strong>
              <span>Identity Lab</span>
            </a>
            <nav>
              {[LayoutGrid, Columns2, Heart].map((Icon, i) => (
                <a
                  key={i}
                  href={'#' + ['directions', 'comparer', 'favoris'][i]}
                  aria-current={view === i ? 'page' : undefined}
                >
                  <Icon size={17} />
                  {['Directions', 'Comparer', 'Favoris'][i]}
                  {i === 2 && <b>{marks.hearts.length}</b>}
                </a>
              ))}
            </nav>
          </div>
        </header>
      )}
      {error && (
        <div role="alert">
          Stockage indisponible. Exportez votre sélection avant de fermer cet
          onglet.
        </div>
      )}
      {d && page === 'D' ? (
        <PureExperience d={d} lab={lab} />
      ) : d ? (
        <Prototype key={page} d={d} lab={lab} />
      ) : (
        <main className="wrap home">
          <section className="intro">
            <div>
              <div className="kicker">
                Phase 00 <span>/</span> Identity Lab
              </div>
              <h1>
                {titles[view]}
                <i>.</i>
              </h1>
            </div>
            {!view ? (
              <div className="switch">
                {[LayoutGrid, List].map((I, i) => (
                  <button
                    key={i}
                    title={i ? 'Liste' : 'Grille'}
                    aria-label={i ? 'Liste' : 'Grille'}
                    aria-pressed={list === !!i}
                    onClick={() => layout(!!i)}
                  >
                    <I size={18} />
                  </button>
                ))}
              </div>
            ) : (
              <button className="action" onClick={() => download(marks)}>
                <Download size={16} />
                Exporter <span>en JSON</span>
              </button>
            )}
          </section>
          {view === 2 ? (
            <Favorites lab={lab} />
          ) : view === 1 ? (
            <Compare lab={lab} />
          ) : (
            <div className={'grid ' + (list ? 'list' : '')}>
              {dirs.map((d) => (
                <Card d={d} key={d.id} lab={lab} list={list} />
              ))}
            </div>
          )}
          <footer>
            Le sport automobile, à la donnée près.
            <span>CORDE &nbsp; / &nbsp; PHASE 00</span>
          </footer>
        </main>
      )}
    </>
  )
}
function download(m: Marks) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            directions: dirs.map((d) => ({
              nom: d.name,
              note: m.ratings[d.id] || null,
              commentaire: m.notes[d.id],
              favoris: parts.filter((p) => m.hearts.includes(d.id + p)),
              tokens: d,
            })),
          },
          null,
          2,
        ),
      ],
      { type: 'application/json' },
    ),
  )
  a.download = 'CORDE-selection.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
function Poster({ d }: { d: Direction }) {
  return (
    <div className={'poster art ' + d.id} style={tokens(d)}>
      <Decor d={d} />
      <div className="word">CORDE</div>
      <img src={'/' + d.id + '.webp'} alt="" />
    </div>
  )
}
function Card({ d, lab, list }: Props & { list?: boolean }) {
  return (
    <article className="card">
      <a className="open" href={'#' + d.id}>
        <Poster d={d} />
        <span className="letter">{d.id}</span>
        <div className="info">
          <div>
            <h2>{d.name}</h2>
            {list && <p>{d.concept}</p>}
            <Swatches d={d} />
          </div>
          <ArrowUpRight size={21} />
        </div>
      </a>
      <Favorite d={d} lab={lab} />
    </article>
  )
}
function Swatches({ d }: { d: Direction }) {
  return (
    <div className="swatches">
      {d.colors.map((c) => (
        <i style={{ background: c }} key={c} title={c} />
      ))}
    </div>
  )
}
function Compare({ lab }: { lab: Lab }) {
  const [chosen, set] = useState<string[]>([])
  return (
    <>
      <div className="filter">
        <span>Isoler des pistes</span>
        {dirs.map(({ id, name }) => (
          <button
            key={id}
            title={name}
            aria-pressed={chosen.includes(id)}
            onClick={() =>
              set(
                chosen.includes(id)
                  ? chosen.filter((k) => k !== id)
                  : [...chosen, id],
              )
            }
          >
            {id}
          </button>
        ))}
        {!!chosen.length && (
          <button onClick={() => set([])}>Tout afficher</button>
        )}
      </div>
      <div
        className={'grid comparisons ' + (chosen.length === 2 ? 'pair' : '')}
      >
        {dirs
          .filter((d) => !chosen.length || chosen.includes(d.id))
          .map((d) => (
            <article key={d.id} className="paper">
              <Card lab={lab} d={d} />
              <div className="notes">
                <Rating d={d} lab={lab} />
                <h3>
                  {d.display} / {d.font}
                </h3>
                <p>
                  <Check size={16} />
                  {d.plus}
                </p>
                <p>
                  <span>△</span>
                  {d.risk}
                </p>
                <textarea
                  aria-label={'Notes pour ' + d.name}
                  value={lab.marks.notes[d.id] || ''}
                  onChange={(e) => lab.note(d.id, e.target.value)}
                  placeholder="Mes observations…"
                />
              </div>
            </article>
          ))}
      </div>
    </>
  )
}
function Favorites({ lab }: { lab: Lab }) {
  const picks = dirs.filter((d) =>
    parts.some((p) => lab.marks.hearts.includes(d.id + p)),
  )
  if (!picks.length)
    return (
      <section className="empty">
        <Heart size={35} />
        <h2>Aucun favori pour le moment</h2>
        <p>
          Gardez une direction entière ou choisissez les éléments à associer
          dans sa fiche.
        </p>
        <a className="action" href="#directions">
          Explorer les directions <ArrowRight size={17} />
        </a>
      </section>
    )
  return (
    <div className="grid">
      {picks.map((d) => (
        <article key={d.id} className="paper">
          <Card d={d} lab={lab} />
          <div className="notes">
            <Rating d={d} lab={lab} />
            <div className="chips">
              {parts
                .filter((p) => lab.marks.hearts.includes(d.id + p))
                .map((p) => (
                  <button
                    key={p}
                    onClick={() => lab.toggle(d.id + p)}
                    title={'Retirer ' + p}
                  >
                    {p}
                    <X size={14} />
                  </button>
                ))}
            </div>
            <p>{lab.marks.notes[d.id]}</p>
          </div>
        </article>
      ))}
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
