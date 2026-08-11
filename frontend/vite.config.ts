import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import fs from "node:fs";
import path from "node:path";

// code_data_app/clients/<slug>/assets/<arquivo> — fora da raiz do frontend
// (é dado do cliente, não código: mesma pasta que já guarda data/ e bi/).
const CLIENTS_DIR = path.resolve(__dirname, "../clients");

const MIME_POR_EXTENSAO: Record<string, string> = {
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".webp": "image/webp",
};

/**
 * Serve `/clients/<slug>/assets/<arquivo>` (logos de cliente) direto da
 * pasta `clients/` do repo, sem duplicar o arquivo dentro de `public/`.
 *
 * Só roda no dev server (`configureServer`). Para um build de produção
 * (`vite build`), os arquivos precisam ser copiados manualmente para
 * `frontend/public/clients/` antes do build — ver docs/arquitetura-multitenant.md.
 */
function servirAssetsDeCliente(): Plugin {
  return {
    name: "servir-assets-de-cliente",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!req.url?.startsWith("/clients/")) return next();

        const relativo = decodeURIComponent(req.url.replace(/^\/clients\//, "").split("?")[0]);
        const caminho = path.join(CLIENTS_DIR, relativo);

        // nunca resolver fora de CLIENTS_DIR (bloqueia "../" no caminho)
        if (!caminho.startsWith(CLIENTS_DIR + path.sep)) return next();
        if (!fs.existsSync(caminho) || !fs.statSync(caminho).isFile()) return next();

        const tipo = MIME_POR_EXTENSAO[path.extname(caminho).toLowerCase()];
        if (tipo) res.setHeader("Content-Type", tipo);
        fs.createReadStream(caminho).pipe(res);
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), servirAssetsDeCliente()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "src") },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://localhost:8000", changeOrigin: true },
    },
  },
});
