import { defineConfig } from 'vite'
import { resolve } from 'node:path'
export default defineConfig({
  resolve: { dedupe: ['react', 'react-dom', 'lucide-react'] },
  server: {
    fs: {
      allow: [
        resolve('.'),
        resolve('../directions'),
        resolve('../assets'),
        resolve('../design-system'),
      ],
    },
  },
  build: { chunkSizeWarningLimit: 700 },
})
