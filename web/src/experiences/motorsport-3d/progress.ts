/** Progression partagée entre le défilement, la scène et les textes. Aucun rendu React à chaque image. */
export interface Progress {
  get: () => number
  set: (value: number) => void
  subscribe: (listener: (value: number) => void) => () => void
}

export function createProgress(initial = 0): Progress {
  let current = initial
  const listeners = new Set<(value: number) => void>()
  return {
    get: () => current,
    set(value) {
      const next = Math.min(1, Math.max(0, value))
      if (next === current) return
      current = next
      listeners.forEach((listener) => listener(next))
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
  }
}
