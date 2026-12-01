import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Em desenvolvimento, as chamadas /api e /health são encaminhadas para o backend.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
