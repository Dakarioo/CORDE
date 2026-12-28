import { Link, useParams } from 'react-router'
import { NotFound } from '../app/ErrorPage'
import { links } from '../app/routes'
import { Bars } from '../charts/Bars'
import { Figure } from '../charts/Figure'
import { LineChart } from '../charts/LineChart'
import { DataTable } from '../components/DataTable'
import { Notice, PageHead, Section, Stats, Tabs } from '../components/ui'
import { ahead } from '../data/client'
import { useDirectory, useFile, useNotes, useParam, useSeason } from '../data/hooks'
import { useTitle } from '../hooks/useTitle'
import type { ConstructorHistory } from '../types/contracts'
import { finishLabel, number, ordinal, percent, plural, points, shortEvent, signedPercent } from '../utils/format'
import { SeasonSelect } from './parts/controls'
import { Duels } from './parts/Duels'
import { TEAM_WARNING } from './Teams'

export default function TeamPage() {
  const { team } = useParams()
  const { constructors } = useFile('constructors_index', 'constructors/index.json')
  const history = constructors.find((row) => row.constructor_id === team)
  return history ? <Card history={history} /> : <NotFound />
}

const CURVES = [
  { value: 'part', label: 'Part des points' },
  { value: 'qualifications', label: 'Écart en qualifications' },
  { value: 'abandons', label: 'Abandons' },
] as const

function Card({ history }: { history: ConstructorHistory }) {
  const id = history.constructor_id
  useTitle(history.name)
  const index = useFile('constructors_index', 'constructors/index.json')
  const current = useSeason()
  const notes = useNotes()
  const [asked, setCurve] = useParam('courbe')
  const curve = CURVES.find((option) => option.value === asked)?.value ?? 'part'
  const years = [...history.seasons].sort((a, b) => a.season - b.season)
  const row = years.find((entry) => entry.season === current.season) ?? years.at(-1)!
  const { season } = row
  const value = (entry: (typeof years)[number]) =>
    curve === 'part' ? entry.points_share_pct : curve === 'qualifications' ? entry.median_qualifying_gap_pct : entry.retirement_rate_pct // prettier-ignore
  return (
    <>
      <PageHead
        eyeline={['Écurie', history.nationality ?? 'Nationalité inconnue', `Saison ${season}`]}
        title={history.name}
        lead={TEAM_WARNING}
      >
        <SeasonSelect
          season={season}
          seasons={current.seasons.filter((entry) => years.some((year) => year.season === entry.season))}
          onChange={current.setSeason}
        />
      </PageHead>
      <Stats
        items={[
          {
            label: 'Championnat',
            value: ordinal(row.position),
            detail:
              row.places_gained_on_previous_season === null
                ? 'Première saison chargée'
                : evolution(row.places_gained_on_previous_season),
          },
          { label: 'Points', value: points(row.points), detail: `${percent(row.points_share_pct)} des points` },
          { label: 'Victoires', value: number(row.wins), detail: plural(row.podiums, 'podium') },
          { label: 'Meilleure arrivée', value: ordinal(row.best_finish) },
          {
            label: 'Abandons',
            value: percent(row.retirement_rate_pct, 0),
            detail: `${row.retirements} sur ${plural(row.starts, 'départ')}`,
          },
        ]}
      />
      <Season id={id} season={season} />
      <Section title="D’une saison à l’autre">
        <Figure
          title={CURVES.find((option) => option.value === curve)!.label}
          unit={
            curve === 'part'
              ? '% des points distribués'
              : curve === 'qualifications'
                ? '% du meilleur temps, médiane'
                : '% des départs'
          }
          scope={`${history.name}, ${plural(years.length, 'saison')}.`}
          source={index.provenance}
          metrics={[curve === 'part' ? 'points' : curve === 'qualifications' ? 'qualifying_gap' : 'reliability']}
          method="Une valeur par saison chargée. Une saison en cours se compare avec prudence à une saison entière."
          warnings={notes(index.notes)}
          aside={<Tabs label="Grandeur" value={curve} options={CURVES} onChange={(next) => setCurve(next)} />}
          table={{
            rows: years,
            columns: [
              { label: 'Saison', value: (entry) => String(entry.season) },
              { label: 'Place', numeric: true, value: (entry) => ordinal(entry.position) },
              { label: 'Part des points', numeric: true, value: (entry) => percent(entry.points_share_pct) },
              {
                label: 'Écart en qualifications',
                numeric: true,
                value: (entry) => signedPercent(entry.median_qualifying_gap_pct),
              },
              { label: 'Abandons', numeric: true, value: (entry) => percent(entry.retirement_rate_pct) },
            ],
          }}
        >
          <LineChart
            label={`${CURVES.find((option) => option.value === curve)!.label} de ${history.name}`}
            height={260}
            lines={[
              {
                id,
                label: history.name,
                role: 'a',
                dots: true,
                points: years.map((entry) => ({ x: entry.season, y: value(entry) })),
              },
            ]}
            x={{ label: 'Saison', format: String, ticks: years.map((entry) => entry.season) }}
            y={{ format: (y) => percent(y, curve === 'qualifications' ? 1 : 0), zero: true }}
          />
        </Figure>
      </Section>
    </>
  )
}

/** Places gagnées au classement depuis la saison précédente, en toutes lettres. */
const evolution = (places: number) =>
  places === 0
    ? 'Même place que la saison précédente'
    : `${plural(Math.abs(places), 'place')} ${places > 0 ? 'gagnée' : 'perdue'}${Math.abs(places) > 1 ? 's' : ''} en un an`

function Season({ id, season }: { id: string; season: number }) {
  ahead(
    ['season', `seasons/${season}/season.json`],
    ['season_results', `seasons/${season}/results.json`],
    ['season_teammates', `seasons/${season}/teammates.json`],
  )
  const directory = useDirectory(season)
  const results = useFile('season_results', `seasons/${season}/results.json`)
  const teammates = useFile('season_teammates', `seasons/${season}/teammates.json`)
  const races = directory.file.events
    .flatMap((event) => {
      const race = results.sessions.find((entry) => entry.event_id === event.event_id && entry.session === 'R')
      const lines = race?.results.filter((row) => row.constructor_id === id) ?? []
      return lines.length ? [{ event, lines }] : []
    })
    .sort((a, b) => a.event.round - b.event.round)
  const scored = new Map<string, number>()
  for (const session of results.sessions)
    for (const line of session.results)
      if (line.constructor_id === id) scored.set(line.driver_id, (scored.get(line.driver_id) ?? 0) + line.points)
  const drivers = [...scored].sort(([, a], [, b]) => b - a)
  const duels = teammates.duels.filter((duel) => duel.constructor_id === id)
  return (
    <Section title={`Saison ${season}`}>
      <div className="stack">
        <div className="grid">
          <div className={duels.length ? 'c4' : ''}>
            <Figure
              title="Points par pilote"
              unit="Points marqués pour l’écurie"
              scope={`${plural(races.length, 'course')}, sprints compris.`}
              source={results.provenance}
              metrics={['points']}
              method="Points marqués avec cette écurie seulement : un pilote passé par deux écuries est partagé entre elles."
              table={{
                rows: drivers,
                columns: [
                  { label: 'Pilote', value: ([driver]) => directory.driver(driver) },
                  { label: 'Points', numeric: true, value: ([, total]) => points(total) },
                ],
              }}
            >
              <Bars
                label="Points par pilote"
                bars={drivers.map(([driver, total], i) => ({
                  id: driver,
                  label: directory.driver(driver),
                  value: total,
                  text: points(total),
                  to: links.driver(driver, season),
                  isMarked: i === 0,
                }))}
              />
            </Figure>
          </div>
          {duels.length > 0 && (
            <div className="c8">
              <Duels title="Duel interne" directory={directory} file={teammates} duels={duels} />
            </div>
          )}
        </div>
        {races.length ? (
          <DataTable
            caption="Résultats course par course"
            rows={races}
            rowKey={(race) => race.event.event_id}
            columns={[
              {
                label: 'Grand Prix',
                value: (race) =>
                  race.event.sessions.length ? (
                    <Link to={links.event(season, race.event.event_id)}>{shortEvent(race.event.name)}</Link>
                  ) : (
                    shortEvent(race.event.name)
                  ),
              },
              {
                label: 'Arrivées',
                value: (race) =>
                  race.lines
                    .map((line) => `${directory.family(line.driver_id)} ${finishLabel(line.finish).toLowerCase()}`)
                    .join(', '),
              },
              {
                label: 'Grille',
                value: (race) => race.lines.map((line) => (line.grid ? ordinal(line.grid) : 'stands')).join(', '),
              },
              {
                label: 'Points',
                numeric: true,
                value: (race) => points(race.lines.reduce((sum, line) => sum + line.points, 0)),
              },
            ]}
          />
        ) : (
          <Notice title="Aucune course terminée." />
        )}
      </div>
    </Section>
  )
}
