import type { MesEvolucao } from './types'

// Primeiras 5 cores da paleta categórica validada (ordem segura para daltonismo).
const SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac']
export const COR_DEMAIS = '#c2c2c2'
export const DEMAIS = 'Demais'

// A cor segue a categoria, não a posição no mês: as 5 maiores no período inteiro
// ganham cor fixa, e trocar de mês não repinta nada. O resto vira "Demais".
export function coresPorCategoria(evolucao: MesEvolucao[]): Map<string, string> {
  const totais = new Map<string, number>()
  for (const mes of evolucao) {
    for (const [categoria, valor] of Object.entries(mes.por_categoria)) {
      totais.set(categoria, (totais.get(categoria) ?? 0) + valor)
    }
  }
  const ordem = [...totais.entries()]
    .filter(([, valor]) => valor > 0)
    .sort((a, b) => b[1] - a[1])
    .slice(0, SERIES.length)
  return new Map(ordem.map(([categoria], i) => [categoria, SERIES[i]]))
}
