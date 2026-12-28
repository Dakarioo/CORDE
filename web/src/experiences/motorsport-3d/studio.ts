import {
  Color, CubeCamera, DoubleSide, HalfFloatType, Mesh, MeshBasicMaterial, PlaneGeometry, Scene, WebGLCubeRenderTarget,
  type WebGLRenderer,
} from 'three' // prettier-ignore

type Triple = [number, number, number]

/** Studio de la direction Ligne Pure : grand plafonnier blanc et réglettes qui dessinent les arêtes. */
const PANELS: readonly { power: number; at: Triple; size: [number, number]; color?: string; isCeiling?: boolean }[] = [
  { power: 4.2, at: [0, 6, 0], size: [9, 3.2], isCeiling: true },
  { power: 2.6, at: [-6, 2.4, 3], size: [1.2, 5] },
  { power: 2.2, at: [0, 1.6, 7], size: [12, 0.7] },
  { power: 3, at: [2, 2.6, -7], size: [12, 1.4], color: '#dce8fb' },
  { power: 1.4, at: [7, 2, 1], size: [1.6, 4] },
] // prettier-ignore

/** Photographie le studio une seule fois, en 256 px par face. La voiture s'y reflète ensuite sans aucun coût. */
export function photographStudio(renderer: WebGLRenderer): WebGLCubeRenderTarget {
  const studio = new Scene()
  studio.background = new Color('#737a84')
  const plane = new PlaneGeometry()
  for (const { power, at, size, color = '#ffffff', isCeiling } of PANELS) {
    const light = new MeshBasicMaterial({ color, side: DoubleSide, toneMapped: false })
    light.color.multiplyScalar(power)
    const panel = new Mesh(plane, light)
    panel.position.set(...at)
    panel.scale.set(...size, 1)
    if (isCeiling) panel.rotation.x = Math.PI / 2
    else panel.lookAt(0, 0.4, 0)
    studio.add(panel)
  }
  const floor = new Mesh(plane, new MeshBasicMaterial({ color: '#c9ced6' }))
  floor.position.y = -1.4
  floor.rotation.x = -Math.PI / 2
  floor.scale.set(40, 40, 1)
  studio.add(floor)

  const target = new WebGLCubeRenderTarget(256, { type: HalfFloatType })
  new CubeCamera(0.1, 1000, target).update(renderer, studio)
  studio.traverse((item) => item instanceof Mesh && (item.material as MeshBasicMaterial).dispose())
  plane.dispose()
  return target
}
