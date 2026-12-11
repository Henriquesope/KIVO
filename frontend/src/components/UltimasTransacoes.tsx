import { diaMes, reais } from '../formatar'
import type { Transacao } from '../types'
import { Icone } from './Icone'
import { iconeDaCategoria } from './iconeCategoria'
import { Painel } from './Painel'
import { COR_DEMAIS } from '../cores'

interface Props {
  ordem: number
  transacoes: Transacao[]
  cores: Map<string, string>
}

// Os quatro lançamentos mais recentes do mês, como a lista de atividades da referência.
export function UltimasTransacoes({ ordem, transacoes, cores }: Props) {
  const recentes = [...transacoes].sort((a, b) => b.data.localeCompare(a.data) || b.id - a.id).slice(0, 4)

  return (
    <Painel
      ordem={ordem}
      className="flex flex-col p-6"
      titulo="Últimas transações"
      acao={
        <a href="#transacoes" className="link-suave alvo-ampliado">
          Ver todas <Icone nome="seta" className="h-4 w-4" />
        </a>
      }
    >
      {recentes.length === 0 ? (
        <p className="mt-6 text-sm text-tinta-2">Nenhuma transação neste mês.</p>
      ) : (
        <ul className="mt-5 flex flex-1 flex-col justify-between gap-4">
          {recentes.map((t) => {
            const cor = cores.get(t.categoria) ?? COR_DEMAIS
            return (
              <li key={t.id} className="flex items-center gap-3.5">
                <span
                  className="grid h-11 w-11 shrink-0 place-items-center rounded-full"
                  style={{ background: `color-mix(in srgb, ${cor} 32%, transparent)`, color: 'var(--color-tinta)' }}
                >
                  <Icone nome={iconeDaCategoria(t.categoria)} className="h-5 w-5" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[15px]">{t.descricao}</p>
                  <p className="mt-0.5 truncate text-[13px] text-tinta-3">
                    {diaMes(t.data)} · {t.categoria}
                  </p>
                </div>
                <span className={`shrink-0 text-sm font-medium ${t.tipo === 'entrada' ? 'text-positivo' : ''}`}>
                  {t.tipo === 'entrada' ? '+' : '−'} {reais(t.valor)}
                </span>
              </li>
            )
          })}
        </ul>
      )}
    </Painel>
  )
}
