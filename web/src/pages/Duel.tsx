import { use, useMemo, useState } from 'react'
import { Link } from 'react-router'
import { links } from '../app/routes'
import { DeltaBars } from '../charts/DeltaBars'
import { Figure, type FigureTable } from '../charts/Figure'
import { DataBoundary } from '../components/DataBoundary'
import { DataTable } from '../components/DataTable'
import { isWithheld, NoDetail } from '../components/NoDetail'
import { Notice, PageHead, Section, Stats } from '../components/ui'
import { ahead, loadOptional } from '../data/client'
import { useDirectory, useFile, useNotes, usePair, useSeason, type Directory } from '../data/hooks'
import { duel, median, pairedPace, qualifyingDelta, type Duel, type Tally } from '../experiences/comparisons/duel'
import { MISSING, number, ordinal, percent, plural, points, shortEvent, signed, signedPercent } from '../utils/format'
import { Duels } from './parts/Duels'
import { PairSelect, pairOf, SeasonSelect } from './parts/controls'
import { PointsProgress } from './parts/PointsProgress'

/** Phrase sur la solidité d'un score. Elle décrit le hasard possible, pas le talent. */
function verdict({ a, b, probability }: Tally): string {
  if (probability === null) return 'Aucune course comparable.'
  if (a === b) return 'Égalité parfaite.'
  const chance = percent(probability * 100, probability < 0.1 ? 1 : 0)
  return probability < 0.05
    ? `Un partage aussi net arriverait dans ${chance} des cas à pile ou face : le hasard seul l’explique mal.`
    : `Un partage de ${Math.max(a, b)} à ${Math.min(a, b)} arrive dans ${chance} des cas à pile ou face : il ne départage pas les deux pilotes.`
}

export default function DuelPage() {
  const { season, seasons, setSeason } = useSeason()
  ahead(
    ['season', `seasons/${season}/season.json`],
    ['season_performance', `seasons/${season}/performance.json`],
    ['season_teammates', `seasons/${season}/teammates.json`],
  )
  const directory = useDirectory(season)
  const performance = useFile('season_performance', `seasons/${season}/performance.json`)
  const teammates = useFile('season_teammates', `seasons/${season}/teammates.json`)
  const notes = useNotes()
  const [askedA, askedB, setPair] = usePair()
  const ranked = useMemo(() => {
    const place = new Map(directory.file.driver_standings.map((row) => [row.driver_id, row.position ?? 99]))
    return performance.drivers.map((row) => row.driver_id).sort((x, y) => (place.get(x) ?? 99) - (place.get(y) ?? 99))
  }, [performance, directory])
  const [a, b] = pairOf(ranked, askedA, askedB)
  const result = useMemo(() => duel(performance, a, b), [performance, a, b])
  const [nameA, nameB] = [directory.family(a), directory.family(b)]
  const pairs = teammates.duels.filter(
    (row) => [row.driver_a, row.driver_b].includes(a) && [row.driver_a, row.driver_b].includes(b),
  )
  return (
    <>
      <PageHead
        eyeline={['Duel', `Saison ${season}`]}
        title={`${nameA} face à ${nameB}`}
        lead="Seules comptent les courses où les deux pilotes ont pris le départ. Le résultat mêle le pilote, la voiture et la stratégie."
      >
        <SeasonSelect season={season} seasons={seasons} onChange={(next) => setSeason(next, ['a', 'b'])} />
        <PairSelect
          a={a}
          b={b}
          options={ranked.map((id) => ({ value: id, label: directory.driver(id) }))}
          onChange={setPair}
        />
      </PageHead>
      {!result ? (
        <Notice title="Aucune course en commun.">Ces deux pilotes n’ont jamais pris le même départ en {season}.</Notice>
      ) : (
        <>
          <Stats
            items={[
              {
                label: 'Courses communes',
                value: number(result.meetings.length),
                detail: result.alone ? `${plural(result.alone, 'course')} avec un seul des deux` : 'Toutes les courses',
              },
              {
                label: 'Qualifications',
                value: `${result.qualifying.a} à ${result.qualifying.b}`,
                detail: verdict(result.qualifying),
              },
              {
                label: 'Courses, tous deux classés',
                value: `${result.race.a} à ${result.race.b}`,
                detail: verdict(result.race),
              },
            ]}
          />
          {!result.sameCar && (
            <Notice title="Voitures différentes.">
              Les deux pilotes ne conduisaient pas la même voiture : ces écarts décrivent un ensemble pilote et voiture.
            </Notice>
          )}
          <Places result={result} directory={directory} a={a} b={b} performance={performance} />
          {pairs.length > 0 && (
            <Duels title="Écart estimé entre coéquipiers" directory={directory} file={teammates} duels={pairs} />
          )}
          <TimeGaps key={`${season}${a}${b}`} result={result} directory={directory} a={a} b={b} />
          <PointsProgress directory={directory} kind="driver" />
          <Section title="Course par course">
            <DataTable
              caption={`${nameA} et ${nameB}, course par course`}
              hideCaption
              rows={result.meetings}
              rowKey={(row) => row.event}
              columns={[
                {
                  label: 'Grand Prix',
                  value: (row) => (
                    <Link to={`${links.event(season, row.event)}?vue=rythme&a=${a}&b=${b}`}>
                      {shortEvent(directory.event(row.event))}
                    </Link>
                  ),
                },
                { label: `Qualif. ${nameA}`, numeric: true, value: (row) => ordinal(row.qualifyingA) },
                { label: `Qualif. ${nameB}`, numeric: true, value: (row) => ordinal(row.qualifyingB) },
                {
                  label: `Arrivée ${nameA}`,
                  numeric: true,
                  value: (row) => (row.bothClassified || row.pointsA ? ordinal(row.rankA) : `(${ordinal(row.rankA)})`),
                },
                {
                  label: `Arrivée ${nameB}`,
                  numeric: true,
                  value: (row) => (row.bothClassified || row.pointsB ? ordinal(row.rankB) : `(${ordinal(row.rankB)})`),
                },
                { label: 'Comparable', value: (row) => (row.bothClassified ? 'Oui' : 'Non, un pilote non classé') },
                { label: `Points ${nameA}`, numeric: true, value: (row) => points(row.pointsA) },
                { label: `Points ${nameB}`, numeric: true, value: (row) => points(row.pointsB) },
              ]}
            />
            <p className="note" style={{ marginTop: 14 }}>
              Points au barème commun, sprints exclus. Entre parenthèses : rang d’une course où l’un des deux n’est pas
              classé.
            </p>
          </Section>
          <Notice>{notes(performance.notes)}</Notice>
        </>
      )}
    </>
  )
}

interface PartProps {
  result: Duel
  directory: Directory
  a: string
  b: string
}
function Places({
  result,
  directory,
  a,
  b,
  performance,
}: PartProps & { performance: ReturnType<typeof useFile<'season_performance'>> }) {
  const [nameA, nameB] = [directory.family(a), directory.family(b)]
  const make = (kind: 'qualifying' | 'race') =>
    result.meetings.map((row) => {
      const [x, y] =
        kind === 'qualifying'
          ? [row.qualifyingA, row.qualifyingB]
          : row.bothClassified
            ? [row.rankA, row.rankB]
            : [null, null]
      return {
        id: row.event,
        label: String(directory.events.get(row.event)?.round ?? ''),
        title: shortEvent(directory.event(row.event)),
        value: x === null || y === null ? null : y - x,
      }
    })
  const figure = (kind: 'qualifying' | 'race', title: string, method: string) => {
    const deltas = make(kind)
    return (
      <Figure
        title={title}
        unit="Places d’écart, par manche"
        scope={`${plural(deltas.filter((row) => row.value !== null).length, 'course comparable', 'courses comparables')} sur ${result.meetings.length}.`}
        source={performance.provenance}
        metrics={['driver_event', 'teammates']}
        method={method}
        table={{
          rows: deltas,
          columns: [
            { label: 'Grand Prix', value: (row) => row.title },
            { label: `Avance de ${nameA}`, numeric: true, value: (row) => signed(row.value) },
          ],
        }}
      >
        <DeltaBars
          label={`${title}, ${nameA} face à ${nameB}`}
          format={(value) => signed(value)}
          sides={[`${nameA} devant`, `${nameB} devant`]}
          deltas={deltas}
        />
      </Figure>
    )
  }
  return (
    <div className="grid">
      <div className="c6">
        {figure(
          'qualifying',
          'Places en qualifications',
          'Place du second pilote moins celle du premier. Une croix : au moins un des deux n’a pas de place en qualifications.',
        )}
      </div>
      <div className="c6">
        {figure(
          'race',
          'Places à l’arrivée',
          'Place du second pilote moins celle du premier, quand les deux sont classés. Une croix : abandon ou disqualification, donc aucune comparaison.',
        )}
      </div>
    </div>
  )
}

/** Écarts de temps exacts : deux fichiers par course, lus seulement si on les demande. */
function TimeGaps(props: PartProps) {
  const [asked, setAsked] = useState(false)
  const files = props.result.meetings.length * 2
  return (
    <Section
      title="Écarts de temps"
      lead="Temps de qualifications dans la dernière phase commune, et rythme sur les tours appariés."
    >
      {isWithheld('race_pace') && isWithheld('qualifying_results') ? (
        <DataBoundary>
          <GapFigure {...props} />
        </DataBoundary>
      ) : asked ? (
        <DataBoundary label={`Lecture de ${files} fichiers`}>
          <GapFigure {...props} />
        </DataBoundary>
      ) : (
        <button type="button" className="pill ghost" onClick={() => setAsked(true)}>
          Calculer depuis {files} fichiers de course
        </button>
      )}
    </Section>
  )
}
const gathered = new Map<string, Promise<unknown>>()
/** Une même promesse par sélection : React relit celle qu'il a déjà attendue. */
function gather(season: number, a: string, b: string, events: string[]) {
  const key = `${season}|${a}|${b}`
  const make = () =>
    Promise.all(
      events.map(async (event) => {
        const root = `seasons/${season}/${event}`
        const [detailed, pace, official] = await Promise.all([
          loadOptional('qualifying_results', `${root}/Q/results.json`),
          loadOptional('race_pace', `${root}/R/pace.json`),
          loadOptional('season_results', `seasons/${season}/results.json`),
        ])
        // Sans le fichier de la séance, les temps officiels de la saison donnent le même écart.
        const qualifying = detailed ?? official?.qualifying?.find((entry) => entry.event_id === event)
        return {
          event,
          qualifying: qualifying ? qualifyingDelta(qualifying, a, b) : null,
          pace: pace ? pairedPace(pace, a, b) : { laps: 0, delta: null },
          source: (pace ?? detailed ?? (qualifying && official))?.provenance,
        }
      }),
    )
  if (!gathered.has(key))
    gathered.set(
      key,
      make().catch((error) => (gathered.delete(key), Promise.reject(error))),
    )
  return gathered.get(key) as ReturnType<typeof make>
}
function GapFigure({ result, directory, a, b }: PartProps) {
  const rows = use(gather(directory.file.season, a, b, result.meetings.map((row) => row.event))) // prettier-ignore
  const [nameA, nameB] = [directory.family(a), directory.family(b)]
  const source = rows.find((row) => row.source)?.source
  if (!source) return <Notice title="Aucun détail publié pour ces courses." />
  const middle = (values: (number | null)[]) => signedPercent(median(values.filter((value) => value !== null)))
  const table: FigureTable<(typeof rows)[number]> = {
    rows,
    columns: [
      { label: 'Grand Prix', value: (row: (typeof rows)[number]) => shortEvent(directory.event(row.event)) },
      { label: 'Qualifications', numeric: true, value: (row: (typeof rows)[number]) => signedPercent(row.qualifying) },
      {
        label: 'Rythme de course',
        needs: 'race_pace',
        numeric: true,
        value: (row: (typeof rows)[number]) => signedPercent(row.pace.delta),
      },
      {
        label: 'Tours appariés',
        needs: 'race_pace',
        numeric: true,
        value: (row: (typeof rows)[number]) => row.pace.laps || MISSING,
      },
    ],
  }
  const figure = (title: string, metric: string, read: (row: (typeof rows)[number]) => number | null) => (
    <Figure
      title={title}
      unit={`% d’écart, ${nameB} moins ${nameA}`}
      scope={`Médiane : ${middle(rows.map(read))} sur ${plural(rows.filter((row) => read(row) !== null).length, 'course')}.`}
      source={source}
      metrics={[metric]}
      method={
        metric === 'relative_pace'
          ? 'Médiane des écarts entre les deux pilotes au même numéro de tour, tours retenus des deux côtés, cinq au moins. Calcul fait dans le navigateur selon la méthode du moteur, dont il reproduit les résultats de référence.'
          : 'Rapport des temps dans la dernière phase où les deux pilotes ont tourné, moins un. Calcul fait dans le navigateur selon la méthode du moteur.'
      }
      table={table}
    >
      <DeltaBars
        label={title}
        format={(value) => signedPercent(value)}
        sides={[`${nameA} plus rapide`, `${nameB} plus rapide`]}
        deltas={rows.map((row) => ({
          id: row.event,
          label: String(directory.events.get(row.event)?.round ?? ''),
          title: shortEvent(directory.event(row.event)),
          value: read(row),
        }))}
      />
    </Figure>
  )
  return (
    <div className="grid">
      <div className="c6">{figure('Temps de qualifications', 'qualifying_gap', (row) => row.qualifying)}</div>
      <div className="c6">
        {isWithheld('race_pace') ? (
          <NoDetail kind="race_pace" title="Rythme non publié" withheld="Est concerné : le rythme de course." />
        ) : (
          figure('Rythme de course', 'relative_pace', (row) => row.pace.delta)
        )}
      </div>
    </div>
  )
}
