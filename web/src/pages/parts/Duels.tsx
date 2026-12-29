import { links } from '../../app/routes'
import { Figure } from '../../charts/Figure'
import { Intervals } from '../../charts/Intervals'
import { Tabs } from '../../components/ui'
import { useNotes, useParam, type Directory } from '../../data/hooks'
import { published, type Needing } from '../../data/mode'
import type { SeasonTeammatesKind, TeammateDuel } from '../../types/contracts'
import { plural, signedPercent } from '../../utils/format'

const SIDES: (Needing & { value: 'qualifications' | 'course'; label: string })[] = [
  { value: 'qualifications', label: 'Qualifications' },
  { value: 'course', label: 'Rythme de course', needs: 'race_pace' },
]

interface Props {
  title: string
  directory: Directory
  file: SeasonTeammatesKind
  duels: readonly TeammateDuel[]
}
/** Duels internes d'une saison, avec l'intervalle calculé par le moteur. Même voiture ou presque, donc la comparaison la plus propre. */
export function Duels({ title, directory, file, duels }: Props) {
  const [asked, setSide] = useParam('duels')
  const sides = published(SIDES)
  const side = sides.find((option) => option.value === asked)?.value ?? 'qualifications'
  const notes = useNotes()
  const read = (duel: TeammateDuel) => (side === 'course' ? duel.race_pace_delta_pct : duel.qualifying_delta_pct)
  const score = (duel: TeammateDuel) =>
    side === 'course'
      ? `${duel.race_a_ahead} à ${duel.race_b_ahead}`
      : `${duel.qualifying_a_ahead} à ${duel.qualifying_b_ahead}`
  const pair = (duel: TeammateDuel) => `${directory.family(duel.driver_a)}, ${directory.family(duel.driver_b)}`
  if (!duels.length) return null
  return (
    <Figure
      title={title}
      unit="% d’écart, estimation et intervalle à 95 %"
      scope={`Saison ${directory.file.season}, ${plural(duels.length, 'paire')}.`}
      source={file.provenance}
      metrics={['teammates', side === 'course' ? 'relative_pace' : 'qualifying_gap']}
      method="Écart du second nommé par rapport au premier, sur les courses disputées ensemble. Point plein : l’intervalle exclut zéro. Point vide : l’écart observé peut venir du hasard. Avec peu de courses, l’intervalle reste large."
      warnings={notes(file.notes)}
      aside={
        sides.length > 1 && (
          <Tabs label="Terrain du duel" value={side} options={sides} onChange={(next) => setSide(next)} />
        )
      }
      table={{
        rows: duels,
        columns: [
          { label: 'Paire', value: pair },
          { label: 'Courses', numeric: true, value: (duel) => duel.races },
          { label: 'Score', numeric: true, value: score },
          { label: 'Écart', numeric: true, value: (duel) => signedPercent(read(duel)?.estimate) },
          { label: 'De', numeric: true, value: (duel) => signedPercent(read(duel)?.low) },
          { label: 'À', numeric: true, value: (duel) => signedPercent(read(duel)?.high) },
        ],
      }}
    >
      <Intervals
        label={title}
        format={(value) => signedPercent(value)}
        sides={['Second plus rapide', 'Premier plus rapide']}
        rows={duels.map((duel) => ({
          id: duel.constructor_id + duel.driver_a + duel.driver_b,
          label: pair(duel),
          detail: `${directory.team(duel.constructor_id)}, score ${score(duel)}`,
          to: links.duel(duel.driver_a, duel.driver_b, directory.file.season),
          estimate: read(duel)?.estimate ?? null,
          low: read(duel)?.low ?? null,
          high: read(duel)?.high ?? null,
        }))}
      />
    </Figure>
  )
}
