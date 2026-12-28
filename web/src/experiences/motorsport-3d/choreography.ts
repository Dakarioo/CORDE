/**
 * Mise en scène de la monoplace : tout se déduit de la progression `p`, entre 0 et 1.
 *
 * Aucune fonction ne garde d'état. La même progression donne toujours la même image, dans les deux sens de défilement :
 * c'est ce qui rend la décomposition réversible. Repère : mètres, avant vers -X, haut vers +Y, côté gauche vers +Z.
 */
export type Vec3 = readonly [number, number, number]

export const clamp = (value: number, low = 0, high = 1) => Math.min(high, Math.max(low, value))
export const smooth = (t: number) => t * t * (3 - 2 * t)
export const mix = (a: number, b: number, t: number) => a + (b - a) * t
/** Avancement lissé de `p` entre deux bornes. */
export const phase = (p: number, from: number, to: number) => smooth(clamp((p - from) / (to - from)))

// --- Décomposition ------------------------------------------------------------------------------------------------

interface Move {
  readonly offset: Vec3
  /** Début et fin du mouvement dans la décomposition : ce qui bloque une pièce part avant elle. */
  readonly window: readonly [number, number]
}

const CENTRAL: Record<string, Move> = {
  AileAV: { offset: [-1.05, -0.08, 0], window: [0.05, 0.5] },
  AileAR: { offset: [1.1, 0.42, 0], window: [0.08, 0.54] },
  Nez: { offset: [-0.55, 0.14, 0], window: [0.2, 0.62] },
  Capot: { offset: [0.42, 1.5, 0], window: [0.24, 0.76] },
  Cockpit: { offset: [-0.12, 0.72, 0], window: [0.36, 0.84] },
  Casque: { offset: [-0.2, 1.26, 0], window: [0.4, 0.9] },
  Moteur: { offset: [0.36, 0.66, 0], window: [0.46, 0.94] },
  Boite: { offset: [0.72, 0.06, 0], window: [0.5, 1] },
  Plancher: { offset: [0, -0.46, 0], window: [0.42, 0.9] },
}
const PAIRED: [RegExp, (side: number) => Move][] = [
  [/^A[VR][GD]$/, (s) => ({ offset: [0, 0, s * 1.22], window: [0, 0.42] })],
  [/^Frein/, (s) => ({ offset: [0, 0, s * 0.72], window: [0.08, 0.5] })],
  [/^Train/, (s) => ({ offset: [0, 0, s * 0.34], window: [0.16, 0.58] })],
  [/^Ponton/, (s) => ({ offset: [0.02, 0.1, s * 0.74], window: [0.28, 0.76] })],
  [/^Radiateur/, (s) => ({ offset: [0, 0.13, s * 0.3], window: [0.4, 0.84] })],
]
const STILL: Move = { offset: [0, 0, 0], window: [0, 1] }

function moveOf(piece: string): Move {
  if (CENTRAL[piece]) return CENTRAL[piece]
  const side = piece.endsWith('G') ? 1 : -1
  return PAIRED.find(([pattern]) => pattern.test(piece))?.[1](side) ?? STILL
}

/** Écartement général : 0 = assemblée, 1 = éclatée. La recomposition suit le même chemin à l'envers. */
export const spread = (p: number) => phase(p, 0.4, 0.58) * (1 - phase(p, 0.875, 0.965))
/** La voiture se soulève quand elle s'ouvre, pour laisser voir le plancher. */
export const LIFT = 0.62
/** Avance finale en mètres, roues comprises : la voiture repart. */
export const roll = (p: number) => -1.1 * phase(p, 0.955, 1)
export const WHEEL_RADIUS = 0.36

export function pieceOffset(piece: string, opened: number): Vec3 {
  const { offset, window } = moveOf(piece)
  const k = phase(opened, window[0], window[1])
  return [offset[0] * k, offset[1] * k, offset[2] * k]
}
/** Au chapitre des freins, la roue avant gauche roule vers l'arrière et dégage le disque. En mètres. */
export const wheelAside = (piece: string, p: number) =>
  piece === 'AVG' ? 1.3 * phase(p, 0.688, 0.712) * (1 - phase(p, 0.742, 0.768)) : 0

// --- Caméra -------------------------------------------------------------------------------------------------------

export interface Shot {
  readonly at: number
  /** Degrés. 0 : de face ; 90 : du côté gauche. */
  readonly azimuth: number
  readonly elevation: number
  /** Largeur et hauteur à montrer dans la zone de la voiture, en mètres. */
  readonly span: number
  readonly rise: number
  readonly target: Vec3
}

export const SHOTS: readonly Shot[] = [
  { at: 0, azimuth: 33, elevation: 11, span: 5.5, rise: 2.5, target: [-0.1, 0.42, 0] },
  { at: 0.09, azimuth: 27, elevation: 8.5, span: 5.3, rise: 2.4, target: [-0.15, 0.42, 0] },
  { at: 0.18, azimuth: 18, elevation: 16, span: 2.75, rise: 1.8, target: [-1.95, 0.34, 0.06] },
  { at: 0.225, azimuth: 22, elevation: 17, span: 2.65, rise: 1.75, target: [-1.85, 0.36, 0.06] },
  { at: 0.29, azimuth: 15, elevation: 27, span: 2.2, rise: 1.4, target: [-0.3, 0.7, 0.02] },
  { at: 0.33, azimuth: 21, elevation: 25, span: 2.15, rise: 1.4, target: [-0.25, 0.7, 0.02] },
  { at: 0.4, azimuth: 157, elevation: 13, span: 2.9, rise: 1.8, target: [1.9, 0.5, 0.05] },
  { at: 0.5, azimuth: 74, elevation: 19, span: 6.9, rise: 3.4, target: [0, 0.8, 0] },
  { at: 0.6, azimuth: 40, elevation: 25, span: 7.3, rise: 4.1, target: [0.05, 1.1, 0.05] },
  { at: 0.655, azimuth: 50, elevation: 13, span: 4.3, rise: 2.5, target: [-1.35, 0.95, 1.35] },
  { at: 0.685, azimuth: 53, elevation: 13, span: 4.2, rise: 2.5, target: [-1.3, 0.95, 1.35] },
  { at: 0.71, azimuth: 62, elevation: 10, span: 1.95, rise: 1.25, target: [-1.55, 0.98, 1.5] },
  { at: 0.735, azimuth: 68, elevation: 10, span: 1.85, rise: 1.25, target: [-1.55, 0.98, 1.5] },
  { at: 0.765, azimuth: 40, elevation: 14, span: 2.9, rise: 1.9, target: [-0.3, 1.8, 0] },
  { at: 0.785, azimuth: 36, elevation: 14, span: 2.8, rise: 1.9, target: [-0.3, 1.8, 0] },
  { at: 0.815, azimuth: 27, elevation: 21, span: 6.6, rise: 3.6, target: [-0.35, 1.05, 0] },
  { at: 0.835, azimuth: 30, elevation: 21, span: 6.6, rise: 3.6, target: [-0.3, 1.05, 0] },
  { at: 0.875, azimuth: 62, elevation: 24, span: 6.6, rise: 3.7, target: [0.1, 1.05, 0.1] },
  { at: 0.965, azimuth: 29, elevation: 5, span: 5.6, rise: 2.3, target: [-0.15, 0.44, 0] },
  { at: 1, azimuth: 31, elevation: 4, span: 5.4, rise: 2.2, target: [-0.75, 0.46, 0] },
]

type Framing = Omit<Shot, 'at'>

/** Cadrage à la progression `p`. Chaque plan est atteint à vitesse nulle, d'où l'absence d'à-coup entre deux plans. */
export function framing(p: number, shots: readonly Shot[] = SHOTS): Framing {
  const next = shots.findIndex((shot) => shot.at >= p)
  if (next === 0) return shots[0]
  if (next < 0) return shots[shots.length - 1]
  const a = shots[next - 1]
  const b = shots[next]
  const t = smooth(clamp((p - a.at) / (b.at - a.at)))
  const lerp = (key: 'azimuth' | 'elevation') => mix(a[key], b[key], t)
  // Interpolation géométrique du cadre : un zoom paraît régulier quand le rapport l'est.
  const zoom = (key: 'span' | 'rise') => a[key] * (b[key] / a[key]) ** t
  return {
    azimuth: lerp('azimuth'),
    elevation: lerp('elevation'),
    span: zoom('span'),
    rise: zoom('rise'),
    target: [0, 1, 2].map((i) => mix(a.target[i], b.target[i], t)) as unknown as Vec3,
  }
}

/** Zone de l'écran réservée à la voiture, en pixels. */
export interface Region {
  readonly x: number
  readonly y: number
  readonly width: number
  readonly height: number
}

export const FOV = 26

export interface CameraPose {
  readonly position: Vec3
  readonly target: Vec3
  /** Décalage de vue qui amène la cible au centre de la zone, sans déformer la perspective. */
  readonly shift: readonly [number, number]
}

export function cameraPose(frame: Framing, region: Region, width: number, height: number): CameraPose {
  const metresPerPixel = Math.max(frame.span / region.width, frame.rise / region.height)
  const distance = (metresPerPixel * height) / (2 * Math.tan((FOV * Math.PI) / 360))
  const azimuth = (frame.azimuth * Math.PI) / 180
  const elevation = (frame.elevation * Math.PI) / 180
  const flat = Math.cos(elevation) * distance
  return {
    position: [
      frame.target[0] - Math.cos(azimuth) * flat,
      frame.target[1] + Math.sin(elevation) * distance,
      frame.target[2] + Math.sin(azimuth) * flat,
    ],
    target: frame.target,
    shift: [width / 2 - (region.x + region.width / 2), height / 2 - (region.y + region.height / 2)],
  }
}

// --- Chapitres ------------------------------------------------------------------------------------------------------

export interface Chapter {
  readonly id: string
  readonly from: number
  /** Progression où le chapitre se lit le mieux : cible des raccourcis et du mode pas à pas. */
  readonly hold: number
  readonly part: string
  readonly title: readonly [string, string]
  readonly text: string
  /** Pièces mises en avant ; les autres s'effacent. */
  readonly focus?: RegExp
  readonly link?: { readonly to: string; readonly label: string }
}

export const CHAPTERS: readonly Chapter[] = [
  {
    id: 'apparition', from: 0, hold: 0, part: 'Monoplace',
    title: ['La précision', 'en mouvement'],
    text: 'Le sport automobile, à la donnée près.',
  },
  {
    id: 'avant', from: 0.125, hold: 0.205, part: 'Train avant',
    title: ['L’air passe', 'ici d’abord'],
    text: 'Quatre volets, un museau étroit et des bras de suspension profilés : l’avant répartit l’air vers le reste de la voiture.',
  },
  {
    id: 'habitacle', from: 0.25, hold: 0.31, part: 'Habitacle',
    title: ['Une place', 'mesurée'],
    text: 'Le halo entoure le casque. Au-dessus, la prise d’air nourrit le moteur, logé juste derrière la cloison.',
  },
  {
    id: 'arriere', from: 0.355, hold: 0.4, part: 'Train arrière',
    title: ['La sortie', 'compte autant'],
    text: 'Aileron, diffuseur et échappement se partagent quelques décimètres. Rien n’y est posé au hasard.',
  },
  {
    id: 'decomposition', from: 0.45, hold: 0.6, part: 'Vue éclatée',
    title: ['Pièce', 'par pièce'],
    text: 'Les roues partent les premières, puis les freins, la carrosserie et la mécanique. Une course se lit de la même façon : en séparant ce qui se mesure.',
  },
  {
    id: 'pneus', from: 0.63, hold: 0.67, part: 'Roues',
    title: ['Relais', 'et stratégies'],
    text: 'Gommes, arrêts et évolution du rythme, relais par relais. L’usure elle-même n’est pas mesurée.',
    focus: /^A[VR][GD]$/, link: { to: '/strategies', label: 'Explorer les stratégies' },
  },
  {
    id: 'freins', from: 0.697, hold: 0.722, part: 'Freins',
    title: ['Un tour', 'à la loupe'],
    text: 'Vitesse, accélérateur, frein et rapport, superposés pour deux pilotes. Les trous de mesure restent visibles.',
    focus: /^Frein/, link: { to: '/telemetrie', label: 'Ouvrir la télémétrie' },
  },
  {
    id: 'pilotes', from: 0.75, hold: 0.775, part: 'Cockpit',
    title: ['Pilote', 'contre pilote'],
    text: 'Duels appariés, course par course. L’écart entre coéquipiers est celui qui dépend le moins de la voiture.',
    focus: /^(Casque|Cockpit)$/, link: { to: '/pilotes', label: 'Comparer les pilotes' },
  },
  {
    id: 'ailerons', from: 0.8, hold: 0.825, part: 'Ailerons',
    title: ['Chaque circuit', 'a son profil'],
    text: 'Vitesse de pointe, part de pleine charge, neutralisations. L’appui n’est pas mesuré : aucune valeur n’en est donnée.',
    focus: /^Aile/, link: { to: '/grands-prix', label: 'Parcourir les Grands Prix' },
  },
  {
    id: 'chassis', from: 0.85, hold: 0.872, part: 'Châssis',
    title: ['L’écurie', 'dans son ensemble'],
    text: 'Points, régularité et écart de la meilleure voiture. Ces résultats ne séparent pas la voiture de ses pilotes.',
    focus: /^(Cellule|Plancher|Moteur|Boite|Capot|Ponton[GD])$/, link: { to: '/ecuries', label: 'Voir les écuries' },
  },
  {
    id: 'recomposition', from: 0.905, hold: 1, part: 'Prête à repartir',
    title: ['Aux données', 'maintenant'],
    text: 'Le championnat, les Grands Prix et les duels vous attendent dans le Paddock.',
    link: { to: '/paddock', label: 'Entrer dans le Paddock' },
  },
] // prettier-ignore

export function chapterAt(p: number): number {
  let found = 0
  CHAPTERS.forEach((chapter, index) => {
    if (p >= chapter.from) found = index
  })
  return found
}

/** Effacement des pièces hors sujet : 0 = pleine présence. Progressif aux bords de chaque chapitre. */
export function veil(piece: string, p: number): number {
  let total = 0
  CHAPTERS.forEach((chapter, index) => {
    if (!chapter.focus || chapter.focus.test(piece)) return
    const end = CHAPTERS[index + 1]?.from ?? 1.1
    total = Math.max(
      total,
      phase(p, chapter.from - 0.012, chapter.from + 0.012) * (1 - phase(p, end - 0.012, end + 0.012)),
    )
  })
  return total * 0.82
}

// --- Repères ----------------------------------------------------------------------------------------------------------

export interface Note {
  readonly id: string
  readonly piece: string
  /** Point désigné, voiture assemblée. Il suit la pièce. */
  readonly anchor: Vec3
  readonly label: string
  readonly from: number
  readonly to: number
  /** Position de l'étiquette par rapport au point, en pixels sur grand écran. */
  readonly offset: readonly [number, number]
}

export const NOTES: readonly Note[] = [
  { id: 'volets', piece: 'AileAV', anchor: [-2.4, 0.22, 0.62], label: 'Aileron avant', from: 0.145, to: 0.245, offset: [54, 86] },
  { id: 'museau', piece: 'Nez', anchor: [-2.05, 0.41, 0], label: 'Museau', from: 0.15, to: 0.245, offset: [-96, -92] },
  { id: 'triangles', piece: 'TrainAVG', anchor: [-1.66, 0.46, 0.42], label: 'Suspension', from: 0.155, to: 0.245, offset: [40, -104] },
  { id: 'halo', piece: 'Cockpit', anchor: [-0.53, 0.85, 0.05], label: 'Halo', from: 0.265, to: 0.35, offset: [-104, -58] },
  { id: 'casque', piece: 'Casque', anchor: [-0.12, 0.94, 0.04], label: 'Pilote', from: 0.27, to: 0.35, offset: [-30, -92] },
  { id: 'admission', piece: 'Capot', anchor: [0.03, 0.95, 0.06], label: 'Prise d’air', from: 0.275, to: 0.35, offset: [86, -64] },
  { id: 'ponton', piece: 'PontonG', anchor: [-0.44, 0.47, 0.6], label: 'Entrée des radiateurs', from: 0.28, to: 0.35, offset: [30, 96] },
  { id: 'aileron', piece: 'AileAR', anchor: [2.35, 0.95, 0.2], label: 'Aileron arrière', from: 0.375, to: 0.43, offset: [-70, -76] },
  { id: 'diffuseur', piece: 'Plancher', anchor: [2.24, 0.14, 0.2], label: 'Diffuseur', from: 0.38, to: 0.43, offset: [-64, 88] },
  { id: 'moteur', piece: 'Moteur', anchor: [0.86, 0.5, 0.14], label: 'Bloc moteur', from: 0.575, to: 0.63, offset: [92, -34] },
  { id: 'boite', piece: 'Boite', anchor: [1.7, 0.36, 0.05], label: 'Boîte de vitesses', from: 0.58, to: 0.63, offset: [70, 42] },
  { id: 'radiateur', piece: 'RadiateurG', anchor: [0.05, 0.4, 0.56], label: 'Radiateur', from: 0.58, to: 0.63, offset: [-46, 92] },
  { id: 'plancher', piece: 'Plancher', anchor: [0.6, 0.12, 0.74], label: 'Plancher', from: 0.585, to: 0.63, offset: [86, 70] },
  { id: 'cellule', piece: 'Cellule', anchor: [-1.3, 0.55, 0], label: 'Cellule de survie', from: 0.585, to: 0.63, offset: [-120, -66] },
  { id: 'disque', piece: 'FreinAVG', anchor: [-1.59, 0.5, 0.76], label: 'Disque ventilé', from: 0.7, to: 0.748, offset: [-88, -88] },
  { id: 'etrier', piece: 'FreinAVG', anchor: [-1.47, 0.47, 0.78], label: 'Étrier', from: 0.703, to: 0.748, offset: [84, -84] },
] // prettier-ignore

/** Opacité d'un repère : entrée et sortie courtes, jamais de coupure nette. */
export const noteOpacity = (note: Note, p: number) =>
  phase(p, note.from, note.from + 0.014) * (1 - phase(p, note.to - 0.014, note.to))

/** Point désigné par un repère, à la progression `p`. */
export function noteAnchor(note: Note, p: number): Vec3 {
  const opened = spread(p)
  const offset = pieceOffset(note.piece, opened)
  return [note.anchor[0] + offset[0] + roll(p), note.anchor[1] + offset[1] + LIFT * opened, note.anchor[2] + offset[2]]
}
