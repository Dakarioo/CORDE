import { defineConfig, devices } from '@playwright/test'

/** Adresse du site à tester. Sans `CORDE_SITE`, le site construit, servi comme le ferait GitHub Pages. */
const live = process.env.CORDE_SITE
const local = 'http://127.0.0.1:4180/CORDE/'

/** Sur un poste, Chrome dessine avec la vraie carte graphique. En intégration, Playwright dessine par logiciel. */
const chrome = { ...devices['Desktop Chrome'], channel: process.env.CI ? undefined : 'chrome' }
const desktop = { ...chrome, viewport: { width: 1440, height: 900 } }
const firefox = { ...devices['Desktop Firefox'], viewport: { width: 1440, height: 900 } }
const webkit = { ...devices['Desktop Safari'], viewport: { width: 1440, height: 900 } }

/**
 * Données réelles : essais à part, sans nom ni valeur attendus. Ils se lancent sur le poste (`npm run dev:local` ou une
 * répétition), ou après la mise en ligne d'exports autorisés. Jamais sur la démonstration.
 */
const real = [
  { name: 'reel', testDir: 'tests/real', use: desktop },
  { name: 'reel-telephone', testDir: 'tests/real', use: { ...devices['Pixel 7'], channel: chrome.channel } },
]

/**
 * `npm run build` d'abord. Chaque moteur parcourt les pages, les interactions et le récit. Les projets WebKit utilisent
 * le moteur de Safari, pas Safari : ils ne remplacent pas un essai sur un appareil Apple.
 */
export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  workers: process.env.CI ? 2 : 4,
  timeout: process.env.CI ? 240_000 : 60_000,
  expect: { timeout: process.env.CI ? 30_000 : 10_000 },
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: live ?? local, locale: 'fr-FR', trace: 'retain-on-failure' },
  webServer: live ? undefined : { command: 'node scripts/serve-pages.mjs', url: local, reuseExistingServer: false },
  projects: process.env.CORDE_REAL
    ? real
    : [
        { name: 'bureau', use: desktop },
        { name: 'portable', use: { ...desktop, viewport: { width: 1180, height: 720 } }, testMatch: 'pages.spec.ts' },
        { name: 'tablette', use: { ...desktop, viewport: { width: 834, height: 1112 }, hasTouch: true }, testMatch: 'pages.spec.ts' }, // prettier-ignore
        { name: 'telephone', use: { ...devices['Pixel 7'], channel: chrome.channel }, testMatch: ['pages.spec.ts', 'story.spec.ts'] }, // prettier-ignore
        { name: 'firefox', use: firefox, testIgnore: 'a11y.spec.ts' },
        { name: 'webkit', use: webkit, testIgnore: 'a11y.spec.ts' },
        { name: 'webkit-iphone', use: devices['iPhone 15'], testMatch: ['pages.spec.ts', 'story.spec.ts'] },
        { name: 'webkit-ipad', use: devices['iPad Pro 11'], testMatch: 'pages.spec.ts' },
      ],
})
