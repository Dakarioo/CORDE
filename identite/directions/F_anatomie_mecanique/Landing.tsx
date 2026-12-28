import type { LandingProps } from '../../identity-lab/src/data'
const Plus = ({ size }: { size: number }) => (
  <span style={{ fontSize: size }}>+</span>
)
const groups = [
  ['Ailerons', '^Aile'],
  ['Trains roulants', '^(AV|AR|Train)'],
  ['Carrosserie', 'Ponton|Capot|Nez'],
  ['Groupe moteur', 'Moteur'],
]
export default function Landing({
  signature,
  cta,
  focus,
  highlight,
}: LandingProps) {
  return (
    <>
      <div className="anatomy">
        <small>C–01 / VUE ÉCLATÉE</small>
        <h1>
          Anatomie <br />
          mécanique
        </h1>
        <p>{signature}</p>
        <div className="parts">
          {groups.map(([label, pattern], i) => (
            <button
              key={pattern}
              aria-pressed={focus === pattern}
              onClick={() => highlight(focus === pattern ? '' : pattern)}
            >
              0{i + 1} &nbsp; {label}
              <Plus size={14} />
            </button>
          ))}
        </div>
        {cta}
      </div>
    </>
  )
}
