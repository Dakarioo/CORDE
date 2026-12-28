import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import type { Progress } from './progress'

gsap.registerPlugin(ScrollTrigger)

/**
 * Relie le défilement réel à la progression. Le défilement reste celui du navigateur : rien n'est intercepté ni épinglé.
 * `scrub` ajoute une demi-seconde d'inertie à l'image, pas à la page.
 */
export function linkScroll(track: HTMLElement, progress: Progress, barHeight: () => number): () => void {
  const state = { p: 0 }
  const context = gsap.context(() => {
    gsap.to(state, {
      p: 1,
      ease: 'none',
      onUpdate: () => progress.set(state.p),
      scrollTrigger: { trigger: track, start: () => `top ${barHeight()}`, end: 'bottom bottom', scrub: 0.5 },
    })
  })
  return () => context.revert()
}
