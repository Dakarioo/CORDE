import type { Page } from '@playwright/test'

/**
 * Erreurs de console, exceptions et requêtes en échec, hors statut 404 attendu de la page elle-même. Chrome l'écrit
 * « 404 (Not Found) » en HTTP/1.1 et « 404 () » en HTTP/2 ; une ressource absente reste signalée par sa réponse.
 */
export function watch(page: Page) {
  const problems: string[] = []
  page.on('pageerror', (error) => problems.push(`exception : ${error.message}`))
  page.on('console', (message) => {
    if (message.type() === 'error' && !/status of 404 \(/.test(message.text())) problems.push(message.text())
  })
  page.on('response', (response) => {
    if (response.status() >= 400 && response.request().resourceType() !== 'document')
      problems.push(`${response.status()} ${response.url()}`)
  })
  return problems
}
