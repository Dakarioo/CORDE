/**
 * Réactivité des graphiques et des filtres sur le site construit, processeur ralenti quatre fois.
 *   npm run build, puis node scripts/measure-ui.mjs   écrit reports/phase_05/interactions.json
 * Chaque durée va du geste à l'image suivante, telle que le navigateur la rapporte (API Event Timing, base de l'INP).
 */
import { chromium } from '@playwright/test'
import { spawn } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'

const ROOT = resolve(import.meta.dirname, '..')
const PORT = 4182
const SITE = `http://127.0.0.1:${PORT}/CORDE/`
const server = spawn(process.execPath, [join(ROOT, 'scripts/serve-pages.mjs'), String(PORT)], { stdio: ['ignore', 'pipe', 'inherit'] }) // prettier-ignore
await new Promise((ready) => server.stdout.once('data', ready))
const browser = await chromium.launch({ channel: 'chrome' })
const round = (value) => Math.round(value * 10) / 10
const at = (values, q) => values.toSorted((a, b) => a - b)[Math.min(values.length - 1, Math.floor(values.length * q))]

/** Ouvre une page, exécute des gestes et rend la durée du plus lent de chacun. */
async function gestures(path, name, act, times = 8) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await context.newPage()
  await page.addInitScript(() => {
    window.events = []
    new PerformanceObserver((list) => list.getEntries().forEach((entry) => entry.interactionId && window.events.push(entry.duration))).observe({ type: 'event', durationThreshold: 16, buffered: true }) // prettier-ignore
  })
  await page.goto(SITE + path)
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForLoadState('networkidle')
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: 4 })
  const slowest = []
  for (let i = 0; i < times; i++) {
    await page.evaluate(() => (window.events.length = 0))
    await act(page, i)
    await page.waitForTimeout(350)
    slowest.push(await page.evaluate(() => Math.max(0, ...window.events)))
  }
  await context.close()
  return { geste: name, page: `/${path}`, essais: times, mediane_ms: at(slowest, 0.5), pire_ms: Math.max(...slowest) }
}

/** Promène la souris sur la trace de vitesse et relève l'intervalle entre deux images, cinq canaux synchronisés. */
async function sweep() {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await context.newPage()
  await page.goto(SITE + 'telemetrie')
  const plot = page.locator('.figure .plot').first()
  await plot.scrollIntoViewIfNeeded()
  await page.waitForLoadState('networkidle')
  const box = await plot.boundingBox()
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: 4 })
  await page.evaluate(() => {
    window.frames_ = []
    let last = performance.now()
    const step = (now) => {
      window.frames_.push(now - last)
      last = now
      requestAnimationFrame(step)
    }
    requestAnimationFrame(step)
  })
  for (let i = 0; i <= 120; i++) await page.mouse.move(box.x + (box.width * i) / 120, box.y + box.height / 2)
  const frames = (await page.evaluate(() => window.frames_)).slice(3)
  await context.close()
  return { images: frames.length, mediane_ms: round(at(frames, 0.5)), p95_ms: round(at(frames, 0.95)), pire_ms: round(Math.max(...frames)) } // prettier-ignore
}

/** Part du navigateur : lire, vérifier et mettre en forme un fichier déjà téléchargé. */
async function display(path) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await context.newPage()
  await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: 4 })
  const start = Date.now()
  await page.goto(SITE + path)
  await page.locator('.figure svg, .figure .bars, .figure ol').first().waitFor()
  const shown = Date.now() - start
  const files = await page.evaluate(() => performance.getEntriesByType('resource').filter((entry) => entry.name.includes('/data/')).map((entry) => entry.responseEnd)) // prettier-ignore
  await context.close()
  return { page: `/${path}`, fichiers: files.length, premier_graphique_ms: shown, derniere_donnee_ms: Math.round(Math.max(...files)) } // prettier-ignore
}

try {
  const press = (key) => (page) => page.getByRole('slider').first().press(key)
  // Au clavier : une sélection faite par script n'est pas un geste, le navigateur ne la mesurerait pas.
  const choose = (name) => (page, i) =>
    page
      .getByRole('combobox', { name })
      .first()
      .press(i % 2 ? 'ArrowUp' : 'ArrowDown')
  const tab = (names) => (page, i) => page.getByRole('tab', { name: names[i % names.length], exact: true }).or(page.getByRole('button', { name: names[i % names.length], exact: true })).first().click() // prettier-ignore
  const report = {
    reglage: 'Chrome, 1440 × 900, processeur ralenti 4 fois, serveur local',
    gestes: [
      await gestures('telemetrie', 'Curseur de télémétrie au clavier', press('ArrowRight'), 12),
      await gestures('pilotes', 'Recherche, une lettre', (page, i) => page.getByRole('searchbox').press('elisemar'[i])),
      await gestures('pilotes/duel', 'Changer de pilote', choose('Pilote B')),
      await gestures('strategies', 'Changer de Grand Prix', choose('Grand Prix')),
      await gestures('grands-prix/2043/evt_20430628', 'Changer d’onglet', tab(['Rythme', 'Stratégies', 'Secteurs', 'Résultats'])), // prettier-ignore
    ],
    curseur_souris_sur_cinq_canaux: await sweep(),
    affichage: [],
  }
  for (const path of ['paddock', 'telemetrie', 'strategies', 'histoire', 'grands-prix/2043/evt_20430628?vue=rythme'])
    report.affichage.push(await display(path))
  mkdirSync(join(ROOT, 'reports/phase_05'), { recursive: true })
  writeFileSync(join(ROOT, 'reports/phase_05/interactions.json'), JSON.stringify(report, null, 2) + '\n')
  console.table(report.gestes)
  console.table([report.curseur_souris_sur_cinq_canaux])
  console.table(report.affichage)
} finally {
  await browser.close()
  server.kill()
}
