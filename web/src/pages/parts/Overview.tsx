import { links } from '../../app/routes'
import { Bars } from '../../charts/Bars'
import { Figure } from '../../charts/Figure'
import { isWithheld } from '../../components/NoDetail'
import { More, Notice, PageHead, Section, Stats } from '../../components/ui'
import { ahead } from '../../data/client'
import { useDirectory, useFile, useNotes, useRelease, useSeason } from '../../data/hooks'
import { published, type Needing } from '../../data/mode'
import { finishedEvents, raceOf } from '../../data/select'
import { date, number, ordinal, plural, points, shortEvent } from '../../utils/format'
import { Calendar } from './Calendar'
import { SeasonSelect } from './controls'
import { PointsProgress } from './PointsProgress'
import { Link } from 'react-router'

const DOORS: (Needing & { to: string; title: string; text: string })[] = [
  { to: '/telemetrie', needs: 'telemetry_index', title: 'Superposer deux tours', text: 'Vitesse, pédales, rapport et écart estimé au même endroit du circuit.' },
  { to: '/pilotes/duel', title: 'Comparer deux pilotes', text: 'Course par course, sur les seules épreuves disputées ensemble.' },
  { to: '/strategies', needs: 'strategy', title: 'Lire une stratégie', text: 'Gommes, relais et arrêts, puis le rythme pendant chaque relais.' },
  { to: '/histoire', title: 'Comparer des saisons', text: 'Un barème commun pour rapprocher des années différentes.' },
] // prettier-ignore

/** Vue d'ensemble du championnat. Partagée par le Paddock et par l'accueil, sous la séquence 3D. */
export function Overview({ isHome }: { isHome?: boolean }) {
  const { season, entry, seasons, setSeason } = useSeason()
  ahead(
    ['season', `seasons/${season}/season.json`],
    ['season_results', `seasons/${season}/results.json`],
    ['metrics', 'metrics.json'],
  )
  const directory = useDirectory(season)
  const results = useFile('season_results', `seasons/${season}/results.json`)
  const { metrics } = useFile('metrics', 'metrics.json')
  const { manifest } = useRelease()
  const notes = useNotes()
  const { file } = directory
  const last = finishedEvents(file, results).at(-1)
  const podium = last
    ? raceOf(results, last.event_id)!.results.filter((row) => ['1', '2', '3'].includes(row.finish))
    : []
  const next = file.events.filter((event) => !raceOf(results, event.event_id)).sort((a, b) => a.round - b.round)[0]
  const drivers = [...file.driver_standings].sort((a, b) => (a.position ?? 99) - (b.position ?? 99))
  const teams = [...file.constructor_standings].sort((a, b) => (a.position ?? 99) - (b.position ?? 99))
  const scope = `Saison ${season}, après ${plural(entry.finished, 'course')} sur ${entry.events}.`
  const teamOf = (id: string) => raceOf(results, last?.event_id ?? '')?.results.find((row) => row.driver_id === id)?.constructor_id // prettier-ignore
  const Head = isHome ? HomeHead : PageHead
  return (
    <>
      <Head
        eyeline={['Championnat', `Saison ${season}`, `Données du ${date(file.data_updated_at)}`]}
        title="Le Paddock"
        lead="Classements, dernières courses et accès directs aux analyses."
      >
        <SeasonSelect
          season={season}
          seasons={seasons}
          onChange={(value) => setSeason(value, ['a', 'b', 'ecurie-a', 'ecurie-b'])}
        />
      </Head>
      <Stats
        items={[
          {
            label: 'Courses',
            value: `${entry.finished} / ${entry.events}`,
            detail: entry.is_complete ? 'Saison terminée' : 'Saison en cours',
          },
          {
            label: 'En tête, pilotes',
            value: drivers[0] ? directory.family(drivers[0].driver_id) : 'n. d.',
            detail: drivers[0] && `${points(drivers[0].points)} points`,
          },
          {
            label: 'En tête, écuries',
            value: teams[0] ? directory.team(teams[0].constructor_id) : 'n. d.',
            detail: teams[0] && `${points(teams[0].points)} points`,
          },
          isWithheld('event')
            ? {
                label: 'Saisons publiées',
                value: number(seasons.length),
                detail: `De ${Math.min(...seasons.map((row) => row.season))} à ${Math.max(...seasons.map((row) => row.season))}`,
              }
            : {
                label: 'Grands Prix détaillés',
                value: number(entry.detailed),
                detail: `${plural(manifest.partitions.length, 'Grand Prix', 'Grands Prix')} sur ${plural(seasons.length, 'saison')}`,
              },
          {
            label: 'Indicateurs documentés',
            value: number(metrics.length),
            detail: <Link to="/methode#indicateurs">Lire leurs définitions</Link>,
          },
        ]}
      />
      {file.notes && file.notes.length > 0 && <Notice>{notes(file.notes)}</Notice>}

      <Section
        title="Dernière course"
        aside={last && <More to={links.event(season, last.event_id)}>Ouvrir ce Grand Prix</More>}
      >
        {last && (
          <div className="podium">
            <div>
              <h3>{last.name}</h3>
              <p className="note">
                {directory.circuits.get(last.circuit_id)?.name}, {date(last.race_start_utc)}
              </p>
              {next && (
                <p className="note">
                  Prochaine manche : {shortEvent(next.name)}, le {date(next.race_start_utc)}.
                </p>
              )}
            </div>
            <ol>
              {podium.map((row) => (
                <li key={row.driver_id}>
                  <b>{ordinal(Number(row.finish))}</b>
                  <Link to={links.driver(row.driver_id, season)}>{directory.driver(row.driver_id)}</Link>
                  <small>
                    {directory.team(row.constructor_id)},{' '}
                    {row.grid ? `parti ${ordinal(row.grid)}` : row.grid === 0 ? 'parti des stands' : 'grille n. d.'}
                  </small>
                </li>
              ))}
            </ol>
          </div>
        )}
      </Section>

      <Section
        title="Classements"
        lead="Totaux officiels, course et sprint. Les pages Pilotes et Écuries donnent le détail."
      >
        <div className="grid">
          <div className="c6">
            <Figure
              title="Pilotes"
              unit="Points au championnat"
              scope={scope}
              source={file.provenance}
              metrics={['points', 'wins']}
              method="Classement officiel de la saison, dix premiers. Le tableau contient tous les pilotes."
              table={{
                columns: [
                  { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
                  { label: 'Place', numeric: true, value: (row) => ordinal(row.position) },
                  { label: 'Points', numeric: true, value: (row) => points(row.points) },
                  { label: 'Victoires', numeric: true, value: (row) => number(row.wins) },
                ],
                rows: drivers,
              }}
            >
              <Bars
                label="Dix premiers pilotes"
                bars={drivers.slice(0, 10).map((row, i) => ({
                  id: row.driver_id,
                  label: directory.driver(row.driver_id),
                  detail: directory.team(teamOf(row.driver_id) ?? ''),
                  value: row.points,
                  text: points(row.points),
                  to: links.driver(row.driver_id, season),
                  isMarked: i === 0,
                }))}
              />
            </Figure>
          </div>
          <div className="c6">
            <Figure
              title="Écuries"
              unit="Points au championnat"
              scope={scope}
              source={file.provenance}
              metrics={['points']}
              method="Classement officiel de la saison. Les points mêlent la voiture, les pilotes et l’exécution : ils ne mesurent pas la qualité de la voiture seule."
              table={{
                columns: [
                  { label: 'Écurie', value: (row) => directory.team(row.constructor_id) },
                  { label: 'Place', numeric: true, value: (row) => ordinal(row.position) },
                  { label: 'Points', numeric: true, value: (row) => points(row.points) },
                  { label: 'Part', numeric: true, value: (row) => `${number(row.points_share_pct, 1)} %` },
                  { label: 'Victoires', numeric: true, value: (row) => number(row.wins) },
                ],
                rows: teams,
              }}
            >
              <Bars
                label="Classement des écuries"
                bars={teams.map((row, i) => ({
                  id: row.constructor_id,
                  label: directory.team(row.constructor_id),
                  detail: plural(row.wins, 'victoire'),
                  value: row.points,
                  text: points(row.points),
                  to: links.team(row.constructor_id, season),
                  isMarked: i === 0,
                }))}
              />
            </Figure>
          </div>
        </div>
      </Section>
      <PointsProgress directory={directory} kind="driver" />

      <Section title="Aller plus loin">
        <ul className="cards">
          {published(DOORS).map((door) => (
            <li key={door.to}>
              <Link className="card" to={door.to} viewTransition>
                <strong>{door.title}</strong>
                <span>{door.text}</span>
              </Link>
            </li>
          ))}
        </ul>
      </Section>
      <Section title="Calendrier" lead="Un Grand Prix s’ouvre dès que ses données ont passé les contrôles de qualité.">
        <Calendar directory={directory} />
      </Section>
    </>
  )
}

/** Sur l'accueil, le titre de niveau 1 est celui du site : le Paddock y devient une section. */
const HomeHead = ({ eyeline, title, lead, children }: Parameters<typeof PageHead>[0]) => (
  <header className="head">
    <div>
      <div className="eyeline">
        <span>{eyeline.slice(1).join(' · ')}</span>
      </div>
      <h2 className="as-title">
        {title}
        <span className="dot" aria-hidden="true">
          .
        </span>
      </h2>
      <p>{lead}</p>
    </div>
    <div className="controls">{children}</div>
  </header>
)
