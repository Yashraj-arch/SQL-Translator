import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/auth": "http://127.0.0.1:8000",
      "/admin": "http://127.0.0.1:8000",
      "/translate": "http://127.0.0.1:8000",
      "/coach": "http://127.0.0.1:8000",
      "/assistant": "http://127.0.0.1:8000",
      "/explain": "http://127.0.0.1:8000",
      "/diagnose": "http://127.0.0.1:8000",
      "/optimize": "http://127.0.0.1:8000",
      "/levelup": "http://127.0.0.1:8000",
    },
  },
});
