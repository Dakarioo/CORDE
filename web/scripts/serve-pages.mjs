/**
 * Sert `dist/` comme GitHub Pages : sous-chemin du dépôt, compression gzip, dossier sans barre finale redirigé avec ses
 * paramètres, adresse inconnue rendue par `404.html` avec un statut 404. Usage : node scripts/serve-pages.mjs [port]
 * `CORDE_DIST` sert un autre dossier construit, par exemple la répétition d'une mise en ligne.
 */
import { existsSync, readFileSync, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join, normalize, resolve, sep } from 'node:path'
import { gzipSync } from 'node:zlib'

const root = resolve(import.meta.dirname, '..', process.env.CORDE_DIST ?? 'dist')
const base = process.env.CORDE_BASE ?? '/CORDE/'
const port = Number(process.argv[2] ?? 4180)
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.jpg': 'image/jpeg',
  '.png': 'image/png',
  '.txt': 'text/plain; charset=utf-8',
  '.xml': 'application/xml',
  '.woff2': 'font/woff2',
  '.glb': 'model/gltf-binary',
}
const compressible = new Set(['.html', '.js', '.css', '.json', '.svg'])
const cache = new Map()

createServer((request, response) => {
  const { pathname, search } = new URL(request.url, 'http://localhost')
  if (!pathname.startsWith(base)) return response.writeHead(404).end('Hors du sous-chemin')
  let path = normalize(join(root, decodeURIComponent(pathname.slice(base.length))))
  if (path !== root && !path.startsWith(root + sep)) return response.writeHead(403).end()
  if (existsSync(path) && statSync(path).isDirectory()) {
    if (!pathname.endsWith('/')) return response.writeHead(301, { location: `${pathname}/${search}` }).end()
    path = join(path, 'index.html')
  }
  const found = existsSync(path)
  if (!found) path = join(root, '404.html')
  const extension = extname(path)
  if (!cache.has(path)) {
    const body = readFileSync(path)
    cache.set(path, compressible.has(extension) ? gzipSync(body) : body)
  }
  response.writeHead(found ? 200 : 404, {
    'content-type': types[extension] ?? 'application/octet-stream',
    'cache-control': 'max-age=600',
    ...(compressible.has(extension) && { 'content-encoding': 'gzip' }),
  })
  response.end(cache.get(path))
}).listen(port, '127.0.0.1', () => console.log(`http://127.0.0.1:${port}${base}`))
