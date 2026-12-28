import { act, render, screen, waitFor } from '@testing-library/react'
import { createMemoryRouter } from 'react-router'
import { RouterProvider } from 'react-router/dom'
import { expect } from 'vitest'
import { routes } from '../../src/app/router'

/** Ouvre une adresse du site, comme un visiteur, et attend la fin des chargements. */
export async function visit(address: string) {
  const router = createMemoryRouter(routes, { initialEntries: [address] })
  const view = await act(async () => render(<RouterProvider router={router} />))
  await settled()
  return { router, ...view, search: () => new URLSearchParams(router.state.location.search) }
}
export async function settled() {
  await waitFor(
    () => {
      expect(document.querySelector('main')).not.toBeNull()
      expect(document.querySelector('.loading')).toBeNull()
      expect(screen.getAllByRole('heading', { level: 1 }).length).toBe(1)
    },
    { timeout: 8000 },
  )
}
