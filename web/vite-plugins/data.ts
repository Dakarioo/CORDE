import { createReadStream, existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { join, normalize, resolve, sep } from 'node:path'
import type { Plugin } from 'vite'

const ENGINE = resolve(import.meta.dirname, '../../data-engine')

/** Dossier `v1` de la publication locale en service, ou rien si le moteur n'a encore rien produit. */
export function localPublication(engine = ENGINE): string | undefined {
  const pointer = join(engine, 'publication', 'current.json')
  if (!existsSync(pointer)) return undefined
  const { publication_id: id } = JSON.parse(readFileSync(pointer, 'utf8'))
  const folder = join(engine, 'publication', 'releases', id, 'v1')
  return existsSync(folder) ? folder : undefined
}

/** Une source n'est publiable que si `data-engine/config/sources.toml` le déclare. Même règle que `corde rights`. */
export function rightsEstablished(engine = ENGINE): boolean {
  const text = readFileSync(join(engine, 'config', 'sources.toml'), 'utf8')
  const flags = [...text.matchAll(/^public_redistribution\s*=\s*(\w+)/gm)].map((match) => match[1])
  return flags.length > 0 && flags.every((flag) => flag === 'true')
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

/** Dernière barrière : relit le site construit et refuse toute donnée qui ne vient pas du jeu de démonstration. */
export function onlyPublishable(mode: string): Plugin {
  let folder = ''
  return {
    name: 'corde-only-publishable',
    apply: 'build',
    configResolved(config) {
      folder = resolve(config.root, config.build.outDir)
    },
    closeBundle() {
      if (mode === 'published') return // contrôlé avant le build par `rightsEstablished`
      const refused = unpublishable(folder)
      if (refused.length) throw new Error(`Données non publiables dans le site :\n${refused.join('\n')}`)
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
