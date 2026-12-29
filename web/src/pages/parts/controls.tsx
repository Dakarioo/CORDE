import { Select } from '../../components/ui'
import type { Directory } from '../../data/hooks'
import type { SeasonEntry } from '../../types/contracts'
import { shortEvent } from '../../utils/format'

interface SeasonProps {
  season: number
  seasons: readonly SeasonEntry[]
  onChange: (season: number) => void
}
export const SeasonSelect = ({ season, seasons, onChange }: SeasonProps) => (
  <Select
    label="Saison"
    value={String(season)}
    onChange={(value) => onChange(Number(value))}
    options={[...seasons]
      .sort((a, b) => b.season - a.season)
      .map((entry) => ({
        value: String(entry.season),
        label: String(entry.season) + (entry.is_complete ? '' : entry.finished ? ' (en cours)' : ' (à venir)'),
      }))}
  />
)

interface EventProps {
  directory: Directory
  value: string
  onChange: (event: string) => void
}
/** Grands Prix dont le détail est publié. */
export const EventSelect = ({ directory, value, onChange }: EventProps) => (
  <Select
    label="Grand Prix"
    value={value}
    onChange={onChange}
    options={detailedEvents(directory).map((event) => ({
      value: event.event_id,
      label: `${event.round}. ${shortEvent(event.name)}`,
    }))}
  />
)
export const detailedEvents = (directory: Directory) =>
  directory.file.events.filter((event) => event.sessions.includes('R')).sort((a, b) => a.round - b.round)

interface PairProps {
  a: string
  b: string
  options: readonly { value: string; label: string }[]
  onChange: (a: string, b: string) => void
  kind?: string
}
/** Deux sujets comparés. Choisir le même des deux côtés les échange : la comparaison reste toujours possible. */
export const PairSelect = ({ a, b, options, onChange, kind = 'Pilote' }: PairProps) => (
  <>
    <Select
      label={`${kind} A`}
      value={a}
      options={options}
      onChange={(value) => onChange(value, value === b ? a : b)}
    />
    <Select
      label={`${kind} B`}
      value={b}
      options={options}
      onChange={(value) => onChange(value === a ? b : a, value)}
    />
  </>
)

/** Paire demandée dans l'adresse si elle existe, sinon les deux premiers choix. */
export function pairOf(ids: readonly string[], a: string | null, b: string | null): [string, string] {
  const first = a && ids.includes(a) ? a : (ids.find((id) => id !== b) ?? '')
  return [first, b && b !== first && ids.includes(b) ? b : (ids.find((id) => id !== first) ?? '')]
}
