import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { WITHHELD } from '../../src/data/mode'
import type { SeasonKind, SeasonResultsKind } from '../../src/types/contracts'
import { demo } from './read'
import { visit } from './render'
import { replies } from './setup'

/**
 * Site limité aux résultats officiels, comme avec F1DB seule. Le championnat fictif est relu sans ses fichiers détaillés :
 * un Grand Prix perd ses séances, et la saison gagne les champs que porte une source de résultats.
 */
const EVENT = 'evt_20430628'
const PAGE = `/grands-prix/2043/${EVENT}`
const DETAILED = ['event', 'race_results', 'qualifying_results', 'race_pace', 'laps', 'strategy', 'telemetry_index']
const kinds = WITHHELD as Set<string>
const plain = (text: string | null) => (text ?? '').replace(/\s/g, ' ')

function officialSeason(edit: (results: SeasonResultsKind) => void = () => undefined) {
  const season = demo('season', 'seasons/2043/season.json') as SeasonKind
  for (const event of season.events) event.sessions = []
  const results = demo('season_results', 'seasons/2043/results.json') as SeasonResultsKind
  const race = results.sessions.find((entry) => entry.event_id === EVENT && entry.session === 'R')!.results
  race.forEach((row, i) => Object.assign(row, { status: 'Finished', laps: 60, total_time_ms: 5_400_000 + 1500 * i, fastest_lap_ms: 80_000 + i })) // prettier-ignore
  Object.assign(race[1], { grid: 0 })
  Object.assign(race[2], { grid: null })
  Object.assign(race[3], { status: 'Lapped', laps: 59, total_time_ms: null })
  Object.assign(race.at(-1)!, { status: 'Gearbox', laps: 12, total_time_ms: null, finish: 'R', outcome: 'retired' })
  const ids = race.map((row) => [row.driver_id, row.constructor_id])
  results.qualifying = [{ event_id: EVENT, results: ids.map(([driver_id, constructor_id], i) => ({ position: i + 1, driver_id, constructor_id, phases_ms: [81_000 + i, i < 5 ? 80_500 + 10 * i : null, null], gap_pct: 0.1 * i })) }] // prettier-ignore
  results.pit_stops = [{ event_id: EVENT, stops: [
    { driver_id: ids[0][0], stop: 1, lap: 20, pit_lane_ms: 22_400 },
    { driver_id: ids[0][0], stop: 2, lap: 41, pit_lane_ms: 900_000 },
    { driver_id: ids[1][0], stop: 1, lap: 22, pit_lane_ms: null },
  ] }] // prettier-ignore
  edit(results)
  const manifest = demo('manifest', 'manifest.json')
  manifest.files = manifest.files.filter(({ kind }) => !DETAILED.includes(kind))
  replies.set('manifest.json', () => Response.json(manifest))
  replies.set('seasons/2043/season.json', () => Response.json(season))
  replies.set('seasons/2043/results.json', () => Response.json(results))
}

beforeEach(() => DETAILED.forEach((kind) => kinds.add(kind)))
afterEach(() => kinds.clear())

describe('Grand Prix connu par ses résultats officiels', () => {
  it('donne le classement sans inventer ce qui manque', async () => {
    officialSeason()
    await visit(PAGE)
    const rows = within(screen.getByRole('table', { name: 'Classement de la course' }))
      .getAllByRole('row')
      .slice(1)
    const cells = (i: number) =>
      within(rows.at(i)!)
        .getAllByRole('cell')
        .map((cell) => plain(cell.textContent))
    expect(cells(0)).toContain('1:30:00,000')
    expect(cells(1)).toEqual(expect.arrayContaining(['Stands', '+1,500 s']))
    expect(cells(2)).toContain('n. d.')
    expect(cells(3)).toContain('+1 tour')
    expect(cells(-1)).toEqual(expect.arrayContaining(['Abandon', 'Boîte de vitesses']))
    expect(screen.getByRole('main').textContent).not.toMatch(/undefined|NaN|\bnull\b|drv_|con_|evt_/)
  })
  it('dit ce qui n’est pas autorisé, même quand l’adresse le demande', async () => {
    officialSeason()
    await visit(`${PAGE}?vue=rythme`)
    expect(screen.getByRole('table', { name: 'Classement de la course' })).toBeTruthy()
    expect(screen.getByText('Donnée non autorisée')).toBeTruthy()
    expect(screen.getByRole('main').textContent).toContain('Sont concernés : le rythme')
    expect(screen.queryByRole('button', { name: 'Rythme' })).toBeNull()
  })
  it('montre les qualifications et les arrêts, sans classer un arrêt de quinze minutes', async () => {
    officialSeason()
    await visit(`${PAGE}?vue=qualifications`)
    expect(plain(screen.getByRole('list', { name: 'Écarts en qualifications' }).textContent)).toContain('1:20,500 en Q2') // prettier-ignore
    const stops = await (async () => {
      document.body.replaceChildren()
      await visit(`${PAGE}?vue=arrets`)
      return within(screen.getByRole('list', { name: 'Passage le plus court de chaque pilote' })).getAllByRole('listitem') // prettier-ignore
    })()
    expect(plain(stops[0].textContent)).toMatch(/2 passages, tours 20, 41.*22,4 s/)
    expect(plain(stops[1].textContent)).toMatch(/1 passage, tour 22.*n\. d\./)
  })
  it('n’a pas d’onglet pour une séance absente des données', async () => {
    officialSeason((results) => {
      results.qualifying = []
      results.pit_stops = []
    })
    await visit(PAGE)
    const tabs = screen.getByRole('group', { name: 'Résultats de ce Grand Prix' })
    expect(within(tabs).getAllByRole('button').map((tab) => tab.textContent)).toEqual(['Résultats', 'Circuit']) // prettier-ignore
  })
  it('s’ouvre depuis le calendrier', async () => {
    officialSeason()
    const { router } = await visit('/grands-prix?saison=2043')
    await userEvent.setup().click(screen.getByRole('link', { name: /Port-Lumière/ }))
    expect(router.state.location.pathname).toBe(PAGE)
  })
})

describe('pages sans rythme de course', () => {
  it('retirent les onglets et les colonnes qui seraient toujours vides', async () => {
    officialSeason()
    await visit('/histoire')
    const history = screen.getByRole('main')
    expect(within(history).queryByRole('button', { name: 'Rythme' })).toBeNull()
    expect(within(history).queryByRole('columnheader', { name: 'Détaillées' })).toBeNull()
    expect(within(history).getAllByRole('button', { name: 'Qualifications' }).length).toBe(2)
    document.body.replaceChildren()
    await visit('/pilotes/drv_marchetti')
    expect(screen.queryByRole('columnheader', { name: 'Rythme relatif' })).toBeNull()
  })
  it('comparent deux pilotes avec les temps officiels des qualifications', async () => {
    officialSeason()
    const [first, second] = (demo('season_results', 'seasons/2043/results.json') as SeasonResultsKind).sessions.find((entry) => entry.event_id === EVENT && entry.session === 'R')!.results // prettier-ignore
    await visit(`/pilotes/duel?saison=2043&a=${first.driver_id}&b=${second.driver_id}`)
    const figure = screen.getByRole('figure', { name: 'Temps de qualifications' })
    expect(plain(figure.textContent)).toContain('Médiane : +0,01 % sur 1 course')
    expect(screen.queryByRole('figure', { name: 'Rythme de course' })).toBeNull()
  })
})

describe('saison dont seul le calendrier est connu', () => {
  /** Entre la publication d'un calendrier et la première course : aucun pilote, aucun classement, aucun autre fichier. */
  beforeEach(() => {
    const index = demo('seasons_index', 'seasons/index.json')
    index.seasons.push({ ...index.seasons[0], season: 2044, events: 8, finished: 0, detailed: 0, is_complete: false, leading_driver_id: null, leading_constructor_id: null }) // prettier-ignore
    const season = demo('season', 'seasons/2043/season.json') as SeasonKind
    const events = season.events.map((event) => ({ ...event, sessions: [], event_id: event.event_id.replace('2043', '2044') })) // prettier-ignore
    const bare = { ...season, season: 2044, events, drivers: [], constructors: [], driver_standings: [], constructor_standings: [] } // prettier-ignore
    const results = { ...demo('season_results', 'seasons/2043/results.json'), season: 2044, sessions: [] }
    const manifest = demo('manifest', 'manifest.json')
    for (const name of ['season', 'results'])
      manifest.files.push({ ...manifest.files.find(({ path }) => path === `seasons/2043/${name}.json`)!, path: `seasons/2044/${name}.json` }) // prettier-ignore
    replies.set('manifest.json', () => Response.json(manifest))
    replies.set('seasons/index.json', () => Response.json(index))
    replies.set('seasons/2044/season.json', () => Response.json(bare))
    replies.set('seasons/2044/results.json', () => Response.json(results))
  })
  it('se lit dans le calendrier, avec ses Grands Prix à venir', async () => {
    await visit('/grands-prix?saison=2044')
    expect(screen.getByRole('heading', { name: /Saison 2044/ })).toBeTruthy()
    expect(screen.getAllByText('À venir')).toHaveLength(8)
    document.body.replaceChildren()
    await visit('/grands-prix/2044/evt_20440628')
    expect(screen.getByRole('main').textContent).toContain('n’est pas publié')
  })
  it.each(['/paddock', '/pilotes', '/ecuries', '/pilotes/duel', '/strategies', '/telemetrie'])(
    'laisse %s sur la dernière saison courue',
    async (path) => {
      await visit(`${path}?saison=2044`)
      expect(screen.queryByRole('alert')).toBeNull()
      expect(screen.queryByRole('option', { name: /2044/ })).toBeNull()
      expect(screen.getAllByRole('option', { name: /2043/ }).length).toBeGreaterThan(0)
    },
  )
})
