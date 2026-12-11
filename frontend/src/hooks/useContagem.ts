import { useEffect, useRef, useState } from 'react'

const DURACAO = 900
const semMovimento = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

// Faz o número "contar" do valor anterior até o novo, desacelerando no fim.
export function useContagem(alvo: number): number {
  // Começa do zero (ou já no valor, sem movimento) para o valor final não piscar antes de contar.
  const [atual, setAtual] = useState(() => (semMovimento() ? alvo : 0))
  const anterior = useRef(0)

  useEffect(() => {
    const inicio = anterior.current
    anterior.current = alvo
    if (semMovimento() || inicio === alvo) {
      setAtual(alvo)
      return
    }
    const comeco = performance.now()
    let quadro = 0
    const passo = (agora: number) => {
      const t = Math.min(1, (agora - comeco) / DURACAO)
      const suave = 1 - Math.pow(1 - t, 4)
      setAtual(inicio + (alvo - inicio) * suave)
      if (t < 1) quadro = requestAnimationFrame(passo)
    }
    quadro = requestAnimationFrame(passo)
    return () => cancelAnimationFrame(quadro)
  }, [alvo])

  return atual
}
