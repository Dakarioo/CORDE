const MODEL = `${import.meta.env.BASE_URL}assets/models/c01.glb`
let reading: Promise<ArrayBuffer> | undefined

/**
 * Fichier de la C–01, demandé une seule fois par visite. Séparé de Three.js : son téléchargement commence avec celui du
 * code 3D au lieu de l'attendre. Un échec n'est pas gardé, pour que « Relancer la 3D » puisse réussir.
 */
export function modelFile(): Promise<ArrayBuffer> {
  reading ??= fetch(MODEL, { priority: 'low' })
    .then((response) => {
      if (!response.ok) throw new Error(`Modèle 3D illisible : statut ${response.status}`)
      return response.arrayBuffer()
    })
    .catch((error: unknown) => {
      reading = undefined
      throw error
    })
  return reading
}
