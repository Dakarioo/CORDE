/** Pages fixes du site : une seule liste pour la navigation, les titres et les fichiers produits au build. */
export interface PageInfo {
  readonly path: string
  readonly title: string
  readonly description: string
  /** Intitulé dans la navigation principale, si la page y figure. */
  readonly nav?: string
  /** Résumé d'un site qui ne publie que des résultats officiels, sans tours ni télémétrie. */
  readonly history?: string
  /** Type de fichier sans lequel la page n'a rien à montrer. */
  readonly needs?: string
  /** Page qui présente le projet, sans résultat de course : la seule famille ouverte aux moteurs de recherche. */
  readonly isAbout?: true
}

/** Phrase du résumé qui ne vaut que pour la démonstration. */
export const DEMO_ONLY = ' Démonstration sur un championnat fictif.'
export const HOME: PageInfo = {
  path: '',
  title: 'CORDE · Le sport automobile, à la donnée près',
  description:
    'CORDE explore la course automobile par la donnée : télémétrie, rythme, relais et duels, avec leurs incertitudes.' +
    DEMO_ONLY,
  history:
    'CORDE explore l’histoire de la Formule 1 par la donnée : résultats, qualifications, classements et duels, saison par saison. Projet indépendant et non officiel.',
  isAbout: true,
}

export const STATIC_ROUTES: readonly PageInfo[] = [
  { path: 'paddock', nav: 'Paddock', title: 'Le Paddock', description: 'Classements, calendrier et dernières courses de la saison, avec la date des données.' },
  { path: 'grands-prix', nav: 'Grands Prix', title: 'Grands Prix', description: 'Résultats, rythme, relais et secteurs de chaque Grand Prix.', history: 'Résultats, qualifications et passages aux stands de chaque Grand Prix.' },
  { path: 'pilotes', nav: 'Pilotes', title: 'Pilotes', description: 'Résultats, régularité et duels des pilotes sur la période disponible.' },
  { path: 'pilotes/duel', title: 'Duel de pilotes', description: 'Deux pilotes comparés course par course, avec leurs effectifs.' },
  { path: 'ecuries', nav: 'Écuries', title: 'Écuries', description: 'Points, régularité et duels internes des écuries.' },
  { path: 'telemetrie', nav: 'Télémétrie', title: 'Laboratoire de télémétrie', description: 'Deux tours superposés : vitesse, accélérateur, frein, rapport, régime et écart estimé.', needs: 'telemetry_index' },
  { path: 'strategies', nav: 'Stratégies', title: 'Stratégies', description: 'Pneumatiques, relais, arrêts et évolution du rythme.', needs: 'strategy' },
  { path: 'histoire', nav: 'Histoire', title: 'Histoire et tendances', description: 'Saisons comparées avec un barème commun.' },
  { path: 'methode', title: 'Méthode', description: 'Définitions des indicateurs, sources, limites et mode de données.', isAbout: true },
  { path: 'mentions', title: 'Mentions et crédits', description: 'Auteur, hébergeur, sources, licences et vie privée du site CORDE.', isAbout: true },
] // prettier-ignore

/** Titre de l'onglet pour une adresse, la page la plus précise d'abord. Une fiche le remplace par son propre nom. */
export function titleOf(pathname: string): string {
  const path = pathname.replace(/^\/|\/$/g, '')
  const page = STATIC_ROUTES.filter((route) => path === route.path || path.startsWith(route.path + '/')).at(-1)
  return page ? `${page.title} · CORDE` : HOME.title
}

export const links = {
  driver: (id: string, season?: number) => `/pilotes/${id}${season ? `?saison=${season}` : ''}`,
  team: (id: string, season?: number) => `/ecuries/${id}${season ? `?saison=${season}` : ''}`,
  event: (season: number, id: string) => `/grands-prix/${season}/${id}`,
  duel: (a: string, b: string, season: number) => `/pilotes/duel?saison=${season}&a=${a}&b=${b}`,
  telemetry: (season: number, event: string, session = 'Q') =>
    `/telemetrie?saison=${season}&gp=${event}&session=${session}`,
}
