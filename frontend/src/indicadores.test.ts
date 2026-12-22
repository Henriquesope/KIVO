import { describe, expect, it } from 'vitest'
import { diasCobertos, gastoPorDia, mesParcial } from './indicadores'
import type { Transacao } from './types'

const t = (data: string, valor = 10, extra: Partial<Transacao> = {}): Transacao => ({
  id: 1, data, descricao: 'x', valor, tipo: 'saida', banco: 'nubank_cartao', categoria: 'Mercado',
  parcela_atual: null, parcela_total: null, corrigida: false, ...extra,
})

describe('dias cobertos', () => {
  it('conta do primeiro ao último lançamento', () => {
    expect(diasCobertos([t('2026-11-03'), t('2026-11-10')])).toBe(8)
    expect(diasCobertos([])).toBe(0)
  })

  it('mês vazio não é parcial, é vazio', () => {
    expect(mesParcial([])).toBe(false)
    expect(mesParcial([t('2026-11-03')])).toBe(true)
    expect(mesParcial([t('2026-11-01'), t('2026-11-28')])).toBe(false)
  })
})

describe('gasto por dia', () => {
  it('monta o calendário do mês', () => {
    const { vaziosNoInicio, dias } = gastoPorDia('2026-02', [])
    expect(vaziosNoInicio).toBe(0) // 1º de fevereiro de 2026 é domingo
    expect(dias).toHaveLength(28)
  })

  it('soma só gastos', () => {
    const { dias } = gastoPorDia('2026-11', [
      t('2026-11-05', 30), t('2026-11-05', 20),
      t('2026-11-05', 900, { categoria: 'Transferências' }), t('2026-11-05', 500, { tipo: 'entrada' }),
    ])
    expect(dias[4]).toMatchObject({ total: 50, compras: 2 })
    expect(dias[5].nivel).toBe(0)
  })

  it('uma compra enorme não achata os outros dias', () => {
    const { dias } = gastoPorDia('2026-11', [10, 20, 30, 5000].map((v, i) => t(`2026-11-0${i + 1}`, v)))
    expect(dias.slice(0, 4).map((d) => d.nivel)).toEqual([1, 2, 3, 4])
  })
})
