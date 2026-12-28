import { Link } from 'react-router'
import { links } from '../../app/routes'
import { isWithheld } from '../../components/NoDetail'
import { useFile, type Directory } from '../../data/hooks'
import { winnerOf } from '../../data/select'
import { shortDate, shortEvent } from '../../utils/format'

/** Calendrier d'une saison. Seul un Grand Prix dont le détail est publié devient un lien. */
export function Calendar({ directory }: { directory: Directory }) {
  const { file } = directory
  const results = useFile('season_results', `seasons/${file.season}/results.json`)
  return (
    <ol className="cards">
      {[...file.events]
        .sort((a, b) => a.round - b.round)
        .map((event) => {
          const winner = winnerOf(results, event.event_id)
          const content = (
            <>
              <span className="tagline">
                Manche {event.round} · {shortDate(event.race_start_utc)}
                {event.has_sprint && ' · Sprint'}
              </span>
              <strong>{shortEvent(event.name)}</strong>
              <span>{directory.circuits.get(event.circuit_id)?.name}</span>
              <span className="card-foot">
                {winner ? (
                  <>
                    Victoire de <b>{directory.driver(winner.driver_id)}</b>
                    {!event.sessions.length && (isWithheld('event') ? ', détail non autorisé' : ', détail non publié')}
                  </>
                ) : (
                  'À venir'
                )}
              </span>
            </>
          )
          return (
            <li key={event.event_id}>
              {event.sessions.length ? (
                <Link className="card" to={links.event(file.season, event.event_id)} viewTransition>
                  {content}
                </Link>
              ) : (
                <div className="card quiet">{content}</div>
              )}
            </li>
          )
        })}
    </ol>
  )
}
