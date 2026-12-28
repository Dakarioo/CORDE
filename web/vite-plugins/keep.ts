import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { BUILT, type Release } from './pages.ts'

/** Versions précédentes dont le code reste en ligne. */
const GENERATIONS = 2

/**
 * Ajoute au site construit le code des versions précédentes. Le réseau de diffusion de GitHub Pages sert une page jusqu'à
 * dix minutes après son remplacement, et un onglet peut rester ouvert plus longtemps : sans leurs fichiers, ces pages
 * resteraient vides. `read` lit un fichier du site en ligne. Rend le nombre de fichiers repris et ce qui n'a pas pu l'être.
 * Quand le site passe de la démonstration aux données réelles, ou l'inverse, l'ancien code lirait des données disparues :
 * il n'est pas repris.
 */
export async function keepPrevious(folder: string, read: (path: string) => Promise<Buffer>) {
  const own: Release = JSON.parse(readFileSync(join(folder, 'release.json'), 'utf8'))
  const live: Partial<Release> = JSON.parse((await read('release.json')).toString('utf8'))
  const same = JSON.stringify(own.code[0])
  const previous = live.data === own.data ? (live.code ?? []) : []
  const older = previous.filter((version) => JSON.stringify(version) !== same).slice(0, GENERATIONS)
  const lost: string[] = []
  let kept = 0
  for (const version of older)
    for (const [name, print] of Object.entries(version)) {
      const file = join(folder, name)
      try {
        if (!BUILT.test(name)) throw new Error('nom inattendu')
        if (existsSync(file)) continue
        const bytes = await read(name)
        if (createHash('sha256').update(bytes).digest('hex') !== print) throw new Error('empreinte différente')
        mkdirSync(dirname(file), { recursive: true })
        writeFileSync(file, bytes)
        kept++
      } catch (error) {
        delete version[name]
        lost.push(`${name} : ${error instanceof Error ? error.message : error}`)
      }
    }
  writeFileSync(join(folder, 'release.json'), JSON.stringify({ ...own, code: [own.code[0], ...older] }) + '\n')
  return { kept, versions: older.length, lost }
}
