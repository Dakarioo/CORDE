import { cpSync, createReadStream, existsSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { join, normalize, resolve, sep } from 'node:path'
import type { Plugin } from 'vite'
import { ENGINE, REAL, refused } from './rights.ts'

/** Dossier `v1` de la publication locale en service, ou rien si le moteur n'a encore rien produit. */
export function localPublication(engine = ENGINE): string | undefined {
  const pointer = join(engine, 'publication', 'current.json')
  if (!existsSync(pointer)) return undefined
  const { publication_id: id } = JSON.parse(readFileSync(pointer, 'utf8'))
  const folder = join(engine, 'publication', 'releases', id, 'v1')
  return existsSync(folder) ? folder : undefined
}

/**
 * Exports réels, sur ce poste seulement. Le serveur de développement les lit dans `data-engine/publication`, où ils
 * restent ignorés de Git. Rien n'est copié dans `public/` : un build ne peut donc pas les emporter.
 */
export function localData(base: string): Plugin {
  return {
    name: 'corde-local-data',
    apply: 'serve',
    configureServer(server) {
      const root = localPublication()
      if (!root) throw new Error('Aucune publication locale : lancer `uv run corde export` dans data-engine')
      server.config.logger.info(`Données réelles, poste local : ${root}`)
      server.middlewares.use(`${base}data/local/`, (request, response) => {
        const path = normalize(join(root, decodeURIComponent((request.url ?? '').split('?')[0])))
        const isInside = path.startsWith(root + sep)
        if (!isInside || !path.endsWith('.json') || !existsSync(path)) {
          response.statusCode = 404
          response.end()
          return
        }
        response.setHeader('Content-Type', 'application/json')
        response.setHeader('Cache-Control', 'no-store')
        createReadStream(path).pipe(response)
      })
    },
  }
}

/**
 * Remplace la démonstration par les exports triés, une fois le site construit. Ils vont du dossier du moteur au site sans
 * passer par `public/`, que Git suit. Démonstration et données réelles ne sont jamais ensemble dans un même site.
 */
export function authorizedData(source: string): Plugin {
  let folder = ''
  return {
    name: 'corde-authorized-data',
    apply: 'build',
    configResolved(config) {
      folder = resolve(config.root, config.build.outDir)
    },
    closeBundle() {
      rmSync(join(folder, 'data'), { recursive: true, force: true })
      cpSync(source, join(folder, REAL), { recursive: true })
    },
  }
}

/** Dernière barrière du build : relit chaque donnée du site, avec la règle du mode. `engine` porte le registre des droits. */
export function onlyPublishable(mode: string, engine = ENGINE): Plugin {
  let folder = ''
  return {
    name: 'corde-only-publishable',
    apply: 'build',
    configResolved(config) {
      folder = resolve(config.root, config.build.outDir)
    },
    closeBundle() {
      const found = mode === 'demo' ? unpublishable(folder) : refused(folder, engine)
      if (found.length) throw new Error(`Données non publiables dans le site :\n${found.slice(0, 20).join('\n')}`)
    },
  }
}

/** Fichiers JSON d'un dossier dont une source n'est pas `demo`. */
export function unpublishable(folder: string): string[] {
  const found: string[] = []
  const visit = (path: string) => {
    if (statSync(path).isDirectory()) return readdirSync(path).forEach((name) => visit(join(path, name)))
    if (!path.endsWith('.json')) return
    const file = JSON.parse(readFileSync(path, 'utf8'))
    const providers = (file.provenance?.sources ?? []).map((source: { provider: string }) => source.provider)
    if (
      file.kind &&
      file.kind !== 'manifest' &&
      (!providers.length || providers.some((name: string) => name !== 'demo'))
    )
      found.push(path)
  }
  if (existsSync(folder)) visit(folder)
  return found
}
