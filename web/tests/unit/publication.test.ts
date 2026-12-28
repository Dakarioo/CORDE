import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { rightsEstablished, unpublishable } from '../../vite-plugins/data'
import { json, text } from './read'

const web = join(import.meta.dirname, '../..')
const folder = () => mkdtempSync(join(tmpdir(), 'corde-'))

describe('droits et publication', () => {
  it('lit le même réglage que le moteur : aucune source réelle n’est publiable', () => {
    expect(rightsEstablished()).toBe(false)
  })
  it('exige l’accord de toutes les sources, pas d’une seule', () => {
    const cases: [string, boolean][] = [
      ['public_redistribution = true\n[b]\npublic_redistribution = true', true],
      ['public_redistribution = true\n[b]\npublic_redistribution = false', false],
      ['# public_redistribution = true', false],
      ['', false],
    ]
    for (const [content, expected] of cases) {
      const engine = folder()
      mkdirSync(join(engine, 'config'))
      writeFileSync(join(engine, 'config', 'sources.toml'), content)
      expect(rightsEstablished(engine)).toBe(expected)
    }
  })
  it('repère toute donnée qui ne vient pas de la démonstration', () => {
    const site = folder()
    const file = (name: string, providers: string[]) =>
      writeFileSync(join(site, name), JSON.stringify({ kind: 'season', provenance: { sources: providers.map((provider) => ({ provider })) } })) // prettier-ignore
    file('demo.json', ['demo'])
    expect(unpublishable(site)).toEqual([])
    file('reel.json', ['jolpica'])
    file('mixte.json', ['demo', 'openf1'])
    file('anonyme.json', [])
    expect(
      unpublishable(site)
        .map((path) => path.slice(site.length + 1))
        .sort(),
    ).toEqual(['anonyme.json', 'mixte.json', 'reel.json'])
  })
  it('ne garde dans public/ que des données de démonstration', () => {
    expect(unpublishable(join(web, 'public'))).toEqual([])
  })
  it('n’a aucun export réel suivi par Git ni prêt à l’être', () => {
    const files = execFileSync('git', ['ls-files', '--cached', '--others', '--exclude-standard', '.'], { cwd: web, encoding: 'utf8' }).split('\n').filter((path) => path.endsWith('.json')) // prettier-ignore
    expect(files.length).toBeGreaterThan(400)
    const named = files.filter((path) => /"provider":\s*"(jolpica|openf1)"/.test(readFileSync(join(web, path), 'utf8')))
    expect(named).toEqual([])
  })
  it('n’utilise aucun nom de saison, de pilote ou d’écurie réels', () => {
    const { drivers } = json<{ drivers: { family_name: string }[] }>('public/data/demo/v1/drivers/index.json')
    const { constructors } = json<{ constructors: { name: string }[] }>('public/data/demo/v1/constructors/index.json')
    const { seasons } = json<{ seasons: { season: number }[] }>('public/data/demo/v1/seasons/index.json')
    const real = text('../data-engine/config/identity_overrides.toml').toLowerCase()
    for (const { family_name } of drivers) expect(real).not.toContain(family_name.toLowerCase())
    for (const { name } of constructors) expect(real).not.toContain(name.toLowerCase())
    expect(Math.min(...seasons.map((entry) => entry.season))).toBeGreaterThan(2040)
  })
})
