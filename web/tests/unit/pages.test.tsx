import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { STATIC_ROUTES } from '../../src/app/routes'
import { demo } from './read'
import { settled, visit } from './render'
import { replies } from './setup'

const EVENT = '/grands-prix/2043/evt_20430628'
const PAGES: [string, string, number][] = [
  ['/paddock', 'Le Paddock', 3],
  ['/grands-prix', 'Grands Prix', 0],
  ['/grands-prix?vue=circuits', 'Grands Prix', 1],
  [EVENT, 'Port-Lumière', 1],
  [`${EVENT}?vue=qualifications`, 'Port-Lumière', 1],
  [`${EVENT}?vue=rythme`, 'Port-Lumière', 3],
  [`${EVENT}?vue=strategies`, 'Port-Lumière', 3],
  [`${EVENT}?vue=secteurs`, 'Port-Lumière', 1],
  [`${EVENT}?vue=circuit`, 'Port-Lumière', 1],
  ['/pilotes', 'Pilotes', 1],
  ['/pilotes?vue=periode', 'Pilotes', 0],
  ['/pilotes/drv_marchetti', 'Élise Marchetti', 3],
  ['/pilotes/duel?a=drv_marchetti&b=drv_okonjo', 'Marchetti face à Okonjo', 4],
  ['/ecuries', 'Écuries', 3],
  ['/ecuries/con_halcyon', 'Halcyon', 3],
  ['/telemetrie', 'Laboratoire de télémétrie', 2],
  ['/telemetrie?session=R', 'Laboratoire de télémétrie', 2],
  ['/strategies', 'Stratégies', 4],
  ['/histoire', 'Histoire et tendances', 2],
  ['/methode', 'Méthode', 0],
]
const leaks = /undefined|NaN|\[object|\bnull\b|drv_|con_|cir_|evt_/

describe.each(PAGES)('%s', (address, title, figures) => {
  it('affiche un vrai contenu, dont chaque graphique est documenté', async () => {
    await visit(address)
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain(title)
    const main = screen.getByRole('main')
    expect(main.textContent!.length).toBeGreaterThan(400)
    expect(main.textContent).not.toMatch(leaks)
    const found = screen.queryAllByRole('figure')
    expect(found.length).toBeGreaterThanOrEqual(figures)
    for (const figure of found) {
      const name = within(figure).getAllByRole('heading')[0].textContent!
      expect(figure.querySelector('.figure-unit')!.textContent!.length, `unité de ${name}`).toBeGreaterThan(3)
      expect(figure.querySelector('footer')!.textContent, `source et périmètre de ${name}`).toMatch(
        /.{6,}\. Source : Simulation CORDE, données du 14 septembre 2043\./,
      )
      fireEvent.click(within(figure).getByRole('button', { name: /^Tableau/ }))
      const tables = within(figure).getAllByRole('table')
      expect(within(tables.at(-1)!).getAllByRole('row').length, `tableau de ${name}`).toBeGreaterThan(1)
      await act(async () => fireEvent.click(within(figure).getByRole('button', { name: /^Méthode/ })))
      expect(figure.querySelector('.figure-panel')!.textContent!.length, `méthode de ${name}`).toBeGreaterThan(60)
      expect(figure.textContent).not.toMatch(leaks)
    }
  })
})

describe('navigation', () => {
  it('mène à chaque page depuis le menu', async () => {
    const { router } = await visit('/')
    for (const { path, nav } of STATIC_ROUTES.filter((page) => page.nav)) {
      const menu = screen.getByRole('navigation', { name: 'Navigation principale' })
      // `act` attend la page chargée à la demande. Le vrai clic est vérifié dans Chrome, tests/e2e/site.spec.ts.
      await act(async () => within(menu).getByRole('link', { name: nav }).click())
      await waitFor(() => expect(router.state.location.pathname).toBe(`/${path}`))
      await waitFor(() => expect(document.activeElement).toBe(screen.getByRole('main')), { timeout: 4000 })
      await settled()
      expect(document.title).toMatch(/.+ · CORDE$/)
    }
  })
  it.each([
    '/nulle-part',
    '/pilotes/drv_inconnu',
    '/ecuries/con_inconnue',
    '/grands-prix/1999/evt_x',
    '/grands-prix/2043/evt_x',
  ])('répond proprement à %s', async (address) => {
    await visit(address)
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('Sortie de piste')
  })
  it('annonce un Grand Prix à venir sans inventer de résultat', async () => {
    await visit('/grands-prix/2043/evt_20431018')
    expect(screen.getByRole('main').textContent).toContain('n’est pas publié')
    expect(screen.queryByRole('table')).toBeNull()
  })
  it('affiche le récit et le Paddock à l’accueil, même sans WebGL', async () => {
    await visit('/')
    expect(document.querySelector('.story')!.getAttribute('data-status')).toBe('unsupported')
    expect(screen.getByRole('img', { name: /Monoplace C–01/ })).toBeTruthy()
    expect(screen.getByRole('heading', { level: 2, name: /Le Paddock/ })).toBeTruthy()
  })
})

describe('récit sans WebGL', () => {
  it('avance et recule pas à pas, sans perdre le focus', async () => {
    await visit('/')
    const user = userEvent.setup()
    const story = document.querySelector<HTMLElement>('.story')!
    const next = screen.getByRole('button', { name: 'Suite' })
    next.focus()
    for (const chapter of ['avant', 'habitacle', 'arriere', 'decomposition', 'pneus']) {
      await user.keyboard('{Enter}')
      expect(story.dataset.chapter).toBe(chapter)
      expect(document.activeElement).toBe(next)
    }
    expect(screen.getByRole('link', { name: /Explorer les stratégies/ }).getAttribute('href')).toBe('/strategies')
    await user.click(screen.getByRole('button', { name: 'Chapitre précédent' }))
    expect(story.dataset.chapter).toBe('decomposition')
  })
})

describe('sélections', () => {
  it('garde la saison et la paire dans l’adresse', async () => {
    const { search } = await visit('/pilotes/duel')
    const user = userEvent.setup()
    await user.selectOptions(screen.getAllByRole('combobox', { name: 'Pilote B' })[0], 'drv_benkacem')
    await settled()
    expect(search().get('a')).toBe('drv_marchetti')
    expect(search().get('b')).toBe('drv_benkacem')
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('Marchetti face à Benkacem')
    await user.selectOptions(screen.getByRole('combobox', { name: 'Saison' }), '2042')
    await settled()
    expect(search().get('saison')).toBe('2042')
    expect(search().get('b')).toBeNull()
  })
  it('échange les deux pilotes quand on choisit deux fois le même', async () => {
    const { search } = await visit('/pilotes/duel?a=drv_marchetti&b=drv_benkacem')
    await userEvent.selectOptions(screen.getAllByRole('combobox', { name: 'Pilote A' })[0], 'drv_benkacem')
    await settled()
    expect([search().get('a'), search().get('b')]).toEqual(['drv_benkacem', 'drv_marchetti'])
  })
  it('ne lit les fichiers de course d’un duel qu’à la demande', async () => {
    await visit('/pilotes/duel?a=drv_marchetti&b=drv_benkacem')
    const before = (fetch as unknown as { mock: { calls: unknown[] } }).mock.calls.length
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Calculer depuis 12 fichiers/ })))
    await settled()
    expect((fetch as unknown as { mock: { calls: unknown[] } }).mock.calls.length - before).toBe(12)
    expect(await screen.findByRole('heading', { name: 'Temps de qualifications' })).toBeTruthy()
  })
  it('cherche un pilote sans accent', async () => {
    await visit('/pilotes')
    const user = userEvent.setup()
    await user.type(screen.getByRole('searchbox'), 'elise')
    expect(screen.getByRole<HTMLInputElement>('searchbox').value).toBe('elise') // aucune lettre perdue
    const names = () => within(screen.getByRole('table', { name: /Bilan des pilotes/ })).getAllByRole('rowheader')
    await waitFor(() => expect(names().map((cell) => cell.textContent)).toEqual(['Élise Marchetti']))
    await user.clear(screen.getByRole('searchbox'))
    await user.type(screen.getByRole('searchbox'), 'zzz')
    expect(await screen.findByText('Aucun pilote trouvé')).toBeTruthy()
  })
})

describe('données manquantes et pannes', () => {
  it('dit qu’une séance manque au lieu d’afficher des zéros', async () => {
    await visit('/grands-prix/2041/evt_20410519?vue=qualifications')
    expect(screen.getByRole('main').textContent).toContain('Qualifications absentes.')
    expect(screen.queryByRole('figure')).toBeNull()
  })
  it('explique l’absence de télémétrie de course', async () => {
    replies.set('seasons/2041/evt_20410519/Q/telemetry/index.json', () => new Response(null, { status: 404 }))
    await visit('/telemetrie?saison=2041&gp=evt_20410519')
    expect(screen.getByText('Aucun tour publié pour cette séance')).toBeTruthy()
  })
  it('refuse l’écart progressif quand une distance est incohérente, garde les secteurs', async () => {
    const path = 'seasons/2043/evt_20430802/Q/telemetry/index.json'
    const index = demo('telemetry_index', path)
    index.laps[1].is_distance_consistent = false
    replies.set(path, () => Response.json(index))
    await visit('/telemetrie?saison=2043&gp=evt_20430802')
    const main = screen.getByRole('main').textContent!
    expect(main).toContain('Écart progressif non calculé.')
    expect(main).toContain('distance incohérente')
    expect(screen.queryByRole('heading', { name: 'Écart estimé le long du tour' })).toBeNull()
    expect(within(screen.getByRole('table', { name: 'Temps par secteur' })).getAllByRole('row')).toHaveLength(5)
  })
  it('isole une panne et permet de réessayer', async () => {
    replies.set('seasons/2043/evt_20430628/R/pace.json', () => new Response(null, { status: 503 }))
    await visit(`${EVENT}?vue=rythme`)
    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('Port-Lumière')
    expect(screen.getByRole('alert').textContent).toContain('Le fichier n’a pas pu être chargé.')
    replies.clear()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: /Réessayer/ })))
    await settled()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(await screen.findByRole('heading', { name: 'Rythme de course' })).toBeTruthy()
  })
  it('refuse d’afficher un fichier hors contrat', async () => {
    replies.set(
      'seasons/2043/teammates.json',
      () => new Response('{"kind":"season_teammates","schema_version":"1.2.0"}'),
    )
    await visit('/ecuries')
    expect(screen.getByRole('alert').textContent).toContain('ne respecte pas son contrat')
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Donnée indisponible')
  })
})

describe('télémétrie', () => {
  it('synchronise tous les canaux sur un seul curseur, au clavier compris', async () => {
    await visit('/telemetrie')
    const sliders = screen.getAllByRole<HTMLInputElement>('slider')
    expect(sliders.length).toBe(5)
    fireEvent.change(sliders[0], { target: { value: '200' } })
    for (const slider of sliders) expect(slider.value).toBe('200')
    expect(sliders[0].getAttribute('aria-valuetext')).toMatch(/m : .* km\/h|m : \w+ \d+/)
    const readout = document.querySelector('.readout')!.textContent!
    expect(readout).toMatch(/km\/h/)
    expect(readout).toMatch(/±/)
  })
  it('n’affiche jamais un écart sans dire qu’il est estimé', async () => {
    await visit('/telemetrie')
    expect(screen.getByRole('main').textContent).toMatch(/Écart estimé/)
    expect(screen.getByRole('main').textContent).toMatch(
      /la courbe peut s’écarter de \d+ ms au plus, en plus de la bande/,
    )
    expect(screen.getByRole('main').textContent).not.toMatch(/écart (exact|réel) le long/i)
  })
})
