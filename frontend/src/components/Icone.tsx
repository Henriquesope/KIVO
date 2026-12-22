// Ícones desenhados no mesmo traço (24px, linha 1.75), sem biblioteca.
const CAMINHOS = {
  barras: 'M5 20V12M10 20V5M15 20v-9M20 20v-5',
  repetir: 'M17 2l3 3-3 3M4 11V9a4 4 0 0 1 4-4h12M7 22l-3-3 3-3M20 13v2a4 4 0 0 1-4 4H4',
  enviar: 'M12 16V4M7 9l5-5 5 5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3',
  pessoa: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 20.5a7.5 7.5 0 0 1 15 0',
  busca: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4',
  tendencia: 'M3 17l6-6 4 4 8-8M15 7h6v6',
  calendario: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
  seta: 'M5 12h14M13 6l6 6-6 6',
  subir: 'M12 19V5M6 11l6-6 6 6',
  descer: 'M12 5v14M6 13l6 6 6-6',
  ok: 'M5 12.5l4.5 4.5L19 7.5',
  erro: 'M6 6l12 12M18 6L6 18',
  alerta: 'M12 9v4M12 17h.01M10.3 3.9L2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z',
  lapis: 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4',
  copias: 'M8 8h12v12H8zM16 8V4H4v12h4',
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
