import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { clearCache, forgetFailures, load, loadOptional, loadRelease } from '../../src/data/client'
import { compatibility, DataError, SUPPORTED, verify } from '../../src/data/contract'
import type { Contracts } from '../../src/types/contracts'
import { demo, json } from './read'
import { DEMO, replies, requested } from './setup'

const failure = (promise: Promise<unknown>) =>
  promise.then(
    () => 'aucune',
    (error) => (error instanceof DataError ? error.failure : String(error)),
  )
const body = (value: unknown) => () => new Response(JSON.stringify(value))

describe('version des contrats', () => {
  it('suit celle du moteur', () => {
    const schema = json<{ properties: { schema_version: { enum: string[] } } }>(
      '../data-engine/contracts/v1/manifest.schema.json',
    )
    expect(schema.properties.schema_version.enum.at(-1)).toBe(SUPPORTED)
  })
  it('accepte les champs ajoutés, refuse une rupture', () => {
    expect(['1.0.0', '1.3.0', '1.4.0', '2.0.0', '0.9.0', ''].map((v) => compatibility(v))).toEqual(['exact', 'exact', 'newer', 'incompatible', 'incompatible', 'incompatible']) // prettier-ignore
  })
})

describe('jeu de démonstration', () => {
  const manifest = demo('manifest', 'manifest.json')
  it('contient exactement les fichiers du manifeste', () => {
    const files = readdirSync(DEMO, { recursive: true, withFileTypes: true })
      .filter((entry) => entry.isFile())
      .map((entry) =>
        join(entry.parentPath, entry.name)
          .slice(DEMO.length + 1)
          .replaceAll('\\', '/'),
      )
    expect(files.filter((file) => file !== 'manifest.json').sort()).toEqual(
      manifest.files.map((file) => file.path).sort(),
    )
  })
  it('respecte les contrats du moteur, fichier par fichier', { timeout: 60_000 }, async () => {
    const problems = await Promise.all(
      manifest.files.map(({ path, kind }) =>
        verify(kind as keyof Contracts, demo(kind as keyof Contracts, path), path).then(() => null, (error) => `${path} ${error.detail}`)), // prettier-ignore
    )
    expect(problems.filter(Boolean)).toEqual([])
  })
})

describe('lecture des exports', () => {
  it('ne demande chaque fichier qu’une fois, avec la version du manifeste', async () => {
    const [first, second] = await Promise.all([
      load('season', 'seasons/2043/season.json'),
      load('season', 'seasons/2043/season.json'),
    ])
    expect(first).toBe(second)
    expect(requested).toEqual(['manifest.json', 'seasons/2043/season.json'])
    const { files } = await loadRelease()
    expect(fetch).toHaveBeenLastCalledWith(
      expect.stringContaining(`season.json?v=${files.get('seasons/2043/season.json')!.version}`),
      undefined,
    )
  })
  it('sépare l’absence prévue de la panne', async () => {
    expect(await loadOptional('telemetry_index', 'seasons/2043/evt_20430315/Z/telemetry/index.json')).toBeNull()
    expect(await failure(load('event', 'seasons/1999/rien.json'))).toBe('missing')
    replies.set('history/trends.json', () => Promise.reject(new TypeError('coupure')))
    expect(await failure(loadOptional('trends', 'history/trends.json'))).toBe('network')
  })
  it('refuse un fichier abîmé, étranger ou d’une version inconnue', async () => {
    const trends = demo('trends', 'history/trends.json')
    const { seasons: _, ...incomplete } = trends
    const cases: [string, () => Response][] = [
      ['invalid', () => new Response('<!doctype html>')],
      ['invalid', body({ ...trends, kind: 'season' })],
      ['invalid', body(incomplete)],
      ['invalid', body({ ...trends, seasons: 'toutes' })],
      ['incompatible', body({ ...trends, schema_version: '2.0.0' })],
      ['missing', () => new Response(null, { status: 404 })],
      ['network', () => new Response(null, { status: 503 })],
    ]
    for (const [expected, reply] of cases) {
      clearCache()
      replies.set('history/trends.json', reply)
      expect(await failure(load('trends', 'history/trends.json'))).toBe(expected)
    }
  })
  it('lit un contrat mineur plus récent, champs inconnus compris', async () => {
    replies.set(
      'history/trends.json',
      body({ ...demo('trends', 'history/trends.json'), schema_version: '1.9.0', nouveau: 1 }),
    )
    expect((await load('trends', 'history/trends.json')).seasons).toEqual([2041, 2042, 2043])
  })
  it('redemande un fichier en échec, garde les autres', async () => {
    replies.set('history/trends.json', () => new Response(null, { status: 503 }))
    await load('metrics', 'metrics.json')
    expect(await failure(load('trends', 'history/trends.json'))).toBe('network')
    replies.clear()
    await forgetFailures()
    await load('trends', 'history/trends.json')
    await load('metrics', 'metrics.json')
    expect(requested.filter((path) => path === 'metrics.json')).toHaveLength(1)
    expect(requested.filter((path) => path === 'history/trends.json')).toHaveLength(2)
  })
  it('refuse un manifeste incompatible', async () => {
    replies.set('manifest.json', body({ ...demo('manifest', 'manifest.json'), schema_version: '2.0.0' })) // prettier-ignore
    expect(await failure(load('trends', 'history/trends.json'))).toBe('incompatible')
  })
})
