import type { LandingProps } from '../../identity-lab/src/data'
import Chart from '../../identity-lab/src/Chart'
export default function Landing({ signature, cta, d }: LandingProps) {
  return (
    <>
      <div className="timing">
        <span>RUN 01 &nbsp; / &nbsp; DÉMO</span>
        <h1>
          Analyse <br />
          du tour<span>.</span>
        </h1>
        <p>{signature}</p>
        <strong>
          01:26<span>.408</span>
        </strong>
        <small>CHRONO &nbsp; / &nbsp; TOUR 07</small>
        {cta}
      </div>
      <div className="channel">
        <small>ACCÉLÉRATEUR &nbsp; • &nbsp; %</small>
        <Chart d={d} />
      </div>
    </>
  )
}
