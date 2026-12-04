import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { COR_DEMAIS, DEMAIS } from '../cores'
import { porcentagem, reais } from '../formatar'
import type { TotalCategoria } from '../types'

interface Props {
  porCategoria: TotalCategoria[]
  total: number
  cores: Map<string, string>
}

interface Fatia {
  categoria: string
  valor: number
  cor: string
}

export function GraficoCategorias({ porCategoria, total, cores }: Props) {
  const comGasto = porCategoria.filter((c) => c.valor > 0)
  const coloridas: Fatia[] = comGasto
    .filter((c) => cores.has(c.categoria))
    .map((c) => ({ ...c, cor: cores.get(c.categoria)! }))
  const demais = comGasto
    .filter((c) => !cores.has(c.categoria))
    .reduce((soma, c) => soma + c.valor, 0)
  const fatias = demais > 0 ? [...coloridas, { categoria: DEMAIS, valor: demais, cor: COR_DEMAIS }] : coloridas

  return (
    <section className="rounded-xl border border-linha bg-superficie p-5">
      <h2 className="font-medium">Gastos por categoria</h2>
      {comGasto.length === 0 ? (
        <p className="py-16 text-center text-sm text-tinta-2">Nenhum gasto neste mês.</p>
      ) : (
        <div className="mt-4 flex flex-col items-center gap-6 xl:flex-row xl:items-start">
          <div className="relative h-52 w-52 shrink-0">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={fatias}
                  dataKey="valor"
                  nameKey="categoria"
                  innerRadius="62%"
                  outerRadius="100%"
                  stroke="#ffffff"
                  strokeWidth={2}
                  isAnimationActive={false}
                >
                  {fatias.map((f) => (
                    <Cell key={f.categoria} fill={f.cor} />
                  ))}
                </Pie>
                <Tooltip formatter={(valor) => reais(Number(valor))} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-xs text-tinta-2">Total</span>
              <span className="font-semibold">{reais(total)}</span>
            </div>
          </div>

          {/* A lista é a versão em tabela do gráfico: todo valor fica legível sem passar o mouse. */}
          <ul className="w-full min-w-0 space-y-1.5 text-sm">
            {comGasto.map((c) => (
              <li key={c.categoria} className="flex items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: cores.get(c.categoria) ?? COR_DEMAIS }}
                  aria-hidden
                />
                <span className="truncate">{c.categoria}</span>
                <span className="ml-auto tabular-nums">{reais(c.valor)}</span>
                <span className="w-12 text-right text-tinta-2 tabular-nums">
                  {porcentagem((100 * c.valor) / total)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
