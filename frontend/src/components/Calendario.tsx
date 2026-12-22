import { useState } from 'react'
import { reais } from '../formatar'
import { gastoPorDia, type DiaDoMes } from '../indicadores'
import type { Transacao } from '../types'

const SEMANA = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb']
const MISTURA = [0, 22, 45, 70, 100]
const fundo = (nivel: DiaDoMes['nivel']) =>
  nivel === 0 ? 'var(--color-suave)' : `color-mix(in srgb, var(--color-botao) ${MISTURA[nivel]}%, var(--color-suave))`

const descrever = (d: DiaDoMes) =>
  d.compras ? `Dia ${d.dia}: ${reais(d.total)} em ${d.compras} ${d.compras === 1 ? 'compra' : 'compras'}` : `Dia ${d.dia}: sem gastos`

export function Calendario({ mes, transacoes }: { mes: string; transacoes: Transacao[] }) {
  const { vaziosNoInicio, dias } = gastoPorDia(mes, transacoes)
  const maisCaro = dias.reduce((a, b) => (b.total > a.total ? b : a))
  const [foco, setFoco] = useState<DiaDoMes | null>(null)

  return (
    <div onMouseLeave={() => setFoco(null)}>
      <div className="grid grid-cols-7 gap-1.5 text-center">
        {SEMANA.map((d) => (
          <span key={d} className="pb-1 text-[0.8125rem] text-tinta-2">{d}</span>
        ))}
        {dias.map((d) => (
          <button
            key={d.dia}
            type="button"
            onMouseEnter={() => setFoco(d)}
            onFocus={() => setFoco(d)}
            onClick={() => setFoco(d)}
            aria-label={descrever(d)}
            style={{ background: fundo(d.nivel), gridColumnStart: d.dia === 1 ? vaziosNoInicio + 1 : undefined }}
            className={`h-11 rounded-lg text-sm ${d.nivel === 4 ? 'font-medium text-white' : ''}`}
          >
            {d.dia}
          </button>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm text-tinta-2">
        <span>{descrever(foco ?? maisCaro)}</span>
        <span className="flex items-center gap-1.5" aria-hidden>
          menos
          {([1, 2, 3, 4] as const).map((n) => (
            <span key={n} className="h-3 w-3 rounded-[3px]" style={{ background: fundo(n) }} />
          ))}
          mais
        </span>
      </div>
    </div>
  )
}
