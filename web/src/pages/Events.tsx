import { Link } from 'react-router'
import { links } from '../app/routes'
import { Histogram } from '../charts/Histogram'
import { Figure } from '../charts/Figure'
import { DataTable } from '../components/DataTable'
import { isWithheld, NoDetail } from '../components/NoDetail'
import { PageHead, Section, Select, Tabs } from '../components/ui'
import { useDirectory, useFile, useNames, useNotes, useParam, useSeason } from '../data/hooks'
import {
  duration,
  number,
  ordinal,
  percent,
  plural,
  points,
  seasonSpan,
  shortEvent,
  signedPercent,
} from '../utils/format'
import { Calendar } from './parts/Calendar'
import { SeasonSelect } from './parts/controls'

const VIEWS = [
  { value: 'saison', label: 'Par saison' },
  { value: 'circuits', label: 'Par circuit' },
] as const
type View = (typeof VIEWS)[number]['value']

export default function Events() {
  const [view, setView] = useParam('vue')
  const active: View = view === 'circuits' ? 'circuits' : 'saison'
  return (
    <>
      <PageHead
        eyeline={['Grands Prix', 'Courses et circuits']}
        title="Grands Prix"
        lead={
          isWithheld('event')
            ? 'Choisir une course pour lire son classement, ses qualifications et ses arrêts, ou un circuit pour suivre ses éditions.'
            : 'Choisir une course pour lire son classement, son rythme et ses relais, ou un circuit pour suivre ses éditions.'
        }
      />
      <Tabs label="Présentation" value={active} options={VIEWS} onChange={(next) => setView(next)} />
      {active === 'saison' ? <BySeason /> : <ByCircuit />}
    </>
  )
}

function BySeason() {
  const { season, seasons, setSeason } = useSeason({ withUpcoming: true })
  const directory = useDirectory(season)
  return (
    <Section title={`Saison ${season}`} aside={<SeasonSelect season={season} seasons={seasons} onChange={setSeason} />}>
      <Calendar directory={directory} />
    </Section>
  )
}

function ByCircuit() {
  const { circuits } = useFile('circuits_index', 'circuits/index.json')
  const known = circuits.filter((circuit) => circuit.editions > 0).sort((a, b) => a.name.localeCompare(b.name, 'fr'))
  const [asked, setCircuit] = useParam('circuit')
  const chosen = known.find((circuit) => circuit.circuit_id === asked) ?? known[0]
  return (
    <Section
      title={chosen.name}
      lead={`${chosen.locality}, ${chosen.country}. ${plural(chosen.editions, 'édition')} dans les saisons chargées.`}
      aside={
        <Select
          label="Circuit"
          value={chosen.circuit_id}
          onChange={(value) => setCircuit(value)}
          options={known.map((circuit) => ({ value: circuit.circuit_id, label: circuit.name }))}
        />
      }
    >
      <CircuitHistory id={chosen.circuit_id} />
    </Section>
  )
}

/** Éditions d'un circuit, repris tel quel dans la fiche d'un Grand Prix. */
export function CircuitHistory({ id }: { id: string }) {
  const file = useFile('circuit', `circuits/${id}.json`)
  const names = useNames()
  const notes = useNotes()
  const editions = [...file.editions].sort((a, b) => b.season - a.season)
  const profiles = [...(file.profiles ?? [])].sort((a, b) => b.season - a.season)
  const converted = editions.filter((edition) => edition.won_from_first_qualifying_place !== null)
  const wins = file.drivers.filter((driver) => driver.wins > 0).sort((a, b) => b.wins - a.wins)
  return (
    <div className="stack">
      <DataTable
        caption="Éditions courues"
        rows={editions}
        rowKey={(row) => row.event_id}
        columns={[
          { label: 'Saison', value: (row) => <Link to={links.event(row.season, row.event_id)}>{row.season}</Link> },
          { label: 'Vainqueur', value: (row) => names.driver(row.winner_id) },
          { label: 'Écurie', value: (row) => names.team(row.winner_constructor_id) },
          {
            label: 'Premier en qualifications',
            value: (row) => (row.qualifying_first_id ? names.driver(row.qualifying_first_id) : 'n. d.'),
          },
          { label: 'Temps', numeric: true, value: (row) => duration(row.best_qualifying_ms) },
          { label: 'Meilleur tour en course', numeric: true, value: (row) => duration(row.fastest_lap_ms) },
          {
            label: 'Écart au record',
            numeric: true,
            title: 'Meilleur temps de qualifications rapporté au meilleur de la période',
            value: (row) => percent(row.qualifying_gap_to_record_pct, 2),
          },
          { label: 'Abandons', numeric: true, value: (row) => `${row.retirements} / ${row.starts}` },
        ]}
      />
      <div className="grid">
        <div className="c6">
          <Figure
            title="Victoires sur ce circuit"
            unit="Nombre de courses gagnées"
            scope={`Saisons ${seasonSpan(file.loaded_seasons)}.`}
            source={file.provenance}
            metrics={['circuit_history']}
            method={`Seules les saisons chargées comptent. Le premier des qualifications a gagné ${converted.filter((edition) => edition.won_from_first_qualifying_place).length} fois sur ${converted.length}.`}
            warnings={notes(file.notes)}
            table={{
              rows: file.drivers,
              columns: [
                { label: 'Pilote', value: (row) => names.driver(row.driver_id) },
                { label: 'Courses', numeric: true, value: (row) => row.events },
                { label: 'Victoires', numeric: true, value: (row) => row.wins },
                { label: 'Meilleure arrivée', numeric: true, value: (row) => ordinal(row.best_finish) },
                {
                  label: 'Écart moyen en qualifications',
                  numeric: true,
                  value: (row) => signedPercent(row.mean_qualifying_gap_pct),
                },
                { label: 'Points', numeric: true, value: (row) => points(row.points) },
              ],
            }}
          >
            <Histogram
              label={`Victoires par pilote : ${wins.map((row) => `${names.driver(row.driver_id)} ${row.wins}`).join(', ')}`}
              buckets={wins.slice(0, 8).map((row) => ({
                label: names.driver(row.driver_id).split(' ').at(-1)!,
                count: row.wins,
                title: `${names.driver(row.driver_id)} : ${plural(row.wins, 'victoire')}`,
              }))}
            />
          </Figure>
        </div>
        <div className="c6">
          <h3 className="sub">Caractère du circuit</h3>
          {profiles.length === 0 ? (
            <NoDetail
              kind="event"
              title="Aucune édition détaillée sur ce circuit"
              withheld="Sont concernés : les neutralisations, la voie des stands et la télémétrie."
            />
          ) : (
            <>
              <DataTable
                caption="Neutralisations, arrêts et télémétrie par édition"
                hideCaption
                rows={profiles}
                rowKey={(row) => row.event_id}
                columns={[
                  { label: 'Saison', value: (row) => String(row.season) },
                  { label: 'Tours neutralisés', numeric: true, value: (row) => percent(row.neutralised_laps_pct) },
                  { label: 'Arrêts par pilote', numeric: true, value: (row) => number(row.mean_stops, 1) },
                  {
                    label: 'Voie des stands',
                    numeric: true,
                    title: 'Durée médiane, drapeau vert',
                    value: (row) =>
                      row.median_pit_lane_ms === null ? 'n. d.' : `${number(row.median_pit_lane_ms / 1000, 1)} s`,
                  },
                  {
                    label: 'Plein gaz',
                    numeric: true,
                    title: 'Part médiane du tour',
                    value: (row) => percent(row.median_full_throttle_pct, 0),
                  },
                  {
                    label: 'Vitesse maximale',
                    numeric: true,
                    value: (row) =>
                      row.median_top_speed_kmh === null ? 'n. d.' : `${number(row.median_top_speed_kmh)} km/h`,
                  },
                ]}
              />
              <p className="note">
                Plein gaz et vitesse maximale viennent des tours de qualifications mesurés : quelques pilotes par
                course, pas le plateau entier. {shortEvent(editions[0]?.name ?? '')} reste comparable d’une année à
                l’autre seulement si le tracé n’a pas changé.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
