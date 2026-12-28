import { preview } from 'vite'
import { chromium } from 'playwright-core'
import { writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const server = await preview({
  preview: { port: 4183, host: '127.0.0.1', strictPort: true },
})
const browser = await chromium.launch({ channel: 'chrome' })
try {
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 } })
  const errors = []
  page.on('pageerror', (e) => errors.push(String(e)))
  page.on('response', (r) => {
    if (r.status() >= 400) errors.push(r.url())
  })
  await page.goto(server.resolvedUrls.local[0], { waitUntil: 'networkidle' })
  await page.locator('.open').first().click()
  await page.waitForSelector('.stage[data-status=live]')
  await page.waitForTimeout(600)
  const result = await page.evaluate(async () => {
    const canvas = document.querySelector('canvas'),
      gl = canvas.getContext('webgl2')
    const ext = gl.getExtension('WEBGL_debug_renderer_info')
    const times = []
    const distance =
      document.querySelector('.track').offsetHeight -
      document.querySelector('.scene').offsetHeight
    const start =
      document.querySelector('.track').getBoundingClientRect().top -
      document.querySelector('.tools').offsetHeight
    for (let i = 0; i < 121; i++) {
      times.push(await new Promise((resolve) => requestAnimationFrame(resolve)))
      window.scrollTo(0, start + distance * (1 - Math.abs(60 - i) / 60))
    }
    const dt = times
      .slice(1)
      .map((t, i) => t - times[i])
      .sort((a, b) => a - b)
    return {
      renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : 'inconnu',
      width: innerWidth,
      height: innerHeight,
      frames: dt.length,
      median: dt[60],
      p95: dt[113],
    }
  })
  console.log(result, errors)
  assert.deepEqual(errors, [])
  writeFileSync(
    '../comparisons/performance.json',
    JSON.stringify(result, null, 2),
  )
} finally {
  await browser.close()
  await server.close()
}
