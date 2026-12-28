import { createBrowserRouter, useLocation, type RouteObject } from 'react-router'
import { DataBoundary } from '../components/DataBoundary'
import { code } from '../utils/lostCode'
import { ErrorPage, NotFound } from './ErrorPage'
import { Layout } from './Layout'

/** Une page est chargée à la demande, et ses données absentes n'arrêtent ni la navigation ni le reste du site. */
const page = (path: string, read: () => Promise<{ default: () => React.ReactNode }>): RouteObject => ({
  path,
  lazy: async () => {
    const { default: Content } = await code(read)
    return {
      Component: function Page() {
        const { pathname, search } = useLocation()
        return (
          <div className="page">
            <DataBoundary page resetKey={pathname + search}>
              <Content />
            </DataBoundary>
          </div>
        )
      },
    }
  },
})

export const routes: RouteObject[] = [
  {
    path: '/',
    Component: Layout,
    ErrorBoundary: ErrorPage,
    HydrateFallback: () => null,
    children: [
      {
        ErrorBoundary: ErrorPage,
        children: [
          { index: true, lazy: async () => ({ Component: (await code(() => import('../pages/Home'))).default }) },
          page('paddock', () => import('../pages/Paddock')),
          page('grands-prix', () => import('../pages/Events')),
          page('grands-prix/:season/:event', () => import('../pages/Event')),
          page('pilotes', () => import('../pages/Drivers')),
          page('pilotes/duel', () => import('../pages/Duel')),
          page('pilotes/:driver', () => import('../pages/Driver')),
          page('ecuries', () => import('../pages/Teams')),
          page('ecuries/:team', () => import('../pages/Team')),
          page('telemetrie', () => import('../pages/Telemetry')),
          page('strategies', () => import('../pages/Strategies')),
          page('histoire', () => import('../pages/History')),
          page('methode', () => import('../pages/Method')),
          page('mentions', () => import('../pages/Legal')),
          { path: '*', Component: NotFound },
        ],
      },
    ],
  },
]

export const createRouter = () =>
  createBrowserRouter(routes, { basename: import.meta.env.BASE_URL.replace(/\/$/, '') || '/' })
