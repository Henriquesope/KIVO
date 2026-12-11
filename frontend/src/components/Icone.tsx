// Ícones desenhados no mesmo traço (24px, linha 1.75), sem biblioteca.
const CAMINHOS = {
  inicio: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
  barras: 'M5 20V12M10 20V5M15 20v-9M20 20v-5',
  lista: 'M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01',
  repetir: 'M17 2l3 3-3 3M4 11V9a4 4 0 0 1 4-4h12M7 22l-3-3 3-3M20 13v2a4 4 0 0 1-4 4H4',
  enviar: 'M12 16V4M7 9l5-5 5 5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3',
  busca: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4',
  sino: 'M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15zM10 21h4',
  tendencia: 'M3 17l6-6 4 4 8-8M15 7h6v6',
  etiqueta: 'M3 12V4h8l10 10-8 8zM7.5 8.5h.01',
  recibo: 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6',
  calendario: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
  seta: 'M5 12h14M13 6l6 6-6 6',
  subir: 'M12 19V5M6 11l6-6 6 6',
  descer: 'M12 5v14M6 13l6 6 6-6',
  ok: 'M5 12.5l4.5 4.5L19 7.5',
  erro: 'M6 6l12 12M18 6L6 18',
  alerta: 'M12 9v4M12 17h.01M10.3 3.9L2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z',
  lapis: 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4',
  // categorias
  cafe: 'M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM17 10h1.5a2.5 2.5 0 0 1 0 5H17M8 2v3M12 2v3',
  carrinho: 'M3 4h2l2.5 11h11L21 7H6.5M9 20h.01M18 20h.01',
  carro: 'M5 16V11l2-5h10l2 5v5zM3 11h18M7 16v3M17 16v3M7.5 13h.01M16.5 13h.01',
  casa: 'M3 10.5 12 3l9 7.5V21H3zM9 21v-6h6v6',
  raio: 'M13 2 4 14h7l-1 8 9-12h-7z',
  play: 'M4 4h16v16H4zM10 9l5 3-5 3z',
  coracao: 'M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z',
  livro: 'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19V5',
  ingresso: 'M3 8V6h18v2a2 2 0 0 0 0 4v2H3v-2a2 2 0 0 0 0-4zM3 18h18M14 6v8',
  sacola: 'M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2',
  trocar: 'M7 7h13l-4-4M17 17H4l4 4',
  pontos: 'M5 12h.01M12 12h.01M19 12h.01',
} as const

export type NomeIcone = keyof typeof CAMINHOS

export function Icone({ nome, className = 'h-5 w-5' }: { nome: NomeIcone; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden
    >
      <path d={CAMINHOS[nome]} />
    </svg>
  )
}
