import type { Key, ReactNode } from 'react'
import { published, type Needing } from '../data/mode'
import { MISSING } from '../utils/format'

export interface Column<Row> extends Needing {
  readonly label: string
  readonly value: (row: Row) => ReactNode
  /** Valeur numérique : alignée à droite. */
  readonly numeric?: boolean
  readonly title?: string
}
interface Props<Row> {
  caption: string
  columns: readonly Column<Row>[]
  rows: readonly Row[]
  rowKey: (row: Row, index: number) => Key
  hideCaption?: boolean
}

/** Tableau de données. Une colonne dont la source n'est pas autorisée disparaît. La première colonne nomme la ligne ; une valeur absente reste visible comme telle. */
export function DataTable<Row>({ caption, columns: wanted, rows, rowKey, hideCaption }: Props<Row>) {
  const columns = published(wanted)
  if (!rows.length) return <p className="note">Aucune ligne à afficher.</p>
  return (
    <div className="table-wrap" tabIndex={0} role="group" aria-label={caption}>
      <table className="table">
        <caption className={hideCaption ? 'sr-only' : undefined}>{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.label} scope="col" className={column.numeric ? 'num' : undefined} title={column.title}>
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={rowKey(row, index)}>
              {columns.map((column, i) => {
                const value = column.value(row)
                const className = [column.numeric && 'num', value === MISSING && 'nd'].filter(Boolean).join(' ')
                return i === 0 ? (
                  <th key={column.label} scope="row" className={className || undefined}>
                    {value}
                  </th>
                ) : (
                  <td key={column.label} className={className || undefined}>
                    {value}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
