import { describe, expect, it } from 'vitest'
import { json, text } from './read'

const identity = json<{ colors: string[]; radius: number; duration: number; font: string }>(
  '../identite/directions/D_ligne_pure/direction.json',
)
const pure = text('../identite/directions/D_ligne_pure/pure.css').toLowerCase()
const tokens = text('src/design-system/tokens.css').toLowerCase()
const token = (name: string) => tokens.match(new RegExp(`--${name}:\\s*([^;]+);`))?.[1].trim()

describe('identité Ligne Pure', () => {
  it('reprend les quatre couleurs de la direction, dans leur rôle', () => {
    expect(['ground', 'graphite', 'blue', 'aluminium'].map(token)).toEqual(identity.colors)
  })
  it('reprend le rayon et la durée de la direction', () => {
    expect(token('radius')).toBe(`${identity.radius}px`)
    expect(token('duration')).toBe(`${identity.duration}ms`)
  })
  it('reprend l’encre, le gris de texte et le blanc de la feuille de style validée', () => {
    for (const name of ['ink', 'fog', 'paper']) expect(pure, name).toContain(token(name))
  })
  it('utilise la police de la direction', () => {
    expect(token('sans')).toContain(identity.font.toLowerCase())
  })
  it('n’introduit aucune teinte hors du bleu et des gris', () => {
    const sheets = ['tokens', 'base', 'components'].map((name) => text(`src/design-system/${name}.css`))
    sheets.push(text('src/charts/charts.css'), text('src/experiences/telemetry/telemetry.css'), text('src/experiences/motorsport-3d/experience.css')) // prettier-ignore
    const colours = new Set(sheets.join('\n').match(/#[0-9a-f]{6}\b/gi))
    for (const colour of colours) {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16))
      const spread = Math.max(r, g, b) - Math.min(r, g, b)
      // Un gris légèrement froid est permis ; une couleur franche doit être dominée par le bleu.
      if (spread > 12) expect(b, colour).toBe(Math.max(r, g, b))
    }
  })
})
