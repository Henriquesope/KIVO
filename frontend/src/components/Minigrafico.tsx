import { useId } from 'react'

interface Props {
  valores: number[]
  cor: string
  className?: string
}

const L = 160
const A = 64

// Curva suave (Catmull-Rom convertida em Bézier) passando por todos os pontos.
function curva(pontos: [number, number][]) {
  if (pontos.length < 2) return ''
  let d = `M${pontos[0][0]},${pontos[0][1]}`
  for (let i = 0; i < pontos.length - 1; i++) {
    const [x0, y0] = pontos[Math.max(0, i - 1)]
    const [x1, y1] = pontos[i]
    const [x2, y2] = pontos[i + 1]
    const [x3, y3] = pontos[Math.min(pontos.length - 1, i + 2)]
    d += ` C${x1 + (x2 - x0) / 6},${y1 + (y2 - y0) / 6} ${x2 - (x3 - x1) / 6},${y2 - (y3 - y1) / 6} ${x2},${y2}`
  }
  return d
}

// Minigráfico do canto do card: só a forma da série, sem eixos.
export function Minigrafico({ valores, cor, className = '' }: Props) {
  const id = useId()
  // Com menos de 3 pontos a curva é só uma reta: não diz nada, então não aparece.
  if (valores.length < 3) return null
  const max = Math.max(...valores)
  const min = Math.min(...valores)
  const faixa = max - min || 1
  const pontos = valores.map((v, i): [number, number] => [
    (i / (valores.length - 1)) * L,
    A - 6 - ((v - min) / faixa) * (A - 14),
  ])
  const linha = curva(pontos)

  return (
    <svg viewBox={`0 0 ${L} ${A}`} preserveAspectRatio="none" className={className} aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={cor} stopOpacity={0.45} />
          <stop offset="100%" stopColor={cor} stopOpacity={0} />
        </linearGradient>
      </defs>
      <path d={`${linha} L${L},${A} L0,${A} Z`} fill={`url(#${id})`} className="surgir" />
      <path d={linha} fill="none" stroke={cor} strokeWidth={2} strokeLinecap="round" pathLength={1} className="desenhar" />
    </svg>
  )
}
