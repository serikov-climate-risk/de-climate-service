import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

const api = 'http://127.0.0.1:8000'
export default defineConfig({
  plugins: [vue()],
  server: { proxy: { '/indicators': api, '/timeseries': api, '/regions': api, '/maps': api } },
  build: { chunkSizeWarningLimit: 1500 },
  test: { environment: 'happy-dom' },
})
