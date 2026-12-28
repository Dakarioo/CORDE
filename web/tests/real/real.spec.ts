import AxeBuilder from '@axe-core/playwright'
import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import { STATIC_ROUTES } from '../../src/app/routes'
import type { DriversIndexKind, ManifestKind, SeasonKind, SeasonsIndexKind } from '../../src/types/contracts'
import { watch } from '../e2e/watch'

/**
 * Le site avec des données réelles : poste local, répétition ou exports autorisés. Aucun nom ni aucune valeur n'est écrit
 * ici. Les adresses se déduisent des exports servis, et un détail absent doit dire pourquoi il l'est.
 */
async function exported(request: APIRequestContext) {
  for (const root of ['data/v1/', 'data/local/']) {
    const read = async <T>(path: string): Promise<T> => (await request.get(root + path)).json()
    const found = await request.get(`${root}manifest.json`)
    if (!found.ok() || !found.headers()['content-type']?.includes('json')) continue
    const manifest: ManifestKind = await found.json()
    const { seasons } = await read<SeasonsIndexKind>('seasons/index.json')
    const last = [...seasons].sort((a, b) => a.season - b.season).findLast((entry) => entry.finished > 0)!
    const season = await read<SeasonKind>(`seasons/${last.season}/season.json`)
    const { drivers } = await read<DriversIndexKind>('drivers/index.json')
    return { root, manifest, season, drivers }
  }
  throw new Error('Aucune donnée réelle servie à cette adresse')
}

async function ready(page: Page, path: string) {
  await page.goto(path)
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
  await expect(page.locator('.loading')).toHaveCount(0, { timeout: 30_000 })
}

test('chaque page fixe s’affiche, sans erreur ni donnée fictive', async ({ page }) => {
  test.setTimeout(120_000)
  const problems = watch(page)
  for (const path of ['', ...STATIC_ROUTES.map((route) => route.path)]) {
    await ready(page, path)
    await expect(page.locator('.failure[role=alert]'), path).toHaveCount(0)
    await expect(page.locator('body'), path).not.toContainText('Simulation CORDE')
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), path).toBeLessThanOrEqual(0)
  }
  expect(problems).toEqual([])
})

test('un pilote, une écurie, un duel et chaque vue du dernier Grand Prix', async ({ page, request }) => {
  test.setTimeout(120_000)
  const { manifest, season } = await exported(request)
  const problems = watch(page)
  const [first, second] = season.driver_standings
  await ready(page, `pilotes/${first.driver_id}?saison=${season.season}`)
  await ready(page, `ecuries/${season.constructor_standings[0].constructor_id}?saison=${season.season}`)
  await ready(page, `pilotes/duel?saison=${season.season}&a=${first.driver_id}&b=${second.driver_id}`)
  const event = season.events.findLast((entry) => entry.sessions.includes('R')) ?? season.events[0]
  const root = `grands-prix/${season.season}/${event.event_id}`
  for (const view of ['resultats', 'qualifications', 'rythme', 'strategies', 'secteurs', 'circuit']) {
    await ready(page, `${root}?vue=${view}`)
    await expect(page.locator('.failure[role=alert]'), view).toHaveCount(0)
  }
  const isDetailed = manifest.partitions.length > 0
  if (isDetailed) await expect(page.locator('.figure, table').first()).toBeVisible()
  else await expect(page.getByText('n’a pas autorisé sa mise en ligne')).toBeVisible()
  expect(problems).toEqual([])
})

test('un détail retenu se dit non autorisé, un détail publié s’affiche', async ({ page, request }) => {
  const { manifest } = await exported(request)
  const kinds = new Set(manifest.files.map((file) => file.kind))
  const problems = watch(page)
  for (const [path, kind] of [
    ['telemetrie', 'telemetry_index'],
    ['strategies', 'strategy'],
  ] as const) {
    await ready(page, path)
    const refusal = page.getByText('Donnée non autorisée')
    if (kinds.has(kind)) {
      await expect(refusal, path).toHaveCount(0)
      await expect(page.locator('.figure').first(), path).toBeVisible()
    } else await expect(refusal.first(), path).toBeVisible()
  }
  expect(problems).toEqual([])
})

test('les sources, les dates et les licences sont affichées', async ({ page, request }) => {
  const { manifest } = await exported(request)
  await ready(page, 'methode')
  const section = page.locator('#sources')
  const names = new Set(manifest.attribution.flatMap((text) => ['Jolpica', 'OpenF1'].filter((name) => text.toLowerCase().includes(name.toLowerCase())))) // prettier-ignore
  expect(names.size).toBeGreaterThan(0)
  const shown = section.getByRole('table', { name: 'Fournisseurs des données affichées' })
  for (const name of names) await expect(shown).toContainText(name)
  await expect(shown).toContainText(manifest.licence)
  await expect(section).toContainText('indépendant et non officiel')
  await expect(page.locator('.foot')).toContainText(manifest.attribution[0])
})

test('la page des sources et la page d’un pilote restent accessibles', async ({ page, request }) => {
  const { drivers } = await exported(request)
  for (const path of ['methode', 'telemetrie', `pilotes/${drivers[0].driver_id}`]) {
    await ready(page, path)
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze() // prettier-ignore
    expect(violations.map(({ id, nodes }) => `${path} ${id} : ${nodes.map((node) => node.target).join(' | ')}`)).toEqual([]) // prettier-ignore
  }
})
