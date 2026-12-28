import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Contracts } from '../../src/types/contracts'

const ROOT = join(import.meta.dirname, '../..')
export const text = (path: string) => readFileSync(join(ROOT, path), 'utf8')
export const json = <T>(path: string) => JSON.parse(text(path)) as T
/** Un export de démonstration, typé par son contrat. */
export const demo = <K extends keyof Contracts>(_kind: K, path: string) =>
  json<Contracts[K]>(`public/data/demo/v1/${path}`)
