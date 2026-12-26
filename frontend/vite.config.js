import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The API URL is read from VITE_API_URL (default http://localhost:8000). No proxy needed: the backend enables CORS.
export default defineConfig({ plugins: [react()], server: { port: 5173, host: true } })
