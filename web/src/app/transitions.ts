/**
 * Retire les fondus entre pages sur WebKit, le moteur de Safari et de tous les navigateurs d'iPhone. Sa version de test
 * 2413 plante pendant ce fondu dès qu'une page étroite contient des graphiques. La page change alors sans animation.
 */
export function avoidFragileTransitions({ userAgent } = navigator): void {
  const isWebKit = /AppleWebKit/.test(userAgent) && !/Chrome|Chromium|Edg/.test(userAgent)
  if (isWebKit) Object.defineProperty(document, 'startViewTransition', { value: undefined, configurable: true })
}
