import { useEffect, useId, useState } from 'react'
import { mesPorExtenso } from '../formatar'
import { Icone, type NomeIcone } from './Icone'

const SECOES: { id: string; titulo: string; icone: NomeIcone }[] = [
  { id: 'inicio', titulo: 'Início', icone: 'inicio' },
  { id: 'categorias', titulo: 'Categorias', icone: 'barras' },
  { id: 'recorrentes', titulo: 'Recorrentes', icone: 'repetir' },
  { id: 'transacoes', titulo: 'Transações', icone: 'lista' },
  { id: 'importar', titulo: 'Importar', icone: 'enviar' },
]

interface Props {
  mes?: string
  meses: string[]
  aoTrocarMes: (mes: string) => void
}

// Marca na navegação a seção que está mais perto do topo da tela.
// `chave` muda quando as seções aparecem (troca de mês, primeiro carregamento).
function useSecaoAtiva(chave?: string) {
  const [ativa, setAtiva] = useState(SECOES[0].id)
  useEffect(() => {
    const observador = new IntersectionObserver(
      (entradas) => {
        const visivel = entradas
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0]
        if (visivel) setAtiva(visivel.target.id)
      },
      { rootMargin: '-15% 0px -60% 0px' },
    )
    for (const s of SECOES) {
      const el = document.getElementById(s.id)
      if (el) observador.observe(el)
    }
    return () => observador.disconnect()
  }, [chave])
  return ativa
}

// Duas pílulas inclinadas em azul-lavanda: a marca do app.
// O degradê precisa de id próprio: a cópia da lateral fica escondida no celular,
// e um degradê dentro de um elemento escondido não pinta.
function Marca({ className = 'h-9 w-14' }: { className?: string }) {
  const id = useId()
  return (
    <svg viewBox="0 0 56 36" className={className} aria-hidden>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#e6eaff" />
          <stop offset="100%" stopColor="#8f9cff" />
        </linearGradient>
      </defs>
      <rect x="4" y="9" width="30" height="15" rx="7.5" transform="rotate(-38 19 16.5)" fill={`url(#${id})`} opacity="0.85" />
      <rect x="22" y="12" width="30" height="15" rx="7.5" transform="rotate(-38 37 19.5)" fill={`url(#${id})`} />
    </svg>
  )
}

function SeletorMes({ mes, meses, aoTrocarMes, className = '' }: Props & { className?: string }) {
  if (!mes) return null
  return (
    <select value={mes} onChange={(e) => aoTrocarMes(e.target.value)} aria-label="Mês" className={`campo ${className}`}>
      {meses.map((m) => (
        <option key={m} value={m}>
          {mesPorExtenso(m)}
        </option>
      ))}
    </select>
  )
}

export function Lateral(props: Props) {
  const ativa = useSecaoAtiva(props.mes)

  return (
    <>
      {/* Desktop: barra lateral fixa */}
      <aside className="vidro sticky top-5 hidden h-[calc(100vh-2.5rem)] max-h-[60rem] w-60 shrink-0 flex-col p-5 lg:flex">
        <Marca className="mt-2 ml-2 h-10 w-16" />
        <p className="sr-only">Organizador de Gastos</p>
        <nav aria-label="Seções" className="mt-12 space-y-1.5">
          {SECOES.map((s) => (
            <a
              key={s.id}
              href={`#${s.id}`}
              aria-current={ativa === s.id ? 'location' : undefined}
              className={`flex items-center gap-3.5 rounded-[14px] px-4 py-3 text-[15px] transition-colors ${
                ativa === s.id
                  ? 'bg-vidro-forte font-semibold text-tinta shadow-[inset_0_1px_0_rgb(255_255_255/0.2)]'
                  : 'text-tinta-2 hover:bg-vidro hover:text-tinta'
              }`}
            >
              <Icone nome={s.icone} className="h-5 w-5" />
              {s.titulo}
            </a>
          ))}
        </nav>

        <div className="vidro-interno mt-auto p-4">
          <p className="flex items-center gap-2 text-[15px] font-semibold">
            <Icone nome="calendario" className="h-4 w-4 text-lavanda" />
            Mês em análise
          </p>
          <p className="mt-0.5 text-[13px] text-tinta-2">Troque para ver outro mês</p>
          <SeletorMes {...props} className="mt-3 w-full" />
        </div>
      </aside>

      {/* Celular e tablet: barra no topo. Abaixo de 640px o seletor desce para uma segunda linha. */}
      <header className="vidro sticky top-3 z-10 flex flex-wrap items-center gap-x-3 gap-y-2.5 px-4 py-3 lg:hidden">
        <Marca className="h-7 w-11" />
        <p className="mr-auto font-semibold">Organizador de Gastos</p>
        <SeletorMes {...props} className="order-last w-full sm:order-none sm:w-auto" />
        <a href="#importar" className="botao h-11 w-11 px-0" aria-label="Importar extratos">
          <Icone nome="enviar" className="h-4 w-4" />
        </a>
      </header>
    </>
  )
}
