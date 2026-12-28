import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { verify } from '../../src/data/contract'
import { duel } from '../../src/experiences/comparisons/duel'
import { compareLaps } from '../../src/experiences/telemetry/compare'
import type { Contracts } from '../../src/types/contracts'
import { localPublication } from '../../vite-plugins/data'

/**
 * Exports réels, sur le poste qui les a produits. Ailleurs, ce fichier ne teste rien : les données ne sont ni versionnées
 * ni publiables. Aucun nom ni aucune valeur n'est écrit ici, seulement des règles.
 */
const root = localPublication() ?? ''
const read = <K extends keyof Contracts>(path: string) =>
  JSON.parse(readFileSync(join(root, path), 'utf8')) as Contracts[K]

describe.skipIf(!root)('publication réelle de ce poste', () => {
  const files = root ? read<'manifest'>('manifest.json').files : []
  const paths = (kind: string) => files.filter((file) => file.kind === kind).map((file) => file.path)

  it('respecte les contrats, fichier par fichier', { timeout: 120_000 }, async () => {
    const problems: string[] = []
    for (const { path, kind } of files)
      await verify(kind as keyof Contracts, read(path), path).catch((error) => problems.push(`${path} ${error.detail}`))
    expect(files.length).toBeGreaterThan(1000)
    expect(problems).toEqual([])
  })

  it('retrouve le score de tous les duels de coéquipiers du moteur', () => {
    let checked = 0
    for (const path of paths('season_teammates')) {
      const season = read<'season_performance'>(path.replace('teammates', 'performance'))
      for (const pair of read<'season_teammates'>(path).duels) {
        // Le moteur ne compte que les courses disputées dans la même voiture : le site aussi, sur ces seules courses.
        const found = duel(season, pair.driver_a, pair.driver_b)
        if (!found?.sameCar || found.meetings.length !== pair.races) continue
        const score = [found.qualifying.a, found.qualifying.b, found.race.a, found.race.b]
        const expected = [pair.qualifying_a_ahead, pair.qualifying_b_ahead, pair.race_a_ahead, pair.race_b_ahead]
        expect(score, `${path} ${pair.driver_a} ${pair.driver_b}`).toEqual(expected)
        checked++
      }
    }
    expect(checked).toBeGreaterThan(30)
  })

  it('retrouve l’écart de télémétrie du moteur, qualification par qualification', { timeout: 60_000 }, () => {
    let checked = 0
    for (const path of paths('telemetry_comparison')) {
      const folder = path.replace(/\.json$/, '')
      const index = read<'telemetry_index'>(`${folder}/index.json`)
      const event = path.split('/').slice(0, 3).join('/')
      const { traces, position } = read<'telemetry_comparison'>(path)
      const trace = (i: number) => {
        const entry = index.laps.find((lap) => lap.driver_id === traces[i].driver_id && lap.lap === traces[i].lap)
        return entry && read<'lap_trace'>(`${event}/${entry.path}`)
      }
      const [a, b] = [trace(0), trace(1)]
      if (!a || !b) continue
      const found = compareLaps(a, b, index, position)
      const errors = position.flatMap((_, i) => {
        const [mine, expected] = [found.delta[i], traces[1].delta_ms[i]]
        return mine === null || expected === null ? [] : [Math.abs(mine - expected)]
      })
      if (!found.isAligned || !errors.length) continue
      expect(Math.max(...errors), path).toBeLessThanOrEqual(found.reductionMs + 12)
      checked++
    }
    expect(checked).toBeGreaterThan(50)
  })
})
