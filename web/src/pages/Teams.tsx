import { Link } from 'react-router'
import { links } from '../app/routes'
import { Bars } from '../charts/Bars'
import { Figure } from '../charts/Figure'
import { DataTable } from '../components/DataTable'
import { Notice, PageHead } from '../components/ui'
import { ahead } from '../data/client'
import { useDirectory, useFile, useSeason } from '../data/hooks'
import { ordinal, percent, plural, points, signedPercent } from '../utils/format'
import { SeasonSelect } from './parts/controls'
import { Duels } from './parts/Duels'
import { PointsProgress } from './parts/PointsProgress'

export const TEAM_WARNING = 'Points, écarts et rythme mêlent la voiture, les pilotes, la stratégie et la fiabilité. Aucune source ne permet d’isoler la qualité de la voiture.' // prettier-ignore

export default function Teams() {
  const { season, seasons, setSeason, entry } = useSeason()
  ahead(
    ['season', `seasons/${season}/season.json`],
    ['season_constructors', `seasons/${season}/constructors.json`],
    ['season_teammates', `seasons/${season}/teammates.json`],
  )
  const directory = useDirectory(season)
  const file = useFile('season_constructors', `seasons/${season}/constructors.json`)
  const teammates = useFile('season_teammates', `seasons/${season}/teammates.json`)
  const rows = [...file.constructors].sort((a, b) => (a.position ?? 99) - (b.position ?? 99))
  const scope = `Saison ${season}, ${plural(entry.finished, 'course')}.`
  return (
    <>
      <PageHead
        eyeline={['Écuries', `Saison ${season}`]}
        title="Écuries"
        lead="Points, fiabilité, évolution et duels internes. Un résultat d’écurie n’est pas une mesure de sa voiture."
      >
        <SeasonSelect
          season={season}
          seasons={seasons}
          onChange={(next) => setSeason(next, ['ecurie-a', 'ecurie-b'])}
        />
      </PageHead>
      <div className="grid">
        <div className="c5">
          <Figure
            title="Part des points"
            unit="% des points distribués cette saison"
            scope={scope}
            source={file.provenance}
            metrics={['points']}
            method="Points de l’écurie rapportés à tous les points marqués. La part se compare d’une saison à l’autre, contrairement au total."
            table={{
              rows,
              columns: [
                { label: 'Écurie', value: (row) => directory.team(row.constructor_id) },
                { label: 'Part', numeric: true, value: (row) => percent(row.points_share_pct) },
                { label: 'Points', numeric: true, value: (row) => points(row.points) },
              ],
            }}
          >
            <Bars
              label="Part des points par écurie"
              bars={rows.map((row, i) => ({
                id: row.constructor_id,
                label: directory.team(row.constructor_id),
                value: row.points_share_pct,
                text: percent(row.points_share_pct),
                to: links.team(row.constructor_id, season),
                isMarked: i === 0,
              }))}
            />
          </Figure>
        </div>
        <div className="c7 stack">
          <DataTable
            caption={`Bilan des écuries, saison ${season}`}
            rows={rows}
            rowKey={(row) => row.constructor_id}
            columns={[
              {
                label: 'Écurie',
                value: (row) => (
                  <Link to={links.team(row.constructor_id, season)}>{directory.team(row.constructor_id)}</Link>
                ),
              },
              { label: 'Place', numeric: true, value: (row) => ordinal(row.position) },
              { label: 'Points', numeric: true, value: (row) => points(row.points) },
              { label: 'Victoires', numeric: true, value: (row) => row.wins },
              { label: 'Podiums', numeric: true, value: (row) => row.podiums },
              { label: 'Abandons', numeric: true, value: (row) => `${row.retirements} / ${row.starts}` },
              {
                label: 'Écart en qualifications',
                numeric: true,
                title: 'Médiane des deux voitures',
                value: (row) => signedPercent(row.median_qualifying_gap_pct),
              },
            ]}
          />
          <Notice title="Lire ces chiffres avec prudence.">{TEAM_WARNING}</Notice>
        </div>
      </div>
      <PointsProgress directory={directory} kind="team" />
      <Duels title="Duels internes" directory={directory} file={teammates} duels={teammates.duels} />
    </>
  )
}
