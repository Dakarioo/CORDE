import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import type { Plugin } from 'vite'
import { DEMO_ONLY, HOME, STATIC_ROUTES } from '../src/app/routes.ts'
import { SITE } from '../src/app/site.ts'
import { REAL } from './rights.ts'

export interface Page {
  /** Adresse relative au site, vide pour l'accueil. */
  readonly path: string
  readonly title: string
  readonly description: string
  readonly isIndexed: boolean
}

const DEMO = 'data/demo/v1'
const FICTION = 'Championnat fictif de démonstration.'
const isDemonstration = (folder: string) => existsSync(join(folder, DEMO))

/**
 * Toutes les adresses du site : les pages fixes, puis une par pilote, écurie et Grand Prix des données présentes.
 * GitHub Pages ne connaît que des fichiers : une adresse absente de cette liste répond par un statut 404.
 */
export function pageList(folder: string): Page[] {
  const isDemo = isDemonstration(folder)
  const root = join(folder, isDemo ? DEMO : REAL)
  // Un index non autorisé n'est pas dans le site : ses pages non plus. Dans la démonstration, tout doit y être.
  const read = (path: string) =>
    isDemo || existsSync(join(root, path)) ? JSON.parse(readFileSync(join(root, path), 'utf8')) : {}
  const kinds = new Set(read('manifest.json').files?.map(({ kind }: { kind: string }) => kind))
  const isHistory = !isDemo && !kinds.has('event')
  // Des résultats inventés n'ont rien à faire dans un moteur de recherche : seules les pages de présentation y entrent.
  // Une page réelle sans donnée publiée n'y a pas sa place non plus.
  const pages: Page[] = [HOME, ...STATIC_ROUTES].map(({ path, title, description, history, needs, isAbout }) => ({
    path,
    title: path ? `${title} · CORDE` : title,
    description: isDemo
      ? isAbout
        ? description
        : `${description} ${FICTION}`
      : ((isHistory && history) || description).replace(DEMO_ONLY, ''),
    isIndexed: isDemo ? !!isAbout : !needs || kinds.has(needs),
  }))
  const add = (path: string, name: string, description: string) =>
    pages.push({
      path,
      title: `${name} · CORDE`,
      description: isDemo ? `${description} ${FICTION}` : description,
      isIndexed: !isDemo,
    })
  for (const { driver_id: id, given_name: given, family_name: family } of read('drivers/index.json').drivers ?? [])
    add(
      `pilotes/${id}`,
      `${given} ${family}`,
      `${given} ${family} : résultats, régularité et duels, saison par saison.`,
    )
  for (const { constructor_id: id, name } of read('constructors/index.json').constructors ?? [])
    add(`ecuries/${id}`, name, `${name} : points, qualifications, abandons et duels internes.`)
  for (const { season } of read('seasons/index.json').seasons ?? [])
    for (const { event_id: id, name } of read(`seasons/${season}/season.json`).events ?? [])
      add(
        `grands-prix/${season}/${id}`,
        `${name} ${season}`,
        `${name} ${season} : ${isHistory ? 'classement, qualifications et passages aux stands' : 'résultats, rythme, relais et secteurs'}.`,
      )
  return pages
}

const escape = (text: string) => text.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;')

/** Rien ne se charge ni ne s'envoie hors du site. Le décodeur du modèle est en WebAssembly ; React pose des styles. */
const POLICY = [
  "default-src 'self'",
  "script-src 'self' 'wasm-unsafe-eval'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "connect-src 'self' blob:",
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'none'",
].join('; ')

/** En-tête propre à une page : titre, résumé, adresse de référence, carte de partage et consigne aux moteurs. */
export function head({ path, title, description, isIndexed }: Page, isDemo = true): string {
  const url = SITE.url + (path && `${path}/`)
  const meta = (name: string, content: string, key = 'name') => `<meta ${key}="${name}" content="${escape(content)}" />`
  const og = (name: string, content: string) => meta(`og:${name}`, content, 'property')
  return [
    `<meta http-equiv="Content-Security-Policy" content="${POLICY}" />`,
    `<title>${escape(title)}</title>`,
    meta('description', description),
    meta('author', SITE.author),
    meta('robots', isIndexed ? 'index, follow' : 'noindex, follow'),
    `<link rel="canonical" href="${url}" />`,
    og('type', 'website'),
    og('site_name', 'CORDE'),
    og('locale', 'fr_FR'),
    og('title', title),
    og('description', description),
    og('url', url),
    // L'image de partage porte la mention « championnat fictif » : elle n'accompagne que la démonstration.
    ...(isDemo
      ? [
          og('image', `${SITE.url}assets/share.jpg`),
          og('image:width', '1200'),
          og('image:height', '630'),
          og('image:alt', 'La monoplace C–01 de CORDE, décomposée en pièces. Démonstration, données fictives.'),
          meta('twitter:card', 'summary_large_image'),
        ]
      : [meta('twitter:card', 'summary')]),
    ...(path
      ? []
      : [
          `<script type="application/ld+json">${JSON.stringify({
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            name: 'CORDE',
            url: SITE.url,
            description,
            inLanguage: 'fr',
            author: { '@type': 'Person', name: SITE.author },
          })}</script>`,
        ]),
  ].join('\n    ')
}

/** Écrit chaque adresse, la page d'erreur, le plan du site et la consigne aux robots. */
export function writePages(folder: string): void {
  const shell = readFileSync(join(folder, 'index.html'), 'utf8')
    .replace(/\s*<title>[\s\S]*?<\/title>/, '')
    .replace(/\s*<meta\s+name="description"[\s\S]*?\/>/, '')
  const render = (page: Page) =>
    shell.replace(/(<meta charset="UTF-8" \/>)/, (charset) => `${charset}\n    ${head(page, isDemonstration(folder))}`)
  const pages = pageList(folder)
  for (const page of pages) {
    mkdirSync(join(folder, page.path), { recursive: true })
    writeFileSync(join(folder, page.path, 'index.html'), render(page))
  }
  const lost = { ...pages[0], title: 'Page introuvable · CORDE', isIndexed: false }
  writeFileSync(join(folder, '404.html'), render(lost).replace(/\s*<link rel="canonical"[^>]*>/, ''))
  const urls = pages.filter((page) => page.isIndexed).map(({ path }) => `  <url><loc>${SITE.url}${path && `${path}/`}</loc></url>`) // prettier-ignore
  writeFileSync(
    join(folder, 'sitemap.xml'),
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`,
  )
  // Rien n'est interdit de lecture : un robot doit pouvoir lire la consigne « noindex » des pages de résultats.
  writeFileSync(join(folder, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE.url}sitemap.xml\n`)
  writeFileSync(join(folder, '.nojekyll'), '')
}

/** Le manifeste de Vite sert à mesurer le site, pas à le lire : il quitte le dossier publié. */
function keepManifest(folder: string, cache: string): void {
  mkdirSync(cache, { recursive: true })
  renameSync(join(folder, '.vite/manifest.json'), join(cache, 'build-manifest.json'))
  rmdirSync(join(folder, '.vite'))
}

/** Fichier de code produit par le build : son nom porte une empreinte et change avec son contenu. */
export const BUILT = /^assets\/[\w.-]+-[\w-]{8}\.(js|css)$/

/** `release.json`. Relu après chaque mise en ligne, puis par la suivante, qui garde quelque temps l'ancien code. */
export interface Release {
  readonly commit: string
  readonly data: string
  /** Fichiers de code et leur empreinte SHA-256, un groupe par version, la plus récente d'abord. */
  readonly code: Record<string, string>[]
}

const codeOf = (folder: string) =>
  Object.fromEntries(
    readdirSync(join(folder, 'assets'))
      .map((name) => `assets/${name}`)
      .filter((name) => BUILT.test(name))
      .sort()
      .map((name) => [
        name,
        createHash('sha256')
          .update(readFileSync(join(folder, name)))
          .digest('hex'),
      ]),
  )

function commit(): string {
  if (process.env.CORDE_COMMIT) return process.env.CORDE_COMMIT
  try {
    return execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()
  } catch {
    return 'inconnu'
  }
}

export function staticPages(mode: string): Plugin {
  let folder = ''
  let cache = ''
  return {
    name: 'corde-static-pages',
    apply: 'build',
    configResolved(config) {
      folder = resolve(config.root, config.build.outDir)
      cache = resolve(config.root, mode === 'rehearsal' ? '.cache/rehearsal-build' : '.cache')
    },
    closeBundle() {
      keepManifest(folder, cache)
      writePages(folder)
      const release: Release = { commit: commit(), data: mode, code: [codeOf(folder)] }
      writeFileSync(join(folder, 'release.json'), JSON.stringify(release) + '\n')
    },
  }
}
