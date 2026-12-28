import type { LandingProps } from '../../identity-lab/src/data'

export default function Landing({ signature, cta }: LandingProps) {
  return (
    <>
      <div className="heritage">
        <span>GRAND PRIX &nbsp; ✦ &nbsp; ÉDITION N° 01</span>
        <h1>Les mémoires du circuit</h1>
        <p>{signature}</p>
      </div>
      <div className="year">N° 01</div>
      <div className="book">{cta}</div>
    </>
  )
}
