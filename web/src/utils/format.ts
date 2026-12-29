/** Écriture des valeurs, en français. Une valeur absente s'écrit « n. d. », jamais zéro. */
export const MISSING = 'n. d.'
type Maybe = number | null | undefined
const known = (value: Maybe): value is number => value !== null && value !== undefined && Number.isFinite(value)

const formats = new Map<string, Intl.NumberFormat>()
function decimal(value: number, digits: number, signed = false) {
  const key = `${digits}${signed}`
  if (!formats.has(key))
    formats.set(
      key,
      new Intl.NumberFormat('fr-FR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
        signDisplay: signed ? 'exceptZero' : 'auto',
      }),
    )
  // Le trait d'union d'Intl devient un vrai signe moins.
  return formats.get(key)!.format(value).replace('-', '−')
}

export const number = (value: Maybe, digits = 0) => (known(value) ? decimal(value, digits) : MISSING)
export const signed = (value: Maybe, digits = 0) => (known(value) ? decimal(value, digits, true) : MISSING)
export const withUnit = (value: Maybe, unit: string, digits = 0) =>
  known(value) ? `${decimal(value, digits)} ${unit}` : MISSING
export const percent = (value: Maybe, digits = 1) => withUnit(value, '%', digits)
export const signedPercent = (value: Maybe, digits = 2) =>
  known(value) ? `${decimal(value, digits, true)} %` : MISSING

/** Points : une décimale seulement quand le barème en a produit une. */
export const points = (value: Maybe) => (known(value) ? decimal(value, Number.isInteger(value) ? 0 : 1) : MISSING)

/** Durée d'un tour ou d'une course : 1:23,456 ou 1:32:04,120. */
export function duration(ms: Maybe, digits = 3): string {
  if (!known(ms)) return MISSING
  const unit = 10 ** (3 - digits)
  const total = Math.round(ms / unit) * unit
  const hours = Math.floor(total / 3_600_000)
  const minutes = Math.floor((total % 3_600_000) / 60_000)
  const seconds = ((total % 60_000) / 1000).toFixed(digits).padStart(digits ? digits + 3 : 2, '0')
  const head = hours ? `${hours}:${String(minutes).padStart(2, '0')}` : String(minutes)
  return `${head}:${seconds}`.replace('.', ',')
}
export const seconds = (ms: Maybe, digits = 3) => (known(ms) ? `${decimal(ms / 1000, digits)} s` : MISSING)
export const gap = (ms: Maybe, digits = 3) => (known(ms) ? `${decimal(ms / 1000, digits, true)} s` : MISSING)

const day = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })
const short = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', timeZone: 'UTC' })
export const date = (iso: string) => day.format(new Date(iso))
export const shortDate = (iso: string) => short.format(new Date(iso))

export const plural = (count: number, one: string, many = `${one}s`) =>
  `${decimal(count, 0)} ${Math.abs(count) < 2 ? one : many}`
export const ordinal = (position: Maybe) => (known(position) ? (position === 1 ? '1er' : `${position}e`) : MISSING)
/** « Grand Prix de Nerval » devient « Nerval », « British Grand Prix » devient « British GP ». */
export const shortEvent = (name: string) =>
  name.replace(/^Grand Prix (de la |de l['’]|du |des |de |d['’])?/i, '').replace(/ Grand Prix$/i, ' GP')

/** « 2010 à 2026 » quand les saisons se suivent, sinon la liste. */
export function seasonSpan(seasons: readonly number[]): string {
  const [first, last] = [Math.min(...seasons), Math.max(...seasons)]
  return seasons.length > 3 && last - first === seasons.length - 1 ? `${first} à ${last}` : seasons.join(', ')
}

const FINISH: Record<string, string> = { R: 'Abandon', D: 'Disqualifié', W: 'Non partant', N: 'Non classé', E: 'Exclu', F: 'Non qualifié' } // prettier-ignore
/** Résultat à l'arrivée : une place, ou la raison de son absence. */
export const finishLabel = (finish: string | null | undefined) =>
  !finish ? MISSING : /^\d+$/.test(finish) ? ordinal(Number(finish)) : (FINISH[finish] ?? finish)

/** Place au départ. Zéro : départ depuis la voie des stands. Vide : la source ne donne aucune place. */
export const gridLabel = (grid: Maybe) => (grid === 0 ? 'Stands' : ordinal(grid))

const EXCLUSION: Record<string, string> = {
  first_lap: 'Premier tour',
  in_lap: 'Entrée aux stands',
  out_lap: 'Sortie des stands',
  safety_car: 'Voiture de sécurité',
  virtual_safety_car: 'Voiture de sécurité virtuelle',
  red_flag: 'Drapeau rouge',
  neutralised: 'Course neutralisée',
  slow_outlier: 'Tour très lent',
  incomplete: 'Temps incomplet',
  not_race: 'Hors course',
}
/** Raison pour laquelle un tour ne compte pas dans le rythme. */
export const exclusionLabel = (code: string) => EXCLUSION[code] ?? code
