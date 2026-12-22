import { mesPorExtenso, reais } from '../formatar'
import type { Variacao as Dados, VariacaoCategoria } from '../types'

const comSinal = (v: number) => `${v > 0 ? '+' : '−'} ${reais(Math.abs(v))}`

// "3 compras a mais; cada uma saiu R$ 4,00 mais cara": é isso que separa hábito de preço.
function motivo(c: VariacaoCategoria): string {
  if (!c.compras_antes) return 'Não apareceu no mês anterior'
  if (!c.compras_depois) return 'Não apareceu neste mês'
  const n = c.compras_depois - c.compras_antes
  const quantas = n === 0 ? 'Mesmo número de compras' : `${Math.abs(n)} ${Math.abs(n) === 1 ? 'compra' : 'compras'} a ${n > 0 ? 'mais' : 'menos'}`
  const cada = c.depois / c.compras_depois - c.antes / c.compras_antes
  return Math.abs(cada) < 1 ? quantas : `${quantas}; em média ${reais(Math.abs(cada))} ${cada > 0 ? 'mais caras' : 'mais baratas'}`
}

export function Variacao({ variacao, aviso }: { variacao: Dados; aviso?: string }) {
  if (!variacao.total_antes)
    return <p className="text-tinta-2">Não há gastos em {mesPorExtenso(variacao.comparado_com)} para comparar.</p>
  const categorias = variacao.categorias.filter((c) => Math.abs(c.diferenca) >= 1)
  const maior = Math.max(1, ...categorias.map((c) => Math.abs(c.diferenca)))

  return (
    <>
      <p className="max-w-prose text-tinta-2">
        O total de {mesPorExtenso(variacao.mes)} ficou{' '}
        <strong className="font-semibold text-tinta">
          {reais(Math.abs(variacao.diferenca))} {variacao.diferenca >= 0 ? 'acima' : 'abaixo'}
        </strong>{' '}
        do de {mesPorExtenso(variacao.comparado_com)} ({reais(variacao.total_antes)}). {aviso}
      </p>
      <ul className="mt-5 divide-y divide-linha">
        {categorias.map((c) => (
          <li key={c.categoria} className="grid grid-cols-[1fr_auto] items-center gap-x-6 gap-y-1.5 py-3 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_8.5rem]">
            <span>
              {c.categoria}
              <span className="block text-sm text-tinta-2">{motivo(c)}</span>
            </span>
            {/* Zero no centro: para a direita gastou mais, para a esquerda gastou menos. */}
            <span className="relative order-last col-span-2 h-3 md:order-none md:col-span-1" aria-hidden>
              <span className="absolute inset-y-[-4px] left-1/2 w-px bg-barra" />
              <span
                className={`absolute inset-y-0 ${c.diferenca > 0 ? 'left-1/2 rounded-r-[4px] bg-aumento' : 'right-1/2 rounded-l-[4px] bg-destaque'}`}
                style={{ width: `${(50 * Math.abs(c.diferenca)) / maior}%` }}
              />
            </span>
            <span className="text-right font-medium whitespace-nowrap">{comSinal(c.diferenca)}</span>
          </li>
        ))}
      </ul>
    </>
  )
}
