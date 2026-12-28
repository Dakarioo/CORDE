import { DataBoundary } from '../components/DataBoundary'
import { Experience } from '../experiences/motorsport-3d/Experience'
import { Overview } from './parts/Overview'

export default function Home() {
  return (
    <>
      <h1 className="sr-only">CORDE, le sport automobile à la donnée près</h1>
      <Experience />
      <div className="after-story" id="apercu">
        <div className="page">
          <DataBoundary>
            <Overview isHome />
          </DataBoundary>
        </div>
      </div>
    </>
  )
}
