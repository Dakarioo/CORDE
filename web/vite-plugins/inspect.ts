import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { extname, join, relative } from 'node:path'
import { unpublishable } from './data.ts'
import { BUILT, pageList } from './pages.ts'
import { ENGINE, REAL, refused } from './rights.ts'

/**
 * Contrôle du site construit, juste avant sa mise en ligne. Un fichier passe seulement s'il est attendu, si son contenu
 * est celui qui a été accepté, et si rien en lui ne trahit une donnée réelle, un secret ou le poste de travail.
 */
export interface Accepted {
  /** Fichiers fixes du site et leur empreinte SHA-256, tenus dans `public-assets.json`. */
  readonly files: Readonly<Record<string, string>>
}

const DEMO = 'data/demo/v1/'
const MANIFEST = `${DEMO}manifest.json`
/** Ce que le site doit contenir. L'appelant le dit : un site ne choisit pas lui-même la règle qui le juge. */
export type Expected = 'demo' | 'published' | 'rehearsal'
const ROOT = new Set(['404.html', 'robots.txt', 'sitemap.xml', 'release.json', '.nojekyll'])
const TEXT = new Set(['.html', '.js', '.css', '.json', '.svg', '.txt', '.xml'])
/** GitHub Pages accepte 1 Go. Au-delà de ces tailles, c'est surtout qu'un fichier imprévu s'est glissé dans le site. */
const MAX_BYTES: Record<Expected, number> = { demo: 20e6, published: 120e6, rehearsal: 120e6 }

/** Pilotes et écuries des saisons que le moteur sait lire. Aucun de ces noms ne doit apparaître dans la démonstration. */
const REAL_NAMES = [
  'Albon', 'Alonso', 'Antonelli', 'Bearman', 'Bortoleto', 'Bottas', 'Colapinto', 'Doohan', 'Gasly', 'Hadjar', 'Hamilton',
  'Hirakawa', 'Hülkenberg', 'Hulkenberg', 'Lawson', 'Leclerc', 'Lindblad', 'Magnussen', 'Norris', 'Ocon', 'Pérez',
  'Perez', 'Piastri', 'Ricciardo', 'Russell', 'Sainz', 'Sargeant', 'Stroll', 'Tsunoda', 'Verstappen', 'Zhou',
  'Alfa Romeo', 'AlphaTauri', 'Alpine F1', 'Aston Martin', 'Audi', 'Cadillac', 'Ferrari', 'Haas', 'McLaren', 'Mercedes',
  'Red Bull', 'Sauber', 'Williams',
  // Saisons 2010 à 2022. « Button », « Pic » ou « Palmer » se confondraient avec des mots courants ou des identifiants.
  'Barrichello', 'Buemi', 'Chandhok', 'Ericsson', 'Fittipaldi', 'Giovinazzi', 'Glock', 'Grosjean', 'Haryanto', 'Heidfeld',
  'Karthikeyan', 'Kobayashi', 'Kovalainen', 'Kubica', 'Kvyat', 'Latifi', 'Liuzzi', 'Maldonado', 'Massa', 'Mazepin',
  'Nasr', 'Räikkönen', 'Raikkonen', 'Rosberg', 'Schumacher', 'Sirotkin', 'Sutil', 'Trulli', 'Vandoorne', 'Vergne', 'Vettel',
  'Webber', 'Wehrlein', 'Caterham', 'Force India', 'Marussia', 'Racing Point', 'Toro Rosso',
] // prettier-ignore

const FORBIDDEN: readonly [reason: string, pattern: RegExp][] = [
  ['chemin d’un poste de travail', /[A-Za-z]:(?:\\{1,2}|\/)Users(?:\\{1,2}|\/)|\/(?:home|Users)\/[\w.-]+\//],
  ['jeton GitHub', /\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{20,}/],
  ['clé d’accès', /\bAKIA[0-9A-Z]{16}\b|\bAIza[\w-]{35}|\bsk-[\w-]{20,}|\bxox[abprs]-[\w-]{10,}/],
  ['clé privée', /-----BEGIN [A-Z ]*PRIVATE KEY-----/],
  ['jeton de session', /\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}/],
  ['carte de source', /[#@]\s*sourceMappingURL=/],
  ['adresse d’un service de données', /api\.jolpi\.ca|api\.openf1\.org|ergast\.com|media\.formula1\.com/i],
  ['adresse de courriel', /[\w.+-]+@[\w-]+\.(?:com|fr|net|org|io|ai|dev)\b/i],
]
/** Interdits partout dans la démonstration, et hors des données et des pages dans un site de données réelles. */
const REAL_TRACES: readonly [reason: string, pattern: RegExp][] = [
  ['fournisseur réel', /"provider"\s*:\s*"(?!demo")[^"]*"/],
  ['nom réel', new RegExp(`(?<![\\p{L}\\d])(?:${REAL_NAMES.join('|')})(?![\\p{L}\\d])`, 'u')],
]

const sha256 = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex')

/** Blocs qui portent des métadonnées : logiciel, auteur, position, chemin du fichier d'origine. */
function metadata(name: string, bytes: Buffer): string[] {
  const found: string[] = []
  if (name.endsWith('.webp'))
    for (let at = 12; at + 8 <= bytes.length; at += 8 + bytes.readUInt32LE(at + 4) + (bytes.readUInt32LE(at + 4) % 2)) {
      const type = bytes.toString('latin1', at, at + 4)
      if (type === 'EXIF' || type === 'XMP ') found.push(type.trim())
    }
  if (name.endsWith('.png'))
    for (let at = 8; at + 12 <= bytes.length; at += 12 + bytes.readUInt32BE(at)) {
      const type = bytes.toString('latin1', at + 4, at + 8)
      if (['tEXt', 'zTXt', 'iTXt', 'eXIf'].includes(type)) found.push(type)
    }
  if (name.endsWith('.jpg'))
    for (let at = 2; at + 4 <= bytes.length && bytes[at] === 0xff && bytes[at + 1] !== 0xda;) {
      // APP1 (Exif, XMP), APP13 (Photoshop) et commentaire. APP0 et les tables de décodage ne disent rien de l'auteur.
      if ([0xe1, 0xed, 0xfe].includes(bytes[at + 1])) found.push(`segment ${bytes[at + 1].toString(16)}`)
      at += 2 + bytes.readUInt16BE(at + 2)
    }
  return found
}

/** Une donnée de démonstration est marquée comme telle, et datée d'une époque qui n'existe pas encore. */
function demoData(
  file: { kind?: string; licence?: string; provenance?: { licence?: string } },
  text: string,
): string[] {
  const found: string[] = []
  if (!file.kind) found.push('donnée sans type')
  const dated = text.replace(/"date_of_birth"\s*:\s*"[^"]*"/g, '') // un pilote de 2041 est né vers 2013
  const real = dated.match(/"(?:19\d\d|20[0-3]\d)-[01]\d-[0-3]\d|"season"\s*:\s*(?:19\d\d|20[0-3]\d)\b/)
  if (real) found.push(`date d’une saison réelle : ${real[0].slice(0, 22)}`)
  const licence = file.licence ?? file.provenance?.licence
  if (licence !== undefined && licence !== 'CC0 1.0') found.push(`licence inattendue : ${licence}`)
  return found
}

export function listFiles(folder: string): string[] {
  return readdirSync(folder, { recursive: true, encoding: 'utf8' })
    .filter((name) => statSync(join(folder, name)).isFile())
    .map((name) => name.replaceAll('\\', '/'))
    .sort()
}

/** Empreinte et taille de chaque fichier : la vérification du site en ligne compare octet par octet. */
export const inventory = (folder: string) =>
  Object.fromEntries(
    listFiles(folder).map((name) => {
      const bytes = readFileSync(join(folder, name))
      return [name, { sha256: sha256(bytes), bytes: bytes.length }]
    }),
  )

/**
 * Raisons de refuser le site. Une liste vide autorise la mise en ligne ; un contrôle qui échoue la refuse aussi. Sans
 * précision, seule la démonstration est acceptée. `engine` : dossier du registre des droits.
 */
export function inspect(folder: string, accepted: Accepted, expected: Expected = 'demo', engine = ENGINE): string[] {
  try {
    return examine(folder, accepted, expected, engine)
  } catch (error) {
    return [`contrôle impossible : ${error instanceof Error ? error.message : error}`]
  }
}

function examine(folder: string, accepted: Accepted, kind: Expected, engine: string): string[] {
  const isDemo = kind === 'demo'
  const root = isDemo ? DEMO : REAL
  if (!existsSync(join(folder, 'index.html')) || !existsSync(join(folder, root, 'manifest.json')))
    return ['site incomplet : page d’accueil ou manifeste des données absent']
  // Un site ne porte qu'un seul jeu de données : le mélange est refusé d'emblée, quels que soient les droits.
  if (existsSync(join(folder, isDemo ? REAL : DEMO)))
    return ['site mélangé : données réelles et données de démonstration']
  const problems: string[] = []
  const names = listFiles(folder)
  const refuse = (name: string, reason: string) => problems.push(`${name} : ${reason}`)

  const manifest = JSON.parse(readFileSync(join(folder, root, 'manifest.json'), 'utf8'))
  const data = new Map<string, string>(manifest.files.map((file: { path: string; sha256: string }) => [root + file.path, file.sha256])) // prettier-ignore
  const pages = new Set(pageList(folder).map(({ path }) => (path ? `${path}/index.html` : 'index.html')))
  // Le manifeste réel change à chaque publication : ses fichiers sont tenus par leur empreinte, lui par les droits.
  const fixed = Object.entries(accepted.files).filter(([name]) => isDemo || !name.startsWith('data/'))
  const expected = new Map([...fixed, ...data])

  let total = 0
  let bundles = ''
  for (const name of names) {
    const bytes = readFileSync(join(folder, name))
    total += bytes.length
    const print = expected.get(name)
    if (print === undefined) {
      const isManifest = !isDemo && name === `${REAL}manifest.json`
      if (!pages.has(name) && !ROOT.has(name) && !BUILT.test(name) && !isManifest) refuse(name, 'fichier non prévu')
    } else if (print !== sha256(bytes)) refuse(name, 'contenu différent de celui qui a été accepté')

    // Les binaires sont lus octet par octet : un chemin ou un nom peut se cacher dans un modèle ou une image.
    const text = bytes.toString(TEXT.has(extname(name)) ? 'utf8' : 'latin1')
    const mayName = !isDemo && (name.startsWith(REAL) || name.endsWith('.html'))
    for (const [reason, pattern] of mayName ? FORBIDDEN : [...FORBIDDEN, ...REAL_TRACES]) {
      const match = text.match(pattern)
      // Dans un binaire, une suite de lettres au hasard finit par ressembler à un nom court ou à un courriel.
      if (match && (TEXT.has(extname(name)) || match[0].length > 9)) refuse(name, reason)
    }
    metadata(name, bytes).forEach((type) => refuse(name, `métadonnées dans l’image (${type})`))
    if (isDemo && name.startsWith('data/') && name.endsWith('.json'))
      demoData(JSON.parse(text), text).forEach((reason) => refuse(name, reason))
    if (name.endsWith('.js')) bundles += text
  }
  for (const name of [...expected.keys(), ...pages, ...ROOT])
    if (!names.includes(name)) refuse(name, 'fichier manquant')
  if (isDemo)
    for (const path of unpublishable(folder))
      refuse(relative(folder, path).replaceAll('\\', '/'), 'source non publiable')
  else problems.push(...refused(folder, engine))

  if (!bundles.includes(root))
    problems.push(`code : le site ne lit pas les données ${isDemo ? 'de démonstration' : 'autorisées'}`)
  if (isDemo && /data\/(?:local|v1)\//.test(bundles)) problems.push('code : le site cherche des données réelles')
  if (!isDemo && /data\/(?:local|demo)\//.test(bundles)) problems.push('code : le site cherche d’autres données')
  const { data: declared } = JSON.parse(readFileSync(join(folder, 'release.json'), 'utf8'))
  if (declared !== kind)
    problems.push(
      `release.json : le site ne se déclare pas comme ${isDemo ? 'une démonstration' : `« ${kind} », mais « ${declared} »`}`,
    )
  const limit = MAX_BYTES[kind]
  if (total > limit) problems.push(`poids total de ${Math.round(total / 1e6)} Mo, au-delà de ${limit / 1e6} Mo`)
  return problems
}

/** Ressources fixes acceptées : tout `public/`, sauf les données que le manifeste décrit déjà. */
export function acceptable(folder: string): Accepted {
  const names = listFiles(folder).filter((name) => !name.startsWith(DEMO) || name === MANIFEST)
  return { files: Object.fromEntries(names.map((name) => [name, sha256(readFileSync(join(folder, name)))])) }
}
