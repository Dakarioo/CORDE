import { RotateCw } from 'lucide-react'
import { Component, Suspense, type ReactNode } from 'react'
import { forgetFailures } from '../data/client'
import { DataError } from '../data/contract'

interface Props {
  children: ReactNode
  /** Change quand la sélection change : l'erreur précédente ne doit pas rester affichée. */
  resetKey?: string
  label?: string
  /** La page entière dépend de ce bloc : son échec en devient le titre principal. */
  page?: boolean
}

/** Attente et échec d'un bloc de données. Un bloc en échec n'empêche pas de lire le reste de la page. */
export class DataBoundary extends Component<Props, { error: Error | null }> {
  state: { error: Error | null } = { error: null }

  static getDerivedStateFromError(error: Error) {
    return { error }
  }
  componentDidUpdate(before: Props) {
    if (before.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null })
  }
  retry = async () => {
    await forgetFailures()
    this.setState({ error: null })
  }
  render() {
    const { error } = this.state
    if (error && !(error instanceof DataError)) throw error
    const Title = this.props.page ? 'h1' : 'h3'
    if (error instanceof DataError && error.failure === 'withheld')
      return (
        <div className="failure" role="note">
          <Title>Donnée non autorisée</Title>
          <p>{error.message}</p>
        </div>
      )
    if (error instanceof DataError)
      return (
        <div className="failure" role="alert">
          <Title>Donnée indisponible</Title>
          <p>
            {error.message} <code>{error.path}</code>
          </p>
          <button className="pill ghost" type="button" onClick={this.retry}>
            Réessayer
            <RotateCw size={16} aria-hidden="true" />
          </button>
        </div>
      )
    return (
      <Suspense
        fallback={
          <div className="loading" role="status">
            <span>{this.props.label ?? 'Lecture des données'}</span>
          </div>
        }
      >
        {this.props.children}
      </Suspense>
    )
  }
}
