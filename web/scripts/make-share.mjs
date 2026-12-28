/**
 * Image de partage et icône, composées avec la scène, les polices et les couleurs du site.
 *   npm run build, puis node scripts/make-share.mjs
 */
import { chromium } from '@playwright/test'
import { spawn } from 'node:child_process'
import { readFileSync } from 'node:fs'
import sharp from 'sharp'

const read = (path) => readFileSync(new URL(`../public/assets/${path}`, import.meta.url)).toString('base64')
const mark = Buffer.from(read('mark.svg'), 'base64').toString()
// La voiture décomposée, sans texte ni étiquettes, prise dans le site construit et recadrée sur elle-même.
const PORT = 4186
async function photographCar(browser) {
  const server = spawn(process.execPath, ['scripts/serve-pages.mjs', String(PORT)], {
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  await new Promise((ready) => server.stdout.once('data', ready))
  try {
    const page = await browser.newPage({ viewport: { width: 1900, height: 1040 }, reducedMotion: 'reduce' })
    await page.goto(`http://127.0.0.1:${PORT}/CORDE/`)
    await page.locator('.story[data-status=live]').waitFor()
    await page.getByRole('button', { name: 'Vue éclatée' }).click()
    await page.addStyleTag({
      content: `html, body, main, .story, .scene { background: none !important }
        .story { --dock: 0px !important }
        .top, .notes, .scene-light, .story-text, .deck, .after-story, .foot { display: none !important }`,
    })
    await page.waitForTimeout(900)
    const shot = await page.screenshot({ omitBackground: true })
    return await sharp(shot).trim({ threshold: 2 }).png().toBuffer()
  } finally {
    server.kill()
  }
}

const card = (car) => `<!doctype html><style>
  @font-face { font-family: Manrope; font-weight: 200 800; src: url(data:font/woff2;base64,${read('fonts/manrope-latin-wght-normal.woff2')}) }
  @font-face { font-family: Plex; src: url(data:font/woff2;base64,${read('fonts/ibm-plex-mono-latin-400-normal.woff2')}) }
  body { margin: 0; width: 1200px; height: 630px; position: relative; overflow: hidden; color: #20242b;
    background: radial-gradient(ellipse at 66% 52%, #fff 0%, #ffffff80 45%, transparent 72%), #eceff4; font-family: Manrope }
  img { position: absolute; right: 24px; top: 24px; width: 735px }
  svg { width: 58px; color: #3055ab }
  .logo { position: absolute; left: 64px; top: 54px; display: flex; gap: 16px; align-items: center; font-size: 27px; letter-spacing: .34em }
  h1 { position: absolute; left: 64px; top: 196px; margin: 0; font-weight: 300; font-size: 58px; line-height: 1.08; letter-spacing: -.045em }
  h1 b { color: #3055ab; font-weight: 300 }
  p { position: absolute; left: 64px; right: 64px; bottom: 38px; margin: 0; padding-top: 16px; border-top: 1px solid #c4cad4; font: 17px Plex; letter-spacing: .04em; color: #59616e }
</style><body><img src="data:image/png;base64,${car.toString('base64')}">
<div class="logo">${mark}CORDE</div>
<h1>Le sport<br>automobile,<br>à la donnée<br>près<b>.</b></h1><p>Démonstration sur un championnat fictif</p>`

const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome' })
const page = await browser.newPage({ viewport: { width: 1200, height: 630 } })
await page.setContent(card(await photographCar(browser)))
await page.evaluate(() => document.fonts.ready)
const { size } = await sharp(await page.screenshot())
  .jpeg({ quality: 86, mozjpeg: true })
  .toFile('public/assets/share.jpg')
await page.setViewportSize({ width: 180, height: 180 })
const icon = Buffer.from(read('favicon.svg'), 'base64').toString().replace('rx="14"', '')
await page.setContent(`<style>body{margin:0}svg{width:180px;display:block}</style>${icon}`)
await sharp(await page.screenshot())
  .png({ palette: true })
  .toFile('public/assets/icon-180.png')
await browser.close()
console.log(`share.jpg : ${Math.round(size / 1024)} Ko`)
