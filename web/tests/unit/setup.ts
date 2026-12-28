import { cleanup } from '@testing-library/react'
import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, beforeEach, vi } from 'vitest'
import { clearCache } from '../../src/data/client'

/** Les tests lisent les vrais fichiers de démonstration, par le même chemin que le navigateur. */
export const DEMO = join(import.meta.dirname, '../../public/data/demo/v1')
const PREFIX = '/CORDE/data/demo/v1/'

/** Réponses forcées, par chemin : pannes et fichiers abîmés. */
export const replies = new Map<string, () => Response | Promise<Response>>()
export const requested: string[] = []

export async function serve(input: RequestInfo | URL): Promise<Response> {
  const path = String(input).split('?')[0].replace(PREFIX, '')
  requested.push(path)
  const forced = replies.get(path)
  if (forced) return forced()
  try {
    return new Response(await readFile(join(DEMO, path)), { status: 200 })
  } catch {
    return new Response(null, { status: 404 })
  }
}

beforeEach(() => {
  clearCache()
  replies.clear()
  requested.length = 0
  vi.stubGlobal('fetch', vi.fn(serve))
})
afterEach(cleanup)

// Ce que jsdom n'offre pas.
vi.stubGlobal('scrollTo', vi.fn())
Element.prototype.scrollIntoView = vi.fn()
HTMLCanvasElement.prototype.getContext = vi.fn(() => null) as never
vi.stubGlobal('matchMedia', (query: string) => ({
  matches: false,
  media: query,
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
}))
