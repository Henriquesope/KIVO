import { cor, type Token } from './tokens'
import type { MesEvolucao } from './types'

// Seis cores claras que se separam bem sobre o fundo azul-marinho
// (azul, ciano, verde, violeta, rosa, areia: tons e claridades diferentes).
const SERIES: Token[] = ['serie-1', 'serie-2', 'serie-3', 'serie-4', 'serie-5', 'serie-6']
export const COR_DEMAIS = 'rgb(214 222 255 / 0.35)'

// A cor segue a categoria, não a posição no mês: as 6 maiores no período inteiro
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
  return new Map(ordem.map(([categoria], i) => [categoria, cor(SERIES[i])]))
}
