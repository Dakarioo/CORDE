import { chromium } from 'playwright-core'
import sharp from 'sharp'
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 940 } })
page.on('pageerror', (err) => console.error(err))
page.on('console', (m) => {
  if (['warning', 'error'].includes(m.type()))
    console.log(m.text().slice(0, 240))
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

await page.addStyleTag({
  content:
    'html, body, .scene{background:transparent!important}.scene>*:not(.stage),.orbit{visibility:hidden!important}.scene .stage{width:1110px!important;height:570px!important;top:50px!important;left:100px!important;bottom:auto!important;right:auto!important}',
})
for (const letter of 'ABCDEF') {
  await page.goto(url + '#' + letter)
  await page.waitForSelector('.stage[data-status=live]')
  await page.waitForTimeout(480)
  async function save(suffix) {
    const shot = await page
      .locator('canvas')
      .screenshot({ omitBackground: true })
    const meta = await sharp(shot).metadata()
    console.log(letter, meta.hasAlpha, meta.width)
    await sharp(shot)
      .webp({ quality: 91 })
      .toFile('../.work/' + letter + '-' + suffix + '.webp')
  }
  if (letter === 'F') await save('closed')
  await page
    .locator('.scrub button')
    .nth(1)
    .evaluate((b) => b.click())
  await page.waitForTimeout(300)
  await save('open')
}
await browser.close()
