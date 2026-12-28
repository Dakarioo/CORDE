import { defineConfig, devices } from '@playwright/test'

const url = 'http://127.0.0.1:4180/CORDE/'
const desktop = { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } }

/** Sur un poste, Chrome dessine avec la vraie carte graphique. En intégration, Playwright dessine par logiciel. */
const channel = process.env.CI ? undefined : 'chrome'

/** Tests sur le site construit, servi comme le ferait GitHub Pages. `npm run build` d'abord. */
export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  workers: process.env.CI ? 2 : 4,
  timeout: process.env.CI ? 240_000 : 60_000,
  expect: { timeout: process.env.CI ? 30_000 : 10_000 },
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: url, channel, locale: 'fr-FR', trace: 'retain-on-failure' },
  webServer: { command: 'node scripts/serve-pages.mjs', url, reuseExistingServer: false },
  projects: [
    { name: 'bureau', use: desktop },
    { name: 'portable', use: { ...desktop, viewport: { width: 1180, height: 720 } }, testMatch: 'pages.spec.ts' },
    { name: 'tablette', use: { ...desktop, viewport: { width: 834, height: 1112 }, hasTouch: true }, testMatch: 'pages.spec.ts' }, // prettier-ignore
    { name: 'telephone', use: devices['Pixel 7'], testMatch: ['pages.spec.ts', 'story.spec.ts'] },
  ],
})
