/** Provenance des données affichées. Le mode est fixé par Vite, jamais par le navigateur. */
export type DataMode = 'demo' | 'local' | 'published'
export const MODE: DataMode = __DATA_MODE__
export const ROOT = __DATA_ROOT__

export const MODE_LABEL: Record<DataMode, string | null> = {
  demo: 'Démonstration',
  local: 'Données réelles, poste local',
  published: null,
}
export const MODE_NOTE: Record<DataMode, string> = {
  demo: 'Championnat fictif : pilotes, écuries, circuits et chronos sont simulés. Le moteur d’analyse, lui, est le vrai.',
  local: 'Exports réels lus sur ce poste. Leur redistribution n’est pas autorisée : cette version ne se publie pas.',
  published: 'Données publiées avec l’accord des fournisseurs.',
}
