import { ArrowDown, ArrowLeft, ArrowRight, RotateCw } from 'lucide-react'
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { Link } from 'react-router'
import { Dotted, Eyeline } from '../../components/ui'
import { useMediaQuery } from '../../hooks/useMediaQuery'
import { chapterAt, CHAPTERS, NOTES } from './choreography'
import { modelFile } from './modelFile'
import { createProgress } from './progress'
import { canRender3D } from './support'
import { storyRange, useStoryScroll } from './useStoryScroll'
import './experience.css'

const Stage = lazy(() => import('./Stage'))
const poster = (id: string) => `${import.meta.env.BASE_URL}assets/posters/${id}.webp`
/** Raccourcis de la réglette : la vue éclatée, puis les pièces reliées à un univers de données. */
const SHORTCUTS = CHAPTERS.map((chapter, index) => ({ ...chapter, index })).filter(
  (chapter) => chapter.focus || chapter.id === 'decomposition',
)

type Status = 'loading' | 'live' | 'lost' | 'unsupported'

/**
 * Récit d'ouverture. Trois lectures du même contenu : au défilement, pas à pas quand les mouvements sont réduits, et en
 * images fixes sans WebGL. Le texte et les liens ne dépendent jamais de la 3D.
 */
export function Experience() {
  const still = useMediaQuery('(prefers-reduced-motion: reduce)')
  const narrow = useMediaQuery('(max-width: 850px)')
  const [status, setStatus] = useState<Status>(() => (canRender3D() ? 'loading' : 'unsupported'))
  const [index, setIndex] = useState(0)
  const [hasTurned, setHasTurned] = useState(false)
  const progress = useMemo(() => createProgress(), [])
  const track = useRef<HTMLElement>(null)
  const zone = useRef<HTMLDivElement>(null)
  const notes = useRef<HTMLDivElement>(null)
  const slider = useRef<HTMLInputElement>(null)
  const percent = useRef<HTMLOutputElement>(null)
  const hasScene = status === 'loading' || status === 'live'
  const scrolls = hasScene && !still
  useStoryScroll(track, progress, scrolls)
  useEffect(() => {
    if (status === 'loading') modelFile().catch(() => setStatus('lost'))
  }, [status])

  useEffect(() => {
    const show = (p: number) => {
      const at = chapterAt(p)
      setIndex(at)
      if (at) setHasTurned(true)
      if (slider.current) {
        slider.current.value = String(Math.round(p * 1000))
        slider.current.style.setProperty('--p', `${p * 100}%`)
      }
      if (percent.current) percent.current.value = `${Math.round(p * 100)} %`
    }
    show(progress.get())
    return progress.subscribe(show)
  }, [progress])

  const go = useCallback(
    (p: number, smooth = true) => {
      if (!scrolls) return progress.set(p)
      const { start, length } = storyRange(track.current!)
      window.scrollTo({ top: start + length * p, behavior: smooth ? 'smooth' : 'instant' })
    },
    [progress, scrolls],
  )

  const chapter = CHAPTERS[index]
  const step = (to: number) => go(CHAPTERS[to].hold)
  return (
    <section
      ref={track}
      className="story"
      data-mode={scrolls ? 'scroll' : 'steps'}
      data-status={status}
      data-chapter={chapter.id}
      aria-label="La monoplace C–01, pièce par pièce"
    >
      <div className="scene">
        <div className="scene-light" aria-hidden="true" />
        <div className="scene-zone" ref={zone}>
          {!hasScene && (
            <img
              key={chapter.id}
              src={poster(chapter.id)}
              alt={`Monoplace C–01, ${chapter.part.toLowerCase()}`}
              width={1200}
              height={760}
            />
          )}
        </div>
        {hasScene && (
          <div className="scene-canvas">
            <Suspense fallback={null}>
              <Stage
                progress={progress}
                zone={zone}
                notes={notes}
                still={still}
                onReady={() => setStatus('live')}
                onLost={() => setStatus('lost')}
              />
            </Suspense>
          </div>
        )}
        {status === 'loading' && (
          <p className="scene-wait" role="status">
            Préparation de la monoplace
          </p>
        )}
        <div className="notes" ref={notes} aria-hidden="true">
          {hasScene &&
            NOTES.map(({ id, label, offset }) => {
              const scale = narrow ? 0.55 : 1
              const [dx, dy] = offset.map((value) => value * scale)
              return (
                <div
                  key={id}
                  data-note={id}
                  className="note-pin"
                  data-side={dx < 0 ? 'left' : 'right'}
                  style={
                    {
                      '--dx': `${dx}px`,
                      '--dy': `${dy}px`,
                      '--length': `${Math.hypot(dx, dy)}px`,
                      '--angle': `${Math.atan2(dy, dx)}rad`,
                    } as CSSProperties
                  }
                >
                  <i />
                  <b />
                  <span>{label}</span>
                </div>
              )
            })}
        </div>

        <div className="story-text">
          <Eyeline items={['C–01', chapter.part]} />
          <div aria-live={scrolls ? undefined : 'polite'}>
            {/* Le premier titre s'affiche d'emblée ; les suivants arrivent en fondu. */}
            <div className={hasTurned ? 'story-copy turned' : 'story-copy'} key={chapter.id}>
              <h2>
                {chapter.title[0]}
                <br />
                <Dotted>{chapter.title[1]}</Dotted>
              </h2>
              <p>{chapter.text}</p>
            </div>
          </div>
          {/* Hors du texte animé : recréer ces boutons à chaque chapitre ferait perdre le focus au clavier. */}
          <div className="story-actions">
            {index === 0 && (
              <button className="pill" type="button" onClick={() => step(1)}>
                Explorer la monoplace
                <ArrowDown size={17} aria-hidden="true" />
              </button>
            )}
            {chapter.link && (
              <Link className="pill" to={chapter.link.to} viewTransition>
                {chapter.link.label}
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
            )}
            {!scrolls && (
              <>
                <button
                  className="pill ghost"
                  type="button"
                  aria-disabled={index === 0}
                  onClick={() => step(Math.max(0, index - 1))}
                >
                  <ArrowLeft size={17} aria-hidden="true" />
                  <span className="sr-only">Chapitre précédent</span>
                </button>
                <button
                  className="pill ghost"
                  type="button"
                  aria-disabled={index === CHAPTERS.length - 1}
                  onClick={() => step(Math.min(CHAPTERS.length - 1, index + 1))}
                >
                  Suite
                  <ArrowRight size={17} aria-hidden="true" />
                </button>
              </>
            )}
            {status === 'lost' && (
              <button className="pill ghost" type="button" onClick={() => setStatus('loading')}>
                Relancer la 3D
                <RotateCw size={16} aria-hidden="true" />
              </button>
            )}
          </div>
        </div>

        <div className="deck">
          <div className="sequence">
            <div className="sequence-title">
              <span>Séquence</span>
              <output ref={percent}>0 %</output>
            </div>
            <div className="scrub">
              <button type="button" onClick={() => step(0)}>
                Assemblée
              </button>
              <input
                ref={slider}
                type="range"
                min={0}
                max={1000}
                step={hasScene ? 5 : 1}
                defaultValue={0}
                aria-label="Position dans la séquence"
                aria-valuetext={`${chapter.part}, chapitre ${index + 1} sur ${CHAPTERS.length}`}
                onChange={(event) => go(Number(event.target.value) / 1000, false)}
              />
              <button type="button" onClick={() => step(CHAPTERS.length - 1)}>
                Recomposée
              </button>
            </div>
          </div>
          <div className="universes" role="group" aria-label="Pièces et univers de données">
            {SHORTCUTS.map(({ id, part, index: target }) => (
              <button key={id} type="button" aria-pressed={index === target} onClick={() => step(target)}>
                {part}
              </button>
            ))}
          </div>
          <a className="deck-exit" href="#apercu" aria-label="Aux données">
            <span>Aux données</span>
            <ArrowDown size={18} aria-hidden="true" />
          </a>
        </div>
      </div>
    </section>
  )
}
