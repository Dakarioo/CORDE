import { createRoot, extend, useFrame, useThree, type ReconcilerRoot } from '@react-three/fiber'
import gsap from 'gsap'
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type RefObject } from 'react'
import {
  ACESFilmicToneMapping, Box3, CanvasTexture, DirectionalLight, Group, Mesh, MeshBasicMaterial, PerspectiveCamera,
  PlaneGeometry, Vector3,
} from 'three' // prettier-ignore
import { cameraPose, FOV, framing, LIFT, noteAnchor, noteOpacity, NOTES, pieceOffset, roll, spread, veil, wheelAside, WHEEL_RADIUS, phase, type Region } from './choreography' // prettier-ignore
import { createLivery, type PieceMaterial } from './livery'
import { loadCar } from './model'
import type { Progress } from './progress'
import { startRatio, watchResolution } from './resolution'
import { photographStudio } from './studio'

const MIST = '#eceff4'
// Seules ces classes servent en JSX. Le composant `Canvas` de Fiber embarquerait tout Three.js.
extend({ DirectionalLight, Group, Mesh, MeshBasicMaterial, PlaneGeometry })

interface Piece {
  readonly name: string
  readonly pivot: Group
  readonly home: Vector3
  readonly material: PieceMaterial
  readonly isWheel: boolean
}

/** Une ombre douce sous chaque appui. Dessinée une fois, déplacée ensuite : pas de carte d'ombre à recalculer. */
function useShadowTexture() {
  const texture = useMemo(() => {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 128
    const context = canvas.getContext('2d')!
    const gradient = context.createRadialGradient(64, 64, 0, 64, 64, 64)
    gradient.addColorStop(0, '#000e')
    gradient.addColorStop(0.4, '#0008')
    gradient.addColorStop(1, '#0000')
    context.fillStyle = gradient
    context.fillRect(0, 0, 128, 128)
    return new CanvasTexture(canvas)
  }, [])
  useEffect(() => () => texture.dispose(), [texture])
  return texture
}

interface CarProps {
  source: Group
  progress: Progress
  region: RefObject<Region>
  ratio: RefObject<number>
  notes: RefObject<HTMLElement | null>
  still: boolean
  onReady: () => void
}

function Car({ source, progress, region, ratio, notes, still, onReady }: CarProps) {
  const { invalidate, camera, scene, gl, setDpr } = useThree()
  const lower = useRef(watchResolution(ratio.current))
  const shadow = useShadowTexture()
  const body = useRef<Group>(null)
  const ground = useRef<Group>(null)
  const key = useRef<DirectionalLight>(null)
  const edge = useRef<DirectionalLight>(null)
  const light = useRef({ reveal: still ? 1 : 0 })
  const pointer = useRef({ x: 0, y: 0, tx: 0, ty: 0 })
  const shown = useRef(false)

  const { pieces, livery } = useMemo(() => {
    const livery = createLivery(MIST)
    const copy = source.clone(true)
    copy.updateMatrixWorld(true)
    const pieces = [...copy.children].map((node): Piece => {
      const material = livery.material()
      node.traverse((child) => {
        if (child instanceof Mesh) child.material = material
      })
      // La pièce tourne et se déplace autour de son centre : la compression du modèle a déplacé son origine.
      const home = new Box3().setFromObject(node).getCenter(new Vector3())
      const pivot = new Group()
      pivot.position.copy(home)
      pivot.add(node)
      node.position.sub(home)
      return { name: node.name, pivot, home, material, isWheel: /^A[VR][GD]$/.test(node.name) }
    })
    return { pieces, livery }
  }, [source])
  useEffect(() => () => livery.dispose(), [livery])
  useEffect(() => progress.subscribe(() => invalidate()), [progress, invalidate])

  // La lumière monte une seule fois, à l'arrivée de la voiture.
  useEffect(() => {
    if (still) {
      light.current.reveal = 1
      invalidate()
      return
    }
    const tween = gsap.to(light.current, { reveal: 1, duration: 1.9, ease: 'power2.out', onUpdate: () => invalidate() })
    return () => void tween.kill()
  }, [still, invalidate])

  // Léger pivot au passage de la souris. Sans mouvement du pointeur, plus aucune image n'est calculée.
  useEffect(() => {
    if (still || !matchMedia('(hover: hover) and (pointer: fine)').matches) return
    const move = (event: PointerEvent) => {
      pointer.current.tx = event.clientX / innerWidth - 0.5
      pointer.current.ty = event.clientY / innerHeight - 0.5
      if (gl.domElement.getBoundingClientRect().bottom > 0) invalidate()
    }
    addEventListener('pointermove', move, { passive: true })
    return () => removeEventListener('pointermove', move)
  }, [still, gl, invalidate])

  const point = useMemo(() => new Vector3(), [])
  useFrame(({ size }, delta) => {
    const next = lower.current(delta)
    if (next) setDpr((ratio.current = next))

    const p = progress.get()
    const opened = spread(p)
    const advance = roll(p)

    const drift = pointer.current
    const follow = 1 - Math.exp(-Math.min(delta, 0.05) * 5)
    drift.x += (drift.tx - drift.x) * follow
    drift.y += (drift.ty - drift.y) * follow
    if (Math.abs(drift.tx - drift.x) + Math.abs(drift.ty - drift.y) > 0.002) invalidate()

    for (const { name, pivot, home, material, isWheel } of pieces) {
      const [x, y, z] = pieceOffset(name, opened)
      const aside = wheelAside(name, p)
      pivot.position.set(home.x + x + aside, home.y + y, home.z + z)
      if (isWheel) pivot.rotation.z = -(advance + aside) / WHEEL_RADIUS
      material.userData.veil.value = veil(name, p)
    }
    body.current!.position.set(advance, LIFT * opened, 0)

    ground.current!.position.x = advance
    ground.current!.children.forEach((mesh, index) => {
      const strength = [0.62, 0.85, 0.9, 0.9, 0.9, 0.9][index]
      const material = (mesh as Mesh).material as MeshBasicMaterial
      material.opacity = strength * (index < 2 ? 1 - 0.55 * opened : 1 - 0.8 * opened)
      if (index >= 2) mesh.position.z = Math.sign(mesh.position.z) * (0.86 + 1.22 * opened)
    })

    const pose = cameraPose(framing(p), region.current, size.width, size.height)
    const view = camera as PerspectiveCamera
    const [tx, ty, tz] = pose.target
    // Rotation du pointeur appliquée autour de la cible, bornée à deux degrés et demi.
    const turn = drift.x * 0.085
    const dx = pose.position[0] - tx
    const dz = pose.position[2] - tz
    view.position.set(
      tx + advance * 0.35 + dx * Math.cos(turn) + dz * Math.sin(turn),
      pose.position[1] - drift.y * 0.35,
      tz - dx * Math.sin(turn) + dz * Math.cos(turn),
    )
    view.setViewOffset(size.width, size.height, pose.shift[0], pose.shift[1], size.width, size.height)
    view.lookAt(tx + advance * 0.35, ty, tz)
    view.updateMatrixWorld()

    const { reveal } = light.current
    // Le contre-jour glisse le long de la carrosserie au début du récit, puis se fixe.
    const sweep = phase(p, 0, 0.14)
    key.current!.intensity = 2.1 * reveal
    edge.current!.intensity = 3 * (0.25 + 0.75 * reveal)
    edge.current!.position.set(-5 + 6 * reveal + 1.5 * sweep, 3, -5)
    scene.environmentIntensity = 0.1 + 0.78 * reveal

    for (const note of NOTES) {
      const element = notes.current?.querySelector<HTMLElement>(`[data-note="${note.id}"]`)
      if (!element) continue
      const opacity = noteOpacity(note, p)
      element.style.opacity = String(opacity)
      element.style.visibility = opacity > 0.01 ? 'visible' : 'hidden'
      if (opacity <= 0.01) continue
      point.set(...noteAnchor(note, p)).project(view)
      const x = ((1 + point.x) / 2) * size.width
      element.style.transform = `translate(${x}px, ${((1 - point.y) / 2) * size.height}px)`
      // Sur petit écran, l'étiquette glisse vers l'intérieur au lieu de sortir du cadre.
      const label = element.lastElementChild as HTMLElement
      const at = x + parseFloat(element.style.getPropertyValue('--dx'))
      const [left, right] =
        element.dataset.side === 'left' ? [at - label.offsetWidth, at] : [at, at + label.offsetWidth]
      const nudge = Math.max(0, 8 - left) - Math.max(0, right - size.width + 8)
      element.style.setProperty('--nudge', `${nudge}px`)
    }
    if (!shown.current) {
      shown.current = true
      onReady()
    }
  })

  const wheels: [number, number][] = [[-1.6, 0.86], [-1.6, -0.86], [1.6, 0.86], [1.6, -0.86]] // prettier-ignore
  return (
    <>
      <directionalLight ref={key} color="#fffaf4" position={[-4, 7, 3.1]} intensity={0} />
      <directionalLight ref={edge} color="#c6defd" position={[1, 3, -5]} intensity={0} />
      <group ref={body}>
        {pieces.map(({ name, pivot }) => (
          <primitive key={name} object={pivot} />
        ))}
      </group>
      <group ref={ground}>
        {[[5.55, 2.7], [5, 1.5]].map(([width, depth], index) => (
          <mesh key={index} rotation-x={-Math.PI / 2} position={[0, 0.001 * (index + 1), 0]}>
            <planeGeometry args={[width, depth]} />
            <meshBasicMaterial map={shadow} color="#101214" transparent depthWrite={false} toneMapped={false} />
          </mesh>
        ))}
        {wheels.map(([x, z]) => (
          <mesh key={`${x}${z}`} rotation-x={-Math.PI / 2} position={[x, 0.004, z]}>
            <planeGeometry args={[1.05, 0.8]} />
            <meshBasicMaterial map={shadow} color="#101214" transparent depthWrite={false} toneMapped={false} />
          </mesh>
        ))}
      </group>
    </>
  ) // prettier-ignore
}

/** La lumière du studio, réfléchie par la carrosserie. */
function Studio() {
  const { gl, scene } = useThree()
  useLayoutEffect(() => {
    const target = photographStudio(gl)
    scene.environment = target.texture
    return () => {
      scene.environment = null
      target.dispose()
    }
  }, [gl, scene])
  return null
}

export interface StageProps extends Omit<CarProps, 'source' | 'region' | 'ratio'> {
  zone: RefObject<HTMLElement | null>
  onLost: () => void
}

export default function Stage({ zone, onLost, ...car }: StageProps) {
  const host = useRef<HTMLDivElement>(null)
  const region = useRef<Region>({ x: 0, y: 0, width: 1, height: 1 })
  const root = useRef<ReconcilerRoot<HTMLCanvasElement>>(null)
  const ratio = useRef(startRatio(devicePixelRatio, innerWidth)) // gardée d'un redimensionnement à l'autre
  const lost = useRef(onLost)
  const [source, setSource] = useState<Group>()
  useLayoutEffect(() => {
    lost.current = onLost
  })

  useEffect(() => {
    let isGone = false
    const quit = () => !isGone && lost.current()
    // Un canevas neuf à chaque montage : Fiber détruit le contexte graphique du précédent en partant.
    const canvas = document.createElement('canvas')
    host.current!.append(canvas)
    canvas.addEventListener('webglcontextlost', (event) => {
      event.preventDefault()
      quit()
    })
    const scene = createRoot(canvas)
    root.current = scene
    const fit = () => {
      const { offsetLeft: x, offsetTop: y, offsetWidth, offsetHeight } = zone.current!
      region.current = { x, y, width: offsetWidth || 1, height: offsetHeight || 1 }
      const { width, height } = host.current!.getBoundingClientRect()
      scene
        .configure({
          frameloop: 'demand',
          dpr: ratio.current,
          size: { width, height, top: 0, left: 0 },
          camera: { fov: FOV, near: 0.2, far: 90 },
          gl: { antialias: true, alpha: true, powerPreference: 'high-performance', toneMapping: ACESFilmicToneMapping },
          onCreated: ({ gl }) => void (gl.toneMappingExposure = 0.9),
        })
        .catch(quit)
    }
    fit()
    const observer = new ResizeObserver(fit)
    observer.observe(host.current!)
    loadCar().then((loaded) => !isGone && setSource(loaded), quit)
    return () => {
      isGone = true
      observer.disconnect()
      scene.unmount()
      canvas.remove()
    }
  }, [zone])

  useEffect(() => {
    if (source)
      root.current!.render(
        <>
          <Studio />
          <Car source={source} region={region} ratio={ratio} {...car} />
        </>,
      )
  })
  return <div ref={host} className="scene-host" aria-hidden="true" />
}
