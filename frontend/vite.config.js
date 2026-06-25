import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: app served at "/" with the dev server proxying API / media / WebSocket
// to Django (single origin -> session & CSRF cookies just work, no CORS).
// Build: assets are referenced under "/static/" because Django (WhiteNoise)
// serves the built bundle from STATIC_URL in production.
export default defineConfig(({ command }) => ({
  base: command === "build" ? "/static/" : "/",
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/media": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
  build: {
    outDir: "dist",
  },
}));