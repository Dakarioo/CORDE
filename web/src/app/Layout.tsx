import { Menu, X } from 'lucide-react'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, ScrollRestoration, useLocation, useNavigation } from 'react-router'
import { DataBoundary } from '../components/DataBoundary'
import { Linked, Logo } from '../components/ui'
import { useRelease } from '../data/hooks'
import { MODE, MODE_LABEL, MODE_NOTE } from '../data/mode'
import { date } from '../utils/format'
import { STATIC_ROUTES, titleOf } from './routes'
import { SITE } from './site'

const PAGES = STATIC_ROUTES.filter((page) => page.nav)

function Header() {
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  const toggle = useRef<HTMLButtonElement>(null)
  useEffect(() => setOpen(false), [pathname])
  useEffect(() => {
    if (!open) return
    const close = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      setOpen(false)
      toggle.current?.focus()
    }
    addEventListener('keydown', close)
    return () => removeEventListener('keydown', close)
  }, [open])
  return (
    <header className="top">
      <Link to="/" aria-label="CORDE, accueil" viewTransition>
        <Logo />
      </Link>
      <button
        ref={toggle}
        className="menu-toggle"
        type="button"
        aria-expanded={open}
        aria-controls="menu"
        aria-label={open ? 'Fermer le menu' : 'Ouvrir le menu'}
        onClick={() => setOpen(!open)}
      >
        {open ? <X size={22} aria-hidden="true" /> : <Menu size={22} aria-hidden="true" />}
      </button>
      <nav id="menu" aria-label="Navigation principale" data-open={open}>
        <ul>
          {PAGES.map(({ path, nav }) => (
            <li key={path}>
              <NavLink to={`/${path}`} viewTransition>
                {nav}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      {MODE_LABEL[MODE] && (
        <Link className="mode" to="/methode#donnees" title={MODE_NOTE[MODE]} data-mode={MODE}>
          {MODE_LABEL[MODE]}
        </Link>
      )}
    </header>
  )
}

function Freshness() {
  const { manifest } = useRelease()
  return (
    <>
      <p>
        Publication du {date(manifest.published_at)}, moteur {manifest.engine_version}, contrats{' '}
        {manifest.schema_version}.
      </p>
      <p>
        <Linked text={manifest.attribution.join(' · ')} />. Licence{' '}
        <a href={manifest.licence_url} rel="noreferrer">
          {manifest.licence}
        </a>
        .
      </p>
      <p>{manifest.disclaimer}</p>
    </>
  )
}

export function Layout() {
  const { pathname, hash } = useLocation()
  const main = useRef<HTMLElement>(null)
  const first = useRef(true)
  const busy = useNavigation().state === 'loading'
  useLayoutEffect(() => {
    document.title = titleOf(pathname)
  }, [pathname])
  useEffect(() => {
    // Au changement de page, le clavier et le lecteur d'écran repartent du contenu.
    if (!first.current && !hash) main.current?.focus({ preventScroll: true })
    first.current = false
  }, [pathname, hash])
  return (
    <>
      <a className="skip" href="#contenu">
        Aller au contenu
      </a>
      <Header />
      <main id="contenu" ref={main} tabIndex={-1} aria-busy={busy}>
        <Outlet />
      </main>
      <footer className="foot">
        <div>
          <Logo />
          <p style={{ marginTop: 14 }}>Le sport automobile, à la donnée près.</p>
          <p>
            Conçu et développé par <span translate="no">{SITE.author}</span>.
          </p>
          {MODE_LABEL[MODE] && <p>{MODE_NOTE[MODE]}</p>}
        </div>
        <div>
          <nav aria-label="Pied de page">
            <ul>
              {STATIC_ROUTES.map(({ path, title }) => (
                <li key={path}>
                  <Link to={`/${path}`}>{title}</Link>
                </li>
              ))}
            </ul>
          </nav>
          <DataBoundary label="Lecture du manifeste">
            <Freshness />
          </DataBoundary>
        </div>
      </footer>
      <ScrollRestoration getKey={(location) => location.pathname} />
    </>
  )
}
