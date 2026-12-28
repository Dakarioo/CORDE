import { chromium } from 'playwright-core'
import { preview } from 'vite'
import { writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const server = await preview({
  preview: { port: 4183, host: '127.0.0.1', strictPort: true },
})
const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 1440, height: 940 } })
const errors = [],
  checks = []
const dest = '../comparisons/'
page.setDefaultTimeout(7500)
page.on('pageerror', (err) => errors.push(String(err)))
page.on('console', (m) => {
  if (['warning', 'error'].includes(m.type()))
    errors.push(m.text().slice(0, 200))
})
page.on('response', (r) => {
  if (r.status() >= 400) errors.push([r.status(), r.url()])
})
const $ = (s) => page.locator(s)
const delay = (n) => page.waitForTimeout(n)
const pass = (s) => {
  checks.push(s)
  console.log(s)
}
const shot = (name) => page.screenshot({ path: dest + 'D-' + name + '.png' })
const live = async () => {
  await $('.stage[data-status=live]').waitFor()
  await delay(400)
}
const position = async (v) => {
  await page.waitForFunction(
    (t) => Math.abs(+document.querySelector('.scrub input').value - t) < 2,
    v,
  )
  await delay(250)
}
const section = async (i) => {
  await $('.ligne-top nav button').nth(i).click()
  await page.waitForFunction(
    (n) =>
      document
        .querySelectorAll('.ligne-top nav button')
        [n].hasAttribute('aria-current'),
    i,
  )
  await delay(800)
}
try {
  await page.goto(server.resolvedUrls.local[0] + '#D', {
    waitUntil: 'networkidle',
  })
  await live()
  for (const i of [1, 2, 0]) {
    await $('.angles button').nth(i).click()
    await delay(800)
    assert.equal(
      await $('.angles button').nth(i).getAttribute('aria-pressed'),
      'true',
    )
    await shot(['studio', 'profil', 'dessus'][i])
  }
  pass('Trois angles de caméra')
  for (const [i, n] of [400, 670, 1000].entries()) {
    await $('.pin').nth(i).click()
    await position(n)
    assert.match(await $('.reading').innerText(), /démo/i)
    await shot(['pneus', 'ailes', 'moteur'][i])
    await $('.scrub button').first().click()
    await position(0)
  }
  pass('Trois repères, étapes et retours en position assemblée')
  await section(1)
  await shot('chrono')
  const marker = await $('.track-map g').getAttribute('transform')
  await $('.pick-lap select').selectOption('1')
  assert.match(await $('.lap-result').innerText(), /1:26,192/)
  for (const i of [1, 2, 0]) {
    await $('.channels button').nth(i).click()
    await $('.split-list button').nth(i).click()
    assert.equal(
      await $('.split-list button').nth(i).getAttribute('aria-pressed'),
      'true',
    )
  }
  assert.notEqual(await $('.track-map g').getAttribute('transform'), marker)
  await $('.trace input').focus()
  await page.keyboard.press('End')
  assert.equal(await $('.trace input').inputValue(), '5000')
  assert.equal(
    await $('.split-list button').last().getAttribute('aria-pressed'),
    'true',
  )
  pass('Tours 08 et 09, trois signaux, secteurs et curseur au clavier')
  await section(2)
  await shot('identite')
  await $('.samples .heart').first().click()
  assert.equal(
    await $('.samples .heart').first().getAttribute('aria-pressed'),
    'true',
  )
  await section(0)
  await $('.device').click()
  await delay(300)
  assert.equal(await $('.ligne-frame').evaluate((e) => e.clientWidth), 390)
  await $('.device').click()
  pass('Identité, favoris et aperçu mobile')
  for (const width of [320, 390, 768, 900, 1280]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 768 })
    await delay(350)
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      width,
    )
    if (width === 390 || width === 320) {
      await $('.pin').last().click()
      await position(1000)
      await shot('moteur-' + width)
      await $('.scrub button').first().click()
      await position(0)
      await section(1)
      await shot('chrono-' + width)
      await section(0)
    }
    pass('Affichage ' + width + ' px')
  }
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.reload({ waitUntil: 'networkidle' })
  await live()
  await $('.pin').last().click()
  await position(1000)
  assert.equal(await page.evaluate(() => scrollY), 0)
  pass('Mouvement réduit')
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null
  })
  await page.reload({ waitUntil: 'networkidle' })
  await $('.stage[data-status=error]').waitFor()
  await $('.scrub button').last().click()
  await page.waitForFunction(
    () =>
      document.querySelector('.stage img').src.endsWith('D-open.webp') &&
      document.querySelector('.stage img').naturalWidth > 0,
  )
  pass('Secours sans WebGL')
  await $('.ligne-footer a').click()
  await $('.pure h1').waitFor()
  pass('Accès à la première esquisse')
  assert.deepEqual(errors, [])
} finally {
  writeFileSync(
    dest + 'D-tests.json',
    JSON.stringify({ checks, errors }, null, 2),
  )
  await browser.close()
  await server.close()
}
