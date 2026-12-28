import type { LandingProps } from '../../identity-lab/src/data'

export default function Landing({ signature, cta }: LandingProps) {
  return (
    <>
      <div className="pure">
        <h1>
          La précision
          <br />
          en mouvement.
        </h1>
        <p>{signature}</p>
      </div>
      <div className="more">{cta}</div>
    </>
  )
}
