import { useEffect } from 'react'

/** Nom d'une fiche dans l'onglet et l'historique. Passe après `Layout`, qui pose d'abord le titre de la rubrique. */
export function useTitle(name: string | undefined) {
  useEffect(() => {
    if (name) document.title = `${name} · CORDE`
  }, [name])
}
