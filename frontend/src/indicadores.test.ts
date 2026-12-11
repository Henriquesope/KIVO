import { describe, expect, it } from 'vitest'
import { diasCobertos, indicadores } from './indicadores'
import type { Resumo, Transacao } from './types'

// Dados falsos, montados só para o teste.
let proximoId = 1
function t(data: string, valor: number, extra: Partial<Transacao> = {}): Transacao {
  return {
    id: proximoId++,
    data,
    descricao: 'Débito - Loja Teste',
    valor,
    tipo: 'saida',
    banco: 'nubank_conta',
    categoria: 'Mercado',
    parcela_atual: null,
    parcela_total: null,
    corrigida: false,
    ...extra,
  }
}

function resumo(mes: string, total: number, evolucao: [string, number][]): Resumo {
  return {
    mes,
    total,
    por_categoria: [{ categoria: 'Mercado', valor: total }],
    evolucao: evolucao.map(([m, v]) => ({ mes: m, total: v, por_categoria: { Mercado: v } })),
    top_gastos: [],
    outros: { quantidade: 0, total_saidas: 0, percentual: 0 },
  }
}

// Um lançamento por dia, do dia `de` ao dia `ate`, de valor 10.
const mesInteiro = (mes: string, de = 1, ate = 30) =>
  Array.from({ length: ate - de + 1 }, (_, i) => t(`${mes}-${String(de + i).padStart(2, '0')}`, 10))

describe('diasCobertos', () => {
  it('conta do primeiro ao último dia com lançamento', () => {
    expect(diasCobertos([t('2026-11-04', 1), t('2026-11-20', 1), t('2026-11-10', 1)])).toBe(17)
  })
  it('é zero sem lançamentos', () => {
    expect(diasCobertos([])).toBe(0)
  })
})

describe('indicadores', () => {
  it('não mostra porcentagem quando o mês anterior é parcial (o caso do +2.907%)', () => {
    const r = resumo('2026-11', 900, [['2026-10', 30], ['2026-11', 900]])
    const ind = indicadores(r, mesInteiro('2026-11'), [t('2026-10-30', 30)])
    expect(ind.variacaoTotal).toEqual({ tipo: 'anterior-incompleto' })
    expect(ind.variacaoMedia).toEqual({ tipo: 'anterior-incompleto' })
  })

  it('compara os totais quando os dois meses estão completos', () => {
    const r = resumo('2026-11', 330, [['2026-10', 300], ['2026-11', 330]])
    const ind = indicadores(r, mesInteiro('2026-11'), mesInteiro('2026-10'))
    expect(ind.variacaoTotal).toEqual({ tipo: 'pct', valor: 10 })
  })

  it('com o mês atual pela metade, compara só a média por dia', () => {
    // Outubro: 300 em 30 dias = 10/dia. Novembro até o dia 15: 225 em 15 dias = 15/dia.
    const r = resumo('2026-11', 225, [['2026-10', 300], ['2026-11', 225]])
    const ind = indicadores(r, mesInteiro('2026-11', 1, 15), mesInteiro('2026-10'))
    expect(ind.variacaoTotal).toEqual({ tipo: 'atual-em-andamento' })
    expect(ind.mediaPorDia).toBe(15)
    expect(ind.variacaoMedia).toEqual({ tipo: 'pct', valor: 50 })
  })

  it('usa o mesmo critério de dias nos dois meses', () => {
    // Os dois extratos cobrem do dia 1 ao 25: médias iguais, variação zero.
    const r = resumo('2026-11', 250, [['2026-10', 250], ['2026-11', 250]])
    const ind = indicadores(r, mesInteiro('2026-11', 1, 25), mesInteiro('2026-10', 1, 25))
    expect(ind.variacaoMedia).toEqual({ tipo: 'pct', valor: 0 })
  })

  it('avisa quando não há mês anterior', () => {
    const r = resumo('2026-11', 300, [['2026-11', 300]])
    expect(indicadores(r, mesInteiro('2026-11')).variacaoTotal).toEqual({ tipo: 'sem-anterior' })
  })

  it('conta lançamentos por dia, não acumulados', () => {
    const r = resumo('2026-11', 30, [['2026-11', 30]])
    const lista = [t('2026-11-01', 10), t('2026-11-01', 10), t('2026-11-03', 10)]
    expect(indicadores(r, lista).serieQuantidade).toEqual([2, 0, 1])
  })

  it('deixa transferências fora do gasto por dia', () => {
    const r = resumo('2026-11', 10, [['2026-11', 10]])
    const lista = [t('2026-11-01', 10), t('2026-11-01', 500, { categoria: 'Transferências' }), t('2026-11-02', 5, { tipo: 'entrada' })]
    expect(indicadores(r, lista).seriePorDia).toEqual([10, 0])
  })

  it('separa saídas e entradas', () => {
    const r = resumo('2026-11', 10, [['2026-11', 10]])
    const ind = indicadores(r, [t('2026-11-01', 10), t('2026-11-02', 5, { tipo: 'entrada' })])
    expect([ind.quantidade, ind.saidas, ind.entradas]).toEqual([2, 1, 1])
  })
})
