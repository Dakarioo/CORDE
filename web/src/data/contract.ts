import type { Contracts } from '../types/contracts'
import { reloadOnce } from '../utils/lostCode'

/** Version des contrats que cette application sait lire. Les types de `types/contracts.ts` en sont tirés. */
export const SUPPORTED = '1.2.0'

export type Failure = 'network' | 'missing' | 'withheld' | 'invalid' | 'incompatible'
const MESSAGES: Record<Failure, string> = {
  network: 'Le fichier n’a pas pu être chargé.',
  missing: 'Cette donnée n’existe pas dans la publication.',
  withheld: 'Cette donnée existe dans le moteur, mais son fournisseur n’a pas autorisé sa mise en ligne.',
  invalid: 'Le fichier ne respecte pas son contrat : il n’est pas affiché.',
  incompatible: 'Ce fichier suit une version de contrat que l’application ne connaît pas.',
}
export class DataError extends Error {
  constructor(
    readonly failure: Failure,
    readonly path: string,
    readonly detail = '',
  ) {
    super(MESSAGES[failure])
    this.name = 'DataError'
  }
}

/** `exact` : validation complète. `newer` : champs ajoutés possibles, lecture tolérante. `incompatible` : refus. */
export function compatibility(version: string, supported = SUPPORTED): 'exact' | 'newer' | 'incompatible' {
  const [major, minor] = version.split('.').map(Number)
  const [knownMajor, knownMinor] = supported.split('.').map(Number)
  if (major !== knownMajor || !Number.isFinite(minor)) return 'incompatible'
  return minor > knownMinor ? 'newer' : 'exact'
}

const schemas = import.meta.glob<object>('../../../data-engine/contracts/v1/*.schema.json', { import: 'default' })
const validators = new Map<string, Promise<(value: unknown) => string | undefined>>()

/** Un contrôleur par contrat, chargé à la première utilisation. */
function validator(kind: string) {
  let found = validators.get(kind)
  if (!found) {
    found = (async () => {
      const read = schemas[`../../../data-engine/contracts/v1/${kind}.schema.json`]
      const [{ Validator }, schema] = await Promise.all([import('@cfworker/json-schema'), read()])
      const checker = new Validator(schema as never, '2020-12')
      return (value: unknown) => {
        const { valid, errors } = checker.validate(value)
        return valid ? undefined : errors.map((e) => `${e.instanceLocation} ${e.error}`).at(-1)
      }
    })()
    validators.set(kind, found)
  }
  return found
}

/** Demande le schéma d'un contrat pendant que son fichier arrive. */
export const prepare = (kind: string) => void validator(kind).catch(() => undefined)

/** Vérifie un fichier contre le schéma publié par le moteur, puis le rend typé. */
export async function verify<K extends keyof Contracts>(kind: K, value: unknown, path: string): Promise<Contracts[K]> {
  const file = value as { kind?: string; schema_version?: string } | null
  if (!file || typeof file !== 'object' || file.kind !== kind)
    throw new DataError('invalid', path, `Contrat attendu : ${kind}`)
  const level = compatibility(file.schema_version ?? '')
  if (level === 'incompatible') throw new DataError('incompatible', path, `Version ${file.schema_version}`)
  if (level === 'exact') {
    const check = await validator(kind).catch((error) => {
      validators.delete(kind)
      reloadOnce()
      throw new DataError('network', path, String(error))
    })
    const problem = check(value)
    if (problem) throw new DataError('invalid', path, problem)
  }
  return value as Contracts[K]
}
