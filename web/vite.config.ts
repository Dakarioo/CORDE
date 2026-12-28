import react from '@vitejs/plugin-react'
import { resolve } from 'node:path'
import { defineConfig } from 'vitest/config'
import { authorizedData, localData, onlyPublishable } from './vite-plugins/data.ts'
import { staticPages } from './vite-plugins/pages.ts'
import { authorizedSet, ENGINE, REAL, REHEARSAL, rightsEstablished, withheldKinds } from './vite-plugins/rights.ts'

const base = process.env.CORDE_BASE ?? '/CORDE/'
/** Mode de Vite vers mode de données. Vite réserve le nom « local » à ses fichiers .env. Tout autre nom : démonstration. */
const modes: Record<string, 'local' | 'published' | 'rehearsal'> = {
  'local-data': 'local',
  published: 'published',
  rehearsal: 'rehearsal',
}
const roots = {
  demo: 'data/demo/v1/', // championnat fictif, versionné dans public/
  local: 'data/local/', // exports réels, serveur de développement seulement
  published: REAL, // exports réels triés par `corde public`, selon les accords consignés
  rehearsal: REAL, // même chaîne avec des accords fictifs, hors de dist/, refusée par le contrôle de mise en ligne
}

/** Exports réels à placer dans le site, ou rien pour les autres modes. Refuse avant d'avoir construit quoi que ce soit. */
function exportsFor(data: string, engine: string): string | undefined {
  if (data !== 'published' && data !== 'rehearsal') return undefined
  if (!rightsEstablished(engine))
    throw new Error('Droits de redistribution non établis (data-engine/config/sources.toml) : build refusé')
  const folder = authorizedSet(engine)
  if (!folder) throw new Error('Aucun export autorisé : lancer `uv run corde public` dans data-engine')
  return folder
}

export default defineConfig(({ command, mode }) => {
  const data = modes[mode] ?? 'demo'
  if (command === 'build' && data === 'local')
    throw new Error('Le mode local ne se construit pas : les exports réels restent sur ce poste')
  const engine = data === 'rehearsal' ? REHEARSAL : ENGINE
  const exported = exportsFor(data, engine)
  return {
    base,
    cacheDir: `node_modules/.vite/${mode}`, // démonstration et données locales peuvent tourner ensemble
    define: {
      __DATA_MODE__: JSON.stringify(data),
      __DATA_ROOT__: JSON.stringify(base + roots[data]),
      __WITHHELD__: JSON.stringify(exported ? withheldKinds(exported, engine) : []),
    },
    plugins: [
      react(),
      ...(data === 'local' ? [localData(base)] : []),
      ...(exported ? [authorizedData(exported)] : []),
      onlyPublishable(data, engine),
      staticPages(data),
    ],
    server: {
      host: '127.0.0.1',
      port: 5180,
      watch: { ignored: ['**/.cache/**', '**/web/blender/**', '**/web/demo/**', '**/web/reports/**'] },
      fs: { allow: [resolve('.'), resolve('../identite'), resolve('../data-engine/contracts')] },
    },
    preview: { host: '127.0.0.1', port: 4180 },
    build: {
      target: 'es2023',
      manifest: true,
      chunkSizeWarningLimit: 1100, // three.js, chargé après le premier écran
      outDir: data === 'rehearsal' ? '.cache/rehearsal' : 'dist',
    },
    test: { environment: 'jsdom', include: ['tests/unit/**/*.test.{ts,tsx}'], setupFiles: ['tests/unit/setup.ts'] },
  }
})
