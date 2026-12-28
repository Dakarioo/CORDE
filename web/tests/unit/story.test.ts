import { describe, expect, it, vi } from 'vitest'
import { cameraPose, chapterAt, CHAPTERS, framing, LIFT, noteAnchor, noteOpacity, NOTES, pieceOffset, roll, spread, veil, wheelAside } from '../../src/experiences/motorsport-3d/choreography' // prettier-ignore
import { createProgress } from '../../src/experiences/motorsport-3d/progress'
import { STATIC_ROUTES } from '../../src/app/routes'
import { json } from './read'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

/** Noms des pièces, lus dans le modèle livré. */
const glb = readFileSync(join(import.meta.dirname, '../../public/assets/models/c01.glb'))
const PIECES = (JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString()).nodes as { name?: string }[]).flatMap(({ name }) => (name ? [name] : [])) // prettier-ignore
const steps = Array.from({ length: 1001 }, (_, i) => i / 1000)
const region = { x: 500, y: 40, width: 900, height: 700 }

/** Tout ce que l'image montre à une progression donnée. */
const picture = (p: number) => ({
  pieces: PIECES.map((piece) => [pieceOffset(piece, spread(p)), veil(piece, p), wheelAside(piece, p)]),
  camera: cameraPose(framing(p), region, 1440, 824),
  roll: roll(p),
  notes: NOTES.map((note) => [noteOpacity(note, p), noteAnchor(note, p)]),
})

describe('récit au défilement', () => {
  it('commence et finit assemblé', () => {
    for (const p of [0, 1]) {
      expect(spread(p)).toBe(0)
      for (const piece of PIECES)
        expect(
          pieceOffset(piece, spread(p)).every((value) => Math.abs(value) === 0),
          piece,
        ).toBe(true)
    }
    expect(spread(0.6)).toBe(1)
  })
  it('rend la même image dans les deux sens', () => {
    const forward = steps.filter((_, i) => i % 25 === 0).map(picture)
    const backward = steps.filter((_, i) => i % 25 === 0).reverse().map(picture).reverse() // prettier-ignore
    expect(backward).toEqual(forward)
  })
  it('sépare vraiment les pièces du modèle', () => {
    const moved = PIECES.filter((piece) => Math.hypot(...pieceOffset(piece, 1)) > 0.2)
    expect(moved.length).toBeGreaterThanOrEqual(15)
  })
  it('ne saute jamais : ni pièce, ni caméra', () => {
    for (let i = 1; i < steps.length; i++) {
      const [before, after] = [steps[i - 1], steps[i]]
      expect(Math.abs(spread(after) - spread(before)) * LIFT).toBeLessThan(0.02)
      const [from, to] = [framing(before), framing(after)].map((frame) => cameraPose(frame, region, 1440, 824))
      expect(Math.hypot(...to.position.map((value, k) => value - from.position[k])), `caméra à ${after}`).toBeLessThan(
        0.6,
      )
    }
  })
  it('range les chapitres dans l’ordre, chacun à sa position d’arrêt', () => {
    CHAPTERS.forEach((chapter, i) => {
      expect(chapterAt(chapter.hold)).toBe(i)
      if (i) expect(chapter.from).toBeGreaterThan(CHAPTERS[i - 1].from)
    })
  })
  it('n’attache un repère et un chapitre qu’à des pièces du modèle', () => {
    for (const note of NOTES) expect(PIECES).toContain(note.piece)
    for (const { focus, id } of CHAPTERS)
      if (focus)
        expect(
          PIECES.some((piece) => focus.test(piece)),
          id,
        ).toBe(true)
  })
  it('laisse le sujet d’un chapitre pleinement visible et voile le reste', () => {
    for (const { focus, hold } of CHAPTERS)
      if (focus)
        for (const piece of PIECES) expect(veil(piece, hold), piece).toBeCloseTo(focus.test(piece) ? 0 : 0.82, 1)
  })
  it('mène chaque univers à une page qui existe', () => {
    const pages = STATIC_ROUTES.map((route) => `/${route.path}`)
    for (const { link } of CHAPTERS) if (link) expect(pages).toContain(link.to.split(/[?#]/)[0])
  })
  it('n’annonce pas une mesure que les sources ne donnent pas', () => {
    const words = CHAPTERS.map((chapter) => `${chapter.title.join(' ')} ${chapter.text}`).join(' ')
    expect(words).not.toMatch(/\d+\s*(ch|kW|kg|N|°C|tr\/min)\b/)
  })
})

describe('progression partagée', () => {
  it('borne la valeur et ne prévient que d’un changement', () => {
    const progress = createProgress()
    const listener = vi.fn()
    const stop = progress.subscribe(listener)
    progress.set(4)
    progress.set(1)
    expect(progress.get()).toBe(1)
    expect(listener).toHaveBeenCalledTimes(1)
    stop()
    progress.set(-1)
    expect(progress.get()).toBe(0)
    expect(listener).toHaveBeenCalledTimes(1)
  })
})

it('décrit fidèlement le modèle livré', () => {
  const report = json<Record<string, unknown>>('reports/model.json')
  expect(JSON.stringify(report)).toContain(String(glb.length))
})
