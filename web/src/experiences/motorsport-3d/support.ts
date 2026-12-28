/** Rendu 3D exécuté par le processeur : quelques images par seconde au mieux. */
const SOFTWARE = /swiftshader|llvmpipe|softpipe|software|basic render/i

/**
 * Vrai si le navigateur sait dessiner la scène de façon fluide. Les images fixes prennent le relais sans WebGL 2, en
 * économie de données, et quand le processeur devrait dessiner à la place d'une carte graphique.
 */
export function canRender3D(): boolean {
  const connection = (navigator as { connection?: { saveData?: boolean } }).connection
  if (connection?.saveData) return false
  try {
    const context = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true })
    if (!context) return false
    const details = context.getExtension('WEBGL_debug_renderer_info')
    const renderer = String(context.getParameter(details?.UNMASKED_RENDERER_WEBGL ?? context.RENDERER))
    context.getExtension('WEBGL_lose_context')?.loseContext()
    return !SOFTWARE.test(renderer)
  } catch {
    return false
  }
}
