import { use, useMemo } from 'react'
import { useSearchParams } from 'react-router'
import { compound } from '../charts/compounds'
import type { Contracts } from '../types/contracts'
import { load, loadOptional, loadRelease } from './client'
import { MODE, WITHHELD } from './mode'

export const useRelease = () => use(loadRelease())
export const useFile = <K extends keyof Contracts>(kind: K, path: string) => use(load(kind, path))
export const useOptionalFile = <K extends keyof Contracts>(kind: K, path: string) => use(loadOptional(kind, path))

export const useSeasons = () => useFile('seasons_index', 'seasons/index.json').seasons

/** Réglages de page dans l'adresse : une sélection se partage et survit au bouton Précédent. */
export function useParam(name: string): [string | null, (value: string | null, clear?: string[]) => void] {
  const [params, setParams] = useSearchParams()
  const change = (value: string | null, clear: string[] = []) =>
    setParams(
      (before) => {
        const next = new URLSearchParams(before)
        if (value === null) next.delete(name)
        else next.set(name, value)
        clear.forEach((key) => next.delete(key))
        return next
      },
      { replace: true, preventScrollReset: true },
    )
  return [params.get(name), change]
}

/** Deux réglages changés ensemble : deux écritures successives de l'adresse s'écraseraient l'une l'autre. */
export function usePair(first = 'a', second = 'b') {
  const [params, setParams] = useSearchParams()
  const change = (a: string, b: string) =>
    setParams(
      (before) => {
        const next = new URLSearchParams(before)
        next.set(first, a)
        next.set(second, b)
        return next
      },
      { replace: true, preventScrollReset: true },
    )
  return [params.get(first), params.get(second), change] as const
}

/**
 * Saison choisie, sinon la plus récente qui a au moins une course terminée. Une saison à venir n'a qu'un calendrier : seule
 * une page qui s'en contente la propose, avec `withUpcoming`.
 */
export function useSeason({ withUpcoming = false } = {}) {
  const seasons = useSeasons().filter((entry) => withUpcoming || entry.finished > 0)
  const [asked, change] = useParam('saison')
  const latest = [...seasons].sort((a, b) => b.season - a.season).find((entry) => entry.finished > 0)!
  const entry = seasons.find((candidate) => String(candidate.season) === asked) ?? latest
  return {
    season: entry.season,
    entry,
    seasons,
    setSeason: (next: number, clear?: string[]) => change(String(next), clear),
  }
}

/** Fiche d'une saison avec ses tables de correspondance : identifiant vers nom, écurie ou Grand Prix. */
export function useDirectory(season: number) {
  const file = useFile('season', `seasons/${season}/season.json`)
  return useMemo(() => {
    const drivers = new Map(file.drivers.map((driver) => [driver.driver_id, driver]))
    const teams = new Map(file.constructors.map((team) => [team.constructor_id, team]))
    const events = new Map(file.events.map((event) => [event.event_id, event]))
    const circuits = new Map(file.circuits.map((circuit) => [circuit.circuit_id, circuit]))
    return {
      file,
      drivers,
      teams,
      events,
      circuits,
      driver: (id: string) => {
        const found = drivers.get(id)
        return found ? `${found.given_name} ${found.family_name}` : id
      },
      family: (id: string) => drivers.get(id)?.family_name ?? id,
      code: (id: string) => drivers.get(id)?.code ?? id.slice(0, 3).toUpperCase(),
      team: (id: string) => teams.get(id)?.name ?? id,
      event: (id: string) => events.get(id)?.name ?? id,
    }
  }, [file])
}
export type Directory = ReturnType<typeof useDirectory>

/** Noms des pilotes et des écuries sur toutes les saisons chargées. */
export function useNames() {
  const { drivers } = useFile('drivers_index', 'drivers/index.json')
  const { constructors } = useFile('constructors_index', 'constructors/index.json')
  return useMemo(() => {
    const people = new Map(drivers.map((driver) => [driver.driver_id, `${driver.given_name} ${driver.family_name}`]))
    const teams = new Map(constructors.map((team) => [team.constructor_id, team.name]))
    return { driver: (id: string) => people.get(id) ?? id, team: (id: string) => teams.get(id) ?? id }
  }, [drivers, constructors])
}

const NO_LAPS = 'Rythme de course non affiché : aucune source autorisée ne fournit les tours.'
/** Notes du moteur, prêtes à lire : identifiants remplacés par les noms, sans balisage. */
export function useNotes() {
  const names = useNames()
  return (notes: readonly string[] | undefined) => {
    const texts = (notes ?? [])
      // Une remarque sur une source réelle n'a pas de sens devant un championnat simulé.
      .filter((note) => MODE !== 'demo' || !/OpenF1|Jolpica|F1DB/.test(note))
      // Le moteur compte les Grands Prix dont il a les tours. Quand ils sont retenus, la raison n'est pas une absence.
      .map((note) => (WITHHELD.has('laps') && /tours confirmés pour 0 /.test(note) ? NO_LAPS : note))
      .map((note) =>
        note
          .replace(', indiquées dans `loaded_seasons`', '')
          .replace('lire `uncertainty`', "lire l'incertitude")
          .replace(/`([^`]*)`/g, '$1')
          .replace(/(\p{L})'(?=\p{L})/gu, '$1’')
          .replace(/drv_\w+/g, names.driver)
          .replace(/\b(HARD|MEDIUM|SOFT|INTERMEDIATE|WET|UNKNOWN)\b/g, (name) => compound(name).name.toLowerCase()),
      )
    return [...new Set(texts)]
  }
}
