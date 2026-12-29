import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, resolve } from 'node:path'

/**
 * Droits de mise en ligne, relus par le site sans passer par le moteur. Le moteur trie les exports ; le site vérifie ce
 * tri à partir du même registre, `data-engine/config/sources.toml`. Une erreur d'un côté ne suffit donc pas à publier.
 */
export const ENGINE = resolve(import.meta.dirname, '../../data-engine')
/** Répétition de la bascule, préparée par `rehearse_public.py` avec des accords fictifs. Elle ne quitte pas ce poste. */
export const REHEARSAL = join(ENGINE, 'data', 'rehearsal')
/** Exports réels autorisés, dans le site construit. */
export const REAL = 'data/v1/'
const OWN_WORK = 'definitions'
const PROOF = ['basis', 'reference', 'obtained_on', 'verified_by', 'conditions']
const LICENCE_PROOF = ['justification', 'restrictions', 'text_version']
/** Fournisseurs du calendrier, des identités et des résultats. Sans l'accord de l'un d'eux, aucun site réel n'a de sens. */
const FOUNDATIONS = ['f1db', 'jolpica']

/** Catégories ouvertes par fournisseur. Un fournisseur sans accord complet n'y figure pas. */
export type Rights = Readonly<Record<string, readonly string[]>>

/** Lecture volontairement stricte : une écriture inattendue ne donne aucun droit. */
export function readRights(engine = ENGINE): Rights {
  const tables: Record<string, Record<string, string>> = {}
  let table: Record<string, string> = {}
  for (const line of readFileSync(join(engine, 'config', 'sources.toml'), 'utf8').split(/\r?\n/)) {
    const header = line.match(/^\[([\w.]+)\]\s*$/)
    const pair = line.match(/^(\w+)\s*=\s*(.+?)\s*$/)
    if (header) table = tables[header[1]] ??= {}
    else if (pair) table[pair[1]] = pair[2]
  }
  const rights: Record<string, string[]> = {}
  for (const [name, { public_redistribution: flag }] of Object.entries(tables)) {
    const proof = tables[`${name}.authorization`]
    const written = (key: string) => (proof?.[key] ?? '').replaceAll('"', '').trim()
    // Une licence se lit sans que personne ait répondu : sa lecture doit être motivée, bornée, et liée au texte exact.
    const isLicence = written('basis') === 'licence'
    const isDocumented =
      [...PROOF, ...(isLicence ? LICENCE_PROOF : [])].every((key) => written(key).length > 2) &&
      (!isLicence || /^[0-9a-f]{40}$/.test(written('text_version')))
    const categories = proof?.categories?.match(/^\[(.*)\]$/)?.[1].match(/"(\w+)"/g) ?? []
    if (flag === 'true' && isDocumented && categories.length)
      rights[name] = categories.map((category) => category.slice(1, -1))
  }
  return rights
}

export function rightsEstablished(engine = ENGINE): boolean {
  const rights = readRights(engine)
  return FOUNDATIONS.some((name) => rights[name]?.includes('results'))
}

export type Categories = Readonly<Record<string, { label: string; kinds: readonly string[] }>>
export const readCategories = (engine = ENGINE): Categories =>
  JSON.parse(readFileSync(join(engine, 'config', 'export_categories.json'), 'utf8'))

/** Dossier `v1` du dernier ensemble trié par `corde public`, ou rien s'il n'y en a pas. */
export function authorizedSet(engine = ENGINE): string | undefined {
  const root = join(engine, 'publication', 'public')
  if (!existsSync(join(root, 'current.json'))) return undefined
  const { publication_id: id } = JSON.parse(readFileSync(join(root, 'current.json'), 'utf8'))
  const folder = join(root, 'releases', id, 'v1')
  return existsSync(join(folder, 'manifest.json')) ? folder : undefined
}

/** Types de fichiers que l'ensemble ne contient pas : le site les annonce comme non autorisés, pas comme absents. */
export function withheldKinds(folder: string, engine = ENGINE): string[] {
  const { files } = JSON.parse(readFileSync(join(folder, 'manifest.json'), 'utf8'))
  const present = new Set(files.map((file: { kind: string }) => file.kind))
  return Object.values(readCategories(engine))
    .flatMap(({ kinds }) => kinds)
    .filter((kind) => !present.has(kind))
}

interface Exported {
  kind?: string
  licence?: string
  attribution?: string[]
  provenance?: { licence?: string; attribution?: string[]; sources?: { provider: string }[] }
}

/** Fichiers de données d'un site qu'aucun accord ne couvre, avec la raison. Tout fichier inattendu en fait partie. */
export function refused(folder: string, engine = ENGINE): string[] {
  const rights = readRights(engine)
  const categories = Object.entries(readCategories(engine))
  const found: string[] = []
  const judge = (path: string): string | undefined => {
    if (!path.endsWith('.json')) return 'format inattendu'
    const file: Exported = JSON.parse(readFileSync(path, 'utf8'))
    const { licence, attribution } = file.kind === 'manifest' ? file : (file.provenance ?? {})
    if (!licence || !attribution?.length) return 'licence ou attribution absente'
    if (file.kind === 'manifest') return undefined
    const category = categories.find(([, { kinds }]) => kinds.includes(file.kind ?? ''))?.[0]
    const providers = [...new Set((file.provenance?.sources ?? []).map(({ provider }) => provider))]
    if (!category || !providers.length) return `type ou source inconnus (${file.kind})`
    const missing = category === OWN_WORK ? [] : providers.filter((name) => !rights[name]?.includes(category))
    return missing.length ? `${category} non autorisé par ${missing.join(', ')}` : undefined
  }
  const visit = (path: string, name: string) => {
    if (statSync(path).isDirectory())
      return readdirSync(path).forEach((entry) => visit(join(path, entry), `${name}/${entry}`))
    const reason = judge(path)
    if (reason) found.push(`${name} : ${reason}`)
  }
  if (existsSync(join(folder, 'data'))) visit(join(folder, 'data'), 'data')
  return found
}
