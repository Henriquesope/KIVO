import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const API = 'http://127.0.0.1:8000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    strictPort: true, // a API só aceita alterações vindas da porta 5173
    // App e API no mesmo endereço: o cookie da sessão não precisa atravessar sites.
    proxy: {
      '/api': {
        target: API,
        rewrite: (caminho) => caminho.replace(/^\/api/, ''),
        configure: (proxy) =>
          proxy.on('error', (_erro, _pedido, resposta) => {
            if (!('writeHead' in resposta)) return
            if (!resposta.headersSent) resposta.writeHead(502, { 'Content-Type': 'application/json' })
            resposta.end(JSON.stringify({ detail: `Não consegui falar com a API em ${API}. O back-end está rodando?` }))
          }),
      },
    },
  },
})
