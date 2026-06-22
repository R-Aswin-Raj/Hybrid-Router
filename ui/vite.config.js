import { defineConfig } from 'vite';

// The UI is plain static HTML/CSS/JS. Vite adds a hot-reloading dev server
// (`npm run dev`), a production build (`npm run build` -> dist/), and a preview
// server for the built output (`npm run preview`).
//
// During dev the page runs on :5173 while the FastAPI/uvicorn backend runs on
// :8000. These proxy rules forward the API routes to the backend so the page
// can call /chat, /route, /health as if they were same-origin — no CORS issues
// and no hard-coded backend URL baked into the page.
const BACKEND = 'http://127.0.0.1:8000';

export default defineConfig({
  server: {
    port: 5173,
    open: false, // set to true to auto-open the browser on `npm run dev`
    proxy: {
      '/chat': BACKEND,
      '/route': BACKEND,
      '/health': BACKEND,
      '/api': BACKEND,
    },
  },
});
