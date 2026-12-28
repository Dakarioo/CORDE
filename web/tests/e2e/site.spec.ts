import { expect, test } from '@playwright/test'
import { STATIC_ROUTES } from '../../src/app/routes'
import { watch } from './watch'

test.describe('GitHub Pages', () => {
  test('sert chaque page fixe avec un statut 200 et son titre', async ({ request }) => {
    for (const { path, title } of STATIC_ROUTES) {
      const response = await request.get(path)
      expect(response.status(), path).toBe(200)
      expect(await response.text()).toContain(`<title>${title} · CORDE</title>`)
    }
  })
  test('ouvre une fiche partagée dans une session neuve, avec ses paramètres, puis la recharge', async ({ page }) => {
    for (const [path, title, name] of [
      ['pilotes/drv_okonjo?saison=2042', 'Dara Okonjo · CORDE', 'Dara Okonjo'],
      ['ecuries/con_halcyon?saison=2041', 'Halcyon · CORDE', 'Halcyon'],
      ['grands-prix/2043/evt_20430628?vue=rythme', 'Grand Prix de Port-Lumière 2043 · CORDE', 'Port-Lumière'],
    ]) {
      const response = await page.goto(path)
      expect(response!.status(), path).toBe(200)
      for (const visit of ['ouverture', 'rechargement']) {
        await expect(page.getByRole('heading', { level: 1 }), visit).toContainText(name)
        await expect(page, visit).toHaveTitle(title)
        expect(new URL(page.url()).search, visit).toBe(path.slice(path.indexOf('?')))
        await page.reload()
      }
    }
  })
  test('annonce une adresse inconnue par un vrai statut 404 et une page utile', async ({ page }) => {
    const response = await page.goto('pilotes/drv_inconnu')
    expect(response!.status()).toBe(404)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Sortie de piste/)
    await page.getByRole('link', { name: 'Retour au Paddock' }).click()
    await expect(page).toHaveTitle('Le Paddock · CORDE')
  })
  test('ne sort jamais du sous-chemin du dépôt', async ({ page, baseURL }) => {
    const outside: string[] = []
    page.on('request', (request) => {
      const { origin, pathname, protocol } = new URL(request.url())
      if (protocol.startsWith('http') && (origin !== new URL(baseURL!).origin || !pathname.startsWith('/CORDE/')))
        outside.push(request.url())
    })
    for (const path of ['', 'paddock', 'telemetrie']) {
      await page.goto(path)
      await page.waitForLoadState('networkidle')
      for (const href of await page
        .locator('a[href^="/"]')
        .evaluateAll((all) => all.map((a) => a.getAttribute('href')!)))
        expect(href).toMatch(/^\/CORDE(\/|$)/)
    }
    expect(outside).toEqual([])
  })
  test('n’a aucun lien interne mort', async ({ page, baseURL }) => {
    const seen = new Set<string>()
    for (const { path } of STATIC_ROUTES) {
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
      await expect(page.locator('.loading')).toHaveCount(0)
      for (const href of await page
        .locator('main a[href^="/CORDE/"]')
        .evaluateAll((all) => all.map((a) => a.getAttribute('href')!)))
        seen.add(href)
    }
    expect(seen.size).toBeGreaterThan(40)
    // Une adresse par famille et par page suffit : toutes partagent le même code, seules les données changent.
    const families = new Map([...seen].map((href) => [href.replace(/\d+|_\w+/g, '#'), href]))
    for (const href of families.values()) {
      expect((await page.goto(new URL(href, baseURL).href))!.status(), href).toBe(200)
      await expect(page.getByRole('heading', { level: 1 }), href).toHaveCount(1)
      await expect(page.getByRole('heading', { level: 1 }), href).not.toContainText('Sortie de piste')
      await expect(page.getByRole('alert'), href).toHaveCount(0)
    }
  })
})

test('affiche toujours l’origine fictive des données', async ({ page }) => {
  for (const path of ['', 'paddock', 'telemetrie']) {
    await page.goto(path)
    await expect(page.locator('header .mode')).toHaveText('Démonstration')
    await expect(page.getByRole('contentinfo')).toContainText('fictif')
  }
})

test('navigue au clavier, déplace le focus et revient en arrière', async ({ page, browserName }) => {
  await page.goto('paddock')
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
  // Réglage d'origine de WebKit : Tab saute les liens. Le lien reçoit donc le focus directement dans ce moteur.
  const skip = page.getByRole('link', { name: 'Aller au contenu' })
  if (browserName === 'webkit') await skip.focus()
  else await page.keyboard.press('Tab')
  await expect(skip).toBeFocused()
  await expect(skip).toBeInViewport()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#contenu$/)
  await page
    .getByRole('navigation', { name: 'Navigation principale' })
    .getByRole('link', { name: 'Stratégies' })
    .press('Enter')
  await expect(page).toHaveTitle('Stratégies · CORDE')
  await expect(page.getByRole('main')).toBeFocused()
  await page.goBack()
  await expect(page).toHaveTitle('Le Paddock · CORDE')
})

test('ouvre et ferme le menu du téléphone au clavier', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('paddock')
  const menu = page.getByRole('button', { name: 'Ouvrir le menu' })
  await menu.press('Enter')
  const link = page.getByRole('navigation', { name: 'Navigation principale' }).getByRole('link', { name: 'Écuries' })
  await expect(link).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(link).toBeHidden()
  await expect(menu).toBeFocused()
  await menu.click()
  await link.click()
  await expect(page).toHaveTitle('Écuries · CORDE')
  await expect(link).toBeHidden()
})

test('garde chaque lettre d’une recherche tapée vite', async ({ page }) => {
  await page.goto('pilotes')
  const field = page.getByRole('searchbox', { name: 'Chercher un pilote' })
  await field.pressSequentially('elise')
  await expect(field).toHaveValue('elise')
  await expect(page.getByRole('table').first().getByRole('rowheader')).toHaveText(['Élise Marchetti'])
  await expect(page).toHaveURL(/recherche=elise/)
})

test('partage une sélection par son adresse', async ({ page, context }) => {
  await page.goto('pilotes/duel')
  await page.getByRole('combobox', { name: 'Pilote B' }).first().selectOption('drv_benkacem')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Marchetti face à Benkacem')
  const other = await context.newPage()
  await other.goto(page.url())
  await expect(other.getByRole('heading', { level: 1 })).toContainText('Marchetti face à Benkacem')
})

test('synchronise le curseur de télémétrie sur tous les canaux', async ({ page }) => {
  const problems = watch(page)
  await page.goto('telemetrie')
  const charts = page.locator('.figure .plot')
  await charts.first().scrollIntoViewIfNeeded()
  const box = (await charts.first().boundingBox())!
  await page.mouse.move(box.x + box.width * 0.6, box.y + box.height / 2)
  const values = () =>
    page.getByRole('slider').evaluateAll((all) => all.map((input) => (input as HTMLInputElement).value))
  const pointed = await values()
  expect(pointed.length).toBe(5)
  expect(new Set(pointed).size).toBe(1)
  await page.getByRole('slider').first().focus()
  await page.keyboard.press('ArrowRight')
  await expect.poll(async () => new Set(await values()).size).toBe(1)
  expect(await values()).not.toEqual(pointed)
  expect(problems).toEqual([])
})

test('isole un fichier en panne et le recharge à la demande', async ({ page }) => {
  let down = true
  await page.route(/\/R\/pace\.json/, (route) => (down ? route.fulfill({ status: 503 }) : route.continue()))
  await page.goto('grands-prix/2043/evt_20430628?vue=rythme')
  await expect(page.getByRole('alert')).toContainText('Donnée indisponible')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Port-Lumière')
  down = false
  await page.getByRole('button', { name: 'Réessayer' }).click()
  await expect(page.getByRole('heading', { name: 'Rythme de course' })).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('prend la nouvelle version quand le site est republié pendant la visite', async ({ page }) => {
  let missing = 0
  await page.goto('mentions')
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
  await page.route(/\/assets\/History-[^/]+\.js/, (route) =>
    missing++ ? route.continue() : route.fulfill({ status: 404 }),
  )
  await page.getByRole('contentinfo').getByRole('link', { name: 'Histoire' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Histoire')
  await expect(page).toHaveURL(/\/histoire\/?$/)
  expect(missing).toBeGreaterThan(1)
})

test('reste navigable quand un fichier de code manque pour de bon', async ({ page }) => {
  await page.route(/\/assets\/(History|manifest\.schema)-[^/]+\.js/, (route) => route.fulfill({ status: 404 }))
  await page.goto('histoire')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Arrêt imprévu')
  await page.getByRole('navigation', { name: 'Navigation principale' }).getByRole('link', { name: 'Paddock' }).click()
  await expect(page.getByRole('main').getByRole('alert')).toContainText('Donnée indisponible')
  await page.getByRole('link', { name: 'CORDE, accueil' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('le sport automobile')
})

test('refuse une version de contrat inconnue sans casser la page', async ({ page }) => {
  await page.route(/\/manifest\.json/, async (route) => {
    const manifest = await (await route.fetch()).json()
    await route.fulfill({ json: { ...manifest, schema_version: '2.0.0' } })
  })
  await page.goto('paddock')
  await expect(page.getByRole('main').getByRole('alert')).toContainText('Donnée indisponible')
  await expect(page.getByRole('navigation', { name: 'Navigation principale' })).toBeVisible()
})

test('ne relit pas un fichier déjà chargé', async ({ page }) => {
  const read: string[] = []
  page.on('request', (request) => request.url().includes('.json') && read.push(request.url()))
  await page.goto('pilotes')
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
  const menu = page.getByRole('navigation', { name: 'Navigation principale' })
  await menu.getByRole('link', { name: 'Écuries' }).click()
  await expect(page).toHaveTitle('Écuries · CORDE')
  await menu.getByRole('link', { name: 'Pilotes' }).click()
  await expect(page).toHaveTitle('Pilotes · CORDE')
  await page.waitForLoadState('networkidle')
  expect(new Set(read).size).toBe(read.length)
})
