import { chromium } from 'playwright-core'
import sharp from 'sharp'
const errors = []
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 940 } })
page.on('pageerror', (err) => errors.push(String(err)))
page.on('console', (m) => {
  if (['warning', 'error'].includes(m.type()))
    errors.push(m.text().slice(0, 240))
})
const url = 'http://127.0.0.1:5173/'
await page.goto(url, { waitUntil: 'networkidle' })
const snap = async (name, w = 1200) => {
  await page.evaluate(() => document.fonts.ready)
  await sharp(await page.screenshot())
    .resize(w)
    .png()
    .toFile('../.work/' + name + '.png')
}

import { writeFileSync, mkdirSync } from 'node:fs'
import assert from 'node:assert/strict'
page.setDefaultTimeout(7500)
const delay = (ms) => page.waitForTimeout(ms)
const dest = '../comparisons'
mkdirSync(dest, { recursive: true })
const report = { browser: browser.version(), errors, results: [], scenes: [] }
const pass = (name) => {
  report.results.push(name)
  console.log(name)
}
page.on('response', (r) => {
  if (r.status() >= 400) errors.push([r.url(), r.status()])
})
const $ = (s) => page.locator(s)
const shot = async (n) => {
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({ path: dest + '/' + n + '.png' })
}
const checkWidth = async () =>
  assert.equal(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
    true,
  )
const route = async (s) => {
  await page.goto(url + '#' + s)
  await delay(100)
}
const live = async () => {
  await $('.stage[data-status=live]').waitFor()
  await delay(360)
}
const control = async (n) => {
  await $('.scrub button').nth(n).click()
  await delay(230)
}
const value = async () =>
  Number(await $('.scrub input[type=range]').inputValue())
try {
  assert.equal(await $('.card').count(), 6)
  await shot('Grille')
  await $('.switch button').last().click()
  assert.equal(await $('.list .card').count(), 6)
  await $('.switch button').first().click()
  await $('.card .heart').first().click()
  await $('.open').first().click()
  await live()
  await $('.tools .switch button').last().click()
  await delay(130)
  assert.equal(await $('.preview').evaluate((e) => e.clientWidth), 390)
  await $('.tools .switch button').first().click()
  await $('.tools button').filter({ hasText: 'Identité' }).click()
  await delay(1350)
  await $('.samples .heart').nth(1).click()
  await $('.examples button').nth(1).click()
  assert.equal(await $('.examples strong').innerText(), '1:26.192')
  await $('.eval .stars button').nth(3).click()
  await $('.eval a').click()
  await $('.filter button').nth(0).click()
  await $('.filter button').nth(5).click()
  assert.equal(await $('.paper').count(), 2)
  await $('textarea').first().fill('Test local')
  await page.reload({ waitUntil: 'networkidle' })
  assert.equal(await $('textarea').first().inputValue(), 'Test local')
  assert.equal(await $('.stars button[aria-pressed=true]').count(), 1)

  await $('a[href="#favoris"]').click()
  await $('.chips').waitFor()
  assert.equal(await $('.chips button').count(), 2)
  const event = page.waitForEvent('download')
  await $('.action').click()
  const download = await event
  const stream = await download.createReadStream()
  let json = ''
  for await (const chunk of stream) json += chunk
  assert.deepEqual(JSON.parse(json).directions[0].favoris, [
    'Direction',
    'Palette',
  ])
  await $('.chips button').first().click()
  assert.equal(await $('.chips button').count(), 1)
  pass(
    'Grille, liste, aperçu mobile, filtres, composants, notes, favoris, persistance, export',
  )
  await page.evaluate(() => localStorage.removeItem('corde-lab-v1'))
  await page.reload({ waitUntil: 'networkidle' })
  await route('comparer')
  await shot('Comparatif')
  for (const letter of 'ABCDEF') {
    await route(letter)
    await live()
    await checkWidth()
    await shot(letter + '-bureau')
    assert.equal(await value(), 0)
    await $('canvas').focus({ preventScroll: true })
    // Isoler le rendu de la voiture du tramage du dégradé CSS derrière
    // le canevas transparent. Les captures de page gardent le décor intégral.
    const image = async () =>
      await $('canvas').screenshot({
        style:
          '.ligne-scene .stage{background:#f4f6f9;box-shadow:0 0 0 8px #f4f6f9}',
      })
    const original = await image()
    await page.keyboard.press('ArrowRight')
    await delay(160)
    assert.ok(!original.equals(await image()))
    await $('.orbit button').nth(1).click()
    await delay(160)
    await page.evaluate(() => window.scrollTo(0, innerHeight * 0.72))
    await delay(250)
    assert.ok((await value()) > 300 && (await value()) < 650)
    await control(1)
    assert.equal(await value(), 1000)
    await shot(letter + '-eclatee')
    assert.ok(!original.equals(await image()))
    await control(0)
    assert.equal(await value(), 0)
    await page.evaluate(() => window.scrollTo(0, 0))
    await delay(200)
    await $('canvas').focus()
    await delay(150)
    const back = await image()
    // Chromium peut arrondir un canal différemment après recomposition GPU.
    const [a, b] = await Promise.all(
      [original, back].map((img) => sharp(img).removeAlpha().raw().toBuffer()),
    )
    assert.equal(a.length, b.length)
    let changedChannels = 0,
      maxDelta = 0
    for (let i = 0; i < a.length; i++) {
      const delta = Math.abs(a[i] - b[i])
      if (delta) changedChannels++
      maxDelta = Math.max(maxDelta, delta)
    }
    const restored = maxDelta <= 1 && changedChannels / a.length < 0.001
    report.scenes.push({
      letter,
      restored,
      maxDelta,
      changedChannels,
      channels: a.length,
    })
    if (letter === 'F') {
      await $('.parts button').last().click()
      await delay(240)
      assert.equal(await value(), 1000)
      assert.equal(await $('.parts [aria-pressed=true]').count(), 1)
    }
    console.log(letter, restored)
  }
  pass(
    'Six scènes WebGL, rotation au clavier, défilement, éclatement et retour, sélection mécanique',
  )
  await $('canvas').evaluate((c) => {
    window.ext = c.getContext('webgl2').getExtension('WEBGL_lose_context')
    window.ext.loseContext()
  })
  await $('.stage[data-status=lost]').waitFor()
  await page.evaluate(() => window.ext.restoreContext())
  await live()
  pass('Perte et restauration du contexte')
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await route('B')
  await live()
  await page.mouse.wheel(0, 280)
  await delay(180)
  assert.equal(await value(), 0)
  await control(1)
  assert.equal(await value(), 1000)
  pass('Mouvement réduit et commande manuelle')
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  for (const width of [390, 320, 768, 1024, 1366]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 768 })
    await route('directions')
    await checkWidth()
    if (width === 390) await shot('Mobile')
    for (const letter of width === 390 ? 'ABCDEF' : 'BF') {
      await route(letter)
      await live()
      await checkWidth()
      if (width === 390) await shot(letter + '-mobile')
    }
    pass('Largeur ' + width + ' px')
  }
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null
  })
  await page.reload({ waitUntil: 'networkidle' })
  await $('.stage[data-status=error]').waitFor()
  await control(1)
  assert.equal(await $('.stage img').getAttribute('src'), '/F-open.webp')
  assert.ok((await $('.stage img').evaluate((i) => i.naturalWidth)) > 0)
  pass('Sans WebGL, rendu de secours éclaté')
  assert.deepEqual(errors, [])
  assert.ok(report.scenes.every((s) => s.restored))
  pass(
    'Retour visuel contrôlé, écart maximal de 1 sur 255 sur moins de 0,1 % des canaux',
  )
} finally {
  writeFileSync(dest + '/tests.json', JSON.stringify(report, null, 2))
  await browser.close()
}
