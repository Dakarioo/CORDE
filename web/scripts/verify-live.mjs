/**
 * Vérifie le site réellement en ligne : bonne version, mêmes octets que l'artefact contrôlé, adresses directes, page
 * d'erreur, HTTPS, et absence de tout ce qui ne doit pas y être.
 *   node scripts/verify-live.mjs <adresse> <inventaire.json> [commit attendu] [demo|published]
 */
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { setTimeout as pause } from 'node:timers/promises'

const [address, list, commit, data = 'demo'] = process.argv.slice(2)
const site = new URL(address)
const inventory = JSON.parse(readFileSync(list, 'utf8'))
const problems = []
const check = (isRight, message) => isRight || problems.push(message)
// Un paramètre inédit contourne les copies que le réseau de diffusion garde dix minutes.
const fresh = (path) => new URL(`${path}?verif=${Date.now()}`, site)
const get = (url, options) => fetch(url, { signal: AbortSignal.timeout(30_000), ...options })

/** La mise en ligne met quelques secondes à se propager. */
async function waitForRelease(expected) {
  let seen
  for (let attempt = 0; attempt < 30; attempt++) {
    const response = await get(fresh('release.json')).catch(() => undefined)
    if (response?.ok) seen = await response.json().catch(() => undefined)
    if (seen && (!expected || seen.commit === expected)) return seen
    await pause(5000)
  }
  throw new Error(`Version attendue absente après deux minutes et demie. Dernière lue : ${JSON.stringify(seen)}`)
}

const release = await waitForRelease(commit)
check(release.data === data, `le site annonce des données « ${release.data} » au lieu de « ${data} »`)

const types = {
  html: 'text/html', js: 'javascript', css: 'text/css', json: 'application/json', webp: 'image/webp',
  jpg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml', woff2: 'font/woff2',
} // prettier-ignore
// Les fichiers dont le nom commence par un point ne sont pas envoyés par l'action officielle.
const names = Object.keys(inventory).filter((name) => !name.split('/').some((part) => part.startsWith('.')))
let bytes = 0
/** Écarts d'un fichier avec l'artefact contrôlé, à une adresse que le réseau de diffusion n'a pas encore vue. */
async function differences(name) {
  const response = await get(fresh(name.endsWith('index.html') ? name.slice(0, -'index.html'.length) : name))
  const body = Buffer.from(await response.arrayBuffer())
  if (response.status !== 200) return [`${name} : statut ${response.status}`]
  if (createHash('sha256').update(body).digest('hex') !== inventory[name].sha256) return [`${name} : contenu différent`]
  const type = response.headers.get('content-type')
  const expected = types[name.split('.').at(-1)]
  if (expected && !type?.includes(expected)) return [`${name} : type ${type}`]
  bytes += body.length
  return []
}
// Les serveurs de GitHub ne basculent pas tous au même instant : un écart ne compte que s'il dure trois minutes.
let differing = new Map(names.map((name) => [name, []]))
for (let round = 0; differing.size && round < 13; round++) {
  if (round) await pause(15_000)
  const queue = [...differing.keys()]
  differing = new Map()
  await Promise.all(
    Array.from({ length: 12 }, async () => {
      for (let name = queue.pop(); name; name = queue.pop()) {
        const found = await differences(name).catch((error) => [`${name} : ${error.message}`])
        if (found.length) differing.set(name, found)
      }
    }),
  )
}
problems.push(...[...differing.values()].flat())

/**
 * Les pages telles que les visiteurs les reçoivent, sans paramètre. Le réseau de diffusion peut servir l'ancienne jusqu'à
 * dix minutes : on attend qu'il ait fini, pour que les essais suivants portent bien sur la nouvelle version.
 */
const start = Date.now()
const digest = async (path) =>
  createHash('sha256')
    .update(Buffer.from(await (await get(new URL(path, site))).arrayBuffer()))
    .digest('hex')
let stale = names.filter((name) => name.endsWith('index.html'))
for (;;) {
  const checked = await Promise.all(
    stale.map(async (name) => {
      const seen = await digest(name.slice(0, -'index.html'.length)).catch(() => undefined)
      return seen === inventory[name].sha256 ? [] : [name]
    }),
  )
  stale = checked.flat()
  if (!stale.length || Date.now() - start > 11 * 60_000) break
  await pause(15_000)
}
stale.forEach((name) => problems.push(`${name} : ancienne page encore servie après onze minutes`))
const wait = Math.round((Date.now() - start) / 1000)

for (const path of [
  'adresse-inconnue',
  '.env',
  '.git/config',
  '.vite/manifest.json',
  data === 'demo' ? 'data/v1/manifest.json' : 'data/demo/v1/manifest.json',
  'data/local/manifest.json',
  'data/demo/v1/corde.duckdb',
  'package.json',
])
  // prettier-ignore
  check((await get(fresh(path))).status === 404, `${path} : devrait être absent`)

const folder = (names.find((name) => name.startsWith('pilotes/drv_')) ?? 'pilotes/index.html').replace(
  '/index.html',
  '',
)
const shared = await get(new URL(`${folder}?saison=2042`, site), { redirect: 'manual' })
if (shared.status === 301)
  check(shared.headers.get('location')?.endsWith('/?saison=2042'), 'une adresse partagée perd ses paramètres')
else check(shared.status === 200, `adresse partagée : statut ${shared.status}`)

if (site.protocol === 'https:') {
  const plain = await get(new URL(site.href.replace('https:', 'http:')), { redirect: 'manual' })
  check([301, 308].includes(plain.status) && plain.headers.get('location')?.startsWith('https:'), 'HTTP ne renvoie pas vers HTTPS') // prettier-ignore
}

if (problems.length) {
  console.error(`Site en ligne non conforme, ${problems.length} écart(s) :`)
  for (const problem of problems.slice(0, 40)) console.error(process.env.CI ? `::error::${problem}` : `  ${problem}`)
  process.exitCode = 1
} else
  console.log(`En ligne et conforme : ${names.length} fichiers identiques, ${(bytes / 1e6).toFixed(1)} Mo, commit ${release.commit.slice(0, 7)}, pages à jour après ${wait} s`) // prettier-ignore
