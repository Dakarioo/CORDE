/**
 * Garde en ligne le code des deux versions précédentes, après un build et avant son contrôle.
 *   node scripts/keep-previous.mjs <adresse du site>
 * Un site injoignable n'empêche pas de publier : il peut s'agir de la première mise en ligne, ou d'une panne à réparer.
 */
import { resolve } from 'node:path'
import { keepPrevious } from '../vite-plugins/keep.ts'

const site = new URL(process.argv[2])
const read = async (path) => {
  const response = await fetch(new URL(`${path}?verif=${Date.now()}`, site), { signal: AbortSignal.timeout(30_000) })
  if (!response.ok) throw new Error(`statut ${response.status}`)
  return Buffer.from(await response.arrayBuffer())
}
const warn = (text) => console.log(process.env.CI ? `::warning::${text}` : text)

try {
  const { kept, versions, lost } = await keepPrevious(resolve(import.meta.dirname, '../dist'), read)
  console.log(`Versions précédentes gardées : ${versions}, soit ${kept} fichiers en plus`)
  lost.forEach((reason) => warn(`Fichier précédent non repris, ${reason}`))
} catch (error) {
  warn(`Aucune version précédente reprise : ${error.message}`)
}
