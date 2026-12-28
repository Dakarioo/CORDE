/**
 * Images fixes de la monoplace, une par chapitre, prises dans la vraie scène. Elles remplacent la 3D sans WebGL.
 * Serveur de développement ouvert dans un autre terminal, puis : node scripts/make-posters.mjs [adresse]
 */
import { chromium } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import sharp from 'sharp'

const url = process.argv[2] ?? 'http://localhost:5180/CORDE/'
const folder = 'public/assets/posters'
const [width, height] = [1200, 760]
mkdirSync(folder, { recursive: true })

const browser = await chromium.launch({
  channel: 'chrome',
  args: [
    '--enable-gpu',
    '--ignore-gpu-blocklist',
    process.platform === 'win32' ? '--use-angle=d3d11' : '--use-angle=default',
  ],
})
// Mouvements réduits : la scène avance pas à pas et s'arrête exactement sur chaque chapitre.
const page = await browser.newPage({ viewport: { width: 1900, height: 1040 }, reducedMotion: 'reduce' })
await page.goto(url)
await page.locator('.story[data-status=live]').waitFor({ timeout: 30_000 })
await page.addStyleTag({
  content: `html, body, main, .story, .scene { background: none !important }
    .top, .notes, .scene-light, .story-text, .deck { visibility: hidden !important }`,
})
const next = page.getByRole('button', { name: 'Suite', includeHidden: true })
let total = 0
for (let index = 0; index < 11; index++) {
  if (index) await next.evaluate((button) => button.click())
  await page.waitForTimeout(900)
  const id = await page.locator('.story').getAttribute('data-chapter')
  const shot = await page.screenshot({ clip: await page.locator('.scene-zone').boundingBox(), omitBackground: true })
  const { size } = await sharp(shot)
    .resize(width, height, { fit: 'contain', background: '#0000' })
    .webp({ quality: 80, alphaQuality: 90 })
    .toFile(`${folder}/${id}.webp`)
  total += size
  console.log(`${id.padEnd(16)} ${(size / 1024).toFixed(0)} Ko`)
}
console.log(`Total ${(total / 1024).toFixed(0)} Ko`)
await browser.close()
