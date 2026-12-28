/**
 * Prépare le GLB de Blender pour le navigateur.
 *
 * Chaque pièce arrive avec jusqu'à huit matières, donc autant d'appels de dessin. Elles deviennent une seule matière :
 * une coordonnée de texture désigne la case de la palette, que `livery.ts` remplit à l'exécution depuis les tokens.
 *
 *   node scripts/optimize-model.mjs
 */
import { readFile, stat, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, join, meshopt, prune, weld } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'

const at = (path) => fileURLToPath(new URL(path, import.meta.url))
const source = at('../blender/C01-web.raw.glb')
const target = at('../public/assets/models/c01.glb')
const palette = JSON.parse(await readFile(at('../src/experiences/motorsport-3d/palette.json'), 'utf8'))

await MeshoptEncoder.ready
await MeshoptDecoder.ready
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const document = await io.read(source)
const root = document.getRoot()
const buffer = root.listBuffers()[0]
const paint = document.createMaterial('Palette').setRoughnessFactor(1).setMetallicFactor(1)

for (const mesh of root.listMeshes()) {
  for (const primitive of mesh.listPrimitives()) {
    const name = primitive.getMaterial()?.getName()
    const slot = palette.indexOf(name)
    if (slot < 0) throw new Error(`Matière inconnue de palette.json : ${name}`)
    const count = primitive.getAttribute('POSITION').getCount()
    const uv = new Float32Array(count * 2).fill(0.5)
    for (let i = 0; i < count; i++) uv[2 * i] = (slot + 0.5) / palette.length
    primitive.setAttribute('TEXCOORD_0', document.createAccessor().setType('VEC2').setArray(uv).setBuffer(buffer))
    primitive.setMaterial(paint)
  }
}
await document.transform(
  join({ keepNamed: false }),
  weld(),
  dedup(),
  prune({ keepAttributes: true }),
  meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12 }),
)
await io.write(target, document)

let triangles = 0
let primitives = 0
const pieces = root.listNodes().filter((node) => root.getDefaultScene()?.listChildren().includes(node))
for (const mesh of root.listMeshes())
  for (const primitive of mesh.listPrimitives()) {
    triangles += primitive.getIndices().getCount() / 3
    primitives++
  }
const report = {
  source_bytes: (await stat(source)).size,
  bytes: (await stat(target)).size,
  triangles,
  draw_calls: primitives,
  pieces: pieces.map((node) => node.getName()).sort(),
}
await writeFile(at('../reports/model.json'), JSON.stringify(report, null, 2) + '\n')
console.log(JSON.stringify(report))
