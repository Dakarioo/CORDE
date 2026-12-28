/**
 * Types TypeScript tirés des JSON Schema du moteur : le site ne peut pas s'écarter du contrat sans que ce script,
 * lancé avec `--check` par les tests, ne le signale.
 */
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { compile } from 'json-schema-to-typescript'

const folder = new URL('../../data-engine/contracts/v1/', import.meta.url)
const target = fileURLToPath(new URL('../src/types/contracts.ts', import.meta.url))
const names = (await readdir(folder)).filter((name) => name.endsWith('.schema.json')).sort()
const pascal = (text) => text.replace(/(^|_)(\w)/g, (_, __, letter) => letter.toUpperCase())

const schema = {
  title: 'Contracts',
  type: 'object',
  additionalProperties: false,
  required: [],
  properties: {},
  $defs: {},
}
for (const name of names) {
  const kind = name.replace('.schema.json', '')
  const { $schema: _, $defs = {}, ...body } = JSON.parse(await readFile(new URL(name, folder), 'utf8'))
  for (const [key, definition] of Object.entries($defs)) {
    const known = schema.$defs[key]
    if (known && JSON.stringify(known) !== JSON.stringify(definition)) throw new Error(`Deux définitions de ${key}`)
    schema.$defs[key] = definition
  }
  const title = `${pascal(kind)}Kind`
  schema.$defs[title] = { ...body, title }
  schema.properties[kind] = { $ref: `#/$defs/${title}` }
  schema.required.push(kind)
}
// Les titres automatiques de Pydantic créeraient un alias par champ.
const strip = (node, isProperty = false) => {
  if (Array.isArray(node)) return node.forEach((item) => strip(item, true))
  if (!node || typeof node !== 'object') return
  if (isProperty) delete node.title
  for (const [key, value] of Object.entries(node)) {
    if (key === 'properties' || key === '$defs')
      for (const item of Object.values(value)) strip(item, key === 'properties')
    else if (typeof value === 'object') strip(value, true)
  }
}
strip(schema)
const text = await compile(schema, 'Contracts', {
  bannerComment: '/* Généré par scripts/make-types.mjs depuis data-engine/contracts/v1. Ne pas modifier. */',
  style: { semi: false, singleQuote: true, printWidth: 120 },
  unreachableDefinitions: false,
})
if (process.argv.includes('--check')) {
  if ((await readFile(target, 'utf8').catch(() => '')) !== text) {
    console.error('src/types/contracts.ts ne correspond plus aux contrats : npm run contracts')
    process.exit(1)
  }
  console.log('Types à jour')
} else {
  await writeFile(target, text)
  console.log(`${names.length} contrats`)
}
