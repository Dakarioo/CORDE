import type { CSSProperties } from 'react'
import A from '../../directions/A_atelier_racing/direction.json'
import B from '../../directions/B_paddock_technique/direction.json'
import C from '../../directions/C_heritage_competition/direction.json'
import D from '../../directions/D_ligne_pure/direction.json'
import E from '../../directions/E_impact_course/direction.json'
import F from '../../directions/F_anatomie_mecanique/direction.json'
export const dirs = [A, B, C, D, E, F]
export type Direction = typeof A
export const tokens = (d: Direction) =>
  ({
    '--bg': d.colors[0],
    '--fg': d.colors[1],
    '--accent': d.colors[2],
    '--muted': d.colors[3],
    '--head': "'" + d.display + "',sans-serif",
    '--body': "'" + d.font + "',sans-serif",
    '--duration': d.duration + 'ms',
    '--r': d.radius + 'px',
  }) as CSSProperties
export const parts = [
  'Direction',
  'Logo',
  'Palette',
  'Typographie',
  'Interface',
  'Graphique',
  'Scène 3D',
]
export type Marks = {
  hearts: string[]
  ratings: Record<string, number>
  notes: Record<string, string>
}
export type Lab = {
  marks: Marks
  toggle: (key: string) => void
  rate: (key: string, value: number) => void
  note: (key: string, value: string) => void
}
export type Props = { d: Direction; lab: Lab }

export type LandingProps = {
  signature: string
  cta: import('react').ReactNode
  d: Direction
  focus: string
  highlight: (s: string) => void
}
