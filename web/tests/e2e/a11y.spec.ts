import { expect, test, type Page } from '@playwright/test'
import { STATIC_ROUTES } from '../../src/app/routes'

/** Critères WCAG 2.2 qu'un moteur de règles ne sait pas juger. Le nom de chaque test cite le critère visé. */
const PATHS = [
  '',
  ...STATIC_ROUTES.map((page) => page.path),
  'pilotes/drv_marchetti',
  'ecuries/con_halcyon',
  'grands-prix/2043/evt_20430628?vue=strategies',
]
const open = async (page: Page, path: string) => {
  await page.goto(path)
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
  await expect(page.locator('.loading')).toHaveCount(0)
}
const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)

test('1.4.10 : aucun défilement horizontal à 320 pixels de large', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 })
  for (const path of PATHS) {
    await open(page, path)
    expect(await overflow(page), `/${path}`).toBeLessThanOrEqual(0)
  }
})

test('1.4.12 : rien n’est coupé quand le lecteur espace le texte', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  for (const path of PATHS) {
    await open(page, path)
    await page.addStyleTag({
      content: `* { line-height: 1.5 !important; letter-spacing: .12em !important; word-spacing: .16em !important }
        p { margin-bottom: 2em !important }`,
    })
    expect(await overflow(page), `/${path}`).toBeLessThanOrEqual(0)
    const cut = await page.evaluate(() =>
      [...document.querySelectorAll<HTMLElement>('main *, header *, footer *')]
        .filter((element) => {
          const { overflowX, overflowY, visibility } = getComputedStyle(element)
          const isVisible = visibility !== 'hidden' && element.clientWidth > 1 && element.clientHeight > 1
          const isText = [...element.childNodes].some((node) => node.nodeType === 3 && node.textContent!.trim())
          const hides = [overflowX, overflowY].some((value) => value === 'hidden' || value === 'clip')
          return isVisible && isText && hides && (element.scrollWidth > element.clientWidth + 1 || element.scrollHeight > element.clientHeight + 1) // prettier-ignore
        })
        .map((element) => `${element.className || element.tagName} : ${element.textContent!.slice(0, 40)}`),
    )
    expect(cut, `/${path}`).toEqual([])
  }
})

test('1.4.1 : un lien dans une phrase se reconnaît sans la couleur', async ({ page }) => {
  for (const path of ['mentions', 'methode', 'paddock']) {
    await open(page, path)
    const plain = await page.locator('p a, dd a').evaluateAll((links) =>
      links
        .filter((link) => {
          const isAlone = link.parentElement!.textContent!.trim() === link.textContent!.trim()
          return !isAlone && !getComputedStyle(link).textDecorationLine.includes('underline')
        })
        .map((link) => link.textContent),
    )
    expect(plain, path).toEqual([])
  }
})

for (const path of ['', 'paddock', 'telemetrie', 'pilotes/duel'])
  test(`2.4.7 et 2.4.11 : focus visible et jamais masqué sur /${path}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await open(page, path)
    const faults: string[] = []
    let count = 0
    for (; count < 400; count++) {
      await page.keyboard.press('Tab')
      const seen = await page.evaluate(async () => {
        await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
        const element = document.activeElement as HTMLElement | null
        if (!element || element === document.body) return null
        const { left, top, right, bottom, width, height } = element.getBoundingClientRect()
        const inside = (x: number, y: number) => {
          const hit = document.elementFromPoint(x, y)
          return !!hit && (element.contains(hit) || hit.contains(element) || !!element.closest('label')?.contains(hit))
        }
        const [x0, x1] = [Math.max(left, 0), Math.min(right, innerWidth)]
        const [y0, y1] = [Math.max(top, 0), Math.min(bottom, innerHeight)]
        const points = [0.1, 0.5, 0.9].flatMap((a) => [0.1, 0.5, 0.9].map((b) => [x0 + (x1 - x0) * a, y0 + (y1 - y0) * b])) // prettier-ignore
        const marks = [element, element.parentElement!, element.closest('label, .search, .plot') ?? element]
        const isMarked = marks.some((node) => {
          const { outlineStyle, outlineWidth, boxShadow } = getComputedStyle(node)
          return (outlineStyle !== 'none' && parseFloat(outlineWidth) >= 1) || boxShadow !== 'none'
        })
        return {
          name: `${element.tagName} ${(element.getAttribute('aria-label') ?? element.textContent ?? '').trim().slice(0, 40)}`,
          isShown: width > 0 && height > 0 && x1 > x0 && y1 > y0 && points.some(([x, y]) => inside(x, y)),
          isMarked,
        }
      })
      if (!seen) break
      if (!seen.isShown) faults.push(`masqué : ${seen.name}`)
      if (!seen.isMarked) faults.push(`sans repère : ${seen.name}`)
    }
    expect(count).toBeGreaterThan(15)
    expect(count).toBeLessThan(400) // le clavier ressort toujours de la page : aucun piège
    expect([...new Set(faults)]).toEqual([])
  })
