import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { keepPrevious } from '../../vite-plugins/keep'

const print = (text: string) => createHash('sha256').update(text).digest('hex')
/** Un groupe de fichiers de code, tel que `release.json` le décrit. */
const version = (files: Record<string, string>) =>
  Object.fromEntries(Object.entries(files).map(([name, text]) => [name, print(text)]))

const now = { 'assets/index-aaaaaaaa.js': 'v4' }
const before = { 'assets/index-bbbbbbbb.js': 'v3', 'assets/index-cccccccc.css': 'v3 styles' }
const older = { 'assets/index-dddddddd.js': 'v2' }
const oldest = { 'assets/index-eeeeeeee.js': 'v1' }

describe('code des versions précédentes', () => {
  let folder = ''
  let online = new Map<string, string>()
  const read = async (path: string) => {
    const text = online.get(path)
    if (text === undefined) throw new Error('statut 404')
    return Buffer.from(text)
  }
  const publish = (...code: Record<string, string>[]) => {
    online = new Map(Object.entries({ ...before, ...older, ...oldest }))
    online.set('release.json', JSON.stringify({ commit: 'ancien', data: 'demo', code }))
  }
  const release = () => JSON.parse(readFileSync(join(folder, 'release.json'), 'utf8'))
  beforeEach(() => {
    folder = mkdtempSync(join(tmpdir(), 'corde-garde-'))
    mkdirSync(join(folder, 'assets'))
    writeFileSync(join(folder, 'assets/index-aaaaaaaa.js'), 'v4')
    writeFileSync(join(folder, 'release.json'), JSON.stringify({ commit: 'neuf', data: 'demo', code: [version(now)] }))
  })
  afterEach(() => rmSync(folder, { recursive: true, force: true }))

  it('garde les deux dernières, pas davantage', async () => {
    publish(version(before), version(older), version(oldest))
    expect(await keepPrevious(folder, read)).toEqual({ kept: 3, versions: 2, lost: [] })
    expect(readFileSync(join(folder, 'assets/index-bbbbbbbb.js'), 'utf8')).toBe('v3')
    expect(existsSync(join(folder, 'assets/index-eeeeeeee.js'))).toBe(false)
    expect(release()).toMatchObject({ commit: 'neuf', code: [version(now), version(before), version(older)] })
  })

  it('ne se compte pas elle-même quand la même version est republiée', async () => {
    publish(version(now), version(before), version(older))
    expect(await keepPrevious(folder, read)).toEqual({ kept: 3, versions: 2, lost: [] })
    expect(release().code).toHaveLength(3)
  })

  it('écarte un fichier absent, modifié ou au nom inattendu', async () => {
    publish(version(before), version({ '../secret.js': 'x' }))
    online.set('assets/index-bbbbbbbb.js', 'autre chose')
    online.delete('assets/index-cccccccc.css')
    const { kept, lost } = await keepPrevious(folder, read)
    expect(kept).toBe(0)
    expect(lost.join('\n')).toMatch(/empreinte différente[\s\S]*statut 404[\s\S]*nom inattendu/)
    expect(release().code.slice(1)).toEqual([{}, {}])
  })

  it('ne reprend rien quand le site change de données', async () => {
    publish(version(before), version(older))
    writeFileSync(join(folder, 'release.json'), JSON.stringify({ data: 'published', code: [version(now)] }))
    expect(await keepPrevious(folder, read)).toEqual({ kept: 0, versions: 0, lost: [] })
    expect(existsSync(join(folder, 'assets/index-bbbbbbbb.js'))).toBe(false)
  })

  it('accepte un site en ligne qui ne tient pas encore cette liste', async () => {
    online = new Map([['release.json', '{"commit":"ancien","data":"demo"}']])
    expect(await keepPrevious(folder, read)).toEqual({ kept: 0, versions: 0, lost: [] })
  })
})
