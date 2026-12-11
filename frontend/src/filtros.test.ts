import { describe, expect, it } from 'vitest'
import { filtrarTransacoes, TODAS, type Filtros } from './filtros'
import type { Transacao } from './types'

// Dados falsos, montados só para o teste.
let proximoId = 1
function t(descricao: string, categoria: string, extra: Partial<Transacao> = {}): Transacao {
  return {
    id: proximoId++,
    data: '2026-11-10',
    descricao,
    valor: 10,
    tipo: 'saida',
    banco: 'nubank_conta',
    categoria,
    parcela_atual: null,
    parcela_total: null,
    corrigida: false,
    ...extra,
  }
}

const padrao: Filtros = { categoria: TODAS, busca: '', soRevisar: false, mostrarTransferencias: false }

const mercado = t('Débito - Mercado Bom', 'Mercado')
const semClasse = t('Débito - Loja Xyz', 'Outros')
const outrosCorrigida = t('Débito - Brechó', 'Outros', { corrigida: true })
const fatura = t('Pagamento de fatura', 'Transferências')
const pix = t('Pix enviado - Fulano', 'Transferências')
const todas = [mercado, semClasse, outrosCorrigida, fatura, pix]

const ids = (ts: Transacao[]) => ts.map((x) => x.id)

describe('filtrarTransacoes', () => {
  it('esconde transferências por padrão e conta quantas são', () => {
    const r = filtrarTransacoes(todas, padrao)
    expect(ids(r.visiveis)).toEqual(ids([mercado, semClasse, outrosCorrigida]))
    expect(r.transferencias).toBe(2)
  })

  it('mostra transferências quando pedido', () => {
    const r = filtrarTransacoes(todas, { ...padrao, mostrarTransferencias: true })
    expect(r.visiveis).toHaveLength(5)
  })

  it('filtrar pela categoria Transferências mostra elas mesmo com o botão desligado', () => {
    const r = filtrarTransacoes(todas, { ...padrao, categoria: 'Transferências' })
    expect(ids(r.visiveis)).toEqual(ids([fatura, pix]))
  })

  it('"só revisar" deixa só Outros que você não corrigiu', () => {
    const r = filtrarTransacoes(todas, { ...padrao, soRevisar: true })
    expect(ids(r.visiveis)).toEqual(ids([semClasse]))
    expect(r.aRevisar).toBe(1)
  })

  it('as contagens não dependem da busca', () => {
    const r = filtrarTransacoes(todas, { ...padrao, busca: 'mercado' })
    expect(ids(r.visiveis)).toEqual(ids([mercado]))
    expect(r.aRevisar).toBe(1)
    expect(r.transferencias).toBe(2)
  })

  it('busca ignora maiúsculas e espaços nas pontas', () => {
    const r = filtrarTransacoes(todas, { ...padrao, busca: '  LOJA ' })
    expect(ids(r.visiveis)).toEqual(ids([semClasse]))
  })
})
