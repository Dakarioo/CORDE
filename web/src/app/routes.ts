/** Pages fixes du site : une seule liste pour la navigation, les titres et les fichiers produits au build. */
export interface PageInfo {
  readonly path: string
  readonly title: string
  readonly description: string
  /** Intitulé dans la navigation principale, si la page y figure. */
  readonly nav?: string
}

export const STATIC_ROUTES: readonly PageInfo[] = [
  { path: 'paddock', nav: 'Paddock', title: 'Le Paddock', description: 'Classements, calendrier et dernières courses de la saison, avec la date des données.' },
  { path: 'grands-prix', nav: 'Grands Prix', title: 'Grands Prix', description: 'Résultats, rythme, relais et secteurs de chaque Grand Prix.' },
  { path: 'pilotes', nav: 'Pilotes', title: 'Pilotes', description: 'Résultats, régularité et duels des pilotes sur la période disponible.' },
  { path: 'pilotes/duel', title: 'Duel de pilotes', description: 'Deux pilotes comparés course par course, avec leurs effectifs.' },
  { path: 'ecuries', nav: 'Écuries', title: 'Écuries', description: 'Points, régularité et duels internes des écuries.' },
  { path: 'telemetrie', nav: 'Télémétrie', title: 'Laboratoire de télémétrie', description: 'Deux tours superposés : vitesse, accélérateur, frein, rapport, régime et écart estimé.' },
  { path: 'strategies', nav: 'Stratégies', title: 'Stratégies', description: 'Pneumatiques, relais, arrêts et évolution du rythme.' },
  { path: 'histoire', nav: 'Histoire', title: 'Histoire et tendances', description: 'Saisons comparées avec un barème commun.' },
  { path: 'methode', title: 'Méthode', description: 'Définitions des indicateurs, sources, limites et mode de données.' },
] // prettier-ignore

export const HOME_TITLE = 'CORDE · Le sport automobile, à la donnée près'

/** Titre de l'onglet pour une adresse, la page la plus précise d'abord. */
export function titleOf(pathname: string): string {
  const path = pathname.replace(/^\/|\/$/g, '')
  const page = STATIC_ROUTES.filter((route) => path === route.path || path.startsWith(route.path + '/')).at(-1)
  return page ? `${page.title} · CORDE` : HOME_TITLE
}

export const links = {
  driver: (id: string, season?: number) => `/pilotes/${id}${season ? `?saison=${season}` : ''}`,
  team: (id: string, season?: number) => `/ecuries/${id}${season ? `?saison=${season}` : ''}`,
  event: (season: number, id: string) => `/grands-prix/${season}/${id}`,
  duel: (a: string, b: string, season: number) => `/pilotes/duel?saison=${season}&a=${a}&b=${b}`,
  telemetry: (season: number, event: string, session = 'Q') =>
    `/telemetrie?saison=${season}&gp=${event}&session=${session}`,
}
