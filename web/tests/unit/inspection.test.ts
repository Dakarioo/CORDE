import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { STATIC_ROUTES } from '../../src/app/routes'
import { SITE } from '../../src/app/site'
import { acceptable, inspect } from '../../vite-plugins/inspect'
import { pageList, writePages } from '../../vite-plugins/pages'

vi.setConfig({ testTimeout: 30_000 }) // chaque contrôle relit tout le site, et une machine chargée prend son temps
const web = join(import.meta.dirname, '../..')
const work = mkdtempSync(join(tmpdir(), 'corde-site-'))
const site = join(work, 'site')
const accepted = JSON.parse(readFileSync(join(web, 'public-assets.json'), 'utf8'))
const put = (name: string, content: string | Buffer) => {
  mkdirSync(dirname(join(site, name)), { recursive: true })
  writeFileSync(join(site, name), content)
}
const text = (name: string) => readFileSync(join(site, name), 'utf8')
const problems = () => inspect(site, accepted)

/** Un vrai site, réduit à ce que le contrôle regarde : `public/`, les pages, un script et la version. */
beforeAll(() => {
  cpSync(join(web, 'public'), site, { recursive: true })
  put('index.html', readFileSync(join(web, 'index.html')))
  writePages(site)
  put('assets/index-AbCd_12-.js', 'const root="/CORDE/data/demo/v1/"')
  put('release.json', '{"commit":"abc","data":"demo"}')
}, 60_000)
afterAll(() => rmSync(work, { recursive: true, force: true }))

describe('contrôle de l’artefact public', () => {
  it('accepte la démonstration, et la liste acceptée suit bien public/', () => {
    expect(problems()).toEqual([])
    expect(acceptable(join(web, 'public'))).toEqual(accepted)
  })

  const planted: [title: string, file: string, content: string | Buffer, reason: RegExp][] = [
    ['un export réel rangé ailleurs', 'assets/notes.json', '{"provider":"jolpica"}', /non prévu/],
    ['une base de données', 'data/demo/v1/corde.parquet', 'PAR1', /non prévu/],
    ['un fichier de configuration', '.env', 'CLE=1', /non prévu/],
    ['une carte de source', 'assets/index-AbCd_12-.js.map', '{}', /non prévu/],
    ['un script inconnu qui porte un jeton', 'assets/extra-AbCd_12-.js', `const t="ghp_${'a1'.repeat(18)}"`, /jeton GitHub/],
    ['un chemin du poste de travail', 'assets/extra-AbCd_12-.js', 'const p="C:\\\\Users\\\\quelquun\\\\projet"', /poste de travail/],
    ['l’adresse d’un fournisseur', 'assets/extra-AbCd_12-.js', 'fetch("https://api.openf1.org/v1/laps")', /service de données/],
    ['un vrai pilote', 'assets/extra-AbCd_12-.js', 'const a="Verstappen"', /nom réel/],
    ['la lecture de données réelles', 'assets/extra-AbCd_12-.js', 'const r="/CORDE/data/v1/"', /cherche des données réelles/],
    ['une clé privée', 'robots.txt', '-----BEGIN RSA PRIVATE KEY-----', /clé privée/],
  ] // prettier-ignore
  it.each(planted)('refuse %s', (_, file, content, reason) => {
    const before = file === 'robots.txt' ? text(file) : undefined
    put(file, content)
    expect(problems().join('\n')).toMatch(reason)
    if (before === undefined) rmSync(join(site, file))
    else put(file, before)
    expect(problems()).toEqual([])
  })

  describe('dans une donnée de démonstration', () => {
    const file = 'data/demo/v1/drivers/index.json'
    let original = ''
    beforeEach(() => {
      original ||= text(file)
      put(file, original)
    })
    afterAll(() => put(file, original))
    const edits: [title: string, change: (content: string) => string, reason: RegExp][] = [
      ['un contenu modifié', (content) => content.replace('Marchetti', 'Marchetta'), /contenu différent/],
      ['une source réelle', (content) => content.replace('"provider":"demo"', '"provider":"openf1"'), /source non publiable/],
      ['un nom réel', (content) => content.replace('Marchetti', 'Leclerc'), /nom réel/],
      ['une date réelle', (content) => content.replace('2043-09-14', '2025-09-14'), /saison réelle/],
      ['une licence réelle', (content) => content.replace('CC0 1.0', 'CC BY-NC-SA 4.0'), /licence inattendue/],
    ] // prettier-ignore
    it.each(edits)('refuse %s', (_, change, reason) => {
      expect(change(original)).not.toBe(original)
      put(file, change(original))
      expect(problems().join('\n')).toMatch(reason)
    })
  })

  it('refuse une image remplacée ou qui porte des métadonnées', () => {
    const name = 'assets/posters/apparition.webp'
    const original = readFileSync(join(site, name))
    const body = Buffer.from('Exif\0\0auteur')
    const size = Buffer.alloc(4)
    size.writeUInt32LE(body.length)
    put(name, Buffer.concat([original, Buffer.from('EXIF'), size, body]))
    const found = problems().join('\n')
    expect(found).toMatch(/contenu différent/)
    expect(found).toMatch(/métadonnées dans l’image \(EXIF\)/)
    put(name, original)
  })

  it('refuse un site incomplet ou qui ne se déclare pas comme une démonstration', () => {
    const page = text('methode/index.html')
    rmSync(join(site, 'methode/index.html'))
    expect(problems()).toEqual(['methode/index.html : fichier manquant'])
    put('methode/index.html', page)
    put('release.json', '{"commit":"abc","data":"published"}')
    expect(problems()).toEqual(['release.json : le site ne se déclare pas comme une démonstration'])
    put('release.json', 'illisible')
    expect(problems()[0]).toMatch(/contrôle impossible/)
    put('release.json', '{"commit":"abc","data":"demo"}')
  })
})

describe('pages écrites pour l’hébergement', () => {
  const read = (path: string) =>
    new DOMParser().parseFromString(text(`${path ? `${path}/` : ''}index.html`), 'text/html')
  const content = (page: Document, name: string) =>
    page.querySelector(`meta[name="${name}"], meta[property="${name}"]`)?.getAttribute('content')

  it('donne un fichier à chaque pilote, écurie et Grand Prix', () => {
    const paths = pageList(site).map((page) => page.path)
    expect(paths).toContain('pilotes/drv_marchetti')
    expect(paths).toContain('ecuries/con_halcyon')
    expect(paths).toContain('grands-prix/2043/evt_20431018') // course pas encore disputée
    expect(new Set(paths).size).toBe(paths.length)
    expect(paths.length).toBe(1 + STATIC_ROUTES.length + 17 + 8 + 19)
  })
  it('décrit chaque page et n’ouvre aux moteurs que celles sans résultat inventé', () => {
    const indexed: string[] = []
    for (const { path } of pageList(site)) {
      const page = read(path)
      expect(page.title, path).toMatch(/CORDE/)
      expect(page.querySelectorAll('title'), path).toHaveLength(1)
      expect(page.querySelector('link[rel=canonical]')!.getAttribute('href')).toBe(SITE.url + (path && `${path}/`))
      expect(content(page, 'og:url')).toBe(SITE.url + (path && `${path}/`))
      expect(content(page, 'og:image')).toBe(`${SITE.url}assets/share.jpg`)
      expect(content(page, 'author')).toBe('CAVORY--DUPUIS')
      if (content(page, 'robots')!.startsWith('index')) indexed.push(path)
      else expect(content(page, 'description'), path).toContain('Championnat fictif')
    }
    expect(indexed).toEqual(['', 'methode', 'mentions'])
    expect(text('sitemap.xml').match(/<loc>/g)).toHaveLength(3)
    expect(text('404.html')).toContain('noindex')
  })
  it('n’autorise aucune ressource extérieure', () => {
    const policy = read('').querySelector('meta[http-equiv="Content-Security-Policy"]')!.getAttribute('content')!
    expect(policy).toContain("default-src 'self'")
    expect(policy).not.toMatch(/https?:|\*/)
  })
})
