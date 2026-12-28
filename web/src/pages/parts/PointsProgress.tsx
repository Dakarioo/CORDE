import { useMemo } from 'react'
import { Figure } from '../../charts/Figure'
import { LineChart, type Line } from '../../charts/LineChart'
import { cumulativePoints, type Kind } from '../../data/select'
import { useFile, usePair, type Directory } from '../../data/hooks'
import { plural, points, shortEvent } from '../../utils/format'
import { pairOf, PairSelect } from './controls'

/** Course aux points : deux sujets choisis en avant, tous les autres en contexte. */
export function PointsProgress({ directory, kind }: { directory: Directory; kind: Kind }) {
  const { season } = directory.file
  const results = useFile('season_results', `seasons/${season}/results.json`)
  const isDriver = kind === 'driver'
  const { events, totals } = useMemo(() => cumulativePoints(directory.file, results, kind), [directory, results, kind])
  const ranked = useMemo(
    () => [...totals.keys()].sort((x, y) => (totals.get(y)!.at(-1) ?? 0) - (totals.get(x)!.at(-1) ?? 0)),
    [totals],
  )
  const [askedA, askedB, setPair] = usePair(...(isDriver ? (['a', 'b'] as const) : (['ecurie-a', 'ecurie-b'] as const)))
  const [a, b] = pairOf(ranked, askedA, askedB)
  const name = isDriver ? directory.driver : directory.team
  const short = isDriver ? directory.family : directory.team
  const lines = useMemo(() => {
    const make = (id: string, role: Line['role']): Line => ({
      id,
      label: short(id),
      role,
      points: totals.get(id)!.map((y, i) => ({ x: i + 1, y })),
    })
    return [...ranked.filter((id) => id !== a && id !== b).map((id) => make(id, 'context')), make(b, 'b'), make(a, 'a')]
  }, [ranked, totals, a, b, short])
  return (
    <Figure
      title={isDriver ? 'La course aux points des pilotes' : 'La course aux points des écuries'}
      unit="Points cumulés, sprints compris"
      scope={`Saison ${season}, ${plural(events.length, 'course')} sur ${directory.file.events.length}.`}
      source={results.provenance}
      metrics={['points']}
      method="Points inscrits à chaque Grand Prix, additionnés dans l’ordre du calendrier. Une courbe commence à la première participation. Une décision prise après la saison peut écarter ce cumul du classement officiel."
      legend={[
        { swatch: 'a', label: name(a) },
        { swatch: 'b', label: name(b) },
        { swatch: 'context', label: isDriver ? 'Autres pilotes' : 'Autres écuries' },
      ]}
      aside={
        <div className="controls">
          <PairSelect
            kind={isDriver ? 'Pilote' : 'Écurie'}
            a={a}
            b={b}
            options={ranked.map((id) => ({ value: id, label: name(id) }))}
            onChange={setPair}
          />
        </div>
      }
      table={{
        columns: [
          { label: isDriver ? 'Pilote' : 'Écurie', value: (id: string) => name(id) },
          ...events.map((event, i) => ({
            label: shortEvent(event.name),
            numeric: true,
            value: (id: string) => points(totals.get(id)![i]),
          })),
        ],
        rows: ranked,
      }}
    >
      <LineChart
        label={`points cumulés de ${name(a)} et ${name(b)}`}
        lines={lines}
        height={330}
        x={{
          label: 'Course',
          ticks: events.map((_, i) => i + 1).filter((_, i) => events.length < 13 || i % 3 === 0),
          short: String,
          format: (x) => `${x}. ${shortEvent(events[x - 1].name)}`,
        }}
        y={{ format: points, zero: true }}
      />
    </Figure>
  )
}
