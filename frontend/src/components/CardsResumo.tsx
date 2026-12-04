import { reais } from '../formatar'
import type { Resumo, Transacao } from '../types'

interface Props {
  resumo: Resumo
  transacoes: Transacao[]
}

function Card({ titulo, valor, detalhe }: { titulo: string; valor: string; detalhe: string }) {
  return (
    <div className="rounded-xl border border-linha bg-superficie p-5">
      <p className="text-sm text-tinta-2">{titulo}</p>
      <p className="mt-1 truncate text-2xl font-semibold">{valor}</p>
      <p className="mt-1 truncate text-sm text-tinta-2">{detalhe}</p>
    </div>
  )
}

export function CardsResumo({ resumo, transacoes }: Props) {
  const maior = resumo.por_categoria.find((c) => c.valor > 0)
  const saidas = transacoes.filter((t) => t.tipo === 'saida').length
  const fatia = maior && resumo.total > 0 ? Math.round((100 * maior.valor) / resumo.total) : 0

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <Card titulo="Total gasto" valor={reais(resumo.total)} detalhe="sem transferências e faturas" />
      <Card
        titulo="Maior categoria"
        valor={maior?.categoria ?? '—'}
        detalhe={maior ? `${reais(maior.valor)} · ${fatia}% do total` : 'nenhum gasto no mês'}
      />
      <Card
        titulo="Transações"
        valor={String(transacoes.length)}
        detalhe={`${saidas} saídas · ${transacoes.length - saidas} entradas`}
      />
    </div>
  )
}
