/**
 * Un morceau de l'application introuvable. Cause habituelle : le site a été republié pendant la visite, et les fichiers
 * de l'ancienne version ont disparu.
 */
export class LostCode extends Error {}

export const code = <T>(read: () => Promise<T>): Promise<T> =>
  read().catch((error) => {
    throw new LostCode(String(error))
  })

/** Recharge la page pour prendre la version en ligne, une seule fois : une page déjà rechargée ne recommence pas. */
export function reloadOnce(): void {
  const [visit] = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[]
  if (navigator.onLine && visit && visit.type !== 'reload') location.reload()
}
