import { useMemo } from 'react'
import { Link } from 'react-router'
import { links } from '../app/routes'
import { Figure } from '../charts/Figure'
import { LineChart, type Line } from '../charts/LineChart'
import { DataTable } from '../components/DataTable'
import { Notice, PageHead, Section, Tabs } from '../components/ui'
import { useFile, useNames, useNotes, usePair, useParam, useSeasons } from '../data/hooks'
import { published, type Needing } from '../data/mode'
import type { ConstructorTrend, DriverTrend } from '../types/contracts'
import { number, percent, plural, signedPercent } from '../utils/format'
import { pairOf, PairSelect } from './parts/controls'
import { Steps } from './Event'

interface Measure<Row> extends Needing {
  readonly value: string
  readonly label: string
  readonly unit: string
  readonly read: (row: Row) => number | null
  readonly format: (value: number) => string
  readonly isLowerBetter?: boolean
}
const TEAMS: Measure<ConstructorTrend>[] = [
  { value: 'part', label: 'Part des points', unit: '% des points au barème commun', read: (row) => row.common_points_share_pct, format: (y) => percent(y, 0) },
  { value: 'qualifications', label: 'Qualifications', unit: '% d’écart au meilleur temps, meilleure voiture, médiane', read: (row) => row.median_best_qualifying_gap_pct, format: (y) => signedPercent(y, 1), isLowerBetter: true },
  { value: 'rythme', needs: 'race_pace', label: 'Rythme', unit: '% d’écart au peloton, meilleure voiture, médiane', read: (row) => row.median_best_relative_pace_pct, format: (y) => signedPercent(y, 1), isLowerBetter: true },
  { value: 'abandons', label: 'Abandons', unit: '% des départs', read: (row) => row.retirement_rate_pct, format: (y) => percent(y, 0) },
  { value: 'interne', needs: 'race_pace', label: 'Écart interne', unit: '% de rythme entre coéquipiers, médiane', read: (row) => row.median_teammate_pace_gap_pct, format: (y) => percent(y, 1) },
] // prettier-ignore
const DRIVERS: Measure<DriverTrend>[] = [
  { value: 'points', label: 'Points par départ', unit: 'Points au barème commun, par départ', read: (row) => row.common_points_per_start, format: (y) => number(y, 0) },
  { value: 'arrivee', label: 'Arrivée médiane', unit: 'Place, courses classées', read: (row) => row.median_finish, format: (y) => number(y, 0), isLowerBetter: true },
  { value: 'qualifications', label: 'Qualifications', unit: '% d’écart au meilleur temps, médiane', read: (row) => row.median_qualifying_gap_pct, format: (y) => signedPercent(y, 1), isLowerBetter: true },
  { value: 'rythme', needs: 'race_pace', label: 'Rythme', unit: '% d’écart au peloton, médiane', read: (row) => row.median_relative_pace_pct, format: (y) => signedPercent(y, 1), isLowerBetter: true },
  { value: 'classees', label: 'Courses classées', unit: '% des départs', read: (row) => row.classified_rate_pct, format: (y) => percent(y, 0) },
] // prettier-ignore

export default function History() {
  const file = useFile('trends', 'history/trends.json')
  const seasons = useSeasons()
  const names = useNames()
  const notes = useNotes()
  const years = [...seasons].sort((a, b) => a.season - b.season).filter((entry) => file.seasons.includes(entry.season))
  return (
    <>
      <PageHead
        eyeline={['Histoire', `${file.seasons[0]} à ${file.seasons.at(-1)}`]}
        title="Histoire et tendances"
        lead="Les saisons n’ont pas toutes le même nombre de courses. Un barème commun et des taux par départ les rapprochent, sans effacer leurs différences."
      />
      <Notice title="Avant de comparer deux saisons :">
        <span>le règlement technique, les pneus et les circuits changent d’une année à l’autre ;</span>
        <span>
          les points sont recalculés avec un seul barème, sprints exclus : ils diffèrent des totaux officiels ;
        </span>
        {notes(file.notes).map((note) => (
          <span key={note}>{note}</span>
        ))}
      </Notice>
      <Section title="Saison par saison">
        <DataTable
          caption="Saisons chargées"
          hideCaption
          rows={years}
          rowKey={(row) => row.season}
          columns={[
            { label: 'Saison', value: (row) => <Link to={`/paddock?saison=${row.season}`}>{row.season}</Link> },
            { label: 'Courses', numeric: true, value: (row) => `${row.finished} / ${row.events}` },
            { label: 'Détaillées', needs: 'event', numeric: true, value: (row) => row.detailed },
            {
              label: 'Premier pilote',
              value: (row) => (row.leading_driver_id ? names.driver(row.leading_driver_id) : 'n. d.'),
            },
            {
              label: 'Première écurie',
              value: (row) => (row.leading_constructor_id ? names.team(row.leading_constructor_id) : 'n. d.'),
            },
            { label: 'État', value: (row) => (row.is_complete ? 'Terminée' : 'En cours') },
          ]}
        />
      </Section>
      <Trend
        title="Écuries"
        kind="team"
        param="ecurie"
        rows={file.constructors}
        idOf={(row) => row.constructor_id}
        size={(row) => row.common_points}
        measures={TEAMS}
      />
      <Trend
        title="Pilotes"
        kind="driver"
        param="pilote"
        rows={file.drivers}
        idOf={(row) => row.driver_id}
        size={(row) => row.common_points}
        measures={DRIVERS}
      />
    </>
  )
}

interface TrendProps<Row> {
  title: string
  kind: 'team' | 'driver'
  param: string
  rows: readonly Row[]
  idOf: (row: Row) => string
  size: (row: Row) => number
  measures: readonly Measure<Row>[]
}
/** Deux sujets suivis de saison en saison ; les autres restent visibles en contexte. */
function Trend<Row extends { season: number }>({ title, kind, param, rows, idOf, size, ...rest }: TrendProps<Row>) {
  const measures = published(rest.measures)
  const file = useFile('trends', 'history/trends.json')
  const names = useNames()
  const notes = useNotes()
  const [asked, setMeasure] = useParam(`${param}-mesure`)
  const [askedA, askedB, setPair] = usePair(`${param}-a`, `${param}-b`)
  const measure = measures.find((option) => option.value === asked) ?? measures[0]
  const name = names[kind]
  const ranked = useMemo(() => {
    const totals = new Map<string, number>()
    for (const row of rows) totals.set(idOf(row), (totals.get(idOf(row)) ?? 0) + size(row))
    return [...totals].sort(([, x], [, y]) => y - x).map(([id]) => id)
  }, [rows, idOf, size])
  const [a, b] = pairOf(ranked, askedA, askedB)
  const of = (id: string, season: number) => {
    const row = rows.find((entry) => entry.season === season && idOf(entry) === id)
    return row ? measure.read(row) : null
  }
  const make = (id: string, role: Line['role']): Line => ({ id, label: name(id), role, dots: role !== 'context', points: file.seasons.map((season) => ({ x: season, y: of(id, season) })) }) // prettier-ignore
  const written = (value: number | null) =>
    value === null ? 'n. d.' : measure.format === TEAMS[0].format ? percent(value) : number(value, 2)
  return (
    <Section title={title}>
      <Figure
        title={measure.label}
        unit={measure.unit}
        scope={`${plural(ranked.length, kind === 'team' ? 'écurie' : 'pilote')}, ${plural(file.seasons.length, 'saison')}.`}
        source={file.provenance}
        metrics={['season_trend', 'common_points']}
        method={<Steps items={file.method} />}
        warnings={notes(file.incomplete)}
        legend={[
          { swatch: 'a', label: name(a) },
          { swatch: 'b', label: name(b) },
          { swatch: 'context', label: 'Les autres' },
        ]}
        aside={
          <div className="controls">
            <PairSelect
              kind={kind === 'team' ? 'Écurie' : 'Pilote'}
              a={a}
              b={b}
              options={ranked.map((id) => ({ value: id, label: name(id) }))}
              onChange={setPair}
            />
          </div>
        }
        table={{
          rows: ranked,
          columns: [
            {
              label: kind === 'team' ? 'Écurie' : 'Pilote',
              value: (id: string) => <Link to={links[kind](id)}>{name(id)}</Link>,
            },
            ...file.seasons.map((season) => ({
              label: String(season),
              numeric: true,
              value: (id: string) => written(of(id, season)),
            })),
          ],
        }}
      >
        <Tabs
          label="Grandeur comparée"
          value={measure.value}
          options={measures}
          onChange={(next) => setMeasure(next)}
        />
        <div style={{ marginTop: 18 }}>
          <LineChart
            label={`${measure.label} de ${name(a)} et ${name(b)}`}
            height={320}
            lines={[
              ...ranked.filter((id) => id !== a && id !== b).map((id) => make(id, 'context')),
              make(b, 'b'),
              make(a, 'a'),
            ]}
            x={{ label: 'Saison', format: String, ticks: file.seasons }}
            y={{ format: measure.format, invert: measure.isLowerBetter, zero: !measure.isLowerBetter }}
          />
        </div>
      </Figure>
    </Section>
  )
}
