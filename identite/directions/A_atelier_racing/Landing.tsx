import type { LandingProps } from '../../identity-lab/src/data'

export default function Landing({ signature, cta }: LandingProps) {
  return (
    <>
      <div className="journal">
        <span>Étude N° 01</span>
        <h1>
          La ligne
          <br />
          <em>de course.</em>
        </h1>
        <p>{signature}</p>
        {cta}
      </div>
      <div className="caption">FIG. 01 &nbsp; / &nbsp; MONOPLACE C–01</div>
    </>
  )
}
