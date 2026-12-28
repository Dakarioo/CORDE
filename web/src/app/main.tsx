import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router/dom'
import '../design-system/tokens.css'
import '../design-system/base.css'
import '../design-system/components.css'
import '../charts/charts.css'
import { start } from '../data/client'
import { createRouter } from './router'
import { avoidFragileTransitions } from './transitions'

avoidFragileTransitions()
start()
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <RouterProvider router={createRouter()} />
  </StrictMode>,
)
