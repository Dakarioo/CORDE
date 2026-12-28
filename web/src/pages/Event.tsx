import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router'
import { links } from '../app/routes'
import { NotFound } from '../app/ErrorPage'
import { Bars } from '../charts/Bars'
import { DeltaBars } from '../charts/DeltaBars'
import { Figure } from '../charts/Figure'
import { Intervals } from '../charts/Intervals'
import { LineChart } from '../charts/LineChart'
import { Spread } from '../charts/Spread'
import { DataTable } from '../components/DataTable'
import { DataBoundary } from '../components/DataBoundary'
import { isWithheld, NoDetail } from '../components/NoDetail'
import { More, Notice, PageHead, Section, Stats, Tabs } from '../components/ui'
import { ahead } from '../data/client'
import {
  useDirectory,
  useFile,
  useNotes,
  useOptionalFile,
  usePair,
  useParam,
  useSeasons,
  type Directory,
} from '../data/hooks'
import { neutralisedBands } from '../data/select'
import { pairedPace, qualifyingDelta } from '../experiences/comparisons/duel'
import { useTitle } from '../hooks/useTitle'
import type { EventKind, WeatherSummary } from '../types/contracts'
import { date, duration, exclusionLabel, finishLabel, gap, MISSING, number, ordinal, percent, plural, points, seconds, shortEvent, signed, signedPercent, statusLabel } from '../utils/format' // prettier-ignore
import { CircuitHistory } from './Events'
import { detailedEvents, pairOf, PairSelect } from './parts/controls'
import { RaceStrategy } from './parts/RaceStrategy'

const VIEWS = [
  { value: 'resultats', label: 'Résultats' },
  { value: 'qualifications', label: 'Qualifications' },
  { value: 'rythme', label: 'Rythme' },
  { value: 'strategies', label: 'Stratégies' },
  { value: 'secteurs', label: 'Secteurs' },
  { value: 'circuit', label: 'Circuit' },
] as const
type View = (typeof VIEWS)[number]['value']

export default function EventPage() {
  const params = useParams()
  const root = `seasons/${params.season}/${params.event}`
  ahead(
    ['season', `seasons/${params.season}/season.json`],
    ['event', `${root}/event.json`],
    ['race_results', `${root}/R/results.json`],
  )
  const known = useSeasons().some((entry) => String(entry.season) === params.season)
  return known ? <Found season={Number(params.season)} id={params.event!} /> : <NotFound />
}

function Found({ season, id }: { season: number; id: string }) {
  const directory = useDirectory(season)
  const calendar = directory.events.get(id)
  useTitle(calendar && `${calendar.name} ${season}`)
  if (!calendar) return <NotFound />
  if (!calendar.sessions.length)
    return (
      <PageHead
        eyeline={[`Saison ${season}`, `Manche ${calendar.round}`]}
        title={shortEvent(calendar.name)}
        lead={
          isWithheld('event')
            ? 'Le détail de ce Grand Prix existe dans le moteur, mais son fournisseur n’a pas autorisé sa mise en ligne.'
            : 'Le détail de ce Grand Prix n’est pas publié : la course n’a pas encore eu lieu, ou ses données n’ont pas passé les contrôles.'
        }
      >
        <More to={`/grands-prix?saison=${season}`}>Voir la saison</More>
      </PageHead>
    )
  return <Detail directory={directory} id={id} />
}

const weatherText = (weather: WeatherSummary | undefined) => {
  if (!weather?.readings) return MISSING
  const [air, track] = [weather.air_temperature_c?.[1], weather.track_temperature_c?.[1]]
  return `${number(air, 0)} °C`.concat(track === undefined ? '' : ` / ${number(track, 0)} °C`)
}

function Detail({ directory, id }: { directory: Directory; id: string }) {
  const { season } = directory.file
  const root = `seasons/${season}/${id}`
  const event = useFile('event', `${root}/event.json`)
  const race = useFile('race_results', `${root}/R/results.json`)
  const [asked, setView] = useParam('vue')
  const view: View = VIEWS.find((entry) => entry.value === asked)?.value ?? 'resultats'
  const notes = useNotes()
  const calendar = directory.events.get(id)!
  const circuit = directory.circuits.get(calendar.circuit_id)
  const all = detailedEvents(directory)
  const index = all.findIndex((entry) => entry.event_id === id)
  const [before, after] = [all[index - 1], all[index + 1]]
  const winner = race.results.find((row) => row.finish === '1')
  const first = event.weekend.find((row) => row.qualifying_position === 1)
  const best = [...race.results].filter((row) => row.pace.best_ms !== null).sort((a, b) => a.pace.best_ms! - b.pace.best_ms!)[0] // prettier-ignore
  const weather = event.sessions.find((session) => session.code === 'R')?.weather
  const { quality } = event
  return (
    <>
      <PageHead
        eyeline={[`Saison ${season}`, `Manche ${calendar.round}`, date(calendar.race_start_utc)]}
        title={shortEvent(calendar.name)}
        lead={circuit && `${circuit.name}, ${circuit.locality}, ${circuit.country}.`}
      >
        {before && <More to={links.event(season, before.event_id)}>Précédent : {shortEvent(before.name)}</More>}
        {after && <More to={links.event(season, after.event_id)}>Suivant : {shortEvent(after.name)}</More>}
      </PageHead>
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
            value: duration(best?.pace.best_ms),
            detail: best && directory.driver(best.driver_id),
          },
          {
            label: 'Non classés',
            value: number(race.results.filter((row) => !/^\d+$/.test(row.finish)).length),
            detail: `sur ${plural(race.results.length, 'engagé')}`,
          },
          {
            label: 'Air / piste',
            value: weatherText(weather),
            detail: weather?.rain_share
              ? `Pluie sur ${percent(weather.rain_share * 100, 0)} des relevés`
              : 'Médianes pendant la course',
          },
        ]}
      />
      <Tabs label="Analyses de ce Grand Prix" value={view} options={VIEWS} onChange={(next) => setView(next)} />
      <DataBoundary resetKey={view}>
        {view === 'resultats' && <Results directory={directory} event={event} />}
        {view === 'qualifications' && <Qualifying directory={directory} root={root} />}
        {view === 'rythme' && <RacePace directory={directory} root={root} />}
        {view === 'strategies' && <RaceStrategy directory={directory} root={root} />}
        {view === 'secteurs' && <Sectors directory={directory} root={root} />}
        {view === 'circuit' && <CircuitHistory id={calendar.circuit_id} />}
      </DataBoundary>
      <Section
        title="Contrôles de qualité"
        lead={`${number(quality.passed)} contrôles réussis, ${number(quality.not_tested)} sans objet.`}
      >
        <div className="stack">
          {quality.completeness_pct !== null && quality.completeness_pct !== undefined && (
            <p className="note">
              {percent(quality.completeness_pct)} des champs attendus sont renseignés pour ce Grand Prix.
            </p>
          )}
          <Notice title={quality.warnings.length ? 'Écarts acceptés et signalés :' : 'Aucun écart signalé.'}>
            {quality.warnings.map((warning) => (
              <span key={warning}>{warning}</span>
            ))}
          </Notice>
          <Notice>{notes(event.notes)}</Notice>
        </div>
      </Section>
    </>
  )
}

function Results({ directory, event }: { directory: Directory; event: EventKind }) {
  const { season } = directory.file
  const race = useFile('race_results', `seasons/${season}/${event.event_id}/R/results.json`)
  const weekend = new Map(event.weekend.map((row) => [row.driver_id, row]))
  const winner = race.results[0]
  const moves = race.results.flatMap((row) => {
    const value = weekend.get(row.driver_id)?.positions_gained
    return value === null || value === undefined ? [] : [{ id: row.driver_id, value }]
  })
  return (
    <div className="stack">
      <Section title="Classement de la course">
        <DataTable
          caption="Classement de la course"
          hideCaption
          rows={race.results}
          rowKey={(row) => row.driver_id}
          columns={[
            {
              label: 'Pilote',
              value: (row) => <Link to={links.driver(row.driver_id, season)}>{directory.driver(row.driver_id)}</Link>,
            },
            { label: 'Arrivée', value: (row) => finishLabel(row.finish) },
            { label: 'Écurie', value: (row) => directory.team(row.constructor_id) },
            { label: 'Grille', numeric: true, value: (row) => (row.grid ? ordinal(row.grid) : 'Stands') },
            { label: 'Tours', numeric: true, value: (row) => row.laps },
            {
              label: 'Temps ou écart',
              numeric: true,
              value: (row) =>
                row === winner
                  ? duration(row.total_time_ms)
                  : row.total_time_ms !== null && winner.total_time_ms !== null && row.laps === winner.laps
                    ? gap(row.total_time_ms - winner.total_time_ms)
                    : statusLabel(row.status),
            },
            { label: 'Points', numeric: true, value: (row) => points(row.points) },
          ]}
        />
      </Section>
      <Figure
        title="Places gagnées ou perdues"
        unit="Places, de la grille à l’arrivée"
        scope={`${plural(moves.length, 'pilote classé', 'pilotes classés')}, dans l’ordre d’arrivée.`}
        source={event.provenance}
        metrics={['positions_gained']}
        method="Place sur la grille moins place à l’arrivée, pilotes classés seulement. Un départ depuis les stands n’a pas de place de grille."
        table={{
          rows: moves,
          columns: [
            { label: 'Pilote', value: (row) => directory.driver(row.id) },
            { label: 'Places', numeric: true, value: (row) => signed(row.value) },
          ],
        }}
      >
        <DeltaBars
          label="Places gagnées ou perdues par pilote"
          format={(value) => signed(value)}
          sides={['Places gagnées', 'Places perdues']}
          deltas={moves.map(({ id, value }) => ({ id, label: directory.code(id), title: directory.driver(id), value }))}
        />
      </Figure>
    </div>
  )
}

function Qualifying({ directory, root }: { directory: Directory; root: string }) {
  const file = useOptionalFile('qualifying_results', `${root}/Q/results.json`)
  if (!file) return <NoQualifying kind="qualifying_results" />
  const best = (row: (typeof file.results)[number]) => row.phases_ms.findLast((time) => time !== null) ?? null
  const last = (row: (typeof file.results)[number]) => row.gaps_pct.findLastIndex((value) => value !== null)
  return (
    <Figure
      title="Écart au premier de chaque phase"
      unit="% du meilleur temps de la phase atteinte"
      scope={plural(file.results.length, 'pilote')}
      source={file.provenance}
      metrics={['qualifying_result', 'qualifying_gap']}
      method="Chaque pilote est comparé au meilleur temps de la dernière phase où il a tourné. Les phases ne se comparent pas entre elles : la piste évolue."
      table={{
        rows: file.results,
        columns: [
          { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
          { label: 'Place', numeric: true, value: (row) => ordinal(row.position) },
          ...([0, 1, 2] as const).map((phase) => ({
            label: `Q${phase + 1}`,
            numeric: true,
            value: (row: (typeof file.results)[number]) =>
              row.phases_ms[phase] === null && row.missing[`q${phase + 1}_ms`] === 'not_applicable'
                ? 'Éliminé'
                : duration(row.phases_ms[phase]),
          })),
          { label: 'Tours annulés', numeric: true, value: (row) => row.deleted_laps },
        ],
      }}
    >
      <Bars
        label="Écarts en qualifications"
        bars={file.results.map((row) => ({
          id: row.driver_id,
          label: directory.driver(row.driver_id),
          detail: last(row) < 0 ? 'Aucun temps' : `${duration(best(row))} en Q${last(row) + 1}`,
          value: row.gaps_pct[last(row)] ?? null,
          text: signedPercent(row.gaps_pct[last(row)]),
          to: links.driver(row.driver_id, directory.file.season),
        }))}
      />
    </Figure>
  )
}
const NoQualifying = ({ kind }: { kind: 'qualifying_results' | 'sectors' }) => (
  <NoDetail kind={kind} title="Qualifications absentes">
    Aucune source n’a fourni cette séance. Rien n’est affiché plutôt qu’un classement reconstitué depuis la grille.
  </NoDetail>
)

function RacePace({ directory, root }: { directory: Directory; root: string }) {
  ahead(['race_pace', `${root}/R/pace.json`], ['laps', `${root}/R/laps.json`])
  const pace = useFile('race_pace', `${root}/R/pace.json`)
  const laps = useFile('laps', `${root}/R/laps.json`)
  const qualifying = useOptionalFile('qualifying_results', `${root}/Q/results.json`)
  const notes = useNotes()
  const [askedA, askedB, setPair] = usePair()
  const [everything, setEverything] = useState(false)
  const ranked = useMemo(() => [...pace.drivers].sort((x, y) => x.relative_pace_pct - y.relative_pace_pct), [pace])
  const bands = useMemo(() => neutralisedBands(laps), [laps])
  const [a, b] = pairOf(ranked.map((row) => row.driver_id), askedA, askedB) // prettier-ignore
  const lines = useMemo(
    () =>
      ([b, a] as const).map((id) => {
        const row = laps.drivers.find((driver) => driver.driver_id === id)
        return {
          id,
          label: directory.family(id),
          role: id === a ? ('a' as const) : ('b' as const),
          points:
            row?.lap.map((x, i) => ({ x, y: everything || row.pace_exclusion[i] === null ? row.time_ms[i] : null })) ??
            [],
        }
      }),
    [laps, a, b, directory, everything],
  )
  const paired = pairedPace(pace, a, b)
  const qualifyingGap = qualifying && qualifyingDelta(qualifying, a, b)
  const rowOf = (id: string) => laps.drivers.find((driver) => driver.driver_id === id)
  const lapCount = Math.max(...laps.drivers.flatMap((driver) => driver.lap))
  return (
    <div className="stack">
      <Figure
        title="Rythme de course"
        unit="% d’écart à la médiane du peloton, un point par tour"
        scope={`${plural(pace.drivers.length, 'pilote')} avec assez de tours comparables.`}
        source={pace.provenance}
        metrics={['relative_pace', 'consistency']}
        method={<Steps items={pace.method} />}
        warnings={notes(pace.notes)}
        legend={[
          { swatch: 'a', label: directory.driver(a) },
          { swatch: 'b', label: directory.driver(b) },
          { swatch: 'context', label: 'Autres pilotes' },
        ]}
        aside={
          <div className="controls">
            <PairSelect
              a={a}
              b={b}
              options={ranked.map((row) => ({ value: row.driver_id, label: directory.driver(row.driver_id) }))}
              onChange={setPair}
            />
          </div>
        }
        table={{
          rows: ranked,
          columns: [
            { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
            { label: 'Médiane', numeric: true, value: (row) => signedPercent(row.relative_pace_pct) },
            { label: 'Étendue interquartile', numeric: true, value: (row) => percent(row.relative_iqr_pct, 2) },
            { label: 'Tours retenus', numeric: true, value: (row) => row.relative_laps },
            {
              label: 'Tours équivalents indépendants',
              numeric: true,
              value: (row) => number(row.effective_observations),
            },
            { label: 'Régularité', numeric: true, value: (row) => seconds(row.detrended_stddev_ms) },
          ],
        }}
      >
        <Spread
          label="Rythme relatif de chaque pilote, du plus rapide au plus lent"
          format={(value) => signedPercent(value, 1)}
          onSelect={(id) => setPair(id, id === b ? a : b)}
          rows={ranked.map((row) => ({
            id: row.driver_id,
            label: directory.family(row.driver_id),
            center: row.relative_pace_pct,
            spread: row.relative_iqr_pct,
            role: row.driver_id === a ? 'a' : row.driver_id === b ? 'b' : 'context',
            points: row.relative_pct.filter((value, i): value is number => value !== null && row.exclusion[i] === null),
          }))}
        />
      </Figure>
      <Figure
        title={`${directory.family(a)} et ${directory.family(b)}, tour par tour`}
        unit="Temps au tour"
        scope={
          paired.delta === null
            ? `Trop peu de tours appariés (${paired.laps}) pour conclure sur le rythme.`
            : `${directory.family(b)} moins ${directory.family(a)} : ${signedPercent(paired.delta)} en médiane sur ${plural(paired.laps, 'tour apparié', 'tours appariés')}${qualifyingGap === null ? '' : `, ${signedPercent(qualifyingGap)} en qualifications`}.`
        }
        source={laps.provenance}
        metrics={['race_pace', 'lap_selection']}
        method="Écart apparié : les deux pilotes au même numéro de tour, tours retenus des deux côtés, puis médiane. Positif : le pilote B est plus lent. Une interruption de la courbe signale un tour écarté ou sans temps."
        warnings={notes(laps.notes)}
        legend={[
          { swatch: 'a', label: directory.driver(a) },
          { swatch: 'b', label: directory.driver(b) },
          ...(bands.length ? [{ swatch: 'band' as const, label: 'Course neutralisée' }] : []),
        ]}
        aside={
          <button type="button" className="chip" aria-pressed={everything} onClick={() => setEverything(!everything)}>
            Montrer les tours écartés
          </button>
        }
        table={{
          rows: Array.from({ length: lapCount }, (_, i) => i + 1),
          columns: [
            { label: 'Tour', value: (lap: number) => lap },
            ...[a, b].flatMap((id) => {
              const row = rowOf(id)
              return [
                {
                  label: directory.family(id),
                  numeric: true,
                  value: (lap: number) => duration(row?.time_ms[row.lap.indexOf(lap)]),
                },
                {
                  label: 'Écarté',
                  value: (lap: number) => {
                    const code = row?.pace_exclusion[row.lap.indexOf(lap)]
                    return code ? exclusionLabel(code) : ''
                  },
                },
              ]
            }),
          ],
        }}
      >
        <LineChart
          label={`temps au tour de ${directory.driver(a)} et ${directory.driver(b)}`}
          lines={lines}
          bands={bands}
          height={320}
          x={{ label: 'Tour', format: (x) => `Tour ${x}`, short: String }}
          y={{ format: (value) => duration(value, 1) }}
        />
      </Figure>
      <div className="grid">
        <div className="c8">
          <Figure
            title="Coéquipiers sur les mêmes tours"
            unit="% d’écart de rythme, intervalle à 95 %"
            scope={plural(pace.teammates.length, 'paire')}
            source={pace.provenance}
            metrics={['relative_pace', 'teammates']}
            method="Le premier nom sert de référence. Intervalle obtenu par rééchantillonnage de blocs de tours d’un même relais. S’il touche zéro, la course ne départage pas les deux coéquipiers."
            table={{
              rows: pace.teammates,
              columns: [
                {
                  label: 'Paire',
                  value: (row) => `${directory.family(row.driver_a)}, ${directory.family(row.driver_b)}`,
                },
                { label: 'Écart', numeric: true, value: (row) => signedPercent(row.delta_pct.estimate) },
                { label: 'De', numeric: true, value: (row) => signedPercent(row.delta_pct.low) },
                { label: 'À', numeric: true, value: (row) => signedPercent(row.delta_pct.high) },
                { label: 'Tours', numeric: true, value: (row) => row.paired_laps },
              ],
            }}
          >
            <Intervals
              label="Écart de rythme entre coéquipiers"
              format={(value) => signedPercent(value)}
              sides={['Second plus rapide', 'Premier plus rapide']}
              rows={pace.teammates.map((row) => ({
                id: row.constructor_id + row.driver_b,
                label: `${directory.family(row.driver_a)}, ${directory.family(row.driver_b)}`,
                detail: `${directory.team(row.constructor_id)}, ${row.paired_laps} tours`,
                ...row.delta_pct,
              }))}
            />
          </Figure>
        </div>
        <div className="c4">
          <h3 className="sub">Tours écartés du rythme</h3>
          <DataTable
            caption="Tours écartés, par raison"
            hideCaption
            rows={pace.excluded_laps}
            rowKey={(row) => row.reason}
            columns={[
              { label: 'Raison', value: (row) => exclusionLabel(row.reason) },
              { label: 'Tours', numeric: true, value: (row) => row.count },
            ]}
          />
        </div>
      </div>
    </div>
  )
}
export const Steps = ({ items }: { items: readonly string[] }) => (
  <ul className="steps">
    {items.map((item) => (
      <li key={item}>{item.replace(/`/g, '')}</li>
    ))}
  </ul>
)

const SESSIONS = [
  { value: 'Q', label: 'Qualifications' },
  { value: 'R', label: 'Course' },
] as const

function Sectors({ directory, root }: { directory: Directory; root: string }) {
  const [asked, setSession] = useParam('session')
  const session = asked === 'R' ? 'R' : 'Q'
  const file = useOptionalFile('sectors', `${root}/${session}/sectors.json`)
  const notes = useNotes()
  const rows = file?.results ?? []
  const [season, event] = root.split('/').slice(1)
  return (
    <div className="stack">
      <Tabs label="Séance" value={session} options={SESSIONS} onChange={(next) => setSession(next)} />
      {!file ? (
        <NoQualifying kind="sectors" />
      ) : (
        <Figure
          title="Meilleurs secteurs"
          unit="Écart au meilleur, en secondes, somme des trois secteurs"
          scope={plural(rows.length, 'pilote')}
          source={file.provenance}
          metrics={['sectors']}
          method="Meilleur temps de chaque pilote dans chaque secteur, réalisés parfois dans des tours différents. Le tour théorique les additionne : personne ne l’a roulé."
          warnings={notes(file.notes)}
          aside={<More to={links.telemetry(Number(season), event, session)}>Superposer deux tours</More>}
          table={{
            rows,
            columns: [
              { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
              ...([0, 1, 2] as const).map((i) => ({
                label: `Secteur ${i + 1}`,
                numeric: true,
                value: (row: (typeof rows)[number]) => seconds(row.sectors_ms[i]),
              })),
              { label: 'Meilleur tour', numeric: true, value: (row) => duration(row.best_lap_ms) },
              { label: 'Tour théorique', numeric: true, value: (row) => duration(row.theoretical_best_ms) },
              { label: 'Non réalisé', numeric: true, value: (row) => seconds(row.unrealised_ms) },
              {
                label: 'Vitesse au radar',
                numeric: true,
                value: (row) => (row.speed_trap_kmh === null ? MISSING : `${number(row.speed_trap_kmh)} km/h`),
              },
            ],
          }}
        >
          <SectorGrid directory={directory} rows={rows} />
        </Figure>
      )}
    </div>
  )
}

/** Écarts par secteur : l'intensité du bleu double le nombre, elle ne le remplace pas. */
function SectorGrid({
  directory,
  rows,
}: {
  directory: Directory
  rows: { driver_id: string; gaps_ms: (number | null)[]; theoretical_best_ms: number | null }[]
}) {
  const top = Math.max(1, ...rows.flatMap((row) => row.gaps_ms.map((value) => value ?? 0)))
  const sorted = [...rows].sort((a, b) => (a.theoretical_best_ms ?? Infinity) - (b.theoretical_best_ms ?? Infinity))
  return (
    <div className="heat" role="group" aria-label="Écarts par secteur, valeurs dans le tableau">
      <span />
      {[1, 2, 3].map((sector) => (
        <em key={sector}>Secteur {sector}</em>
      ))}
      {sorted.map((row) => (
        <div key={row.driver_id}>
          <span>{directory.family(row.driver_id)}</span>
          {row.gaps_ms.map((value, i) => {
            // Teinte plafonnée : le texte sombre reste lisible jusqu'au plus foncé. Le meilleur temps seul est en bleu plein.
            const tint = value === null ? 0 : Math.round((1 - value / top) ** 2 * 58)
            return (
              <b
                key={i}
                data-best={value === 0}
                style={{ background: value ? `color-mix(in oklab, var(--blue) ${tint}%, #eef1f5)` : undefined }}
              >
                {value === null ? MISSING : value === 0 ? 'Meilleur' : gap(value)}
              </b>
            )
          })}
        </div>
      ))}
    </div>
  )
}
