import type { ReactNode } from 'react'
import { WITHHELD } from '../data/mode'
import type { Contracts } from '../types/contracts'
import { Empty } from './ui'

/** Un détail peut manquer pour deux raisons, qui ne se confondent pas : il n'existe pas, ou il n'a pas le droit d'être ici. */
export const isWithheld = (kind: keyof Contracts) => WITHHELD.has(kind)

interface Props {
  kind: keyof Contracts
  /** Ce qui s'affiche quand la donnée manque vraiment. */
  title: string
  children?: ReactNode
  /** Ce qui reste lisible quand la donnée est retenue faute d'autorisation. */
  withheld?: ReactNode
}
export const NoDetail = ({ kind, title, children, withheld }: Props) =>
  isWithheld(kind) ? (
    <Empty title="Donnée non autorisée">
      Aucune source autorisée ne fournit ce détail : il n’est pas mis en ligne et rien ne le remplace ici. {withheld}
    </Empty>
  ) : (
    <Empty title={title}>{children}</Empty>
  )
