import { Link } from 'react-router'
import { links } from '../../app/routes'
import { DeltaBars } from '../../charts/DeltaBars'
import { Figure } from '../../charts/Figure'
import { DataTable } from '../../components/DataTable'
import type { Directory } from '../../data/hooks'
import type { Provenance, ResultLine } from '../../types/contracts'
import { duration, finishLabel, gap, gridLabel, MISSING, plural, points, signed } from '../../utils/format'
import { statusLabel } from '../../utils/status'

type Row = Pick<
  ResultLine,
  'driver_id' | 'constructor_id' | 'grid' | 'finish' | 'points' | 'status' | 'laps' | 'total_time_ms'
>

/** Temps du vainqueur, écart de ceux qui finissent dans le même tour, sinon tours de retard ou motif donné par la source. */
function timeOf(row: Row, winner: Row): string {
  if (row === winner) return duration(row.total_time_ms)
  const late = (winner.laps ?? 0) - (row.laps ?? 0)
  if (row.total_time_ms && winner.total_time_ms && !late) return gap(row.total_time_ms - winner.total_time_ms)
  if (row.status === 'Lapped' && row.laps && late > 0) return `+${plural(late, 'tour')}`
  return row.status ? statusLabel(row.status) : MISSING
}

interface Props {
  directory: Directory
  caption: string
  rows: readonly Row[]
}
/** Classement d'une course ou d'un sprint, dans l'ordre de la source. */
export const Classification = ({ directory, caption, rows }: Props) => (
  <DataTable
    caption={caption}
    hideCaption
    rows={rows}
    rowKey={(row) => row.driver_id}
    columns={[
      {
        label: 'Pilote',
        value: (row) => (
          <Link to={links.driver(row.driver_id, directory.file.season)}>{directory.driver(row.driver_id)}</Link>
        ),
      },
      { label: 'Arrivée', value: (row) => finishLabel(row.finish) },
      { label: 'Écurie', value: (row) => directory.team(row.constructor_id) },
      { label: 'Grille', numeric: true, value: (row) => gridLabel(row.grid) },
      { label: 'Tours', numeric: true, value: (row) => row.laps ?? MISSING },
      { label: 'Temps ou écart', numeric: true, value: (row) => timeOf(row, rows[0]) },
      { label: 'Points', numeric: true, value: (row) => points(row.points) },
    ]}
  />
)

interface MovesProps {
  directory: Directory
  moves: readonly { id: string; value: number }[]
  source: Provenance
}
/** Places entre la grille et l'arrivée, dans l'ordre d'arrivée. */
export const Moves = ({ directory, moves, source }: MovesProps) => (
  <Figure
    title="Places gagnées ou perdues"
    unit="Places, de la grille à l’arrivée"
    scope={`${plural(moves.length, 'pilote classé', 'pilotes classés')}, dans l’ordre d’arrivée.`}
    source={source}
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
)
