import type { Contracts } from '../types/contracts'

/** Provenance des données affichées. Le mode est fixé par Vite, jamais par le navigateur. */
export type DataMode = 'demo' | 'local' | 'published' | 'rehearsal'
export const MODE: DataMode = __DATA_MODE__
export const ROOT = __DATA_ROOT__
/** Types de fichiers que le moteur produit, mais qu'aucun accord ne permet de mettre en ligne. Vide hors publication. */
export const WITHHELD: ReadonlySet<string> = new Set(__WITHHELD__)

/** Onglet, colonne ou raccourci qui n'a de sens qu'avec un type de fichier. */
export interface Needing {
  readonly needs?: keyof Contracts
}
/** Retire ce qui dépend d'un fichier non autorisé : un onglet toujours vide n'apprend rien. */
export const published = <T extends Needing>(items: readonly T[]): T[] =>
  items.filter(({ needs }) => !needs || !WITHHELD.has(needs))

export const MODE_LABEL: Record<DataMode, string | null> = {
  demo: 'Démonstration',
  local: 'Données réelles, poste local',
  published: null,
  rehearsal: 'Répétition, poste local',
}
export const MODE_NOTE: Record<DataMode, string> = {
  demo: 'Championnat fictif : pilotes, écuries, circuits et chronos sont simulés. Le moteur d’analyse, lui, est le vrai.',
  local: 'Exports réels lus sur ce poste. Leur redistribution n’est pas autorisée : cette version ne se publie pas.',
  published: 'Données réelles, publiées selon la licence ou l’accord de chaque fournisseur.',
  rehearsal: 'Essai de la mise en ligne avec des accords fictifs. Cette version ne quitte pas ce poste.',
}
