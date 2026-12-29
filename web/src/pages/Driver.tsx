import { Link, useParams } from 'react-router'
import { NotFound } from '../app/ErrorPage'
import { links } from '../app/routes'
import { Figure } from '../charts/Figure'
import { Histogram } from '../charts/Histogram'
import { LineChart } from '../charts/LineChart'
import { DataTable } from '../components/DataTable'
import { More, Notice, PageHead, Section, Stats, Tabs } from '../components/ui'
import { ahead } from '../data/client'
import { useDirectory, useFile, useNames, useNotes, useParam, useSeason } from '../data/hooks'
import { published, type Needing } from '../data/mode'
import { finishCounts } from '../data/select'
import { useTitle } from '../hooks/useTitle'
import type { DriverCareer } from '../types/contracts'
import {
  finishLabel,
  gridLabel,
  MISSING,
  number,
  ordinal,
  percent,
  plural,
  points,
  shortEvent,
  signedPercent,
} from '../utils/format'
import { Duels } from './parts/Duels'
import { SeasonSelect } from './parts/controls'

export default function DriverPage() {
  const { driver } = useParams()
  ahead(['trends', 'history/trends.json'])
  const { drivers } = useFile('drivers_index', 'drivers/index.json')
  const career = drivers.find((row) => row.driver_id === driver)
  return career ? <Card career={career} /> : <NotFound />
}

function Card({ career }: { career: DriverCareer }) {
  const trends = useFile('trends', 'history/trends.json')
  const years = trends.drivers.filter((row) => row.driver_id === career.driver_id).map((row) => row.season)
  const current = useSeason()
  // La saison demandée peut ne pas être la sienne : on retombe sur sa dernière saison disputée.
  const season = years.includes(current.season) ? current.season : Math.max(...years, career.first_season)
  const name = `${career.given_name} ${career.family_name}`
  useTitle(name)
  return (
    <>
      <PageHead
        eyeline={['Pilote', career.nationality ?? 'Nationalité inconnue', career.code ?? '']}
        title={name}
        lead={`Totaux de ${career.first_season} à ${career.last_season} dans les saisons chargées. Ce n’est pas un palmarès de carrière complet.`}
      >
        <SeasonSelect
          season={season}
          seasons={current.seasons.filter((entry) => years.includes(entry.season))}
          onChange={current.setSeason}
        />
      </PageHead>
      <Stats
        items={[
          { label: 'Départs', value: number(career.starts), detail: plural(career.seasons, 'saison') },
          { label: 'Victoires', value: number(career.wins), detail: `${plural(career.podiums, 'podium')}` },
          { label: 'Premier en qualifications', value: number(career.qualifying_first_places) },
          { label: 'Points', value: points(career.points) },
          {
            label: 'Abandons',
            value: number(career.retirements),
            detail: career.starts ? `${percent((100 * career.retirements) / career.starts, 0)} des départs` : undefined,
          },
          { label: 'Meilleur classement', value: ordinal(career.best_championship_position) },
        ]}
      />
      <SeasonCard id={career.driver_id} name={name} season={season} />
      <Evolution id={career.driver_id} name={name} />
    </>
  )
}

const CURVES: (Needing & { value: 'arrivee' | 'qualifications' | 'rythme'; label: string })[] = [
  { value: 'arrivee', label: 'Arrivée' },
  { value: 'qualifications', label: 'Écart en qualifications' },
  { value: 'rythme', label: 'Rythme de course', needs: 'race_pace' },
]

function SeasonCard({ id, name, season }: { id: string; name: string; season: number }) {
  ahead(
    ['season', `seasons/${season}/season.json`],
    ['season_drivers', `seasons/${season}/drivers.json`],
    ['season_performance', `seasons/${season}/performance.json`],
    ['season_results', `seasons/${season}/results.json`],
    ['season_teammates', `seasons/${season}/teammates.json`],
  )
  const directory = useDirectory(season)
  const drivers = useFile('season_drivers', `seasons/${season}/drivers.json`)
  const performance = useFile('season_performance', `seasons/${season}/performance.json`)
  const results = useFile('season_results', `seasons/${season}/results.json`)
  const teammates = useFile('season_teammates', `seasons/${season}/teammates.json`)
  const notes = useNotes()
  const [asked, setCurve] = useParam('courbe')
  const curves = published(CURVES)
  const curve = curves.find((option) => option.value === asked)?.value ?? 'arrivee'
  const row = drivers.drivers.find((entry) => entry.driver_id === id)
  const events = performance.drivers.find((entry) => entry.driver_id === id)
  if (!row) return <Notice title={`Aucune participation en ${season}.`} />
  const races = results.sessions
    .filter((session) => session.session === 'R')
    .flatMap((session) =>
      session.results
        .filter((line) => line.driver_id === id)
        .map((line) => ({ event: directory.events.get(session.event_id)!, line })),
    )
    .sort((a, b) => a.event.round - b.event.round)
  const counts = finishCounts(races.map((race) => race.line.finish))
  const index = (event: string) => performance.events.indexOf(event)
  const value = (event: string) => {
    const i = index(event)
    if (i < 0 || !events) return null
    return curve === 'arrivee' ? (events.outcome[i] === 'classified' ? events.rank[i] : null) : curve === 'qualifications' ? events.qualifying_gap_pct[i] : events.relative_pace_pct[i] // prettier-ignore
  }
  const write = (y: number | null) =>
    y === null ? MISSING : curve === 'arrivee' ? ordinal(Math.round(y)) : signedPercent(y)
  const about = {
    arrivee: { unit: 'Place à l’arrivée, courses classées', metric: 'finish', method: "Un abandon ou une disqualification interrompt la courbe : la place attribuée par le classement officiel ne décrirait pas la performance." }, // prettier-ignore
    qualifications: { unit: '% du meilleur temps de la phase atteinte', metric: 'qualifying_gap', method: 'Écart au meilleur temps de la dernière phase disputée. Zéro : meilleur temps de la phase.' }, // prettier-ignore
    rythme: { unit: '% d’écart à la médiane du peloton', metric: 'relative_pace', method: 'Médiane des tours retenus, rapportée au peloton au même tour. Sous zéro : plus rapide que la voiture médiane. Absent quand trop peu de tours sont comparables.' }, // prettier-ignore
  }[curve]
  return (
    <Section
      title={`Saison ${season}`}
      lead={row.constructors.map(directory.team).join(', ')}
      aside={<More to={`/pilotes/duel?saison=${season}&a=${id}`}>Comparer à un autre pilote</More>}
    >
      <div className="stack">
        <Stats
          items={[
            {
              label: 'Championnat',
              value: ordinal(row.championship_position),
              detail: `${points(row.championship_points)} points`,
            },
            {
              label: 'Arrivée moyenne',
              value: number(row.mean_finish, 1),
              detail: `Meilleure : ${ordinal(row.best_finish)}`,
            },
            {
              label: 'Qualification moyenne',
              value: number(row.mean_qualifying_position, 1),
              detail: `Écart médian : ${signedPercent(row.median_qualifying_gap_pct)}`,
            },
            {
              label: 'Places gagnées',
              value: number(row.mean_positions_gained, 1),
              detail: 'Moyenne par course classée',
            },
            {
              label: 'Dans les points',
              value: number(row.points_finishes),
              detail: `sur ${plural(row.starts, 'départ')}`,
            },
          ]}
        />
        <div className="grid">
          <div className="c7">
            <Figure
              title="Course après course"
              unit={about.unit}
              scope={`${name}, ${plural(races.length, 'course')} en ${season}.`}
              source={performance.provenance}
              metrics={[about.metric, 'driver_event']}
              method={about.method}
              warnings={notes(performance.notes)}
              aside={<Tabs label="Grandeur" value={curve} options={curves} onChange={(next) => setCurve(next)} />}
              table={{
                rows: races,
                columns: [
                  { label: 'Grand Prix', value: (race) => shortEvent(race.event.name) },
                  { label: 'Valeur', numeric: true, value: (race) => write(value(race.event.event_id)) },
                ],
              }}
            >
              <LineChart
                label={`${CURVES.find((option) => option.value === curve)!.label} de ${name}`}
                lines={[
                  {
                    id,
                    label: name,
                    role: 'a',
                    dots: true,
                    points: races.map((race, i) => ({ x: i + 1, y: value(race.event.event_id) })),
                  },
                ]}
                x={{ label: 'Course', short: String, format: (x) => shortEvent(races[x - 1].event.name) }}
                y={
                  curve === 'arrivee'
                    ? { format: write, invert: true, domain: [0.5, 20.5], ticks: [1, 5, 10, 15, 20] }
                    : { format: write, invert: true, zero: true }
                }
                reference={curve === 'rythme' ? { value: 0, label: 'Médiane du peloton' } : undefined}
              />
            </Figure>
          </div>
          <div className="c5">
            <Figure
              title="Répartition des arrivées"
              unit="Nombre de courses par place"
              scope={`${plural(races.length, 'course')}, dont ${counts.unclassified} sans classement.`}
              source={results.provenance}
              metrics={['finish', 'reliability']}
              method="Une colonne par place. Les courses sans classement (abandon, disqualification, forfait) sont comptées à part, en gris."
              table={{
                rows: [
                  ...counts.places.map((count, i) => ({ label: ordinal(i + 1), count })),
                  { label: 'Sans classement', count: counts.unclassified },
                ],
                columns: [
                  { label: 'Place', value: (bucket) => bucket.label },
                  { label: 'Courses', numeric: true, value: (bucket) => bucket.count },
                ],
              }}
            >
              <Histogram
                label={`Arrivées de ${name}`}
                height={280}
                buckets={[
                  ...counts.places.map((count, i) => ({
                    label: String(i + 1),
                    count,
                    title: `${ordinal(i + 1)} : ${plural(count, 'course')}`,
                  })),
                  {
                    label: 'NC',
                    count: counts.unclassified,
                    title: `Sans classement : ${plural(counts.unclassified, 'course')}`,
                    isMuted: true,
                  },
                ]}
              />
            </Figure>
          </div>
        </div>
        <Duels
          title="Face aux coéquipiers"
          file={teammates}
          directory={directory}
          duels={teammates.duels.filter((duel) => duel.driver_a === id || duel.driver_b === id)}
        />
        <DataTable
          caption={`Résultats de ${name} en ${season}`}
          rows={races}
          rowKey={(race) => race.event.event_id}
          columns={[
            {
              label: 'Grand Prix',
              value: (race) => <Link to={links.event(season, race.event.event_id)}>{shortEvent(race.event.name)}</Link>,
            },
            { label: 'Écurie', value: (race) => directory.team(race.line.constructor_id) },
            {
              label: 'Qualification',
              numeric: true,
              value: (race) => ordinal(events?.qualifying_position[index(race.event.event_id)]),
            },
            { label: 'Grille', numeric: true, value: (race) => gridLabel(race.line.grid) },
            { label: 'Arrivée', numeric: true, value: (race) => finishLabel(race.line.finish) },
            { label: 'Points', numeric: true, value: (race) => points(race.line.points) },
            {
              label: 'Rythme relatif',
              needs: 'race_pace',
              numeric: true,
              value: (race) => signedPercent(events?.relative_pace_pct[index(race.event.event_id)]),
            },
          ]}
        />
      </div>
    </Section>
  )
}

function Evolution({ id, name }: { id: string; name: string }) {
  const trends = useFile('trends', 'history/trends.json')
  const names = useNames()
  const rows = trends.drivers.filter((row) => row.driver_id === id).sort((a, b) => a.season - b.season)
  return (
    <Section
      title="D’une saison à l’autre"
      lead="Barème de points commun à toutes les saisons, sprints exclus."
      aside={<More to="/histoire">Comparer les saisons</More>}
    >
      <DataTable
        caption={`Évolution de ${name}`}
        hideCaption
        rows={rows}
        rowKey={(row) => row.season}
        columns={[
          { label: 'Saison', value: (row) => <Link to={links.driver(id, row.season)}>{row.season}</Link> },
          { label: 'Écurie', value: (row) => row.constructors.map(names.team).join(', ') },
          { label: 'Départs', numeric: true, value: (row) => row.starts },
          { label: 'Points par départ', numeric: true, value: (row) => number(row.common_points_per_start, 1) },
          { label: 'Courses classées', numeric: true, value: (row) => percent(row.classified_rate_pct, 0) },
          { label: 'Arrivée médiane', numeric: true, value: (row) => number(row.median_finish, 1) },
          {
            label: 'Écart en qualifications',
            numeric: true,
            value: (row) => signedPercent(row.median_qualifying_gap_pct),
          },
          {
            label: 'Rythme relatif',
            needs: 'race_pace',
            numeric: true,
            value: (row) => signedPercent(row.median_relative_pace_pct),
          },
        ]}
      />
    </Section>
  )
}
