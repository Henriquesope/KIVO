import { mesAbreviado, mesPorExtenso, reais, reaisCurto } from '../formatar'
import type { MesEvolucao, Previsao, Situacao } from '../types'

const MAXIMO = 12
const ALTURA = 200

interface Props {
  evolucao: MesEvolucao[]
  mes: string
  situacao: Situacao
  previsao: Previsao
  aoTrocarMes: (mes: string) => void
}

// Um gráfico só responde três perguntas: como está o mês, o que é normal e o que vem depois.
// As barras são botões de verdade, então dá para trocar de mês pelo teclado.
export function Meses({ evolucao, mes, situacao, previsao, aoTrocarMes }: Props) {
  const posicao = evolucao.findIndex((m) => m.mes === mes)
  const fim = Math.max(posicao + 1, Math.min(evolucao.length, MAXIMO))
  const visiveis = evolucao.slice(Math.max(0, fim - MAXIMO), fim)
  const temPrevisao = previsao.disponivel && previsao.maximo !== null
  const topo = 1.08 * Math.max(1, ...visiveis.map((m) => m.total), situacao.faixa_max ?? 0, temPrevisao ? previsao.maximo! : 0)
  const px = (valor: number) => Math.max(0, (valor / topo) * ALTURA)

  return (
    <figure>
      <div className="relative">
        {situacao.faixa_min !== null && situacao.faixa_max !== null && (
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 border-y border-dashed border-barra bg-suave/60"
            style={{ bottom: 28 + px(situacao.faixa_min), height: px(situacao.faixa_max) - px(situacao.faixa_min) }}
          />
        )}
        <div className="relative flex items-end gap-1 sm:gap-2">
          {visiveis.map((m) => {
            const atual = m.mes === mes
            return (
              <button
                key={m.mes}
                type="button"
                onClick={() => aoTrocarMes(m.mes)}
                aria-pressed={atual}
                aria-label={`${mesPorExtenso(m.mes)}: ${reais(m.total)}`}
                className="group relative flex min-w-0 flex-1 cursor-pointer flex-col items-center justify-end rounded-lg"
                style={{ height: ALTURA + 28 }}
              >
                <span
                  className={`mb-1 text-[0.8125rem] whitespace-nowrap ${
                    atual ? 'font-semibold' : 'text-tinta-2 opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100'
                  }`}
                >
                  {reaisCurto(m.total)}
                </span>
                <span
                  className={`w-full max-w-10 rounded-t-[4px] transition-[height,background-color] duration-300 ease-saida ${
                    atual ? 'bg-destaque' : 'bg-barra group-hover:bg-tinta-2'
                  }`}
                  style={{ height: px(m.total) }}
                />
                <span className={`h-7 pt-1.5 text-[0.8125rem] whitespace-nowrap ${atual ? 'font-semibold' : 'text-tinta-2'}`}>
                  {mesAbreviado(m.mes).slice(0, 3)}
                </span>
              </button>
            )
          })}
          {temPrevisao && (
            <div
              className="flex min-w-0 flex-1 flex-col items-center justify-end"
              style={{ height: ALTURA + 28 }}
              title={`Previsão para ${mesPorExtenso(previsao.mes)}: ${reais(previsao.total!)}`}
            >
              <span className="relative block w-full max-w-10" style={{ height: px(previsao.maximo!) }}>
                <span
                  className="absolute inset-x-0 top-0 rounded-[4px] border-[1.5px] border-dashed border-destaque bg-destaque/10"
                  style={{ height: px(previsao.maximo!) - px(previsao.minimo!) }}
                />
                <span className="absolute inset-x-0 h-0.5 bg-destaque" style={{ bottom: px(previsao.total!) }} />
              </span>
              <span className="h-7 pt-1.5 text-[0.8125rem] text-tinta-2">{mesAbreviado(previsao.mes).slice(0, 3)}</span>
            </div>
          )}
        </div>
      </div>
      <figcaption className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm text-tinta-2">
        {situacao.faixa_min !== null && (
          <span className="flex items-center gap-2">
            <span className="h-3 w-4 border-y border-dashed border-barra bg-suave" aria-hidden />
            Seu normal: {reaisCurto(situacao.faixa_min)} a {reaisCurto(situacao.faixa_max!)}
          </span>
        )}
        {temPrevisao && (
          <span className="flex items-center gap-2">
            <span className="h-3 w-4 rounded-[3px] border-[1.5px] border-dashed border-destaque bg-destaque/10" aria-hidden />
            Previsão para {mesPorExtenso(previsao.mes)}: {reaisCurto(previsao.minimo!)} a {reaisCurto(previsao.maximo!)}
          </span>
        )}
      </figcaption>
    </figure>
  )
}
