/** Une série de cette longueur, toujours lente, dit que la machine peine ; une image isolée ne dit rien. */
const RUN = 24
/** Sous 26 images par seconde. Un téléphone en économie d'énergie plafonne à 30 : il ne doit pas être pénalisé. */
const SLOW_S = 1 / 26
/** Au-delà, la scène sortait simplement du repos. */
const REST_S = 0.5

/** Finesse de départ : jamais floue sur un écran ordinaire, jamais démesurée sur un écran dense. */
export const startRatio = (screen: number, width: number) => Math.min(Math.max(screen, 1.3), width < 700 ? 1.5 : 1.75)

/**
 * Suit la durée des images et propose une finesse plus basse quand elles s'allongent. Rien ne remonte ensuite : une
 * résolution qui oscille se voit davantage qu'une image un peu plus douce.
 */
export function watchResolution(ratio: number, floor = 1) {
  let count = 0
  let total = 0
  return (delta: number): number | undefined => {
    if (delta > REST_S) {
      count = total = 0
      return undefined
    }
    total += delta
    if (++count < RUN) return undefined
    const isSlow = total / count > SLOW_S
    count = total = 0
    if (!isSlow || ratio <= floor) return undefined
    ratio = Math.max(floor, ratio * 0.8)
    return ratio
  }
}
