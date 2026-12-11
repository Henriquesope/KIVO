import type { Transacao } from './types'

export const TODAS = ''
const TRANSFERENCIAS = 'Transferências'

export interface Filtros {
  categoria: string
  busca: string
  soRevisar: boolean
  mostrarTransferencias: boolean
}

/** "Outros" sem correção é o que o classificador não soube dizer. */
export const precisaRevisar = (t: Transacao) => !t.corrigida && t.categoria === 'Outros'

export const ehTransferencia = (t: Transacao) => t.categoria === TRANSFERENCIAS

// O que a tabela mostra e as contagens dos botões. As contagens ignoram os outros filtros
// de propósito: "Revisar · 7" diz quanto falta no mês, não quanto falta nesta busca.
export function filtrarTransacoes(transacoes: Transacao[], filtros: Filtros) {
  const termo = filtros.busca.trim().toLowerCase()
  // Filtrar por "Transferências" já é pedir para vê-las.
  const comTransferencias = filtros.mostrarTransferencias || filtros.categoria === TRANSFERENCIAS

  const visiveis = transacoes.filter(
    (t) =>
      (comTransferencias || !ehTransferencia(t)) &&
      (!filtros.soRevisar || precisaRevisar(t)) &&
      (filtros.categoria === TODAS || t.categoria === filtros.categoria) &&
      (termo === '' || t.descricao.toLowerCase().includes(termo)),
  )

  return {
    visiveis,
    aRevisar: transacoes.filter(precisaRevisar).length,
    transferencias: transacoes.filter(ehTransferencia).length,
  }
}
