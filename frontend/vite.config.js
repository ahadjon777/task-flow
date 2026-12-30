import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({\n  base: './',
  plugins: [vue()],
  server: { port: 5173, strictPort: true },
})