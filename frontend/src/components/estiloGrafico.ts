// Quem pede menos movimento no sistema vê os gráficos já desenhados.
export const animarGraficos = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
