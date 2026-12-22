import type { Transacao } from './types'

/** Um mês com lançamentos em menos dias que isso provavelmente veio de um extrato parcial. */
export const DIAS_MES_COMPLETO = 20

const dia = (data: string) => Number(data.slice(8, 10))

/** Dias cobertos pelo extrato: do primeiro ao último dia com lançamento, inclusive. */
export function diasCobertos(transacoes: Transacao[]): number {
  if (transacoes.length === 0) return 0
  const dias = transacoes.map((t) => dia(t.data))
  return Math.max(...dias) - Math.min(...dias) + 1
}

export const mesParcial = (transacoes?: Transacao[]) =>
  !!transacoes?.length && diasCobertos(transacoes) < DIAS_MES_COMPLETO

export interface DiaDoMes {
  dia: number
  total: number
  compras: number
  /** 0 = sem gasto; 1 a 4 = do mais leve ao mais pesado. */
  nivel: 0 | 1 | 2 | 3 | 4
}

/** Gasto de cada dia do mês. Os níveis são quartis: uma compra enorme não apaga o resto do mês. */
export function gastoPorDia(mes: string, transacoes: Transacao[]): { vaziosNoInicio: number; dias: DiaDoMes[] } {
  const [ano, numero] = mes.split('-').map(Number)
  const quantos = new Date(ano, numero, 0).getDate()
  const dias: DiaDoMes[] = Array.from({ length: quantos }, (_, i) => ({ dia: i + 1, total: 0, compras: 0, nivel: 0 }))
  for (const t of transacoes) {
    if (t.tipo !== 'saida' || t.categoria === 'Transferências') continue
    const alvo = dias[dia(t.data) - 1]
    alvo.total += t.valor
    alvo.compras += 1
  }
  const ordenados = dias.filter((d) => d.total > 0).map((d) => d.total).sort((a, b) => a - b)
  for (const d of dias) {
    if (d.total === 0) continue
    const abaixo = ordenados.filter((v) => v < d.total).length
    d.nivel = (Math.min(3, Math.floor((4 * abaixo) / ordenados.length)) + 1) as DiaDoMes['nivel']
  }
  return { vaziosNoInicio: new Date(ano, numero - 1, 1).getDay(), dias }
}
