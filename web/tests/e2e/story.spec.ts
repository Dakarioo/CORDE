import { expect, test, type Page } from '@playwright/test'
import sharp from 'sharp'
import { watch } from './watch'

const story = (page: Page) => page.locator('.story')
const chapter = (page: Page, id: string) => expect(story(page)).toHaveAttribute('data-chapter', id)

/** Une machine d'intégration n'a pas de carte graphique : le test accepte le rendu logiciel que le site refuse. */
test.beforeEach(({ page }) =>
  page.addInitScript(() => {
    const { getContext } = HTMLCanvasElement.prototype
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, options?: object) {
      return getContext.call(this, kind, { ...options, failIfMajorPerformanceCaveat: false })
    } as typeof getContext
    const { getParameter } = WebGL2RenderingContext.prototype
    WebGL2RenderingContext.prototype.getParameter = function (name) {
      const value = getParameter.call(this, name)
      return typeof value === 'string' ? value.replace(/swiftshader|llvmpipe/gi, 'test') : value
    }
  }),
)

/**
 * Firefox n'offre pas toujours WebGL à une machine sans carte graphique ni écran : le site montre alors ses images fixes,
 * et il n'y a pas de scène à essayer. Sur un poste, et avec les autres moteurs partout, ces essais ne se sautent jamais.
 */
test.beforeEach(async ({ page, browserName }, { tags }) => {
  if (!process.env.CI || browserName !== 'firefox' || !tags.includes('@3d')) return
  const hasWebGL = await page.evaluate(() => !!document.createElement('canvas').getContext('webgl2'))
  test.skip(!hasWebGL, 'Firefox sans WebGL sur cette machine')
})

/** Compte les tracés WebGL : une scène au repos ne doit plus rien dessiner. */
const countDraws = (page: Page) =>
  page.addInitScript(() => {
    const scope = window as unknown as { draws: number }
    scope.draws = 0
    const { drawElements } = WebGL2RenderingContext.prototype
    WebGL2RenderingContext.prototype.drawElements = function (...args) {
      scope.draws++
      return drawElements.apply(this, args)
    }
  })
const draws = (page: Page) => page.evaluate(() => (window as unknown as { draws: number }).draws)

/**
 * Image de la fenêtre : capturer un élément déplacerait la page. Les étiquettes sont comparées par `state`, au millième
 * de pixel ; dans l'image, Chrome lisse leur texte différemment d'une fois à l'autre.
 */
const shot = (page: Page) => page.screenshot({ animations: 'disabled', style: '.notes { display: none }' })

/** Part des pixels visiblement différents entre deux images. L'anticrénelage du texte varie d'un ou deux niveaux. */
async function changed(before: Buffer, after: Buffer) {
  const [a, b] = await Promise.all([before, after].map((image) => sharp(image).greyscale().raw().toBuffer()))
  expect(a.length).toBe(b.length)
  return a.reduce((count, value, i) => count + (Math.abs(value - b[i]) > 24 ? 1 : 0), 0) / a.length
}

async function open(page: Page) {
  await page.goto('')
  await expect(story(page)).toHaveAttribute('data-status', 'live')
}
/** Une machine lente baisse la finesse de l'image en cours de route. Deux images ne se comparent qu'une fois ce choix fait. */
const settle = (page: Page) =>
  page.evaluate(async () => {
    const canvas = document.querySelector<HTMLCanvasElement>('.scene-canvas canvas')!
    let width = canvas.width
    for (let image = 0, steady = 0; steady < 40; image++) {
      window.scrollTo({ top: 1200 + 400 * Math.sin(image / 6), behavior: 'instant' })
      await new Promise(requestAnimationFrame)
      steady = canvas.width === width ? steady + 1 : 0
      width = canvas.width
    }
  })
/** Place le défilement à une fraction du récit et attend la fin de l'inertie. */
async function scrollTo(page: Page, p: number) {
  await page.evaluate((p) => {
    const track = document.querySelector<HTMLElement>('.story')!
    const bar = document.querySelector<HTMLElement>('.top')!.offsetHeight
    const start = track.getBoundingClientRect().top + scrollY - bar
    window.scrollTo({ top: start + (track.offsetHeight - innerHeight + bar) * p, behavior: 'instant' })
  }, p)
  await expect(page.locator('.sequence output')).toHaveText(`${Math.round(p * 100)} %`, { timeout: 60_000 })
  let before = -1
  let quiet = 0
  await expect
    .poll(
      async () => {
        const now = await draws(page)
        quiet = now === before ? quiet + 1 : 0
        before = now
        return quiet
      },
      { intervals: [200], timeout: 60_000 },
    )
    .toBeGreaterThanOrEqual(3)
}
const state = (page: Page) =>
  page.evaluate(() => ({
    percent: document.querySelector<HTMLOutputElement>('.sequence output')!.value,
    exact: document.querySelector<HTMLElement>('.scrub input')!.style.getPropertyValue('--p'),
    chapter: document.querySelector<HTMLElement>('.story')!.dataset.chapter,
    title: document.querySelector('.story-copy h2')!.textContent,
    notes: [...document.querySelectorAll<HTMLElement>('.note-pin')].map((pin) => [
      Number(pin.style.opacity).toFixed(2),
      pin.style.visibility === 'visible' ? pin.style.transform : '',
    ]),
  }))

test(
  'suit le défilement réel, à l’aller comme au retour, sans recharger le modèle',
  { tag: '@3d' },
  async ({ page }) => {
    const models: string[] = []
    page.on('request', (request) => request.url().endsWith('.glb') && models.push(request.url()))
    const problems = watch(page)
    await countDraws(page)
    await open(page)
    await settle(page)
    const stops = [0, 0.2, 0.44, 0.7, 1]
    const forward = []
    const shots: Buffer[] = []
    for (const p of stops) {
      await scrollTo(page, p)
      forward.push(await state(page))
      shots.push(await shot(page))
    }
    expect(new Set(forward.map((stop) => stop.chapter)).size).toBe(stops.length)
    expect(forward[0].percent).toBe('0 %')
    expect(forward.at(-1)!.percent).toBe('100 %')
    expect(await changed(shots[0], shots[3])).toBeGreaterThan(0.05) // la mesure voit bien un changement
    for (const i of [3, 2, 1, 0]) {
      await scrollTo(page, stops[i])
      expect(await state(page), `retour à ${stops[i]}`).toEqual(forward[i])
      expect(await changed(shots[i], await shot(page)), `image à ${stops[i]}`).toBeLessThan(0.0005)
    }
    expect(models).toHaveLength(1)
    expect(problems).toEqual([])
  },
)

test('ne dessine plus rien au repos ni hors de l’écran', { tag: '@3d' }, async ({ page }) => {
  await countDraws(page)
  await open(page)
  await scrollTo(page, 0.5)
  const before = await draws(page)
  expect(before).toBeGreaterThan(0)
  await page.waitForTimeout(1500)
  expect(await draws(page)).toBe(before)
})

test('la réglette et les pièces mènent au bon chapitre', { tag: '@3d' }, async ({ page }) => {
  await countDraws(page)
  await open(page)
  await page.getByRole('button', { name: 'Roues' }).click()
  await chapter(page, 'pneus')
  await expect(page.getByRole('link', { name: /Explorer les stratégies/ })).toBeVisible()
  await page.getByRole('slider', { name: 'Position dans la séquence' }).focus()
  await page.keyboard.press('Home')
  await chapter(page, 'apparition')
  await page.keyboard.press('End')
  await chapter(page, 'recomposition')
})

test('laisse atteindre les données en un clic', { tag: '@3d' }, async ({ page }) => {
  await open(page)
  await page.getByRole('link', { name: 'Aux données' }).click()
  await expect(page.getByRole('heading', { level: 2, name: /Le Paddock/ })).toBeInViewport()
})

test('supporte un changement de taille pendant le récit', { tag: '@3d' }, async ({ page }) => {
  const problems = watch(page)
  await countDraws(page)
  await open(page)
  await scrollTo(page, 0.44)
  await page.setViewportSize({ width: 820, height: 1000 })
  await expect.poll(() => page.locator('.scene-canvas canvas').evaluate((canvas) => canvas.clientWidth)).toBe(820)
  await scrollTo(page, 0.44)
  await expect(story(page)).toHaveAttribute('data-status', 'live')
  expect((await state(page)).percent).toBe('44 %')
  expect(problems).toEqual([])
})

test('montre les images fixes si le modèle ne se charge pas, puis relance la 3D', { tag: '@3d' }, async ({ page }) => {
  let down = true
  await page.route(/\.glb$/, (route) => (down ? route.fulfill({ status: 503 }) : route.continue()))
  await page.goto('')
  await expect(story(page)).toHaveAttribute('data-status', 'lost')
  await expect(page.getByRole('img', { name: /Monoplace C–01/ })).toBeVisible()
  down = false
  await page.getByRole('button', { name: 'Relancer la 3D' }).click()
  await expect(story(page)).toHaveAttribute('data-status', 'live')
})

test('survit à la perte du contexte graphique, puis relance la 3D', { tag: '@3d' }, async ({ page }) => {
  await open(page)
  await page.locator('.scene-canvas canvas').evaluate((canvas) => {
    const context = (canvas as HTMLCanvasElement).getContext('webgl2')!
    context.getExtension('WEBGL_lose_context')!.loseContext()
  })
  await expect(story(page)).toHaveAttribute('data-status', 'lost')
  await expect(page.getByRole('img', { name: /Monoplace C–01/ })).toBeVisible()
  await page.getByRole('button', { name: 'Relancer la 3D' }).click()
  await expect(story(page)).toHaveAttribute('data-status', 'live')
})

test('montre le premier titre sans fondu, les suivants avec', async ({ page }) => {
  await page.goto('')
  const effect = () => page.locator('.story-copy').evaluate((copy) => getComputedStyle(copy).animationName)
  expect(await effect()).toBe('none')
  await page.getByRole('button', { name: 'Vue éclatée' }).click()
  await expect(page.locator('.story-copy h2')).toContainText('par pièce')
  expect(await effect()).toBe('appear')
})

test('préfère les images fixes à un rendu 3D sans carte graphique', async ({ browser, baseURL }) => {
  const page = await browser.newPage({ baseURL })
  await page.addInitScript(() => {
    const { getParameter } = WebGL2RenderingContext.prototype
    WebGL2RenderingContext.prototype.getParameter = function (name) {
      return name === 37446 ? 'ANGLE (Google, SwiftShader Device)' : getParameter.call(this, name)
    }
  })
  await page.goto('')
  await expect(story(page)).toHaveAttribute('data-status', 'unsupported')
  await expect(page.getByRole('img', { name: /Monoplace C–01/ })).toBeVisible()
  await page.close()
})

test('raconte la même histoire sans WebGL, sans télécharger la 3D', async ({ page }) => {
  await page.addInitScript(() => {
    const { getContext } = HTMLCanvasElement.prototype
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
      return kind.startsWith('webgl') ? null : (getContext as Function).call(this, kind, ...rest)
    } as typeof getContext
  })
  const heavy: string[] = []
  page.on('request', (request) => /\.glb$|Stage-/.test(request.url()) && heavy.push(request.url()))
  const problems = watch(page)
  await page.goto('')
  await expect(story(page)).toHaveAttribute('data-status', 'unsupported')
  const seen = new Set<string>()
  const next = page.getByRole('button', { name: 'Suite' })
  for (let i = 0; i < 11; i++) {
    const image = page.getByRole('img', { name: /Monoplace C–01/ })
    await expect.poll(() => image.evaluate((img) => (img as HTMLImageElement).naturalWidth)).toBe(1200)
    seen.add((await story(page).getAttribute('data-chapter'))!)
    await next.press('Enter')
  }
  expect(seen.size).toBe(11)
  await expect(next).toBeFocused()
  expect(heavy).toEqual([])
  expect(problems).toEqual([])
})

test('avance pas à pas quand les mouvements sont réduits', { tag: '@3d' }, async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await countDraws(page)
  await open(page)
  await expect(story(page)).toHaveAttribute('data-mode', 'steps')
  expect(await story(page).evaluate((track) => track.clientHeight / innerHeight)).toBeLessThan(1.6)
  await page.getByRole('button', { name: 'Suite' }).press('Enter')
  await chapter(page, 'avant')
  expect(await page.evaluate(() => scrollY)).toBe(0)
  const running = await page.evaluate(() => document.getAnimations().filter((animation) => animation.playState === 'running' && Number(animation.effect?.getComputedTiming().duration) > 10).length) // prettier-ignore
  expect(running).toBe(0)
})
