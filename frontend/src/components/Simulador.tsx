import { useEffect, useState } from 'react'
import { reais } from '../formatar'
import { api } from '../services/api'
import type { Recorrentes, Simulacao, TotalCategoria } from '../types'

const FORA = new Set(['Assinaturas', 'Moradia', 'Outros'])
const MAXIMO_CATEGORIAS = 4

interface Props {
  mes: string
  porCategoria: TotalCategoria[]
  recorrentes: Recorrentes
}

export function Simulador({ mes, porCategoria, recorrentes }: Props) {
  const [cortes, setCortes] = useState<Record<string, number>>({})
  const [cancelar, setCancelar] = useState<string[]>([])
  const [resultado, setResultado] = useState<Simulacao | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const categorias = porCategoria.filter((c) => c.valor > 0 && !FORA.has(c.categoria)).slice(0, MAXIMO_CATEGORIAS)

  useEffect(() => {
    const aborto = new AbortController()
    // Espera o controle parar de mexer antes de recalcular.
    const t = setTimeout(async () => {
      try {
        const ativos = Object.fromEntries(Object.entries(cortes).filter(([, v]) => v > 0).map(([c, v]) => [c, v / 100]))
        setResultado(await api.simular(mes, ativos, cancelar, aborto.signal))
        setErro(null)
      } catch (e) {
        if (!aborto.signal.aborted) setErro(e instanceof Error ? e.message : 'Não consegui simular.')
      }
    }, 150)
    return () => {
      clearTimeout(t)
      aborto.abort()
    }
  }, [mes, cortes, cancelar])

  if (categorias.length === 0) return <p className="text-tinta-2">Sem gastos suficientes para simular.</p>

  return (
    <div className="grid gap-x-12 gap-y-8 md:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <div className="space-y-5">
        {categorias.map(({ categoria }) => (
          <label key={categoria} className="block">
            <span className="flex justify-between">
              <span>Cortar {categoria}</span>
              <span className={cortes[categoria] ? 'font-medium' : 'text-tinta-2'}>{cortes[categoria] ?? 0}%</span>
            </span>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={cortes[categoria] ?? 0}
              onChange={(e) => setCortes((c) => ({ ...c, [categoria]: Number(e.target.value) }))}
              className="mt-1 h-8 w-full cursor-pointer"
            />
          </label>
        ))}
        {recorrentes.assinaturas.length > 0 && (
          <fieldset>
            <legend className="mb-1">Cancelar assinaturas</legend>
            {recorrentes.assinaturas.map((a) => (
              <label key={a.descricao} className="flex min-h-11 cursor-pointer items-center gap-3">
                <input
                  type="checkbox"
                  className="h-5 w-5 cursor-pointer"
                  checked={cancelar.includes(a.descricao)}
                  onChange={(e) =>
                    setCancelar((l) => (e.target.checked ? [...l, a.descricao] : l.filter((d) => d !== a.descricao)))
                  }
                />
                <span className="mr-auto">{a.descricao}</span>
                <span className="text-tinta-2">{reais(a.valor_mensal)}</span>
              </label>
            ))}
          </fieldset>
        )}
      </div>
      <div aria-live="polite" className="self-end">
        {erro ? (
          <p className="text-critico">{erro}</p>
        ) : (
          resultado &&
          (resultado.economia_mensal === 0 ? (
            <p className="text-tinta-2">
              Mexa nos controles para ver quanto sobraria. Hoje seu gasto médio é de {reais(resultado.gasto_mensal_atual)} por mês.
            </p>
          ) : (
            <>
              <p className="text-tinta-2">Sobrariam por ano</p>
              <p className="text-4xl font-semibold tracking-[-0.03em]">{reais(resultado.economia_anual)}</p>
              <p className="mt-3 text-[0.9375rem] text-tinta-2">
                {reais(resultado.economia_mensal)} por mês. O gasto médio iria de {reais(resultado.gasto_mensal_atual)} para{' '}
                {reais(resultado.gasto_mensal_simulado)}, com base nos últimos {resultado.meses_de_base.length} meses.
              </p>
            </>
          ))
        )}
      </div>
    </div>
  )
}
