import { More, PageHead, Tabs } from '../components/ui'
import { DataBoundary } from '../components/DataBoundary'
import { NoDetail } from '../components/NoDetail'
import { ahead } from '../data/client'
import { useDirectory, useFile, useOptionalFile, usePair, useParam, useSeason, type Directory } from '../data/hooks'
import { Lab } from '../experiences/telemetry/Lab'
import type { TelemetryIndexKind, TelemetryLapEntry } from '../types/contracts'
import { duration } from '../utils/format'
import { detailedEvents, EventSelect, PairSelect, SeasonSelect } from './parts/controls'

const SESSIONS = [
  { value: 'Q', label: 'Qualifications' },
  { value: 'R', label: 'Course' },
] as const

export default function Telemetry() {
  const { season, seasons, setSeason } = useSeason()
  const directory = useDirectory(season)
  const events = detailedEvents(directory)
  const [askedEvent, setEvent] = useParam('gp')
  const [askedSession, setSession] = useParam('session')
  const event = events.find((entry) => entry.event_id === askedEvent) ?? events.at(-1)
  const session = askedSession === 'R' ? 'R' : 'Q'
  const index = useOptionalFile(
    'telemetry_index',
    `seasons/${season}/${event?.event_id}/${session}/telemetry/index.json`,
  )
  return (
    <>
      <PageHead
        eyeline={['Télémétrie', 'Écart estimé, incertitude affichée']}
        title="Laboratoire de télémétrie"
        lead="Deux tours superposés à la même position du circuit. Les courbes viennent de mesures reçues environ quatre fois par seconde, pas des données internes des écuries."
      >
        <SeasonSelect season={season} seasons={seasons} onChange={(next) => setSeason(next, ['gp', 'a', 'b'])} />
        {event && (
          <EventSelect directory={directory} value={event.event_id} onChange={(next) => setEvent(next, ['a', 'b'])} />
        )}
      </PageHead>
      <Tabs label="Séance" value={session} options={SESSIONS} onChange={(next) => setSession(next, ['a', 'b'])} />
      {index && index.laps.length > 1 ? (
        <DataBoundary resetKey={index.event_id + session}>
          <Pair directory={directory} index={index} />
        </DataBoundary>
      ) : (
        <NoDetail kind="telemetry_index" title="Aucun tour publié pour cette séance">
          {session === 'R'
            ? 'La télémétrie de course n’est collectée que pour des tours demandés explicitement au moteur.'
            : 'Les mesures de cette séance manquent ou n’ont pas passé les contrôles.'}{' '}
          Choisir une autre séance ou un autre Grand Prix.
        </NoDetail>
      )}
    </>
  )
}

const keyOf = (lap: TelemetryLapEntry) => `${lap.driver_id}.${lap.lap}`

function Pair({ directory, index }: { directory: Directory; index: TelemetryIndexKind }) {
  const [askedA, askedB, setPair] = usePair()
  const laps = [...index.laps].sort((x, y) => x.lap_time_ms - y.lap_time_ms)
  // Une adresse peut nommer un pilote sans préciser le tour : on prend alors son meilleur.
  const find = (asked: string | null) =>
    laps.find((lap) => keyOf(lap) === asked) ?? laps.find((lap) => lap.driver_id === asked)
  const first = find(askedA) ?? laps.find((lap) => lap !== find(askedB))!
  const wanted = find(askedB)
  const second = wanted && wanted !== first ? wanted : laps.find((lap) => lap !== first)!
  const root = `seasons/${index.season}/${index.event_id}/`
  ahead(['lap_trace', root + first.path], ['lap_trace', root + second.path])
  const a = useFile('lap_trace', root + first.path)
  const b = useFile('lap_trace', root + second.path)
  return (
    <>
      <div className="controls">
        <PairSelect
          kind="Tour"
          a={keyOf(first)}
          b={keyOf(second)}
          options={laps.map((lap) => ({
            value: keyOf(lap),
            label: `${directory.driver(lap.driver_id)}, tour ${lap.lap}, ${duration(lap.lap_time_ms)}`,
          }))}
          onChange={setPair}
        />
        <More to={`/pilotes/duel?saison=${index.season}&a=${first.driver_id}&b=${second.driver_id}`}>
          Leur duel sur la saison
        </More>
      </div>
      <Lab
        key={keyOf(first) + keyOf(second)}
        directory={directory}
        index={index}
        entries={[first, second]}
        traces={[a, b]}
      />
    </>
  )
}
