import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'
import { load, loadOptional } from '../../src/data/client'
import { WITHHELD } from '../../src/data/mode'
import { listFiles, inspect } from '../../vite-plugins/inspect'
import { pageList, writePages } from '../../vite-plugins/pages'
import { authorizedSet, ENGINE, readCategories, readRights, refused, rightsEstablished, withheldKinds } from '../../vite-plugins/rights' // prettier-ignore
import { DEMO } from './setup'

/**
 * Mise en ligne de données réelles, essayée sans aucune donnée réelle : le championnat fictif est relu comme s'il venait
 * des fournisseurs, avec des accords inventés, dans un dossier temporaire.
 */
vi.setConfig({ testTimeout: 30_000 })
const web = join(import.meta.dirname, '../..')
const work = mkdtempSync(join(tmpdir(), 'corde-droits-'))
afterAll(() => rmSync(work, { recursive: true, force: true }))
const ALL = ['results', 'statistics', 'laps', 'telemetry']

/** Ce qu'une licence demande de plus qu'une réponse écrite. */
const LICENCE = `basis = "licence"
justification = "texte fictif, propre à ce test"
restrictions = "sans garantie"
text_version = "${'0a'.repeat(20)}"`
const proof = (categories: string[]) => `
categories = [${categories.map((name) => `"${name}"`).join(', ')}]
basis = "reply"
reference = "accord fictif, propre à ce test"
obtained_on = 2026-12-28
verified_by = "test automatique"
conditions = "usage non commercial"`

/** Registre d'un moteur temporaire. `granted` : catégories accordées, par fournisseur. */
function engineWith(name: string, granted: Record<string, string[]>, edit = (text: string) => text): string {
  const engine = join(work, name)
  mkdirSync(join(engine, 'config'), { recursive: true })
  cpSync(join(ENGINE, 'config', 'export_categories.json'), join(engine, 'config', 'export_categories.json'))
  const tables = ['f1db', 'jolpica', 'openf1'].map(
    (source) => `[${source}]\npublic_redistribution = ${source in granted}\n${source in granted ? `[${source}.authorization]${proof(granted[source])}` : ''}`, // prettier-ignore
  )
  writeFileSync(join(engine, 'config', 'sources.toml'), edit(tables.join('\n')))
  return engine
}

describe('registre des droits, relu par le site', () => {
  /** Seul test du site lié au contenu du registre. À réécrire dans le commit qui consigne un accord, pas avant. */
  it('n’ouvre que F1DB, pour les résultats et leurs statistiques, avec la configuration versionnée', () => {
    expect(readRights()).toEqual({ f1db: ['results', 'statistics'] })
    expect(rightsEstablished()).toBe(true)
  })
  it('range chaque type de fichier du contrat dans une catégorie', () => {
    const listed = Object.values(readCategories()).flatMap(({ kinds }) => kinds)
    const contracts = readdirSync(join(ENGINE, 'contracts', 'v1')).map((name) => name.replace('.schema.json', ''))
    expect([...listed].sort()).toEqual(contracts.filter((kind) => kind !== 'manifest').sort())
  })
  it('exige l’interrupteur et une preuve complète', () => {
    const all = { jolpica: ALL }
    expect(readRights(engineWith('complet', all))).toEqual({ jolpica: ALL })
    const broken: [string, (text: string) => string][] = [
      ['interrupteur fermé', (text) => text.replace('= true', '= false')],
      ['interrupteur en commentaire', (text) => text.replace('public_redistribution = true', '# public_redistribution = true')],
      ['sans référence', (text) => text.replace(/reference = .*/, '')],
      ['référence vide', (text) => text.replace(/reference = .*/, 'reference = ""')],
      ['sans date', (text) => text.replace(/obtained_on = .*/, '')],
      ['sans catégorie', (text) => text.replace(/categories = .*/, 'categories = []')],
      ['écriture inattendue', (text) => text.replace('= true', '= "true"')],
    ] // prettier-ignore
    for (const [name, edit] of broken) expect(readRights(engineWith('casse', all, edit)), name).toEqual({})
  })
  it('demande plus à une licence qu’à une réponse : un motif, des limites et l’empreinte du texte lu', () => {
    const licence = (edit = (text: string) => text) =>
      engineWith('licence', { f1db: ['results'] }, (text) => edit(text.replace('basis = "reply"', LICENCE)))
    expect(readRights(licence())).toEqual({ f1db: ['results'] })
    for (const key of ['justification', 'restrictions', 'text_version'])
      expect(readRights(licence((text) => text.replace(new RegExp(`${key} = .*`), ''))), key).toEqual({})
    expect(readRights(licence((text) => text.replace(/[0-9a-f]{40}/, 'main')))).toEqual({})
  })
  it('demande une source de résultats : ni OpenF1 seul, ni des statistiques seules ne suffisent', () => {
    expect(rightsEstablished(engineWith('openf1', { openf1: ALL }))).toBe(false)
    expect(rightsEstablished(engineWith('statistiques', { f1db: ['statistics'] }))).toBe(false)
    expect(rightsEstablished(engineWith('resultats', { f1db: ['results'] }))).toBe(true)
  })
  it('ne tire de l’accord d’une source aucun droit pour une autre', () => {
    expect(Object.keys(readRights(engineWith('f1db', { f1db: ALL })))).toEqual(['f1db'])
  })
})

describe('site de données réelles autorisées', () => {
  const site = join(work, 'site')
  const root = join(site, 'data/v1')
  // Images et modèles sont contrôlés par `inspection.test.ts` : ici, les fichiers légers suffisent.
  const { files: assets } = JSON.parse(readFileSync(join(web, 'public-assets.json'), 'utf8'))
  const isLight = (name: string) => !name.startsWith('data/') && statSync(join(web, 'public', name)).size < 60_000
  const accepted = { files: Object.fromEntries(Object.entries<string>(assets).filter(([name]) => isLight(name))) }
  const real = { licence: 'CC BY-NC-SA 4.0', attribution: ['Résultats : jolpica-f1'] }
  const write = (path: string, content: string) => {
    mkdirSync(dirname(path), { recursive: true })
    writeFileSync(path, content)
  }
  let engine = ''
  let kept: string[] = []

  /** Les seuls fichiers de saison, relus comme des exports de Jolpica : c'est l'ensemble d'un accord partiel. */
  beforeAll(async () => {
    const { createHash } = await import('node:crypto')
    engine = engineWith('partiel', { jolpica: ALL })
    for (const name of Object.keys(accepted.files)) cpSync(join(web, 'public', name), join(site, name))
    const manifest = JSON.parse(readFileSync(join(DEMO, 'manifest.json'), 'utf8'))
    const files = manifest.files.filter(({ path }: { path: string }) => !/^seasons\/\d+\/evt_/.test(path))
    for (const file of files) {
      const content = JSON.parse(readFileSync(join(DEMO, file.path), 'utf8'))
      content.provenance = { ...content.provenance, ...real, sources: [{ provider: 'jolpica', resource: 'races', collected_at: '2026-12-28T12:00:00Z' }] } // prettier-ignore
      const body = JSON.stringify(content)
      file.sha256 = createHash('sha256').update(body).digest('hex')
      write(join(root, file.path), body)
    }
    write(join(root, 'manifest.json'), JSON.stringify({ ...manifest, ...real, files, partitions: [] }))
    kept = files.map(({ path }: { path: string }) => path)
    write(join(site, 'index.html'), readFileSync(join(web, 'index.html'), 'utf8'))
    write(join(site, 'assets/index-AbCd_12-.js'), 'const root="/CORDE/data/v1/"')
    write(join(site, 'release.json'), '{"commit":"abc","data":"published"}')
    writePages(site)
  })
  const problems = (from = engine) => inspect(site, accepted, 'published', from)
  const during = (path: string, body: string | undefined, check: () => void) => {
    const before = readFileSync(path)
    if (body === undefined) rmSync(path)
    else writeFileSync(path, body)
    try {
      check()
    } finally {
      writeFileSync(path, before)
    }
  }

  it('est accepté quand l’accord couvre chaque fichier', () => {
    expect(kept.length).toBeGreaterThan(20)
    expect(problems()).toEqual([])
    expect(refused(site, engine)).toEqual([])
  })
  it('est refusé par défaut, sans accord, ou hors de ce que l’accord couvre', () => {
    expect(inspect(site, accepted).length).toBeGreaterThan(0)
    expect(problems(engineWith('ferme', {})).join('\n')).toMatch(/non autorisé par jolpica/)
    expect(problems(engineWith('etroit', { jolpica: ['results'] })).join('\n')).toMatch(/statistics non autorisé par jolpica/) // prettier-ignore
  })
  it('refuse une source non autorisée, un fichier de démonstration, un fichier sans licence', () => {
    const path = join(root, 'drivers/index.json')
    const content = readFileSync(path, 'utf8')
    for (const [from, to, reason] of [
      ['"provider":"jolpica"', '"provider":"openf1"', /non autorisé par openf1/],
      ['"provider":"jolpica"', '"provider":"demo"', /non autorisé par demo/],
      ['"licence":"CC BY-NC-SA 4.0"', '"licence":""', /licence ou attribution absente/],
      ['"kind":"drivers_index"', '"kind":"inconnu"', /type ou source inconnus/],
    ] as const) {
      expect(content).toContain(from)
      during(path, content.replace(from, to), () => expect(problems().join('\n')).toMatch(reason))
    }
  })
  it('refuse la démonstration à côté des données réelles', () => {
    const stray = join(site, 'data/demo/v1/drivers/index.json')
    write(stray, readFileSync(join(DEMO, 'drivers/index.json'), 'utf8'))
    try {
      expect(problems().join('\n')).toMatch(/site mélangé/)
      expect(inspect(site, accepted).length).toBeGreaterThan(0)
    } finally {
      rmSync(join(site, 'data/demo'), { recursive: true })
    }
  })
  it('refuse une répétition, qui se déclare comme telle', () => {
    during(join(site, 'release.json'), '{"commit":"abc","data":"rehearsal"}', () =>
      expect(problems().join('\n')).toMatch(/ne se déclare pas comme « published », mais « rehearsal »/),
    )
  })
  it('refuse toujours un nom réel ou une clé dans le code', () => {
    const code = join(site, 'assets/index-AbCd_12-.js')
    during(code, 'const root="/CORDE/data/v1/",a="Verstappen"', () => expect(problems().join('\n')).toMatch(/nom réel/))
    during(code, `const root="/CORDE/data/v1/",t="ghp_${'a1'.repeat(18)}"`, () => expect(problems().join('\n')).toMatch(/jeton GitHub/)) // prettier-ignore
    during(code, 'const root="/CORDE/data/v1/",d="/CORDE/data/local/"', () => expect(problems().join('\n')).toMatch(/autres données/)) // prettier-ignore
  })
  it('a une page par pilote, écurie et Grand Prix, sans parler de championnat fictif', () => {
    const pages = pageList(site)
    expect(pages.filter(({ path }) => path.startsWith('pilotes/drv_')).length).toBeGreaterThan(10)
    expect(pages.some(({ path }) => path.startsWith('grands-prix/'))).toBe(true)
    for (const { path } of pages) {
      const html = readFileSync(join(site, path, 'index.html'), 'utf8')
      expect(html, path).not.toMatch(/fictif|fictives|share\.jpg/i)
    }
    expect(listFiles(site).filter((name) => name.endsWith('index.html'))).toHaveLength(pages.length)
  })
  it('sait encore se construire quand un index est retenu', () => {
    const path = join(root, 'constructors/index.json')
    during(path, undefined, () => expect(pageList(site).some((page) => page.path.startsWith('ecuries/con_'))).toBe(false)) // prettier-ignore
  })
  it('annonce comme retenus les types absents de l’ensemble', () => {
    expect(withheldKinds(root, engine)).toEqual(expect.arrayContaining(['event', 'laps', 'lap_trace', 'race_results']))
    expect(withheldKinds(root, engine)).not.toContain('season')
  })
  it('ne trouve l’ensemble trié que là où le moteur l’écrit', () => {
    expect(authorizedSet(engine)).toBeUndefined()
    const folder = join(engine, 'publication/public')
    cpSync(root, join(folder, 'releases/essai/v1'), { recursive: true })
    writeFileSync(join(folder, 'current.json'), '{"publication_id":"essai"}')
    expect(authorizedSet(engine)).toBe(join(folder, 'releases', 'essai', 'v1'))
  })
})

describe('donnée retenue ou donnée absente', () => {
  const kinds = WITHHELD as Set<string>
  afterAll(() => kinds.clear())
  it('ne confond pas les deux', async () => {
    const path = 'seasons/2043/evt_20431231/R/laps.json'
    await expect(load('laps', path)).rejects.toMatchObject({ failure: 'missing' })
    kinds.add('laps')
    const other = path.replace('20431231', '20431230')
    await expect(load('laps', other)).rejects.toMatchObject({ failure: 'withheld' })
    await expect(loadOptional('laps', other)).resolves.toBeNull()
    await expect(load('season', 'seasons/1999/season.json')).rejects.toMatchObject({ failure: 'missing' })
  })
})
