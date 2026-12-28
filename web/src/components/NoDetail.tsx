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
}
export const NoDetail = ({ kind, title, children }: Props) =>
  isWithheld(kind) ? (
    <Empty title="Donnée non autorisée">
      Ce détail existe dans le moteur, mais son fournisseur n’a pas autorisé sa mise en ligne. Rien ne le remplace ici.
    </Empty>
  ) : (
    <Empty title={title}>{children}</Empty>
  )
