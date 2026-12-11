import { diaMes, mesAbreviado, reais } from '../formatar'
import type { Recorrente, Recorrentes } from '../types'
import { Icone } from './Icone'
import { Painel } from './Painel'

interface Props {
  ordem: number
  recorrentes: Recorrentes
}

function Lista({ titulo, itens, apagado = false }: { titulo: string; itens: Recorrente[]; apagado?: boolean }) {
  if (itens.length === 0) return null
  return (
    <div>
      <h3 className="text-sm font-medium text-tinta-2">{titulo}</h3>
      <ul className={`mt-2 divide-y divide-linha ${apagado ? 'text-tinta-2' : ''}`}>
        {itens.map((r) => (
          <li key={r.descricao} className="flex flex-wrap items-baseline gap-x-3 py-2.5 text-sm">
            <span className="min-w-0 flex-1 truncate">{r.descricao}</span>
            <span className="font-medium">{reais(r.valor_mensal)}/mês</span>
            <span className="w-full text-[13px] text-tinta-3">
              {reais(r.custo_anual)}/ano · próxima {diaMes(r.proxima_cobranca)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function Assinaturas({ ordem, recorrentes }: Props) {
  const { assinaturas, contas_fixas, possiveis, parcelas, alertas } = recorrentes
  const vazio = assinaturas.length + contas_fixas.length + possiveis.length + parcelas.length === 0

  return (
    <Painel
      ordem={ordem}
      id="recorrentes"
      titulo="Assinaturas e gastos fixos"
      acao={
        recorrentes.total_mensal > 0 && (
          <p className="text-sm">
            <span className="font-semibold">{reais(recorrentes.total_mensal)}/mês</span>
            <span className="text-tinta-2"> · {reais(recorrentes.total_anual)}/ano</span>
          </p>
        )
      }
    >
      {alertas.length > 0 && (
        <ul className="mt-4 space-y-2">
          {alertas.map((alerta) => (
            <li
              key={alerta}
              className="flex items-start gap-2.5 rounded-[10px] border border-aviso/40 bg-aviso/10 px-3 py-2.5 text-sm"
            >
              <Icone nome="alerta" className="mt-px h-4 w-4 shrink-0 text-aviso" />
              <span>{alerta}</span>
            </li>
          ))}
        </ul>
      )}

      {vazio ? (
        <p className="mt-4 text-sm text-tinta-2">
          Nenhuma cobrança recorrente ainda. É preciso pelo menos 2 meses de extrato.
        </p>
      ) : (
        <div className="mt-4 grid gap-x-8 gap-y-6 lg:grid-cols-2">
          <Lista titulo="Assinaturas" itens={assinaturas} />
          <Lista titulo="Contas fixas" itens={contas_fixas} />
          <Lista titulo="Possíveis recorrentes (só 2 meses de dados)" itens={possiveis} apagado />

          {parcelas.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-tinta-2">Parcelas</h3>
              <ul className="mt-2 divide-y divide-linha">
                {parcelas.map((p) => (
                  <li key={`${p.descricao}-${p.termina}`} className="py-2.5 text-sm">
                    <div className="flex items-baseline gap-3">
                      <span className="min-w-0 flex-1 truncate">{p.descricao}</span>
                      <span className="font-medium">{reais(p.valor_parcela)}</span>
                    </div>
                    <div
                      className="mt-2 h-1.5 overflow-hidden rounded-full bg-vidro-forte"
                      role="progressbar"
                      aria-valuenow={p.parcela_atual}
                      aria-valuemax={p.parcela_total}
                      aria-label={`${p.parcela_atual} de ${p.parcela_total} parcelas pagas`}
                    >
                      <div
                        className="h-full rounded-full bg-azul transition-[width] duration-700 ease-(--ease-saida)"
                        style={{ width: `${(100 * p.parcela_atual) / p.parcela_total}%` }}
                      />
                    </div>
                    <p className="mt-1.5 text-[13px] text-tinta-3">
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
    </Painel>
  )
}
