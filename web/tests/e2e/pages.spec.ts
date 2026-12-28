import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'
import { STATIC_ROUTES } from '../../src/app/routes'
import { watch } from './watch'

const EVENT = 'grands-prix/2043/evt_20430628'
const DEEP = [
  EVENT,
  ...['qualifications', 'rythme', 'strategies', 'secteurs', 'circuit'].map((tab) => `${EVENT}?vue=${tab}`),
  'grands-prix?vue=circuits',
  'pilotes?vue=periode',
  'pilotes/drv_marchetti',
  'pilotes/duel?a=drv_marchetti&b=drv_okonjo',
  'ecuries/con_halcyon',
  'telemetrie?session=R',
  'adresse-inconnue',
]

for (const path of ['', ...STATIC_ROUTES.map((page) => page.path), ...DEEP])
  test(`/${path} : contenu, largeur et accessibilité`, async ({ page }, { project }) => {
    const problems = watch(page)
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
    await expect(page.locator('.loading')).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0)
    // Largeur et contenu sur les quatre formats ; les règles d'accessibilité sur les deux extrêmes suffisent.
    if (project.name === 'bureau' || project.name === 'telephone') {
      const { violations } = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'])
        .analyze()
      expect(violations.map(({ id, nodes }) => `${id} : ${nodes.map((node) => node.target).join(' | ')}`)).toEqual([])
    }
    expect(problems).toEqual([])
  })
