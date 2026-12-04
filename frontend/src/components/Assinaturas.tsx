import { diaMes, mesAbreviado, reais } from '../formatar'
import type { Recorrente, Recorrentes } from '../types'

interface Props {
  recorrentes: Recorrentes
}

function Lista({ titulo, itens, apagado = false }: { titulo: string; itens: Recorrente[]; apagado?: boolean }) {
  if (itens.length === 0) return null
  return (
    <div>
      <h3 className="text-sm font-medium text-tinta-2">{titulo}</h3>
      <ul className={`mt-2 divide-y divide-linha ${apagado ? 'text-tinta-2' : ''}`}>
        {itens.map((r) => (
          <li key={r.descricao} className="flex flex-wrap items-baseline gap-x-3 py-2 text-sm">
            <span className="min-w-0 flex-1 truncate">{r.descricao}</span>
            <span className="tabular-nums">{reais(r.valor_mensal)}/mês</span>
            <span className="w-full text-xs text-tinta-2">
              {reais(r.custo_anual)}/ano · próxima {diaMes(r.proxima_cobranca)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function Assinaturas({ recorrentes }: Props) {
  const { assinaturas, contas_fixas, possiveis, parcelas, alertas } = recorrentes
  const vazio = assinaturas.length + contas_fixas.length + possiveis.length + parcelas.length === 0

  return (
    <section className="rounded-xl border border-linha bg-superficie p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-medium">Assinaturas e gastos fixos</h2>
        {recorrentes.total_mensal > 0 && (
          <p className="text-sm">
            <span className="font-semibold">{reais(recorrentes.total_mensal)}/mês</span>
            <span className="text-tinta-2"> · {reais(recorrentes.total_anual)}/ano</span>
          </p>
        )}
      </div>

      {alertas.length > 0 && (
        <ul className="mt-4 space-y-2">
          {alertas.map((alerta) => (
            <li
              key={alerta}
              className="flex gap-2 rounded-lg border border-aviso bg-amber-50 px-3 py-2 text-sm"
            >
              <span aria-hidden>⚠</span>
              <span>
                <strong>Alerta:</strong> {alerta}
              </span>
            </li>
          ))}
        </ul>
      )}

      {vazio ? (
        <p className="mt-4 text-sm text-tinta-2">
          Nenhuma cobrança recorrente ainda. É preciso pelo menos 2 meses de extrato.
        </p>
      ) : (
        <div className="mt-4 grid gap-6 lg:grid-cols-2">
          <Lista titulo="Assinaturas" itens={assinaturas} />
          <Lista titulo="Contas fixas" itens={contas_fixas} />
          <Lista titulo="Possíveis recorrentes (só 2 meses de dados)" itens={possiveis} apagado />

          {parcelas.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-tinta-2">Parcelas</h3>
              <ul className="mt-2 divide-y divide-linha">
                {parcelas.map((p) => (
                  <li key={`${p.descricao}-${p.termina}`} className="py-2 text-sm">
                    <div className="flex items-baseline gap-3">
                      <span className="min-w-0 flex-1 truncate">{p.descricao}</span>
                      <span className="tabular-nums">{reais(p.valor_parcela)}</span>
                    </div>
                    <div
                      className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-linha"
                      role="progressbar"
                      aria-valuenow={p.parcela_atual}
                      aria-valuemax={p.parcela_total}
                      aria-label={`${p.parcela_atual} de ${p.parcela_total} parcelas pagas`}
                    >
                      <div
                        className="h-full rounded-full bg-serie-1"
                        style={{ width: `${(100 * p.parcela_atual) / p.parcela_total}%` }}
                      />
                    </div>
                    <p className="mt-1 text-xs text-tinta-2">
                      {p.parcela_atual}/{p.parcela_total} · faltam {p.faltam} ({reais(p.valor_restante)}) ·
                      termina em {mesAbreviado(p.termina)}
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
