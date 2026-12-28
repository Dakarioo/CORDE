import { describe, expect, it } from 'vitest'
import { startRatio, watchResolution } from '../../src/experiences/motorsport-3d/resolution'

const play = (watch: (delta: number) => number | undefined, delta: number, images: number) =>
  Array.from({ length: images }, () => watch(delta)).filter((ratio) => ratio !== undefined)

describe('finesse de la scène', () => {
  it('part d’une valeur bornée selon l’écran', () => {
    expect(startRatio(1, 1440)).toBe(1.3)
    expect(startRatio(3, 1440)).toBe(1.75)
    expect(startRatio(3, 390)).toBe(1.5)
  })
  it('ne change rien tant que les images arrivent à temps, même à 30 par seconde', () => {
    expect(play(watchResolution(1.75), 1 / 120, 500)).toEqual([])
    expect(play(watchResolution(1.75), 1 / 30, 500)).toEqual([])
  })
  it('baisse par paliers quand la machine peine, sans jamais passer sous un pixel par point', () => {
    const steps = play(watchResolution(1.75), 1 / 15, 500)
    expect(steps[0]).toBeCloseTo(1.4)
    expect(steps.at(-1)).toBe(1)
    expect(steps).toEqual(steps.toSorted((a, b) => b - a))
  })
  it('ignore un à-coup isolé et la sortie du repos', () => {
    const watch = watchResolution(1.75)
    for (let i = 0; i < 40; i++) expect([...play(watch, 0.1, 1), ...play(watch, 1 / 120, 23)]).toEqual([])
    expect(play(watch, 2, 100)).toEqual([])
  })
})
