import { useDeferredValue, useMemo } from 'react'
import { Link } from 'react-router'
import { links } from '../app/routes'
import { Bars } from '../charts/Bars'
import { Figure } from '../charts/Figure'
import { DataTable } from '../components/DataTable'
import { Empty, More, Notice, PageHead, Section, Select, Tabs, SearchField } from '../components/ui'
import { ahead } from '../data/client'
import { useDirectory, useFile, useNotes, useParam, useSeason } from '../data/hooks'
import { matches } from '../utils/search'
import { number, ordinal, plural, points, signedPercent } from '../utils/format'
import { SeasonSelect } from './parts/controls'

const SCOPES = [
  { value: 'saison', label: 'Une saison' },
  { value: 'periode', label: 'Toute la période' },
] as const

export default function Drivers() {
  const [scope, setScope] = useParam('vue')
  const [query, setQuery] = useParam('recherche')
  const active = scope === 'periode' ? 'periode' : 'saison'
  const wanted = useDeferredValue(query ?? '')
  return (
    <>
      <PageHead
        eyeline={['Pilotes', 'Résultats et régularité']}
        title="Pilotes"
        lead="Une saison ou la période entière. Chaque nom ouvre une fiche, et deux pilotes se comparent course par course."
      >
        <SearchField label="Chercher un pilote" value={query ?? ''} onChange={(text) => setQuery(text || null)} />
        <More to="/pilotes/duel">Ouvrir un duel</More>
      </PageHead>
      <Tabs label="Période" value={active} options={SCOPES} onChange={(next) => setScope(next)} />
      {active === 'saison' ? <OneSeason query={wanted} /> : <Period query={wanted} />}
    </>
  )
}

const RANKINGS = [
  { value: 'points', label: 'Points au championnat', unit: 'Points', metric: 'points' },
  { value: 'ecart', label: 'Écart en qualifications', unit: '% du meilleur temps de la phase, médiane de la saison', metric: 'qualifying_gap' },
  { value: 'arrivee', label: 'Arrivée moyenne', unit: 'Place moyenne, courses classées', metric: 'finish' },
] as const // prettier-ignore

function OneSeason({ query }: { query: string }) {
  const { season, seasons, setSeason, entry } = useSeason()
  ahead(['season', `seasons/${season}/season.json`], ['season_drivers', `seasons/${season}/drivers.json`])
  const directory = useDirectory(season)
  const file = useFile('season_drivers', `seasons/${season}/drivers.json`)
  const notes = useNotes()
  const [asked, setRanking] = useParam('tri')
  const ranking = RANKINGS.find((option) => option.value === asked) ?? RANKINGS[0]
  const value = (row: (typeof file.drivers)[number]) =>
    ranking.value === 'points' ? row.championship_points : ranking.value === 'ecart' ? row.median_qualifying_gap_pct : row.mean_finish // prettier-ignore
  const rows = useMemo(() => {
    const direction = ranking.value === 'points' ? -1 : 1
    return file.drivers
      .filter((row) =>
        matches(
          query,
          directory.driver(row.driver_id),
          directory.code(row.driver_id),
          ...row.constructors.map(directory.team),
        ),
      )
      .sort(
        (a, b) =>
          ((value(a) ?? Infinity * direction) - (value(b) ?? Infinity * direction)) * direction ||
          (a.championship_position ?? 99) - (b.championship_position ?? 99),
      )
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [file, directory, query, ranking])
  return (
    <Section
      title={`Saison ${season}`}
      lead={`${plural(file.drivers.length, 'pilote')} sur ${plural(entry.finished, 'course')}.`}
      aside={
        <div className="controls">
          <SeasonSelect season={season} seasons={seasons} onChange={setSeason} />
          <Select label="Classer par" value={ranking.value} options={RANKINGS} onChange={(next) => setRanking(next)} />
        </div>
      }
    >
      {rows.length === 0 ? (
        <Empty title="Aucun pilote trouvé">
          Aucun nom, code ou écurie ne contient « {query} » en {season}.
        </Empty>
      ) : (
        <div className="grid">
          <div className="c5">
            <Figure
              title={ranking.label}
              unit={ranking.unit}
              scope={`Saison ${season}, ${plural(rows.length, 'pilote')}.`}
              source={file.provenance}
              metrics={[ranking.metric]}
              method="Un pilote qui a manqué des courses reste affiché avec ses seules participations : comparer aussi les effectifs du tableau."
              table={{
                rows,
                columns: [
                  { label: 'Pilote', value: (row) => directory.driver(row.driver_id) },
                  { label: ranking.label, numeric: true, value: (row) => write(ranking.value, value(row)) },
                  { label: 'Départs', numeric: true, value: (row) => row.starts },
                ],
              }}
            >
              <Bars
                label={ranking.label}
                bars={rows.map((row, i) => ({
                  id: row.driver_id,
                  label: directory.driver(row.driver_id),
                  value: value(row),
                  text: write(ranking.value, value(row)),
                  to: links.driver(row.driver_id, season),
                  isMarked: i === 0,
                }))}
              />
            </Figure>
          </div>
          <div className="c7 stack">
            <DataTable
              caption={`Bilan des pilotes, saison ${season}`}
              rows={rows}
              rowKey={(row) => row.driver_id}
              columns={[
                {
                  label: 'Pilote',
                  value: (row) => (
                    <Link to={links.driver(row.driver_id, season)}>{directory.driver(row.driver_id)}</Link>
                  ),
                },
                { label: 'Écurie', value: (row) => row.constructors.map(directory.team).join(', ') },
                { label: 'Place', numeric: true, value: (row) => ordinal(row.championship_position) },
                { label: 'Départs', numeric: true, value: (row) => row.starts },
                { label: 'Victoires', numeric: true, value: (row) => row.wins },
                { label: 'Podiums', numeric: true, value: (row) => row.podiums },
                { label: 'Abandons', numeric: true, value: (row) => row.retirements },
                {
                  label: 'Écart en qualifications',
                  numeric: true,
                  value: (row) => signedPercent(row.median_qualifying_gap_pct),
                },
              ]}
            />
            <Notice>{notes(file.notes)}</Notice>
          </div>
        </div>
      )}
    </Section>
  )
}
const write = (ranking: string, value: number | null) =>
  ranking === 'points' ? points(value) : ranking === 'ecart' ? signedPercent(value) : number(value, 1)

function Period({ query }: { query: string }) {
  const file = useFile('drivers_index', 'drivers/index.json')
  const notes = useNotes()
  const rows = file.drivers
    .filter((row) => matches(query, `${row.given_name} ${row.family_name}`, row.code ?? ''))
    .sort((a, b) => b.points - a.points)
  const [from, to] = [file.loaded_seasons[0], file.loaded_seasons.at(-1)]
  return (
    <Section
      title={`De ${from} à ${to}`}
      lead="Totaux des saisons chargées seulement. Une carrière commencée plus tôt est incomplète ici."
    >
      <div className="stack">
        {rows.length ? (
          <DataTable
            caption={`Bilan des pilotes de ${from} à ${to}`}
            hideCaption
            rows={rows}
            rowKey={(row) => row.driver_id}
            columns={[
              {
                label: 'Pilote',
                value: (row) => <Link to={links.driver(row.driver_id)}>{`${row.given_name} ${row.family_name}`}</Link>,
              },
              { label: 'Saisons', numeric: true, value: (row) => row.seasons },
              { label: 'Départs', numeric: true, value: (row) => row.starts },
              { label: 'Points', numeric: true, value: (row) => points(row.points) },
              { label: 'Victoires', numeric: true, value: (row) => row.wins },
              { label: 'Podiums', numeric: true, value: (row) => row.podiums },
              { label: 'Premier en qualifications', numeric: true, value: (row) => row.qualifying_first_places },
              { label: 'Meilleure arrivée', numeric: true, value: (row) => ordinal(row.best_finish) },
              { label: 'Meilleur classement', numeric: true, value: (row) => ordinal(row.best_championship_position) },
            ]}
          />
        ) : (
          <Empty title="Aucun pilote trouvé">Aucun nom ne contient « {query} ».</Empty>
        )}
        <Notice>{notes(file.notes)}</Notice>
      </div>
    </Section>
  )
}
