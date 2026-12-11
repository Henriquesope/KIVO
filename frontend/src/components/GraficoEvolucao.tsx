import { useState } from 'react'
import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { mesAbreviado, mesPorExtenso, reais, reaisCurto } from '../formatar'
import type { MesEvolucao } from '../types'
import { cor } from '../tokens'
import { animarGraficos } from './estiloGrafico'
import { Painel } from './Painel'

interface Props {
  ordem: number
  evolucao: MesEvolucao[]
  mesSelecionado: string
}

const PERIODOS = [
  { rotulo: '3M', meses: 3 },
  { rotulo: '6M', meses: 6 },
  { rotulo: '1A', meses: 12 },
  { rotulo: 'Tudo', meses: Infinity },
]

interface PontoProps {
  cx?: number
  cy?: number
  payload?: { mes: string; total: number }
}

// O mês selecionado ganha um ponto branco e um balão com o valor, como na referência.
function desenharPonto({ cx = 0, cy = 0, payload }: PontoProps, mesSelecionado: string) {
  if (payload?.mes !== mesSelecionado) return <g key={payload?.mes} />
  const texto = reais(payload.total)
  const largura = texto.length * 8.4 + 24
  return (
    <g key={payload.mes}>
      <rect x={cx - largura / 2} y={cy - 44} width={largura} height={28} rx={10} fill="rgb(16 22 58 / 0.85)" stroke="rgb(214 222 255 / 0.2)" />
      <text x={cx} y={cy - 25} textAnchor="middle" fontSize={13} fontWeight={600} fill={cor('tinta')}>
        {texto}
      </text>
      <circle cx={cx} cy={cy} r={6} fill={cor('tinta')} stroke={cor('lavanda')} strokeWidth={2} />
    </g>
  )
}

function Balao({ active, payload, label }: { active?: boolean; payload?: { value: number }[]; label?: string }) {
  if (!active || !payload?.length || !label) return null
  return (
    <div className="vidro px-3 py-2 text-sm">
      <p className="text-tinta-2 first-letter:uppercase">{mesPorExtenso(label)}</p>
      <p className="font-semibold">{reais(payload[0].value)}</p>
    </div>
  )
}

export function GraficoEvolucao({ ordem, evolucao, mesSelecionado }: Props) {
  const [periodo, setPeriodo] = useState(1)
  const ate = evolucao.filter((m) => m.mes <= mesSelecionado)
  const dados = ate.slice(-PERIODOS[periodo].meses).map((m) => ({ mes: m.mes, total: m.total }))
  const eixo = { fill: cor('tinta-2'), fontSize: 13 }

  return (
    <Painel
      ordem={ordem}
      className="flex flex-col p-6 lg:col-span-2"
      titulo="Gastos por mês"
      subtitulo="Total gasto em cada mês, sem transferências"
      acao={
        <div className="flex gap-1 rounded-full border border-linha p-1" role="group" aria-label="Período">
          {PERIODOS.map((p, i) => (
            <button key={p.rotulo} type="button" className="pilula alvo-ampliado" aria-pressed={i === periodo} onClick={() => setPeriodo(i)}>
              {p.rotulo}
            </button>
          ))}
        </div>
      }
    >
      {/* Abaixo do desktop a altura é fixa: com flex-1 numa coluna sem altura, o gráfico sumia. */}
      <div className="mt-5 h-60 lg:h-auto lg:min-h-60 lg:flex-1">
        {dados.length < 2 ? (
          <p className="grid h-full place-items-center text-sm text-tinta-2">É preciso mais de um mês de extrato para ver a evolução.</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={dados} margin={{ top: 48, right: 56, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="preenchimento-mes" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={cor('grafico')} stopOpacity={0.5} />
                  <stop offset="100%" stopColor={cor('grafico')} stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke={cor('linha')} />
              <XAxis dataKey="mes" tickFormatter={mesAbreviado} tick={eixo} axisLine={false} tickLine={false} dy={8} />
              <YAxis tickFormatter={reaisCurto} tick={eixo} axisLine={false} tickLine={false} width={72} />
              <ReferenceLine x={mesSelecionado} stroke={cor('lavanda')} strokeDasharray="3 4" strokeOpacity={0.7} />
              <Tooltip content={<Balao />} cursor={{ stroke: 'rgb(214 222 255 / 0.25)' }} />
              <Area
                type="monotone"
                dataKey="total"
                stroke={cor('lavanda')}
                strokeWidth={2.5}
                fill="url(#preenchimento-mes)"
                dot={(props: PontoProps) => desenharPonto(props, mesSelecionado)}
                activeDot={{ r: 5, fill: cor('tinta'), stroke: cor('menu') }}
                isAnimationActive={animarGraficos}
                animationDuration={1100}
                animationEasing="ease-out"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </Painel>
  )
}
