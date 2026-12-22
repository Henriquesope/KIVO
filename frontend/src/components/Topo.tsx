import { mesPorExtenso } from '../formatar'
import type { Tela } from '../hooks/useTela'
import { Icone } from './Icone'

const TELAS: { id: Tela; titulo: string }[] = [
  { id: 'resumo', titulo: 'Resumo' },
  { id: 'analises', titulo: 'Análises' },
  { id: 'trabalho', titulo: 'Trabalho' },
  { id: 'conversar', titulo: 'Conversar' },
]

export function Marca({ className = 'h-6 w-8' }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 24" className={className} fill="currentColor" aria-hidden>
      <rect x="0" y="7" width="20" height="10" rx="5" transform="rotate(-52 10 12)" opacity="0.5" />
      <rect x="12" y="8" width="20" height="10" rx="5" transform="rotate(-52 22 13)" />
    </svg>
  )
}

interface Props {
  tela: Tela
  mes?: string
  meses: string[]
  demo: boolean
  empreende: boolean
  nome: string
  importando: boolean
  aoTrocarMes: (mes: string) => void
  aoImportar: () => void
}

export function Topo({ tela, mes, meses, demo, empreende, nome, importando, aoTrocarMes, aoImportar }: Props) {
  const telas = TELAS.filter((t) => empreende || t.id !== 'trabalho')
  return (
    <header className="sticky top-0 z-20 border-b border-linha bg-fundo/85 backdrop-blur-xl">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5 sm:px-6">
        <a href="#/resumo" className="flex min-h-11 items-center gap-2 text-destaque">
          <Marca />
          <span className={`text-[1.0625rem] font-semibold tracking-[-0.01em] text-tinta ${demo ? '' : 'sr-only sm:not-sr-only'}`}>Kivo</span>
          {demo && <span className="text-sm text-tinta-2">Demo</span>}
        </a>

        <nav aria-label="Telas" className="order-last flex w-full rounded-full bg-suave p-1 md:order-none md:mx-auto md:w-auto">
          {telas.map((t) => (
            <a
              key={t.id}
              href={`#/${t.id}`}
              aria-current={tela === t.id ? 'page' : undefined}
              className={`flex min-h-9 flex-auto items-center justify-center rounded-full px-2 sm:px-5 text-[0.9375rem] transition-colors duration-150 ${
                tela === t.id ? 'bg-folha font-medium text-tinta' : 'text-tinta-2 hover:text-tinta'
              }`}
            >
              {t.titulo}
            </a>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2 md:ml-0">
          {mes && (tela === 'resumo' || tela === 'analises') && (
            <select value={mes} onChange={(e) => aoTrocarMes(e.target.value)} aria-label="Mês" className="campo">
              {meses.map((m) => (
                <option key={m} value={m}>
                  {mesPorExtenso(m).replace(' de ', ' ')}
                </option>
              ))}
            </select>
          )}
          {mes && tela !== 'conta' && (
            <button type="button" onClick={aoImportar} aria-expanded={importando} className="botao-quieto px-3 sm:px-4">
              <Icone nome="enviar" className="h-4.5 w-4.5" />
              <span className="sr-only sm:not-sr-only">Importar</span>
            </button>
          )}
          {!demo && (
            <a
              href="#/conta"
              aria-label={`Conta de ${nome}`}
              aria-current={tela === 'conta' ? 'page' : undefined}
              className={`botao-quieto w-11 px-0 ${tela === 'conta' ? 'ring-2 ring-destaque' : ''}`}
            >
              <Icone nome="pessoa" className="h-5 w-5" />
            </a>
          )}
        </div>
      </div>
    </header>
  )
}
