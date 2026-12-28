import { useLayoutEffect, useRef, useState } from 'react'

/** Largeur réelle du conteneur : le texte d'un graphique garde sa taille au lieu d'être étiré. */
export function useWidth(initial = 720) {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(initial)
  useLayoutEffect(() => {
    const element = ref.current
    if (!element || typeof ResizeObserver === 'undefined') return
    const read = () => setWidth(Math.max(240, Math.round(element.clientWidth)) || initial)
    read()
    const observer = new ResizeObserver(read)
    observer.observe(element)
    return () => observer.disconnect()
  }, [initial])
  return [ref, width] as const
}
