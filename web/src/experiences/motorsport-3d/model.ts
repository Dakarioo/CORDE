import type { Group } from 'three'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { modelFile } from './modelFile'

let car: Promise<Group> | undefined

/** La C–01, décodée une seule fois par visite. */
export function loadCar(): Promise<Group> {
  car ??= modelFile()
    .then((file) => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(file, ''))
    .then(({ scene }) => scene)
    .catch((error: unknown) => {
      car = undefined
      throw error
    })
  return car
}
