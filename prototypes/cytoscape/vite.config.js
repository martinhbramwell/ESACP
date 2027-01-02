import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    host: 'localhost',  // this computer only: the page shows the rented servers and has no sign-in (#65, #783)
    port: 5173,
    proxy: {
      // Proxy /api to the local FastAPI backend (tools/api.py on port 8088)
      '/api': 'http://localhost:8088',
    },
  },
})
