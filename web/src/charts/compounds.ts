import type { LegendItem, Swatch } from './Figure'

/**
 * Gommes en une seule teinte, du tendre (clair) au dur (foncé). Le rouge, le jaune et le blanc d'usage sortiraient de la
 * palette validée ; l'ordre de dureté, la lettre imprimée et la légende portent la même information.
 */
const COMPOUNDS: Record<string, { swatch: Swatch; letter: string; name: string }> = {
  SOFT: { swatch: 'soft', letter: 'S', name: 'Tendre' },
  MEDIUM: { swatch: 'medium', letter: 'M', name: 'Medium' },
  HARD: { swatch: 'hard', letter: 'D', name: 'Dur' },
  INTERMEDIATE: { swatch: 'intermediate', letter: 'I', name: 'Intermédiaire' },
  WET: { swatch: 'wet', letter: 'P', name: 'Pluie' },
}
const UNKNOWN = { swatch: 'unknown' as Swatch, letter: '?', name: 'Gomme inconnue' }
const ORDER = Object.keys(COMPOUNDS)

export const compound = (name: string | null | undefined) => (name && COMPOUNDS[name]) || UNKNOWN

/** `MEDIUM-HARD` devient « Medium, Dur ». */
export const sequence = (text: string) => text.split('-').map((name) => compound(name).name).join(', ') // prettier-ignore

export const compoundLegend = (names: Iterable<string | null>): LegendItem[] =>
  [...new Set(names)]
    .sort((a, b) => ((ORDER.indexOf(a ?? '') + 9) % 9) - ((ORDER.indexOf(b ?? '') + 9) % 9))
    .map((name) => ({ swatch: compound(name).swatch, label: `${compound(name).letter} · ${compound(name).name}` }))
