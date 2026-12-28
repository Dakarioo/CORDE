import { useMemo } from 'react'
import { compound, compoundLegend, sequence } from '../../charts/compounds'
import { DeltaBars } from '../../charts/DeltaBars'
import { Figure } from '../../charts/Figure'
import { LineChart, type Line } from '../../charts/LineChart'
import { StintTimeline } from '../../charts/StintTimeline'
import { DataTable } from '../../components/DataTable'
import { ahead } from '../../data/client'
import { useFile, useNotes, usePair, type Directory } from '../../data/hooks'
import { neutralisedBands } from '../../data/select'
import type { RacePaceKind, StintEvolutionKind } from '../../types/contracts'
import { finishLabel, MISSING, number, ordinal, plural, seconds, signed, signedPercent } from '../../utils/format'
import { pairOf, PairSelect } from './controls'

/** Relais, gommes et arrêts d'une course. Partagé par la fiche d'un Grand Prix et la page Stratégies. */
export function RaceStrategy({ directory, root }: { directory: Directory; root: string }) {
  ahead(
    ['race_results', `${root}/R/results.json`],
    ['laps', `${root}/R/laps.json`],
    ['strategy', `${root}/R/strategy.json`],
    ['stint_evolution', `${root}/R/stints.json`],
    ['race_pace', `${root}/R/pace.json`],
  )
  const race = useFile('race_results', `${root}/R/results.json`)
  const laps = useFile('laps', `${root}/R/laps.json`)
  const strategy = useFile('strategy', `${root}/R/strategy.json`)
  const stints = useFile('stint_evolution', `${root}/R/stints.json`)
  const pace = useFile('race_pace', `${root}/R/pace.json`)
  const notes = useNotes()
  const bands = useMemo(() => neutralisedBands(laps), [laps])
  const total = Math.max(...race.results.map((row) => row.laps))
  const runners = race.results.filter((row) => row.stints.length)
  const plans = new Map(strategy.drivers.map((row) => [row.driver_id, row]))
  return (
    <div className="stack">
      <Figure
        title="Relais de chaque pilote"
        unit="Tours de course, une barre par train de pneus"
        scope={`${plural(runners.length, 'pilote')} dans l’ordre d’arrivée, ${plural(total, 'tour')}.`}
        source={race.provenance}
        metrics={['stints', 'strategy']}
        method="Relais fournis par la source, contrôlés par le moteur : ni trou ni recouvrement. Le chiffre dans la barre compte ses tours. Les gommes suivent une seule teinte, de la plus tendre (claire) à la plus dure (foncée)."
        legend={[
          ...compoundLegend(runners.flatMap((row) => row.stints.map((stint) => stint.compound))),
          ...(bands.length ? [{ swatch: 'band' as const, label: 'Course neutralisée' }] : []),
        ]}
        table={{
          rows: runners,
          columns: [
            { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
            { label: 'Arrivée', value: (row) => finishLabel(row.finish) },
            {
              label: 'Relais',
              value: (row) =>
                row.stints
                  .map((stint) => `${compound(stint.compound).name} ${stint.last_lap - stint.first_lap + 1}`)
                  .join(', '),
            },
            { label: 'Tours d’arrêt', value: (row) => row.pit_stops.map((stop) => stop.lap).join(', ') || 'Aucun' },
            {
              label: 'Voie des stands',
              numeric: true,
              value: (row) => seconds(plans.get(row.driver_id)?.pit_lane_total_ms, 1),
            },
            {
              label: 'Arrêt le plus court',
              numeric: true,
              value: (row) => seconds(plans.get(row.driver_id)?.fastest_stationary_ms, 1),
            },
          ],
        }}
      >
        <StintTimeline
          label={`Relais de ${plural(runners.length, 'pilote')} sur ${total} tours`}
          laps={total}
          bands={bands}
          rows={runners.map((row) => ({
            id: row.driver_id,
            label: directory.family(row.driver_id),
            note: /^\d+$/.test(row.finish) ? undefined : finishLabel(row.finish),
            blocks: row.stints.map((stint) => ({
              compound: stint.compound,
              first: stint.first_lap,
              last: stint.last_lap,
              title: `${directory.driver(row.driver_id)}, ${compound(stint.compound).name.toLowerCase()}, tours ${stint.first_lap} à ${stint.last_lap}`,
            })),
          }))}
        />
      </Figure>
      <StintPace
        directory={directory}
        pace={pace}
        stints={stints}
        bands={bands}
        order={runners.map((row) => row.driver_id)}
      />
      <div className="grid">
        <div className="c5">
          <Figure
            title="Rythme par gomme"
            unit="% d’écart à la médiane du peloton"
            scope={`${plural(
              stints.compounds.reduce((sum, row) => sum + row.laps, 0),
              'tour retenu',
              'tours retenus',
            )}.`}
            source={stints.provenance}
            metrics={['compound_pace']}
            method="Médiane des tours retenus avec chaque gomme. Les pilotes ne sont pas les mêmes d’une gomme à l’autre : cet écart mêle la voiture, le moment de la course et le pneu."
            warnings={notes(stints.notes)}
            table={{
              rows: stints.compounds,
              columns: [
                { label: 'Gomme', value: (row) => compound(row.compound).name },
                { label: 'Pilotes', numeric: true, value: (row) => row.drivers },
                { label: 'Tours', numeric: true, value: (row) => row.laps },
                { label: 'Écart', numeric: true, value: (row) => signedPercent(row.relative_pace_pct) },
                {
                  label: 'Âge médian',
                  numeric: true,
                  value: (row) =>
                    row.median_tyre_age_laps === null ? MISSING : plural(row.median_tyre_age_laps, 'tour'),
                },
              ],
            }}
          >
            <DeltaBars
              label="Rythme relatif par gomme"
              isPlain
              format={(value) => signedPercent(value)}
              sides={['Plus lent', 'Plus rapide']}
              deltas={stints.compounds.map((row) => ({
                id: row.compound,
                label: compound(row.compound).letter,
                title: compound(row.compound).name,
                value: row.relative_pace_pct,
              }))}
            />
          </Figure>
        </div>
        <div className="c7 stack">
          <div>
            <h3 className="sub">Mêmes pilotes, deux gommes</h3>
            <DataTable
              caption="Pilotes ayant roulé avec les deux gommes"
              hideCaption
              rows={stints.compound_pairs}
              rowKey={(row) => row.compound_a + row.compound_b}
              columns={[
                {
                  label: 'Comparaison',
                  value: (row) =>
                    `${compound(row.compound_b).name} moins ${compound(row.compound_a).name.toLowerCase()}`,
                },
                { label: 'Pilotes', numeric: true, value: (row) => row.drivers },
                { label: 'Écart médian', numeric: true, value: (row) => signedPercent(row.delta_pct) },
                {
                  label: 'Plus lents sur la seconde',
                  numeric: true,
                  value: (row) => `${row.drivers_slower_on_b} / ${row.drivers}`,
                },
                {
                  label: 'Écart d’âge',
                  numeric: true,
                  value: (row) =>
                    row.tyre_age_difference_laps === null
                      ? MISSING
                      : `${signed(row.tyre_age_difference_laps, 1)} tours`,
                },
              ]}
            />
          </div>
          <div>
            <h3 className="sub">Séquences choisies</h3>
            <DataTable
              caption="Séquences de gommes et résultats"
              hideCaption
              rows={strategy.groups}
              rowKey={(row) => row.sequence}
              columns={[
                { label: 'Séquence', value: (row) => sequence(row.sequence) },
                { label: 'Pilotes', numeric: true, value: (row) => row.drivers },
                { label: 'Meilleure arrivée', numeric: true, value: (row) => ordinal(row.best_finish) },
                { label: 'Arrivée médiane', numeric: true, value: (row) => number(row.median_finish, 1) },
                { label: 'Places gagnées', numeric: true, value: (row) => signed(row.mean_positions_gained, 1) },
              ]}
            />
            <p className="note">{notes(strategy.notes).join(' ')}</p>
          </div>
        </div>
      </div>
    </div>
  )
}

interface StintPaceProps {
  directory: Directory
  pace: RacePaceKind
  stints: StintEvolutionKind
  bands: ReturnType<typeof neutralisedBands>
  order: readonly string[]
}
/** Rythme relatif pendant chaque relais. La courbe s'interrompt aux arrêts : deux trains de pneus ne sont pas reliés. */
function StintPace({ directory, pace, stints, bands, order }: StintPaceProps) {
  const [askedA, askedB, setPair] = usePair()
  const known = useMemo(() => order.filter((id) => pace.drivers.some((row) => row.driver_id === id)), [order, pace])
  const [a, b] = pairOf(known, askedA, askedB)
  const lines = useMemo(
    () =>
      [b, a].map((id): Line => {
        const row = pace.drivers.find((driver) => driver.driver_id === id)
        const starts = new Set(stints.stints.filter((stint) => stint.driver_id === id).map((stint) => stint.first_lap))
        return {
          id,
          label: directory.family(id),
          role: id === a ? 'a' : 'b',
          points:
            row?.lap.map((x, i) => ({
              x,
              y: starts.has(x) || row.exclusion[i] !== null ? null : row.relative_pct[i],
            })) ?? [],
        }
      }),
    [pace, stints, a, b, directory],
  )
  const rows = stints.stints.filter((stint) => stint.driver_id === a || stint.driver_id === b)
  return (
    <Figure
      title="Rythme pendant les relais"
      unit="% d’écart à la médiane du peloton, tour par tour"
      scope={`${directory.driver(a)} et ${directory.driver(b)}.`}
      source={stints.provenance}
      metrics={['stint_evolution', 'relative_pace']}
      method="Zéro : la voiture médiane au même tour. Sous zéro : plus rapide. La pente mêle usure, carburant, piste et gestion ; aucune source ne permet de les séparer."
      legend={[
        { swatch: 'a', label: directory.driver(a) },
        { swatch: 'b', label: directory.driver(b) },
        ...(bands.length ? [{ swatch: 'band' as const, label: 'Course neutralisée' }] : []),
      ]}
      aside={
        <div className="controls">
          <PairSelect
            a={a}
            b={b}
            options={known.map((id) => ({ value: id, label: directory.driver(id) }))}
            onChange={setPair}
          />
        </div>
      }
      table={{
        rows,
        columns: [
          { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
          { label: 'Gomme', value: (row) => compound(row.compound).name },
          { label: 'Tours', value: (row) => `${row.first_lap} à ${row.last_lap}` },
          { label: 'Tours retenus', numeric: true, value: (row) => number(row.relative_laps) },
          { label: 'Rythme relatif', numeric: true, value: (row) => signedPercent(row.relative_pace_pct) },
          {
            label: 'Fin moins début',
            numeric: true,
            title: 'Dernier tiers du relais moins premier tiers',
            value: (row) => signedPercent(row.early_to_late_pct),
          },
          { label: 'Pente par tour', numeric: true, value: (row) => signedPercent(row.relative_trend_pct_per_lap, 3) },
        ],
      }}
    >
      <LineChart
        label={`rythme relatif de ${directory.driver(a)} et ${directory.driver(b)}`}
        lines={lines}
        bands={bands}
        reference={{ value: 0, label: 'Médiane du peloton' }}
        x={{ label: 'Tour', format: (x) => `Tour ${x}`, short: String }}
        y={{ format: (value) => signedPercent(value, 1), invert: true }}
      />
    </Figure>
  )
}
