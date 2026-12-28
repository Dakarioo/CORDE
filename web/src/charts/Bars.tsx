import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { MISSING } from '../utils/format'

export interface Bar {
  readonly id: string
  readonly label: ReactNode
  readonly detail?: ReactNode
  readonly value: number | null
  readonly text: string
  readonly to?: string
  readonly isMarked?: boolean
}

/** Barres horizontales triées. Le nom et la valeur sont du texte : la barre n'est qu'un rappel visuel. */
export function Bars({ bars, max, label }: { bars: readonly Bar[]; max?: number; label: string }) {
  const top = max ?? Math.max(1e-9, ...bars.map((bar) => Math.abs(bar.value ?? 0)))
  return (
    <ol className="bars" aria-label={label}>
      {bars.map((bar) => (
        <li key={bar.id} data-marked={bar.isMarked}>
          <span className="bars-label">
            {bar.to ? (
              <Link to={bar.to} viewTransition>
                {bar.label}
              </Link>
            ) : (
              bar.label
            )}
            {bar.detail && <small>{bar.detail}</small>}
          </span>
          <span className="bars-track" aria-hidden="true">
            {bar.value !== null && <i style={{ width: `${(100 * Math.abs(bar.value)) / top}%` }} />}
          </span>
          <b>{bar.value === null ? MISSING : bar.text}</b>
        </li>
      ))}
    </ol>
  )
}
