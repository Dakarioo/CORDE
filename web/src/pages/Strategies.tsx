import { links } from '../app/routes'
import { DeltaBars } from '../charts/DeltaBars'
import { Figure } from '../charts/Figure'
import { DataBoundary } from '../components/DataBoundary'
import { DataTable } from '../components/DataTable'
import { isWithheld, NoDetail } from '../components/NoDetail'
import { Empty, More, Notice, PageHead, Section } from '../components/ui'
import { ahead } from '../data/client'
import { useDirectory, useFile, useNotes, useParam, useSeason } from '../data/hooks'
import { number, percent, plural, shortEvent, signed, signedPercent } from '../utils/format'
import { detailedEvents, EventSelect, SeasonSelect } from './parts/controls'
import { RaceStrategy } from './parts/RaceStrategy'
import { Steps } from './Event'

export default function Strategies() {
  const { season, seasons, setSeason } = useSeason()
  ahead(['season', `seasons/${season}/season.json`], ['season_strategies', `seasons/${season}/strategies.json`])
  const directory = useDirectory(season)
  const events = detailedEvents(directory)
  const [asked, setEvent] = useParam('gp')
  const event = events.find((entry) => entry.event_id === asked) ?? events.at(-1)
  return (
    <>
      <PageHead
        eyeline={['Stratégies', 'Pneus, relais, arrêts']}
        title="Stratégies"
        lead="Ce que les pilotes ont fait, et ce qui l’accompagne. Une association entre un nombre d’arrêts et un résultat n’est pas la preuve d’un effet."
      >
        <SeasonSelect season={season} seasons={seasons} onChange={(next) => setSeason(next, ['gp', 'a', 'b'])} />
        {event && (
          <EventSelect directory={directory} value={event.event_id} onChange={(next) => setEvent(next, ['a', 'b'])} />
        )}
      </PageHead>
      {event ? (
        <Section
          title={shortEvent(event.name)}
          aside={<More to={links.event(season, event.event_id)}>Tout sur ce Grand Prix</More>}
        >
          <DataBoundary resetKey={event.event_id}>
            <RaceStrategy directory={directory} root={`seasons/${season}/${event.event_id}`} />
          </DataBoundary>
        </Section>
      ) : (
        <NoDetail
          kind="strategy"
          title="Aucune course détaillée cette saison"
          withheld="Les passages aux stands connus figurent sur la page de chaque Grand Prix."
        >
          Aucun Grand Prix de cette saison n’a encore ses tours et ses relais. Choisir une autre saison.
        </NoDetail>
      )}
      <DataBoundary resetKey={String(season)}>
        <OverSeason season={season} />
      </DataBoundary>
    </>
  )
}

function OverSeason({ season }: { season: number }) {
  const file = useFile('season_strategies', `seasons/${season}/strategies.json`)
  const notes = useNotes()
  const expected = file.grid_expectation
  const arrival = (grid: number) => (expected ? expected.intercept + expected.slope * grid : null)
  // Sans les relais, il n'y a pas de groupe à comparer. Le motif figure déjà en haut de page quand ils sont retenus.
  if (!file.by_stops.length)
    return isWithheld('strategy') ? null : (
      <Empty title={`Aucun relais publié pour ${season}`}>
        Le bilan par nombre d’arrêts demande au moins une course.
      </Empty>
    )
  return (
    <Section
      title={`La saison ${season} par nombre d’arrêts`}
      lead="Places gagnées ou perdues par rapport à l’arrivée attendue depuis la même place sur la grille."
    >
      <div className="grid">
        <div className="c5">
          <Figure
            title="Places face à l’attendu"
            unit="Places, moyenne par nombre d’arrêts (pilotes entre parenthèses)"
            scope={`${plural(
              file.by_stops.reduce((sum, row) => sum + row.drivers, 0),
              'départ classé',
              'départs classés',
            )}.`}
            source={file.provenance}
            metrics={['strategy_season', 'grid_expectation']}
            method={<Steps items={file.method} />}
            warnings={notes(file.notes)}
            table={{
              rows: file.by_stops,
              columns: [
                { label: 'Arrêts', value: (row) => String(row.stops) },
                { label: 'Places', numeric: true, value: (row) => signed(row.mean_places_vs_expected, 1) },
                { label: 'Pilotes', numeric: true, value: (row) => row.drivers },
              ],
            }}
          >
            <DeltaBars
              isPlain
              label="Places gagnées face à l’attendu, par nombre d’arrêts"
              format={(value) => signed(value, 1)}
              sides={['Mieux qu’attendu', 'Moins bien']}
              deltas={file.by_stops.map((row) => ({
                id: String(row.stops),
                label: `${row.stops} (${row.drivers})`,
                title: plural(row.stops, 'arrêt'),
                value: row.mean_places_vs_expected,
              }))}
            />
          </Figure>
        </div>
        <div className="c7 stack">
          <DataTable
            caption="Groupes de la saison"
            rows={file.by_stops}
            rowKey={(row) => row.stops}
            columns={[
              { label: 'Arrêts', value: (row) => String(row.stops) },
              { label: 'Pilotes', numeric: true, value: (row) => row.drivers },
              { label: 'Courses', numeric: true, value: (row) => row.events },
              { label: 'Arrivée médiane', numeric: true, value: (row) => number(row.median_finish, 1) },
              { label: 'Rythme relatif', numeric: true, value: (row) => signedPercent(row.relative_pace_pct) },
              {
                label: 'Arrêt sous neutralisation',
                numeric: true,
                value: (row) => percent(row.with_neutralised_stop_pct, 0),
              },
            ]}
          />
          {expected && (
            <p className="note">
              Arrivée attendue : droite ajustée sur{' '}
              {plural(expected.classified, 'arrivée classée', 'arrivées classées')}, qui explique{' '}
              {percent(expected.r2 * 100, 0)} de la variance. Un départ {signedPlace(1)} conduit en moyenne vers la
              place {number(arrival(1), 1)}, un départ {signedPlace(10)} vers la place {number(arrival(10), 1)}.
            </p>
          )}
          <Notice title="Pourquoi rester prudent ?">
            Le nombre d’arrêts dépend du circuit, de la météo, des neutralisations et de la voiture. Un groupe à peu
            d’arrêts réunit souvent d’autres courses que le groupe voisin.
          </Notice>
        </div>
      </div>
    </Section>
  )
}
const signedPlace = (grid: number) => (grid === 1 ? 'en tête' : `en ${grid}e position`)
