import { Heart, Star } from 'lucide-react'
import type { Direction, Props } from './data'
export function Favorite({
  d,
  lab,
  part = 'Direction',
}: Props & { part?: string }) {
  const k = d.id + part,
    active = lab.marks.hearts.includes(k)
  const label =
    (active ? 'Retirer des favoris · ' : 'Ajouter aux favoris · ') +
    part +
    ' · ' +
    d.name
  return (
    <button
      className="heart"
      aria-label={label}
      title={label}
      aria-pressed={active}
      onClick={() => lab.toggle(k)}
    >
      <Heart size={17} fill={active ? 'currentColor' : 'none'} />
    </button>
  )
}
export function Rating({ d, lab }: Props) {
  const value = lab.marks.ratings[d.id] || 0
  return (
    <div className="stars" role="group" aria-label={'Évaluer ' + d.name}>
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          title={n === value ? 'Effacer la note' : n + ' sur 5'}
          aria-label={d.name + ' • ' + n + ' sur 5'}
          aria-pressed={value === n}
          onClick={() => lab.rate(d.id, value === n ? 0 : n)}
        >
          <Star size={18} fill={n <= value ? 'currentColor' : 'none'} />
        </button>
      ))}
    </div>
  )
}
export function Decor({ d }: { d: Direction }) {
  return (
    <div className="decor" aria-hidden="true">
      {d.id === 'B' && (
        <svg viewBox="0 0 420 200" preserveAspectRatio="none">
          <path d="M0 79L32 71 38 38 55 38 59 94 79 74 83 63 92 62 105 53 131 53 136 89 148 88 159 73 191 68 198 47 221 47 230 82 264 64 270 42 310 42 316 73 327 72 332 56 353 56 361 77 395 64 420 64" />
          <path
            opacity=".36"
            d="M0 100L51 54 60 80 110 68 130 45 150 100 210 42 225 87 285 77 303 50 318 99 383 84 393 53 420 50"
          />
        </svg>
      )}
      {d.id === 'F' && (
        <svg viewBox="0 0 420 200" preserveAspectRatio="none">
          <circle cx="210" cy="102" r="90" />
          <circle cx="210" cy="102" r="82" />
          <path d="M0 102h420M210 0v200M38 40h70l64 63M375 163h-51l-50-47M28 34v132m-4-130h8m-8 126h8M120 185h180m-178-5v10m176-10v10" />
          <path
            stroke="#ff9541"
            strokeWidth="2"
            d="M50 51h40l40 40m188 58h54"
          />
        </svg>
      )}
    </div>
  )
}
