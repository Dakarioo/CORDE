import { useEffect, type RefObject } from 'react'
import type { Progress } from './progress'

const barHeight = () => document.querySelector<HTMLElement>('.top')?.offsetHeight ?? 0

/** Bornes du récit dans la page, en pixels de défilement. */
export function storyRange(track: HTMLElement) {
  const start = track.getBoundingClientRect().top + scrollY - barHeight()
  return { start, length: Math.max(1, track.offsetHeight - innerHeight + barHeight()) }
}

/** Branche le récit sur le défilement. GSAP arrive après le premier écran, et seulement si le récit défile. */
export function useStoryScroll(track: RefObject<HTMLElement | null>, progress: Progress, enabled: boolean) {
  useEffect(() => {
    if (!enabled) return
    let unlink: (() => void) | undefined
    let isGone = false
    void import('./scrollLink').then(({ linkScroll }) => {
      if (!isGone && track.current) unlink = linkScroll(track.current, progress, barHeight)
    })
    return () => {
      isGone = true
      unlink?.()
    }
  }, [track, progress, enabled])
}
