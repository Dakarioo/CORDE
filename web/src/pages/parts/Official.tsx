import { links } from '../../app/routes'
import { Bars } from '../../charts/Bars'
import { Figure } from '../../charts/Figure'
import { DataBoundary } from '../../components/DataBoundary'
import { NoDetail } from '../../components/NoDetail'
import { Empty, More, PageHead, Section, Stats, Tabs } from '../../components/ui'
import { useFile, useParam, type Directory } from '../../data/hooks'
import { finishedEvents } from '../../data/select'
import type { PitLanePass, SeasonResultsKind } from '../../types/contracts'
import {
  date,
  duration,
  MISSING,
  number,
  ordinal,
  plural,
  seconds,
  shortEvent,
  signedPercent,
} from '../../utils/format'
import { CircuitHistory } from '../Events'
import { Classification, Moves } from './Classification'

type View = 'resultats' | 'sprint' | 'qualifications' | 'arrets' | 'circuit'

/**
 * Grand Prix connu par ses seuls résultats officiels : tout vient des fichiers de la saison. Les tours, les relais et la
 * télémétrie n'ont pas d'équivalent ici, et la page le dit au lieu de les approcher.
 */
export function Official({ directory, id }: { directory: Directory; id: string }) {
  const { season } = directory.file
  const results = useFile('season_results', `seasons/${season}/results.json`)
  const calendar = directory.events.get(id)!
  const circuit = directory.circuits.get(calendar.circuit_id)
  const all = finishedEvents(directory.file, results)
  const index = all.findIndex((event) => event.event_id === id)
  const [before, after] = index < 0 ? [] : [all[index - 1], all[index + 1]]
  return (
    <>
      <PageHead
        eyeline={[`Saison ${season}`, `Manche ${calendar.round}`, date(calendar.race_start_utc)]}
        title={shortEvent(calendar.name)}
        lead={circuit && `${circuit.name}, ${circuit.locality}, ${circuit.country}.`}
      >
        {before && <More to={links.event(season, before.event_id)}>Précédent : {shortEvent(before.name)}</More>}
        {after && <More to={links.event(season, after.event_id)}>Suivant : {shortEvent(after.name)}</More>}
        {index < 0 && <More to={`/grands-prix?saison=${season}`}>Voir la saison</More>}
      </PageHead>
      {index < 0 ? (
        <Empty title="Aucun résultat">
          Le résultat de ce Grand Prix n’est pas publié : la course n’a pas encore eu lieu, ou ses données n’ont pas
          passé les contrôles.
        </Empty>
      ) : (
        <Weekend directory={directory} results={results} id={id} circuit={calendar.circuit_id} />
      )}
    </>
  )
}

const BEYOND = 'Sont concernés : le rythme, les relais et les gommes, les secteurs, la météo et la télémétrie.'

interface WeekendProps {
  directory: Directory
  results: SeasonResultsKind
  id: string
  circuit: string
}
function Weekend({ directory, results, id, circuit }: WeekendProps) {
  const [asked, setView] = useParam('vue')
  const session = (code: 'R' | 'S') =>
    results.sessions.find((entry) => entry.event_id === id && entry.session === code)?.results ?? []
  const [race, sprint] = [session('R'), session('S')]
  const qualifying = results.qualifying?.find((entry) => entry.event_id === id)?.results ?? []
  const stops = results.pit_stops?.find((entry) => entry.event_id === id)?.stops ?? []
  const views: { value: View; label: string }[] = [
    { value: 'resultats', label: 'Résultats' },
    ...(sprint.length ? [{ value: 'sprint' as const, label: 'Sprint' }] : []),
    ...(qualifying.length ? [{ value: 'qualifications' as const, label: 'Qualifications' }] : []),
    ...(stops.length ? [{ value: 'arrets' as const, label: 'Arrêts' }] : []),
    { value: 'circuit', label: 'Circuit' },
  ]
  // Une adresse peut demander une analyse retenue, par exemple le rythme : les résultats s'affichent, avec l'explication.
  const view = views.find((entry) => entry.value === asked)?.value ?? 'resultats'
  const [winner, first] = [race.find((row) => row.finish === '1'), qualifying.find((row) => row.position === 1)]
  const best = race.filter((row) => row.fastest_lap_ms).sort((a, b) => a.fastest_lap_ms! - b.fastest_lap_ms!)[0]
  const moves = race.flatMap((row) =>
    row.grid && /^\d+$/.test(row.finish) ? [{ id: row.driver_id, value: row.grid - Number(row.finish) }] : [],
  )
  return (
    <>
      <Stats
        items={[
          {
            label: 'Vainqueur',
            value: winner ? directory.family(winner.driver_id) : MISSING,
            detail: winner && directory.team(winner.constructor_id),
          },
          {
            label: 'Premier en qualifications',
            value: first ? directory.family(first.driver_id) : MISSING,
            detail: first ? directory.team(first.constructor_id) : 'Séance absente des données',
          },
          {
            label: 'Meilleur tour en course',
            value: duration(best?.fastest_lap_ms),
            detail: best && directory.driver(best.driver_id),
          },
          {
            label: 'Non classés',
            value: number(race.filter((row) => !/^\d+$/.test(row.finish)).length),
            detail: `sur ${plural(race.length, 'engagé')}`,
          },
          {
            label: 'Passages aux stands',
            value: stops.length ? number(stops.length) : MISSING,
            detail: stops.length ? 'pendant la course' : 'Absents des données',
          },
        ]}
      />
      <Tabs label="Résultats de ce Grand Prix" value={view} options={views} onChange={(next) => setView(next)} />
      <DataBoundary resetKey={view}>
        {view === 'resultats' && (
          <div className="stack">
            <Section title="Classement de la course">
              <Classification directory={directory} caption="Classement de la course" rows={race} />
            </Section>
            {moves.length > 0 && <Moves directory={directory} moves={moves} source={results.provenance} />}
          </div>
        )}
        {view === 'sprint' && (
          <Section title="Classement du sprint">
            <Classification directory={directory} caption="Classement du sprint" rows={sprint} />
          </Section>
        )}
        {view === 'qualifications' && (
          <Figure
            title="Écart au premier de chaque phase"
            unit="% du meilleur temps de la phase atteinte"
            scope={plural(qualifying.length, 'pilote')}
            source={results.provenance}
            metrics={['qualifying_result', 'qualifying_gap']}
            method="Chaque pilote est comparé au meilleur temps de la dernière phase où il a tourné. Les phases ne se comparent pas entre elles : la piste évolue."
            table={{
              rows: qualifying,
              columns: [
                { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
                { label: 'Place', numeric: true, value: (row) => ordinal(row.position) },
                ...([0, 1, 2] as const).map((phase) => ({
                  label: `Q${phase + 1}`,
                  numeric: true,
                  value: (row: (typeof qualifying)[number]) => duration(row.phases_ms[phase]),
                })),
              ],
            }}
          >
            <Bars
              label="Écarts en qualifications"
              bars={qualifying.map((row) => {
                const last = row.phases_ms.findLastIndex((time) => time !== null)
                return {
                  id: row.driver_id,
                  label: directory.driver(row.driver_id),
                  detail: last < 0 ? 'Aucun temps' : `${duration(row.phases_ms[last])} en Q${last + 1}`,
                  value: row.gap_pct,
                  text: signedPercent(row.gap_pct),
                  to: links.driver(row.driver_id, directory.file.season),
                }
              })}
            />
          </Figure>
        )}
        {view === 'arrets' && <PitLane directory={directory} results={results} stops={stops} />}
        {view === 'circuit' && <CircuitHistory id={circuit} />}
      </DataBoundary>
      <Section title="Ce que cette page ne montre pas">
        <NoDetail kind="event" title="Détail non publié" withheld={BEYOND}>
          {BEYOND}
        </NoDetail>
      </Section>
    </>
  )
}

/** Une durée au-delà de laquelle le passage comprend une attente, pas seulement un arrêt : course suspendue, abandon. */
const LONG_MS = 120_000

function PitLane({
  directory,
  results,
  stops,
}: {
  directory: Directory
  results: SeasonResultsKind
  stops: readonly PitLanePass[]
}) {
  const passes = new Map<string, PitLanePass[]>()
  for (const stop of stops) passes.set(stop.driver_id, [...(passes.get(stop.driver_id) ?? []), stop])
  const timed = (list: readonly PitLanePass[]) =>
    list.flatMap(({ pit_lane_ms: ms }) => (ms !== null && ms < LONG_MS ? [ms] : []))
  const rows = [...passes]
    .map(([id, list]) => ({ id, list, best: timed(list).sort((a, b) => a - b)[0] ?? null }))
    .sort((a, b) => (a.best ?? Infinity) - (b.best ?? Infinity))
  return (
    <Figure
      title="Passage le plus court dans la voie des stands"
      unit="Secondes, de l’entrée à la sortie de la voie des stands"
      scope={`${plural(stops.length, 'passage')}, ${plural(rows.length, 'pilote')}.`}
      source={results.provenance}
      method="Durée entre l’entrée et la sortie de la voie des stands. Elle comprend la traversée à vitesse limitée : ce n’est pas le temps d’immobilisation. Un passage de plus de deux minutes, course suspendue ou réparation, reste dans le tableau sans entrer dans le classement."
      table={{
        rows,
        columns: [
          { label: 'Pilote', value: (row) => directory.driver(row.id) },
          { label: 'Passages', numeric: true, value: (row) => row.list.length },
          { label: 'Tours', value: (row) => row.list.map((stop) => stop.lap).join(', ') },
          {
            label: 'Durées',
            value: (row) =>
              row.list
                .map(({ pit_lane_ms: ms }) => (ms !== null && ms >= LONG_MS ? duration(ms, 1) : seconds(ms, 1)))
                .join(', '),
          },
        ],
      }}
    >
      <Bars
        label="Passage le plus court de chaque pilote"
        bars={rows.map((row) => ({
          id: row.id,
          label: directory.driver(row.id),
          detail: `${plural(row.list.length, 'passage')}, ${row.list.length > 1 ? 'tours' : 'tour'} ${row.list.map((stop) => stop.lap).join(', ')}`,
          value: row.best,
          text: seconds(row.best, 1),
          to: links.driver(row.id, directory.file.season),
        }))}
      />
    </Figure>
  )
}
