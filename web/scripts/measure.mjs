/**
 * Mesure le site construit et le compare à ses budgets.
 *   node scripts/measure.mjs --sizes   poids seulement, sans navigateur (intégration continue)
 *   node scripts/measure.mjs           poids, chargement, fluidité et mémoire dans Chrome, puis reports/performance.json
 * Les temps dépendent de la machine : le rapport note le processeur et la carte graphique utilisés.
 */
import { spawn } from 'node:child_process'
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import os from 'node:os'
import { join, relative, resolve } from 'node:path'
import { gzipSync } from 'node:zlib'

const ROOT = resolve(import.meta.dirname, '..')
const DIST = join(ROOT, 'dist')
const PORT = 4181
const SITE = `http://127.0.0.1:${PORT}/CORDE/`
const kb = (bytes) => Math.round(bytes / 102.4) / 10
const median = (values) => values.toSorted((a, b) => a - b)[Math.floor(values.length / 2)]
const quantile = (values, q) =>
  values.toSorted((a, b) => a - b)[Math.min(values.length - 1, Math.floor(values.length * q))]
const files = (folder) =>
  readdirSync(folder, { recursive: true }).map((name) => join(folder, name)).filter((path) => statSync(path).isFile()) // prettier-ignore

/** Poids en Ko, gzip compris pour le texte. Un dépassement fait échouer l'intégration. */
const BUDGETS = {
  'JavaScript du premier écran': 145,
  'JavaScript de la 3D et de l’animation, chargé après': 270,
  'Plus gros morceau d’une page de données': 20,
  'Feuilles de style': 20,
  'Modèle 3D': 600,
  'Plus gros fichier de données': 60,
  'Images de repli, les onze': 750,
}

function sizes() {
  const weigh = (path) =>
    /\.(js|css|json|html|svg)$/.test(path) ? gzipSync(readFileSync(path)).length : statSync(path).size
  const all = files(DIST).map((path) => ({ path: relative(DIST, path).replaceAll('\\', '/'), bytes: weigh(path) }))
  const sum = (list) => list.reduce((total, file) => total + file.bytes, 0)
  const scripts = all.filter(({ path }) => path.endsWith('.js'))
  // Premier écran : ce que la page d'accueil importe sans attendre, d'après le manifeste écrit par Vite.
  const manifest = JSON.parse(readFileSync(join(ROOT, '.cache/build-manifest.json'), 'utf8'))
  const reach = (key, seen = new Set()) => {
    if (seen.has(key)) return seen
    seen.add(key)
    manifest[key].imports?.forEach((next) => reach(next, seen))
    return seen
  }
  const first = new Set([...reach('index.html'), ...reach('src/pages/Home.tsx')].map((key) => manifest[key].file))
  const stage = new Set(
    [...reach('src/experiences/motorsport-3d/Stage.tsx'), ...reach('src/experiences/motorsport-3d/scrollLink.ts')].map(
      (key) => manifest[key].file,
    ),
  )
  const rest = scripts.filter(({ path }) => !first.has(path) && !stage.has(path))
  const data = all.filter(({ path }) => path.startsWith('data/') && path.endsWith('.json'))
  const measured = {
    'JavaScript du premier écran': sum(scripts.filter(({ path }) => first.has(path))),
    'JavaScript de la 3D et de l’animation, chargé après': sum(
      scripts.filter(({ path }) => stage.has(path) && !first.has(path)),
    ),
    'Plus gros morceau d’une page de données': Math.max(...rest.map(({ bytes }) => bytes)),
    'Feuilles de style': sum(all.filter(({ path }) => path.endsWith('.css'))),
    'Modèle 3D': sum(all.filter(({ path }) => path.endsWith('.glb'))),
    'Plus gros fichier de données': Math.max(...data.map(({ bytes }) => bytes)),
    'Images de repli, les onze': sum(all.filter(({ path }) => path.includes('posters/'))),
  }
  const rows = Object.entries(BUDGETS).map(([name, budget]) => ({
    name,
    kb: kb(measured[name]),
    budget,
    ok: kb(measured[name]) <= budget,
  }))
  return {
    budgets: rows,
    data: { files: data.length, total_kb: kb(sum(data)), median_kb: kb(median(data.map(({ bytes }) => bytes))) },
    site_kb: kb(sum(all)),
  }
}

/** Chargement d'une page, cache vide, avec un processeur et un réseau ralentis. */
async function load(browser, path, { cpu, mbps, latency, viewport }) {
  const context = await browser.newContext({ viewport })
  const page = await context.newPage()
  const session = await context.newCDPSession(page)
  await session.send('Network.enable')
  await session.send('Network.emulateNetworkConditions', {
    offline: false,
    latency,
    downloadThroughput: (mbps * 1e6) / 8,
    uploadThroughput: (mbps * 1e6) / 8,
  })
  await session.send('Emulation.setCPUThrottlingRate', { rate: cpu })
  let bytes = 0
  session.on('Network.loadingFinished', (event) => (bytes += event.encodedDataLength))
  await page.addInitScript(() => {
    window.seen = { lcp: 0, cls: 0, blocking: 0, scene: 0 }
    // Instant où la voiture remplace l'attente : modèle lu, matières compilées, première image dessinée.
    new MutationObserver(() => {
      if (!window.seen.scene && document.querySelector('.story[data-status="live"]'))
        window.seen.scene = performance.now()
    }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['data-status'] })
    const watch = (type, read) =>
      new PerformanceObserver((list) => list.getEntries().forEach(read)).observe({ type, buffered: true })
    watch('largest-contentful-paint', (entry) => (window.seen.lcp = entry.startTime))
    watch('layout-shift', (entry) => entry.hadRecentInput || (window.seen.cls += entry.value))
    watch('longtask', (entry) => (window.seen.blocking += Math.max(0, entry.duration - 50)))
  })
  await page.goto(SITE + path)
  await page.locator('h1').first().waitFor({ state: 'attached' })
  await page.waitForLoadState('networkidle')
  await page.waitForTimeout(400)
  const seen = await page.evaluate(() => ({
    ...window.seen,
    fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? 0,
  }))
  await context.close()
  return { ...seen, bytes }
}

/** Parcourt le récit de haut en bas puis de bas en haut et relève le temps entre deux images affichées. */
async function frames(browser, viewport, cpu) {
  const context = await browser.newContext({ viewport })
  const page = await context.newPage()
  await page.goto(SITE)
  await page.locator('.story[data-status="live"]').waitFor()
  await page.waitForTimeout(2200) // fin de la montée de lumière
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: cpu })
  const deltas = await page.evaluate(async () => {
    const track = document.querySelector('.story')
    const length = track.offsetHeight - innerHeight
    const deltas = []
    const start = performance.now()
    let last = start
    await new Promise((resolve) => {
      const step = (now) => {
        deltas.push(now - last)
        last = now
        const t = (now - start) / 6000
        if (t >= 1) return resolve()
        window.scrollTo({ top: length * (t < 0.5 ? 2 * t : 2 - 2 * t), behavior: 'instant' })
        requestAnimationFrame(step)
      }
      requestAnimationFrame(step)
    })
    return deltas.slice(2)
  })
  await context.close()
  return {
    images: deltas.length,
    mediane_ms: Math.round(median(deltas) * 10) / 10,
    p95_ms: Math.round(quantile(deltas, 0.95) * 10) / 10,
    pire_ms: Math.round(Math.max(...deltas)),
    au_dela_de_34_ms_pct: Math.round((deltas.filter((d) => d > 34).length / deltas.length) * 1000) / 10,
  }
}

/** Entre et sort de la page d'accueil : la mémoire et les contextes graphiques doivent revenir au même niveau. */
async function memory(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  const session = await page.context().newCDPSession(page)
  await page.goto(SITE)
  const heap = async () => {
    await session.send('HeapProfiler.collectGarbage')
    return kb((await session.send('Runtime.getHeapUsage')).usedSize) / 1000
  }
  const levels = []
  for (let i = 0; i < 6; i++) {
    await page.locator('.story[data-status="live"]').waitFor()
    await page.waitForTimeout(300)
    await page
      .locator('#menu a[href$="/methode"], footer a[href$="/methode"]')
      .first()
      .evaluate((a) => a.click())
    await page.locator('h1', { hasText: 'Méthode' }).waitFor()
    await page.waitForTimeout(300)
    levels.push(Math.round((await heap()) * 10) / 10)
    await page.locator('header a[aria-label="CORDE, accueil"]').click()
  }
  await page.close()
  return levels
}

const report = { ...sizes() }
console.table(report.budgets)
if (!process.argv.includes('--sizes')) {
  const { chromium } = await import('@playwright/test')
  const server = spawn(process.execPath, [join(ROOT, 'scripts/serve-pages.mjs'), String(PORT)], {
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  await new Promise((ready) => server.stdout.once('data', ready))
  const browser = await chromium.launch({ channel: 'chrome' })
  try {
    const desktop = { width: 1440, height: 900 }
    const phone = { width: 390, height: 844 }
    const probe = await browser.newPage()
    const gpu = await probe.evaluate(() => {
      const gl = document.createElement('canvas').getContext('webgl2')
      return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)
    })
    await probe.close()
    report.machine = {
      processeur: os.cpus()[0].model.trim(),
      graphique: gpu,
      navigateur: `Chrome ${browser.version()}`,
      mesure: new Date().toISOString().slice(0, 10),
    }
    // La fluidité d'abord, seule : rien d'autre ne doit occuper la machine.
    report.fluidite = {
      'bureau 1440 × 900': await frames(browser, desktop, 1),
      'bureau, processeur ralenti 4 fois': await frames(browser, desktop, 4),
      'téléphone 390 × 844, processeur ralenti 4 fois': await frames(browser, phone, 4),
    }
    const pages = ['', 'paddock', 'telemetrie', 'strategies']
    const profiles = {
      bureau: { cpu: 1, mbps: 40, latency: 20, viewport: desktop, pages: ['', 'telemetrie'] },
      telephone: { cpu: 4, mbps: 10, latency: 60, viewport: phone, pages },
    }
    report.chargement = {}
    for (const [profile, options] of Object.entries(profiles))
      for (const path of options.pages) {
        const runs = []
        for (let i = 0; i < 3; i++) runs.push(await load(browser, path, options))
        const middle = (key) => median(runs.map((run) => run[key]))
        report.chargement[`${profile}, /${path}`] = {
          fcp_ms: Math.round(middle('fcp')),
          lcp_ms: Math.round(middle('lcp')),
          blocage_ms: Math.round(middle('blocking')),
          cls: Math.round(middle('cls') * 1000) / 1000,
          recu_kb: kb(middle('bytes')),
          ...(path === '' && { voiture_ms: Math.round(middle('scene')) }),
        }
      }
    report.memoire_mo_apres_chaque_visite = await memory(browser)
  } finally {
    await browser.close()
    server.kill()
  }
  console.table(report.fluidite)
  console.table(report.chargement)
  console.log('Mémoire après chaque visite de l’accueil (Mo) :', report.memoire_mo_apres_chaque_visite.join(', '))
  writeFileSync(join(ROOT, 'reports/performance.json'), JSON.stringify(report, null, 2) + '\n')
}
if (report.budgets.some(({ ok }) => !ok)) {
  console.error('Budget dépassé')
  process.exitCode = 1
}
