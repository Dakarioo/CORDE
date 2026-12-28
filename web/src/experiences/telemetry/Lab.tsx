import { Pause, Play } from 'lucide-react'
import { memo, useEffect, useMemo, useState, type ComponentProps } from 'react'
import { Figure, type LegendItem } from '../../charts/Figure'
import { LineChart, type Band, type Line } from '../../charts/LineChart'
import { DataTable } from '../../components/DataTable'
import { Notice, Section } from '../../components/ui'
import { useNotes, type Directory } from '../../data/hooks'
import type { LapTraceKind, TelemetryIndexKind, TelemetryLapEntry } from '../../types/contracts'
import { duration, gap, MISSING, number, percent, seconds, signed, withUnit } from '../../utils/format'
import { compareLaps, gapPositions, GRID, lapWarnings, sectorGaps, sectorPositions, type LapSide } from './compare'
import { TrackMap } from './TrackMap'
import './telemetry.css'

const CHANNELS = [
  { id: 'speed', label: 'Vitesse', unit: 'km/h', height: 230, digits: 0, domain: undefined, ticks: undefined },
  { id: 'throttle', label: 'Accélérateur', unit: '%', height: 118, digits: 0, domain: [-4, 104], ticks: [0, 50, 100] },
  { id: 'brake', label: 'Frein', unit: '%', height: 104, digits: 0, domain: [-6, 106], ticks: [0, 100] },
  { id: 'gear', label: 'Rapport', unit: 'rapport', height: 118, digits: 0, domain: [0.5, 8.5], ticks: [2, 4, 6, 8] },
  { id: 'rpm', label: 'Régime', unit: 'tr/min', height: 130, digits: 0, domain: undefined, ticks: undefined },
] as const satisfies readonly {
  id: keyof LapSide
  label: string
  unit: string
  height: number
  digits: number
  domain: readonly [number, number] | undefined
  ticks: readonly number[] | undefined
}[]
type Channel = (typeof CHANNELS)[number]['id']

// Réglages fixes, hors du composant : un objet recréé à chaque mouvement du curseur ferait redessiner chaque courbe.
const AXES = Object.fromEntries(
  CHANNELS.map(({ id, digits, domain, ticks }) => [
    id,
    { format: (y: number) => number(y, digits), domain: domain as [number, number] | undefined, ticks },
  ]),
) as Record<Channel, ComponentProps<typeof LineChart>['y']>
const DELTA_AXIS = { format: (y: number) => gap(y, 2), zero: true }
const ZERO = { value: 0, label: '' }

/** Vitesse de relecture : un tour dure environ douze secondes. */
const REPLAY = 7

interface Props {
  directory: Directory
  index: TelemetryIndexKind
  entries: [TelemetryLapEntry, TelemetryLapEntry]
  traces: [LapTraceKind, LapTraceKind]
}

export function Lab({ directory, index, entries, traces }: Props) {
  const [a, b] = traces
  const [cursor, setCursor] = useState(Math.round(GRID * 0.12))
  const [playing, setPlaying] = useState(false)
  const [shown, setShown] = useState<readonly Channel[]>(['speed', 'throttle', 'brake', 'gear'])
  const notes = useNotes()
  const compared = useMemo(() => compareLaps(a, b, index), [a, b, index])
  const { distance } = compared
  const sectors = useMemo(() => sectorPositions(a), [a])
  const sectorIndex = useMemo(() => sectors.map((position) => Math.round(position * (GRID - 1))), [sectors])
  const same = a.driver_id === b.driver_id
  const label = (trace: LapTraceKind) => directory.family(trace.driver_id) + (same ? `, tour ${trace.lap}` : '')
  const [nameA, nameB] = [label(a), label(b)]
  const length = distance.at(-1)!

  useEffect(() => {
    if (!playing) return
    const total = compared.a.at.at(-1)!
    const from = cursor >= GRID - 1 ? 0 : compared.a.at[cursor]
    const start = performance.now()
    let frame = requestAnimationFrame(function step(now) {
      const at = from + (now - start) * REPLAY
      if (at >= total) {
        setCursor(GRID - 1)
        setPlaying(false)
        return
      }
      setCursor(compared.a.at.findIndex((value) => value >= at))
      frame = requestAnimationFrame(step)
    })
    return () => cancelAnimationFrame(frame)
    // La relecture part du curseur au moment du clic, sans redémarrer à chaque image.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, compared])

  const bands = useMemo<Band[]>(
    () => traces.flatMap((trace) => gapPositions(trace).map(([from, to]) => ({ from: from * length, to: to * length, label: 'Sans mesure' }))), // prettier-ignore
    [traces, length],
  )
  // Le mot « Sans mesure » n'est écrit qu'une fois : les autres canaux gardent la plage grisée.
  const silent = useMemo(() => bands.map((band) => ({ ...band, label: '' })), [bands])
  const marks = useMemo(
    () => [...sectors.map((position, i) => ({ x: position * length, label: `S${i + 1}` })), { x: length, label: 'S3' }],
    [sectors, length],
  )
  const channelLines = useMemo(
    () =>
      Object.fromEntries(
        CHANNELS.map(({ id }) => [
          id,
          [
            {
              id: 'b',
              label: nameB,
              role: 'b' as const,
              points: distance.map((x, i) => ({ x, y: compared.b[id][i] })),
            },
            {
              id: 'a',
              label: nameA,
              role: 'a' as const,
              points: distance.map((x, i) => ({ x, y: compared.a[id][i] })),
            },
          ] satisfies Line[],
        ]),
      ) as unknown as Record<Channel, Line[]>,
    [compared, distance, nameA, nameB],
  )
  const deltaLine = useMemo<Line[]>(
    () => [
      {
        id: 'delta',
        label: `${nameB} moins ${nameA}`,
        role: 'a',
        points: distance.map((x, i) => ({ x, y: compared.delta[i] })),
      },
    ],
    [compared, distance, nameA, nameB],
  )
  const margin = useMemo(
    () =>
      distance.map((x, i) => {
        const [value, room] = [compared.delta[i], compared.uncertainty[i]]
        return {
          x,
          low: value === null || room === null ? null : value - room,
          high: value === null || room === null ? null : value + room,
        }
      }),
    [compared, distance],
  )
  const legend: LegendItem[] = [
    { swatch: 'a', label: `${nameA}, ${duration(a.lap_time_ms)}` },
    { swatch: 'b', label: `${nameB}, ${duration(b.lap_time_ms)}` },
    ...(bands.length ? [{ swatch: 'band' as const, label: 'Sans mesure' }] : []),
  ]
  const x = useMemo(
    () => ({
      label: 'Distance',
      format: (metres: number) => `${number(metres)} m`,
      short: (metres: number) => `${number(metres / 1000, 0)} km`,
      ticks: Array.from({ length: Math.floor(length / 1000) }, (_, i) => (i + 1) * 1000),
    }),
    [length],
  )
  const scope = `${directory.event(index.event_id)} ${index.season}, ${index.session === 'Q' ? 'qualifications' : 'course'}, un tour par pilote.`
  const warnings = lapWarnings(entries, traces, directory.family)
  const samples = Array.from({ length: 21 }, (_, i) => Math.round((i * (GRID - 1)) / 20))
  const [delta, room] = [compared.delta[cursor], compared.uncertainty[cursor]]
  const isClear = delta !== null && room !== null && Math.abs(delta) > room
  const at = (side: LapSide, id: Channel) => withUnit(side[id][cursor], id === 'gear' ? '' : CHANNELS.find((channel) => channel.id === id)!.unit).trim() // prettier-ignore

  return (
    <div className="lab">
      <div className="lab-side">
        <div className="lab-map">
          <TrackMap side={compared.a} sectors={sectorIndex} cursor={cursor} />
          <button type="button" className="pill ghost" onClick={() => setPlaying(!playing)}>
            {playing ? 'Pause' : 'Relire le tour'}
            {playing ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
          </button>
        </div>
        <dl className="readout" aria-label="Valeurs au curseur">
          <div className="readout-head">
            <dt>{number(distance[cursor])} m</dt>
            <dd>{nameA}</dd>
            <dd>{nameB}</dd>
          </div>
          {CHANNELS.map((channel) => (
            <div key={channel.id}>
              <dt>{channel.label}</dt>
              <dd>{at(compared.a, channel.id)}</dd>
              <dd>{at(compared.b, channel.id)}</dd>
            </div>
          ))}
          <div className="readout-delta">
            <dt>Écart estimé</dt>
            <dd>
              <b>{gap(delta, 2)}</b>
              <small>
                {delta === null
                  ? 'Non calculé ici'
                  : `± ${seconds(room, 2)}. ${isClear ? `${delta > 0 ? nameA : nameB} devant` : 'Dans l’incertitude'}`}
              </small>
            </dd>
          </div>
        </dl>
      </div>
      <div className="stack">
        {warnings.length > 0 && (
          <Notice>
            {warnings.map((warning) => (
              <span key={warning}>{warning}</span>
            ))}
          </Notice>
        )}
        <Figure
          title="Canaux superposés"
          unit="Selon la distance estimée depuis la ligne"
          scope={scope}
          source={a.provenance}
          metrics={['telemetry_profile', 'lap_comparison']}
          method={`Les deux tours sont lus à la même position du circuit. Vitesse interpolée entre deux mesures ; pédales, rapport et régime maintenus à la dernière valeur reçue. Tracés allégés par le moteur : ${number(a.reduction.kept)} mesures gardées sur ${number(a.reduction.received)} pour ${nameA}, ${number(b.reduction.kept)} sur ${number(b.reduction.received)} pour ${nameB}, sans déplacer la vitesse de plus de ${number(Math.max(a.reduction.max_speed_error_kmh, b.reduction.max_speed_error_kmh), 1)} km/h.`}
          legend={legend}
          aside={
            <div className="chips" role="group" aria-label="Canaux affichés">
              {CHANNELS.map((channel) => (
                <button
                  key={channel.id}
                  type="button"
                  className="chip"
                  aria-pressed={shown.includes(channel.id)}
                  onClick={() =>
                    setShown(
                      shown.includes(channel.id) ? shown.filter((id) => id !== channel.id) : [...shown, channel.id],
                    )
                  }
                >
                  {channel.label}
                </button>
              ))}
            </div>
          }
          table={{
            rows: samples,
            columns: [
              { label: 'Distance', value: (i: number) => `${number(distance[i])} m` },
              ...CHANNELS.flatMap((channel) =>
                ([nameA, nameB] as const).map((name, side) => ({
                  label: `${channel.label} ${name}`,
                  numeric: true,
                  value: (i: number) => withUnit((side ? compared.b : compared.a)[channel.id][i], channel.unit),
                })),
              ),
            ],
          }}
        >
          {shown.length === 0 && <p className="note">Aucun canal affiché.</p>}
          {CHANNELS.filter((channel) => shown.includes(channel.id)).map((channel) => (
            <div key={channel.id} className="channel">
              <h3>
                {channel.label} <small>{channel.unit}</small>
              </h3>
              <LineChart
                label={`${channel.label} de ${nameA} et ${nameB}`}
                lines={channelLines[channel.id]}
                height={channel.height}
                bands={channel.id === 'speed' ? bands : silent}
                marks={channel.id === 'speed' ? marks : undefined}
                x={x}
                y={AXES[channel.id]}
                cursor={cursor}
                onCursor={setCursor}
              />
            </div>
          ))}
        </Figure>
        {compared.isAligned ? (
          <Figure
            title="Écart estimé le long du tour"
            unit={`Secondes, ${nameB} moins ${nameA}`}
            scope={scope}
            source={a.provenance}
            metrics={['lap_comparison', 'telemetry_uncertainty']}
            method={`Différence entre les instants de passage au même endroit. L’écart est mesuré aux fins de secteur et à l’arrivée ; partout ailleurs, il est estimé depuis la distance reconstruite. La bande donne l’incertitude de l’endroit${index.uncertainty?.coordinate_gap_p90_m ? ` : neuf positions sur dix sont justes à ${number(index.uncertainty.coordinate_gap_p90_m, 1)} m près, soit plus de temps là où la voiture roule lentement` : ''}.`}
            legend={[
              { swatch: 'a', label: `Au-dessus de zéro : ${nameA} devant` },
              ...(index.uncertainty?.coordinate_gap_p90_m
                ? [{ swatch: 'soft' as const, label: 'Incertitude locale' }]
                : []),
            ]}
            warnings={[
              ...notes(index.notes),
              ...(compared.reductionMs >= 5
                ? [
                    `Les tracés sont allégés pour le site : par endroits, la courbe peut s’écarter de ${number(compared.reductionMs)} ms au plus, en plus de la bande.`,
                  ]
                : []),
            ]}
            table={{
              rows: samples,
              columns: [
                { label: 'Distance', value: (i: number) => `${number(distance[i])} m` },
                { label: 'Écart estimé', numeric: true, value: (i: number) => gap(compared.delta[i]) },
                {
                  label: 'Incertitude',
                  numeric: true,
                  value: (i: number) =>
                    compared.uncertainty[i] === null ? MISSING : `± ${seconds(compared.uncertainty[i])}`,
                },
              ],
            }}
          >
            <LineChart
              label={`écart estimé entre ${nameA} et ${nameB}`}
              lines={deltaLine}
              margin={margin}
              marks={marks}
              bands={bands}
              height={250}
              reference={ZERO}
              x={x}
              y={DELTA_AXIS}
              cursor={cursor}
              onCursor={setCursor}
            />
          </Figure>
        ) : (
          <Notice title="Écart progressif non calculé.">
            La distance reconstruite d’un des deux tours n’est pas cohérente avec les autres. Les secteurs chronométrés,
            eux, restent exacts.
          </Notice>
        )}
        <LapTables entries={entries} traces={traces} nameA={nameA} nameB={nameB} />
      </div>
    </div>
  )
}

interface LapTablesProps extends Pick<Props, 'entries' | 'traces'> {
  nameA: string
  nameB: string
}
/** Tableaux du bas de page. Ils ne dépendent pas du curseur : `memo` les laisse en place pendant qu'il bouge. */
const LapTables = memo(function LapTables({ entries, traces, nameA, nameB }: LapTablesProps) {
  const [a, b] = traces
  const splits = sectorGaps(a, b)
  return (
    <>
      <div className="grid">
        <div className="c6">
          <Section title="Secteurs" lead="Temps chronométrés : ils sont exacts.">
            <DataTable
              caption="Temps par secteur"
              hideCaption
              rows={[
                ...splits,
                { sector: 0, a: a.lap_time_ms, b: b.lap_time_ms, delta: b.lap_time_ms - a.lap_time_ms },
              ]}
              rowKey={(row) => row.sector}
              columns={[
                { label: 'Secteur', value: (row) => (row.sector ? `Secteur ${row.sector}` : 'Tour') },
                { label: nameA, numeric: true, value: (row) => (row.sector ? seconds(row.a) : duration(row.a)) },
                {
                  label: `${nameB} `,
                  numeric: true,
                  value: (row) => (row.sector ? seconds(row.b) : duration(row.b)),
                },
                { label: 'Écart', numeric: true, value: (row) => gap(row.delta) },
              ]}
            />
          </Section>
        </div>
        <div className="c6">
          <Section title="Profil" lead="Part du tour et vitesses, sur les mesures reçues.">
            <Profiles entries={entries} traces={traces} names={[nameA, nameB]} />
          </Section>
        </div>
      </div>
      <Braking entries={entries} names={[nameA, nameB]} />
    </>
  )
})

function Profiles({
  entries,
  traces,
  names,
}: {
  entries: TelemetryLapEntry[]
  traces: LapTraceKind[]
  names: string[]
}) {
  const rows: { label: string; read: (i: number) => string }[] = [
    { label: 'Vitesse maximale', read: (i) => withUnit(traces[i].profile.top_speed_kmh, 'km/h') },
    { label: 'Vitesse minimale', read: (i) => withUnit(traces[i].profile.min_speed_kmh, 'km/h') },
    { label: 'Vitesse moyenne', read: (i) => withUnit(traces[i].profile.mean_speed_kmh, 'km/h', 1) },
    { label: 'Plein gaz', read: (i) => percent(traces[i].profile.full_throttle_pct) },
    { label: 'Au frein', read: (i) => percent(traces[i].profile.braking_pct) },
    { label: 'Ni l’un ni l’autre', read: (i) => percent(traces[i].profile.coasting_pct) },
    { label: 'Changements de rapport', read: (i) => number(traces[i].profile.gear_changes) },
    { label: 'Phases de freinage', read: (i) => number(entries[i].profile.braking_phases) },
    { label: 'Part du tour mesurée', read: (i) => percent(traces[i].profile.measured_pct) },
  ]
  return (
    <DataTable
      caption="Profil des deux tours"
      hideCaption
      rows={rows}
      rowKey={(row) => row.label}
      columns={[
        { label: 'Grandeur', value: (row) => row.label },
        { label: names[0], numeric: true, value: (row) => row.read(0) },
        { label: `${names[1]} `, numeric: true, value: (row) => row.read(1) },
      ]}
    />
  )
}

/** Freinages associés par position : deux freinages éloignés de plus de 150 m ne sont pas le même virage. */
const SAME_CORNER_M = 150
function Braking({ entries, names }: { entries: TelemetryLapEntry[]; names: string[] }) {
  const [first, second] = entries.map((entry) => entry.braking_zones)
  if (!first.length || !second.length) return null
  const rows = first.map((zone) => {
    const near = second.reduce((best, other) => (Math.abs(other.start_distance_m - zone.start_distance_m) < Math.abs(best.start_distance_m - zone.start_distance_m) ? other : best)) // prettier-ignore
    return { zone, other: Math.abs(near.start_distance_m - zone.start_distance_m) <= SAME_CORNER_M ? near : null }
  })
  return (
    <Section
      title="Freinages"
      lead="Le début d’un freinage n’est connu qu’à une mesure près : l’incertitude figure à côté de la distance."
    >
      <DataTable
        caption="Freinages des deux tours, associés par position"
        hideCaption
        rows={rows}
        rowKey={(row) => row.zone.zone}
        columns={[
          {
            label: 'Freinage',
            value: ({ zone }) => `N° ${zone.zone}${zone.touches_gap ? ' (mesure incomplète)' : ''}`,
          },
          {
            label: `Début, ${names[0]}`,
            numeric: true,
            value: ({ zone }) => `${number(zone.start_distance_m)} m ± ${reach(zone)}`,
          },
          {
            label: `Début, ${names[1]}`,
            numeric: true,
            value: ({ other }) =>
              other ? `${number(other.start_distance_m)} m ± ${reach(other)}` : 'Aucun au même endroit',
          },
          {
            label: 'Écart',
            numeric: true,
            value: ({ zone, other }) =>
              other ? `${signed(other.start_distance_m - zone.start_distance_m)} m` : MISSING,
          },
          {
            label: 'Vitesse d’entrée',
            numeric: true,
            value: ({ zone, other }) => `${number(zone.entry_speed_kmh)} / ${number(other?.entry_speed_kmh)}`,
          },
          {
            label: 'Vitesse minimale',
            numeric: true,
            value: ({ zone, other }) => `${number(zone.min_speed_kmh)} / ${number(other?.min_speed_kmh)}`,
          },
          {
            label: 'Durée',
            numeric: true,
            value: ({ zone, other }) => `${seconds(zone.duration_ms, 1)} / ${seconds(other?.duration_ms, 1)}`,
          },
        ]}
      />
    </Section>
  )
}
/** Distance parcourue pendant l'incertitude sur l'instant du freinage. */
const reach = (zone: TelemetryLapEntry['braking_zones'][number]) =>
  zone.onset_uncertainty_ms === null
    ? MISSING
    : `${number((zone.entry_speed_kmh / 3.6) * (zone.onset_uncertainty_ms / 1000))} m`
