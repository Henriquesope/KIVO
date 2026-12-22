import { useEffect, useState } from 'react'

export type Tela = 'resumo' | 'analises' | 'trabalho' | 'conversar' | 'conta'
const TELAS: Tela[] = ['resumo', 'analises', 'trabalho', 'conversar', 'conta']

const daUrl = (): Tela => TELAS.find((t) => window.location.hash === `#/${t}`) ?? 'resumo'

// Endereço na hash: o voltar do navegador funciona sem uma biblioteca de rotas.
export function useTela(): Tela {
  const [tela, setTela] = useState(daUrl)
  useEffect(() => {
    const mudou = () => {
      setTela(daUrl())
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', mudou)
    return () => window.removeEventListener('hashchange', mudou)
  }, [])
  return tela
}
