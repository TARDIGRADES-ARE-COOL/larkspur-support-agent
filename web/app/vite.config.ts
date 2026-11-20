/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the page talks to the gateway on :8080; in production the gateway serves this page.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/sessions": "http://localhost:8080", "/stats": "http://localhost:8080" } },
  test: { environment: "jsdom", globals: true },
});
