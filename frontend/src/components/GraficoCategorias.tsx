import { useState, type CSSProperties } from 'react'
import { COR_DEMAIS } from '../cores'
import { porcentagem, reais } from '../formatar'
import type { TotalCategoria } from '../types'
import { Icone } from './Icone'
import { iconeDaCategoria } from './iconeCategoria'
import { Painel } from './Painel'

interface Props {
  ordem: number
  porCategoria: TotalCategoria[]
  total: number
  cores: Map<string, string>
}

const VISIVEIS = 4

// Cada categoria como uma linha com barra de progresso, como os projetos da referência.
export function GraficoCategorias({ ordem, porCategoria, total, cores }: Props) {
  const [todas, setTodas] = useState(false)
  const comGasto = porCategoria.filter((c) => c.valor > 0)
  const lista = todas ? comGasto : comGasto.slice(0, VISIVEIS)

  return (
    <Painel
      ordem={ordem}
      titulo="Gastos por categoria"
      acao={
        comGasto.length > VISIVEIS && (
          <button type="button" className="link-suave alvo-ampliado" onClick={() => setTodas((v) => !v)} aria-expanded={todas}>
            {todas ? 'Ver menos' : 'Ver todas'} <Icone nome="seta" className={`h-4 w-4 transition-transform ${todas ? '-rotate-90' : ''}`} />
          </button>
        )
      }
    >
      {comGasto.length === 0 ? (
        <p className="mt-6 text-sm text-tinta-2">Nenhum gasto neste mês.</p>
      ) : (
        <ul className="mt-5 space-y-4">
          {lista.map((c, i) => {
            const cor = cores.get(c.categoria) ?? COR_DEMAIS
            const pct = (100 * c.valor) / total
            return (
              <li key={c.categoria} className="grid grid-cols-[2.25rem_minmax(0,1fr)_auto] items-center gap-x-3.5 gap-y-1.5 sm:grid-cols-[2.25rem_9rem_minmax(0,1fr)_7rem_3.5rem]">
                <span
                  className="row-span-2 grid h-9 w-9 place-items-center rounded-[10px] sm:row-span-1"
                  style={{ background: `color-mix(in srgb, ${cor} 40%, transparent)` }}
                >
                  <Icone nome={iconeDaCategoria(c.categoria)} className="h-[18px] w-[18px]" />
                </span>
                <span className="truncate text-[15px]">{c.categoria}</span>
                <span className="text-right text-sm text-tinta-2 sm:order-last">{porcentagem(pct)}</span>
                <span className="col-span-2 h-1.5 overflow-hidden rounded-full bg-vidro-forte sm:col-span-1">
                  <span
                    className="crescer block h-full rounded-full"
                    style={{ width: `${pct}%`, background: cor, '--ordem': i } as CSSProperties}
                  />
                </span>
                <span className="hidden text-right text-sm sm:block">{reais(c.valor)}</span>
              </li>
            )
          })}
        </ul>
      )}
    </Painel>
  )
}
