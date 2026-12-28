import { useEffect } from 'react'
import { isRouteErrorResponse, Link, useRouteError } from 'react-router'
import { PageHead } from '../components/ui'
import { LostCode, reloadOnce } from '../utils/lostCode'

const Home = () => (
  <Link className="pill" to="/paddock">
    Retour au Paddock
  </Link>
)

export const NotFound = () => (
  <div className="page">
    <PageHead
      eyeline={['Erreur 404']}
      title="Sortie de piste"
      lead="Cette adresse ne correspond à aucune page de CORDE."
    >
      <Home />
    </PageHead>
  </div>
)

/** Dernier recours : une erreur de rendu, ou une page dont le code n'a pas pu être chargé. */
export function ErrorPage() {
  const error = useRouteError()
  useEffect(() => {
    if (error instanceof LostCode) reloadOnce()
  }, [error])
  if (isRouteErrorResponse(error) && error.status === 404) return <NotFound />
  return (
    <div className="page">
      <PageHead
        eyeline={['Erreur']}
        title="Arrêt imprévu"
        lead="La page n’a pas pu s’afficher. La recharger suffit souvent ; sinon, le Paddock reste accessible."
      >
        <button className="pill ghost" type="button" onClick={() => location.reload()}>
          Recharger
        </button>
        <Home />
      </PageHead>
    </div>
  )
}
