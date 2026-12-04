import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { mesAbreviado, mesPorExtenso, reais, reaisCurto } from '../formatar'
import type { MesEvolucao } from '../types'

interface Props {
  evolucao: MesEvolucao[]
  mesSelecionado: string
}

interface PontoProps {
  cx?: number
  cy?: number
  payload?: { mes: string; total: number }
}

// Só o mês selecionado ganha rótulo direto; o resto fica no eixo e no tooltip.
function desenharPonto({ cx = 0, cy = 0, payload }: PontoProps, mesSelecionado: string) {
  const selecionado = payload?.mes === mesSelecionado
  return (
    <g key={payload?.mes}>
      <circle
          cx={cx}
          cy={cy}
        r={selecionado ? 6 : 4}
        fill={selecionado ? '#257de0' : '#ffffff'}
        stroke="#257de0"
        strokeWidth={2}
      />
      {selecionado && payload && (
        <text x={cx} y={cy - 12} textAnchor="middle" fontSize={12} fill="#191919">
          {reais(payload.total)}
        </text>
      )}
    </g>
  )
}

export function GraficoEvolucao({ evolucao, mesSelecionado }: Props) {
  const dados = evolucao.map((m) => ({ mes: m.mes, total: m.total }))

  return (
    <section className="rounded-xl border border-linha bg-superficie p-5">
      <h2 className="font-medium">Total gasto por mês</h2>
      <div className="mt-4 h-60">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={dados} margin={{ top: 24, right: 44, left: 0, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="#e7e7e7" />
            <XAxis
              dataKey="mes"
              tickFormatter={mesAbreviado}
              tick={{ fill: '#666666', fontSize: 12 }}
              axisLine={{ stroke: '#c2c2c2' }}
              tickLine={false}
            />
            <YAxis
              tickFormatter={reaisCurto}
              tick={{ fill: '#666666', fontSize: 12 }}
              axisLine={false}
              tickLine={false}
              width={72}
            />
            <Tooltip
              formatter={(valor) => [reais(Number(valor)), 'Total']}
              labelFormatter={(mes) => mesPorExtenso(String(mes))}
            />
            <Line
              type="linear"
              dataKey="total"
              stroke="#257de0"
              strokeWidth={2}
              dot={(props: PontoProps) => desenharPonto(props, mesSelecionado)}
              activeDot={{ r: 6 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
