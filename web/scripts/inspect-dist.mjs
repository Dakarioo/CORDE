/**
 * Dernier contrôle avant une mise en ligne. Échoue si `dist/` contient autre chose que la démonstration attendue.
 *   node scripts/inspect-dist.mjs [dossier] [--inventory fichier.json]
 *   node scripts/inspect-dist.mjs --accept   accepte le contenu actuel de public/ : à relire dans le diff avant de valider
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { acceptable, inspect, inventory } from '../vite-plugins/inspect.ts'

const web = resolve(import.meta.dirname, '..')
const list = resolve(web, 'public-assets.json')
const args = process.argv.slice(2)

if (args.includes('--accept')) {
  const accepted = acceptable(resolve(web, 'public'))
  writeFileSync(list, JSON.stringify(accepted, null, 2) + '\n')
  console.log(`${Object.keys(accepted.files).length} ressources acceptées dans public-assets.json`)
} else {
  const at = args.indexOf('--inventory')
  const target = at < 0 ? undefined : args.splice(at, 2)[1]
  const folder = resolve(args[0] ?? resolve(web, 'dist'))
  const problems = inspect(folder, JSON.parse(readFileSync(list, 'utf8')))
  const files = inventory(folder)
  const bytes = Object.values(files).reduce((sum, file) => sum + file.bytes, 0)
  if (problems.length) {
    console.error(`Mise en ligne refusée, ${problems.length} raison(s) :`)
    for (const problem of problems.slice(0, 50)) console.error(process.env.CI ? `::error::${problem}` : `  ${problem}`)
    process.exitCode = 1
  } else {
    if (target) writeFileSync(target, JSON.stringify(files, null, 2) + '\n')
    console.log(
      `Site conforme : ${Object.keys(files).length} fichiers, ${(bytes / 1e6).toFixed(1)} Mo, données fictives`,
    )
  }
}
