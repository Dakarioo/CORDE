import type { Contracts, FileEntry, ManifestKind } from '../types/contracts'
import { DataError, prepare, verify } from './contract'
import { ROOT, WITHHELD } from './mode'

/**
 * Lecture des exports statiques. Chaque fichier est demandé une fois, vérifié, puis gardé en mémoire. Son adresse porte
 * la version inscrite au manifeste : le cache du navigateur reste valable tant que la donnée n'a pas changé.
 */
const cache = new Map<string, Promise<unknown>>()

async function fetchJson(path: string, init?: RequestInit): Promise<unknown> {
  let response: Response
  try {
    response = await fetch(ROOT + path, init)
  } catch (error) {
    throw new DataError('network', path, String(error))
  }
  if (response.status === 404) throw new DataError('missing', path)
  if (!response.ok) throw new DataError('network', path, `Statut ${response.status}`)
  try {
    return await response.json()
  } catch {
    throw new DataError('invalid', path, 'Contenu illisible')
  }
}

function once<T>(key: string, make: () => Promise<T>): Promise<T> {
  let found = cache.get(key) as Promise<T> | undefined
  if (!found) {
    found = make()
    cache.set(key, found)
  }
  return found
}

export interface Release {
  readonly manifest: ManifestKind
  readonly files: ReadonlyMap<string, FileEntry>
}

export const loadRelease = () =>
  once<Release>('manifest.json', async () => {
    prepare('manifest')
    const manifest = await verify('manifest', await fetchJson('manifest.json', { cache: 'no-cache' }), 'manifest.json')
    return { manifest, files: new Map(manifest.files.map((file) => [file.path, file])) }
  })

export const load = <K extends keyof Contracts>(kind: K, path: string): Promise<Contracts[K]> =>
  once(path, async () => {
    const { files } = await loadRelease()
    const entry = files.get(path)
    if (!entry) throw new DataError(WITHHELD.has(kind) ? 'withheld' : 'missing', path)
    prepare(kind)
    return verify(kind, await fetchJson(`${path}?v=${entry.version}`), path)
  })

/**
 * Demande plusieurs fichiers sans les attendre. React s'arrête à chaque lecture : sans cette annonce, une page qui en
 * lit cinq les enchaînerait un par un. Un échec reste silencieux ici, il s'affiche là où le fichier est lu.
 */
export function ahead(...files: [kind: keyof Contracts, path: string][]): void {
  for (const [kind, path] of files) load(kind, path).catch(() => undefined)
}

/** Premières lectures, lancées avec l'application : manifeste, puis les listes que presque toutes les pages utilisent. */
export const start = () =>
  ahead(
    ['seasons_index', 'seasons/index.json'],
    ['drivers_index', 'drivers/index.json'],
    ['constructors_index', 'constructors/index.json'],
  )

/** Comme `load`, mais rend `null` quand la publication ne contient pas ce fichier. Les autres échecs restent des échecs. */
export const loadOptional = <K extends keyof Contracts>(kind: K, path: string): Promise<Contracts[K] | null> =>
  once(`${path}|optional`, async () => ((await loadRelease()).files.has(path) ? load(kind, path) : null))

/** Oublie ce qui a échoué, pour que « Réessayer » relance vraiment une requête. */
export async function forgetFailures(): Promise<void> {
  for (const [key, promise] of [...cache]) await promise.catch(() => cache.delete(key))
}
export const clearCache = () => cache.clear()
