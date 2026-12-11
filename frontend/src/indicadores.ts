import type { Resumo, Transacao } from './types'

// Os números dos quatro cards do topo, calculados fora da tela para poderem ser testados.

/** Um mês com lançamentos em menos dias que isso provavelmente veio de um extrato parcial. */
export const DIAS_MES_COMPLETO = 20

export type Comparacao =
  | { tipo: 'pct'; valor: number }
  | { tipo: 'sem-anterior' }
  | { tipo: 'anterior-incompleto' }
  | { tipo: 'atual-em-andamento' }

export interface Indicadores {
  total: number
  variacaoTotal: Comparacao
  serieTotal: number[]
  maior?: { categoria: string; valor: number; pct: number }
  serieMaior: number[]
  quantidade: number
  saidas: number
  entradas: number
  serieQuantidade: number[]
  mediaPorDia: number
  variacaoMedia: Comparacao
  seriePorDia: number[]
}

const dia = (data: string) => Number(data.slice(8, 10))
const ehGasto = (t: Transacao) => t.tipo === 'saida' && t.categoria !== 'Transferências'

/** Dias cobertos pelo extrato: do primeiro ao último dia com lançamento, inclusive. */
export function diasCobertos(transacoes: Transacao[]): number {
  if (transacoes.length === 0) return 0
  const dias = transacoes.map((t) => dia(t.data))
  return Math.max(...dias) - Math.min(...dias) + 1
}

function porcentagem(atual: number, anterior: number): Comparacao {
  return { tipo: 'pct', valor: Math.round((100 * (atual - anterior)) / anterior) }
}

export function indicadores(resumo: Resumo, transacoes: Transacao[], transacoesAnteriores?: Transacao[]): Indicadores {
  const indice = resumo.evolucao.findIndex((m) => m.mes === resumo.mes)
  const ate = resumo.evolucao.slice(0, indice + 1).slice(-6)
  const anterior = indice > 0 ? resumo.evolucao[indice - 1] : undefined

  const diasAtual = diasCobertos(transacoes)
  const diasAnterior = transacoesAnteriores ? diasCobertos(transacoesAnteriores) : 0
  const atualCompleto = diasAtual >= DIAS_MES_COMPLETO
  const anteriorCompleto = diasAnterior >= DIAS_MES_COMPLETO

  // Médias com o mesmo critério nos dois meses: total dividido pelos dias que o extrato cobre.
  const mediaPorDia = diasAtual ? resumo.total / diasAtual : 0
  const mediaAnterior = anterior && diasAnterior ? anterior.total / diasAnterior : 0

  let variacaoTotal: Comparacao
  let variacaoMedia: Comparacao
  if (!anterior || anterior.total === 0) {
    variacaoTotal = variacaoMedia = { tipo: 'sem-anterior' }
  } else if (!anteriorCompleto) {
    variacaoTotal = variacaoMedia = { tipo: 'anterior-incompleto' }
  } else {
    // O total de um mês pela metade não se compara com um mês inteiro; a média por dia, sim.
    variacaoTotal = atualCompleto ? porcentagem(resumo.total, anterior.total) : { tipo: 'atual-em-andamento' }
    variacaoMedia = porcentagem(mediaPorDia, mediaAnterior)
  }

  const maiorCategoria = resumo.por_categoria.find((c) => c.valor > 0)
  const maior = maiorCategoria && {
    ...maiorCategoria,
    pct: resumo.total > 0 ? Math.round((100 * maiorCategoria.valor) / resumo.total) : 0,
  }

  // Séries diárias, do primeiro ao último dia com lançamento.
  const primeiro = transacoes.length ? Math.min(...transacoes.map((t) => dia(t.data))) : 1
  const dias = Array.from({ length: diasAtual }, (_, i) => primeiro + i)
  const gastos = transacoes.filter(ehGasto)
  const saidas = transacoes.filter((t) => t.tipo === 'saida').length

  return {
    total: resumo.total,
    variacaoTotal,
    serieTotal: ate.map((m) => m.total),
    maior,
    serieMaior: maior ? ate.map((m) => m.por_categoria[maior.categoria] ?? 0) : [],
    quantidade: transacoes.length,
    saidas,
    entradas: transacoes.length - saidas,
    serieQuantidade: dias.map((d) => transacoes.filter((t) => dia(t.data) === d).length),
    mediaPorDia,
    variacaoMedia,
    seriePorDia: dias.map((d) => gastos.filter((t) => dia(t.data) === d).reduce((s, t) => s + t.valor, 0)),
  }
}
