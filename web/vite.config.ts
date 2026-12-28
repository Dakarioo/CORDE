import react from '@vitejs/plugin-react'
import { resolve } from 'node:path'
import { defineConfig } from 'vitest/config'
import { localData, onlyPublishable, rightsEstablished } from './vite-plugins/data.ts'
import { staticPages } from './vite-plugins/pages.ts'

const base = process.env.CORDE_BASE ?? '/CORDE/'
/** Mode de Vite vers mode de données. Vite réserve le nom « local » à ses fichiers .env. */
const modes: Record<string, 'local' | 'published'> = { 'local-data': 'local', published: 'published' }
const roots = {
  demo: 'data/demo/v1/', // championnat fictif, versionné dans public/
  local: 'data/local/', // exports réels, serveur de développement seulement
  published: 'data/v1/', // exports réels en ligne, après accord des fournisseurs
}

export default defineConfig(({ command, mode }) => {
  const data = modes[mode] ?? 'demo'
  if (command === 'build' && data === 'local')
    throw new Error('Le mode local ne se construit pas : les exports réels restent sur ce poste')
  if (command === 'build' && data === 'published' && !rightsEstablished())
    throw new Error('Droits de redistribution non établis (data-engine/config/sources.toml) : build refusé')
  return {
    base,
    cacheDir: `node_modules/.vite/${mode}`, // démonstration et données locales peuvent tourner ensemble
    define: { __DATA_MODE__: JSON.stringify(data), __DATA_ROOT__: JSON.stringify(base + roots[data]) },
    plugins: [react(), ...(data === 'local' ? [localData(base)] : []), onlyPublishable(data), staticPages(data)],
    server: {
      host: '127.0.0.1',
      port: 5180,
      watch: { ignored: ['**/.cache/**', '**/web/blender/**', '**/web/demo/**', '**/web/reports/**'] },
      fs: { allow: [resolve('.'), resolve('../identite'), resolve('../data-engine/contracts')] },
    },
    preview: { host: '127.0.0.1', port: 4180 },
    build: { target: 'es2023', manifest: true, chunkSizeWarningLimit: 1100 }, // three.js, chargé après le premier écran
    test: { environment: 'jsdom', include: ['tests/unit/**/*.test.{ts,tsx}'], setupFiles: ['tests/unit/setup.ts'] },
  }
})
