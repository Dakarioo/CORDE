import type { LandingProps } from '../../identity-lab/src/data'

export default function Landing({ signature, cta }: LandingProps) {
  return (
    <>
      <div className="impact">
        <h1>
          PLEINE
          <br />
          VITESSE
        </h1>
        <p>{signature}</p>
        {cta}
      </div>
    </>
  )
}
