import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import type { Plugin } from 'vite'
import { STATIC_ROUTES } from '../src/app/routes.ts'

/**
 * GitHub Pages ne connaît que des fichiers. Chaque page fixe reçoit donc son `index.html`, servi avec un statut 200 et
 * son propre titre ; les adresses à paramètre passent par `404.html`, une copie de l'application.
 */
export function staticPages(): Plugin {
  let folder = ''
  return {
    name: 'corde-static-pages',
    apply: 'build',
    configResolved(config) {
      folder = resolve(config.root, config.build.outDir)
    },
    closeBundle() {
      const shell = readFileSync(join(folder, 'index.html'), 'utf8')
      for (const { path, title, description } of STATIC_ROUTES) {
        const page = shell
          .replace(/<title>.*?<\/title>/, `<title>${title} · CORDE</title>`)
          .replace(/(<meta name="description" content=")[^"]*/, `$1${description}`)
        mkdirSync(join(folder, path), { recursive: true })
        writeFileSync(join(folder, path, 'index.html'), page)
      }
      writeFileSync(join(folder, '404.html'), shell)
      writeFileSync(join(folder, '.nojekyll'), '')
    },
  }
}
