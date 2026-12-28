import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import model from '../../assets/models/C01.glb?url'
import type { Direction } from './data'

const clamp = (v: number) => Math.max(0, Math.min(1, v))
function displacement(n: string): [number, number, number, number] {
  const s = n.endsWith('G') ? 1 : -1
  if (n.startsWith('Train')) return [0, 0.08, s * 0.43, 0.21]
  if (n.startsWith('Ponton')) return [0.03, 0.41, s * 0.57, 0.32]
  if (/^(AV|AR)[DG]$/.test(n))
    return [n.startsWith('AV') ? -0.09 : 0.09, 0, s * 0.97, 0]
  const offsets: Record<string, [number, number, number, number]> = {
    AileAV: [-0.96, 0.04, 0, 0.08],
    AileAR: [0.78, 0.74, 0, 0.1],
    Nez: [-0.42, 0.46, 0, 0.29],
    Cockpit: [-0.16, 1.04, 0, 0.42],
    Capot: [0.32, 1.55, 0, 0.33],
    Moteur: [0.18, 0.54, 0, 0.59],
  }
  return offsets[n] || [0, 0, 0, 0]
}
function free(scene: T.Object3D) {
  scene.traverse((o) => {
    if (o instanceof T.Mesh) {
      o.geometry.dispose()
      for (const m of [o.material].flat()) m.dispose()
    }
  })
}
export function mount(
  canvas: HTMLCanvasElement,
  d: Direction,
  ready: (s: 'live' | 'lost' | 'error' | 'restore') => void,
) {
  const renderer = new T.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    powerPreference: 'high-performance',
  })
  renderer.setPixelRatio(
    Math.min(
      Math.max(window.devicePixelRatio, 1.3),
      innerWidth < 700 ? 1.5 : 1.75,
    ),
  )
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = (
    { A: 1.14, B: 0.97, C: 1.08, D: 0.84, E: 1.04, F: 1.13 } as Record<
      string,
      number
    >
  )[d.id]
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(26, 1, 0.05, 60)
  const room = new RoomEnvironment(),
    pmrem = new T.PMREMGenerator(renderer)
  const map = pmrem.fromScene(room, 0.023)
  scene.environment = map.texture
  scene.environmentIntensity = d.id === 'D' ? 0.78 : 1.06
  scene.environmentRotation.y = d.camera[0] * 0.37
  room.dispose()
  pmrem.dispose()
  const [x, y, z] = d.camera
  const key = new T.DirectionalLight(0xfffaf4, 2.25),
    edge = new T.DirectionalLight(
      d.id === 'E'
        ? '#ff602e'
        : d.id === 'C'
          ? '#ffcc7b'
          : d.id === 'A'
            ? '#ffdeb9'
            : '#c6defd',
      3.3,
    )
  key.position.set(-4, 7, -y * 0.55)
  edge.position.set(1, 3, y * 0.85)
  scene.add(key, edge)
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const ctx = c.getContext('2d')!,
    gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  gradient.addColorStop(0, '#000e')
  gradient.addColorStop(0.4, '#0008')
  gradient.addColorStop(1, '#0000')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 128, 128)
  const tex = new T.CanvasTexture(c)
  const pins = Array.from(
    canvas.parentElement!.querySelectorAll<HTMLButtonElement>('[data-pivot]'),
  )
  const pure = pins.length > 0
  function shadow(w: number, h: number, opacity: number) {
    const plane = new T.Mesh(
      new T.PlaneGeometry(w, h),
      new T.MeshBasicMaterial({
        map: tex,
        color: 0x101010,
        transparent: true,
        opacity,
        depthWrite: false,
      }),
    )
    plane.rotation.x = -Math.PI / 2
    scene.add(plane)
    return plane
  }
  shadow(pure ? 5.55 : 6.7, 2.8, pure ? 0.64 : 0.85)
  shadow(5.2, 1.7, 0.9)
  let dead = false,
    visible = true,
    active = false,
    lost = false,
    frame = 0,
    progress = 0,
    angle = 0,
    highlight = ''
  const pieces: {
    o: T.Object3D
    at: T.Vector3
    delta: T.Vector3
    start: number
    contact?: T.Mesh
    samples: T.Vector3[]
  }[] = []
  let first = true
  function invalidate() {
    if (!dead && visible && active && !lost && !frame)
      frame = requestAnimationFrame(draw)
  }
  let view = 0,
    fromSide = 0,
    fromTop = 0,
    side = 0,
    topView = 0,
    since = -1000
  const loader = new GLTFLoader()
  loader.load(
    model,
    ({ scene: car }) => {
      if (dead || lost) {
        free(car)
        return
      }
      const paint: Record<string, string> = {
        Laque: d.livery[0],
        Filet: d.livery[1],
        Marque: d.livery[2],
        Jante: d.livery[3],
      }
      scene.add(car)
      car.updateMatrixWorld()
      for (const o of car.children) {
        const [a, b, c, start] = displacement(o.name)
        const samples: T.Vector3[] = []
        o.traverse((m) => {
          if (!(m instanceof T.Mesh)) return
          const mat: T.MeshStandardMaterial = m.material.clone()
          m.material.dispose()
          m.material = mat
          if (paint[mat.name]) mat.color.set(paint[mat.name])
          if (pure && mat.name === 'Filet') mat.color.set('#4266aa')
          if (pure && mat.name === 'Jante') mat.color.set('#525762')
          if (mat.name === 'Laque') {
            mat.roughness = d.rough
            mat.metalness = d.metal
          }
          const pos = m.geometry.attributes.position
          for (
            let j = 0;
            j < pos.count;
            j += Math.max(1, Math.floor(pos.count / 100))
          )
            samples.push(
              new T.Vector3()
                .fromBufferAttribute(pos, j)
                .applyMatrix4(m.matrixWorld),
            )
        })
        pieces.push({
          o,
          at: o.position.clone(),
          delta: new T.Vector3(a, b, c),
          start,
          samples,
          contact: /^(AV|AR)[DG]$/.test(o.name)
            ? shadow(1.09, 0.84, 0.93)
            : undefined,
        })
      }
      active = true
      highlight = ''
      invalidate()
    },
    undefined,
    () => {
      if (!dead) ready('error')
    },
  )
  const v = new T.Vector3(),
    offset = new T.Vector3(),
    forward = new T.Vector3()
  function draw() {
    frame = 0
    if (dead || !visible || lost) return
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    if (!w || !h) return
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    const p = progress
    const u = d.id === 'E' ? Math.pow(p, 0.73) : p
    const t =
      d.id === 'B'
        ? p
        : d.id === 'C'
          ? u * u * (2 - u)
          : d.id === 'F'
            ? p * (2 - p)
            : d.id === 'D'
              ? (1 - Math.cos(p * Math.PI)) / 2
              : u * u * (3 - 2 * u)
    const baseAzimuth =
      Math.atan2(x, -y) +
      t *
        (
          { A: 0.48, B: -0.48, C: -0.42, D: 0.84, E: 0.47, F: 0.26 } as Record<
            string,
            number
          >
        )[d.id]
    const elev = Math.atan2(z - 0.42, Math.hypot(x, y))
    const lift = elev + (d.id === 'F' ? 0.92 : 0.69) * t * (1 - elev)
    const phase = clamp((performance.now() - since) / 580)
    const blend = phase * phase * (3 - 2 * phase)
    side = fromSide + ((view === 1 ? 1 : 0) - fromSide) * blend
    topView = fromTop + ((view === 2 ? 1 : 0) - fromTop) * blend
    const phi =
      angle +
      (baseAzimuth + (pure ? 0.165 * (1 - t) : 0)) * (1 - side - topView)
    const el =
      lift * (1 - side - topView) + side * (0.064 + 0.16 * t) + 1.548 * topView
    if (phase < 1) invalidate()
    forward.set(
      Math.sin(phi) * Math.cos(el),
      Math.sin(el),
      Math.cos(phi) * Math.cos(el),
    )
    camera.position.copy(forward).multiplyScalar(14)
    camera.lookAt(0, 0, 0)
    camera.updateMatrixWorld()
    let left = Infinity,
      right = -Infinity,
      top = -Infinity,
      bottom = Infinity
    for (const { o, at, delta, start, contact, samples } of pieces) {
      const k = clamp((t - start) / (1 - start))
      offset.copy(delta).multiplyScalar(k * k * (3 - 2 * k))
      o.position.copy(at).add(offset)
      if (contact) contact.position.set(o.position.x, 0.002, o.position.z)
      for (const pt of samples) {
        v.copy(pt).add(offset).applyMatrix4(camera.matrixWorldInverse)
        const a = -v.x / v.z,
          b = -v.y / v.z
        left = Math.min(left, a)
        right = Math.max(right, a)
        top = Math.max(top, b)
        bottom = Math.min(bottom, b)
      }
    }
    // Ajustement dans le plan de projection, sans saut de focale ni pièce hors champ.
    const height = Math.max((right - left) / camera.aspect, top - bottom) * 1.09
    camera.fov = (2 * Math.atan(height / 2) * 180) / Math.PI
    camera.setViewOffset(
      w,
      h,
      ((left + right) * h) / (2 * height),
      (-(top + bottom) * h) / (2 * height),
      w,
      h,
    )
    renderer.render(scene, camera)
    for (const pin of pins) {
      const piece = pieces.find((part) => part.o.name === pin.dataset.pivot)
      if (!piece) continue
      v.copy(piece.o.position)
      if (piece.o.name === 'AVG') v.z += 0.155
      if (piece.o.name === 'Capot') v.y += 0.31
      v.project(camera)
      pin.style.left = (1 + v.x) * 50 + '%'
      pin.style.top = (1 - v.y) * 50 + '%'
    }
    if (!lost && first) {
      first = false
      ready('live')
    }
  }
  const ro = new ResizeObserver(invalidate)
  ro.observe(canvas)
  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting
    invalidate()
  })
  io.observe(canvas)
  function release() {
    free(scene)
    map.dispose()
    tex.dispose()
    renderer.dispose()
  }
  function onLost(e: Event) {
    e.preventDefault()
    lost = true
    release()
    ready('lost')
  }
  function restore() {
    ready('restore')
  }
  canvas.addEventListener('webglcontextlost', onLost)
  canvas.addEventListener('webglcontextrestored', restore)
  return {
    update(p: number, a: number, focus: string, nextView = 0) {
      if (nextView !== view) {
        fromSide = side
        fromTop = topView
        view = nextView
        since = matchMedia('(prefers-reduced-motion: reduce)').matches
          ? -1000
          : performance.now()
      }
      progress = p
      angle = a
      if (highlight !== focus) {
        highlight = focus
        for (const { o } of pieces)
          o.traverse((m) => {
            if (m instanceof T.Mesh)
              m.material.emissive.set(
                focus && new RegExp(focus).test(o.name)
                  ? pure
                    ? '#113c7e'
                    : '#bd4e04'
                  : 0,
              )
          })
      }
      invalidate()
    },
    dispose() {
      dead = true
      cancelAnimationFrame(frame)
      io.disconnect()
      ro.disconnect()
      canvas.removeEventListener('webglcontextlost', onLost)
      canvas.removeEventListener('webglcontextrestored', restore)
      if (!lost) {
        release()
        renderer.forceContextLoss()
      }
    },
  }
}

