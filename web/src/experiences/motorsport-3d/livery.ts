import { DataTexture, NearestFilter, RGBAFormat, SRGBColorSpace, Color, MeshPhysicalMaterial } from 'three'
import direction from '../../../../identite/directions/D_ligne_pure/direction.json'
import palette from './palette.json'

const [paint, , ink] = direction.livery

/**
 * Livrée Ligne Pure. Peinture et marquage viennent du fichier de direction. Le filet et la jante reprennent les deux
 * valeurs que l'étude 02 applique elle-même par-dessus (`identity-lab/src/studio.ts`).
 */
const FINISH: Record<string, { color: string; metal: number; rough: number; coat: number }> = {
  Laque: { color: paint, metal: 0.04, rough: 0.32, coat: 1 },
  Filet: { color: '#4266aa', metal: 0.25, rough: 0.3, coat: 1 },
  Marque: { color: ink, metal: 0.1, rough: 0.4, coat: 0.6 },
  Jante: { color: '#525762', metal: 0.85, rough: 0.32, coat: 0 },
  Slick: { color: '#1d1e20', metal: 0, rough: 0.72, coat: 0 },
  Carbone: { color: '#24272b', metal: 0.35, rough: 0.42, coat: 0.35 },
  Alu: { color: '#aeb3b9', metal: 0.92, rough: 0.27, coat: 0 },
  Ombre: { color: '#0b0c0e', metal: 0, rough: 0.6, coat: 0.2 },
}

function strip(value: (name: string) => [number, number, number], isColor = false) {
  const data = new Uint8Array(palette.flatMap((name) => [...value(name).map((v) => Math.round(v * 255)), 255]))
  const texture = new DataTexture(data, palette.length, 1, RGBAFormat)
  texture.magFilter = texture.minFilter = NearestFilter
  if (isColor) texture.colorSpace = SRGBColorSpace
  texture.needsUpdate = true
  return texture
}

export type PieceMaterial = MeshPhysicalMaterial & { userData: { veil: { value: number }; mist: { value: Color } } }

/** Une matière par pièce, mêmes textures : seul l'effacement diffère, donc un seul programme graphique. */
export function createLivery(mist: string) {
  const srgb = (hex: string) =>
    [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number]
  const color = strip((name) => srgb(FINISH[name].color), true)
  const surface = strip((name) => [0, FINISH[name].rough, FINISH[name].metal])
  const coat = strip((name) => [FINISH[name].coat, 0, 0])
  const made: PieceMaterial[] = []
  return {
    material(): PieceMaterial {
      const material = new MeshPhysicalMaterial({
        map: color, roughnessMap: surface, metalnessMap: surface, clearcoatMap: coat,
        roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: 0.09,
      }) as PieceMaterial // prettier-ignore
      material.userData = { veil: { value: 0 }, mist: { value: new Color(mist) } }
      material.onBeforeCompile = (shader) => {
        shader.uniforms.uVeil = material.userData.veil
        shader.uniforms.uMist = material.userData.mist
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <common>', '#include <common>\nuniform float uVeil;\nuniform vec3 uMist;')
          .replace(
            '#include <opaque_fragment>',
            // Les pièces hors sujet gardent leur relief mais se rapprochent du fond, comme dans une brume.
            'outgoingLight = mix(outgoingLight, uMist * (0.95 + 0.75 * min(dot(outgoingLight, vec3(0.333)), 1.2)), uVeil);\n#include <opaque_fragment>',
          )
      }
      material.customProgramCacheKey = () => 'corde-piece'
      made.push(material)
      return material
    },
    dispose() {
      for (const item of [color, surface, coat, ...made]) item.dispose()
    },
  }
}
