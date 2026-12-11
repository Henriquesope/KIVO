import type { ReactNode } from 'react'
import { useContagem } from '../hooks/useContagem'
import { indicadores, type Comparacao } from '../indicadores'
import { reais } from '../formatar'
import type { Resumo, Transacao } from '../types'
import { Icone, type NomeIcone } from './Icone'
import { Minigrafico } from './Minigrafico'
import { Painel } from './Painel'
import { cor as token } from '../tokens'

interface Props {
  ordem: number
  resumo: Resumo
  transacoes: Transacao[]
  transacoesAnteriores?: Transacao[]
}

// Variação contra o mês anterior. Em gasto, subir é ruim: subida em âmbar, queda em verde.
// Quando a comparação não é justa (mês anterior parcial, mês atual pela metade), diz isso em vez de um número.
function Variacao({ comparacao }: { comparacao: Comparacao }) {
  if (comparacao.tipo !== 'pct') {
    const texto = {
      'sem-anterior': 'sem mês anterior',
      'anterior-incompleto': 'mês anterior incompleto',
      'atual-em-andamento': 'mês em andamento',
    }[comparacao.tipo]
    return <p className="text-sm text-tinta-2">{texto}</p>
  }
  const pct = comparacao.valor
  const subiu = pct > 0
  return (
    <p
      className={`flex items-center gap-1 text-sm font-medium ${subiu ? 'text-aviso' : 'text-positivo'}`}
      title="Comparado com o mês anterior"
    >
      <Icone nome={subiu ? 'subir' : 'descer'} className="h-3.5 w-3.5" />
      {subiu ? '+' : ''}
      {pct.toLocaleString('pt-BR')}%<span className="sr-only"> em relação ao mês anterior</span>
    </p>
  )
}

interface CardProps {
  ordem: number
  icone: NomeIcone
  titulo: string
  valor: string
  rodape: ReactNode
  serie: number[]
  cor: string
}

function Card({ ordem, icone, titulo, valor, rodape, serie, cor }: CardProps) {
  return (
    <Painel as="div" ordem={ordem} className="relative overflow-hidden p-5">
      <div className="flex items-center gap-3">
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-vidro-forte">
          <Icone nome={icone} className="h-[18px] w-[18px]" />
        </span>
        <p className="truncate text-[15px] text-tinta-2">{titulo}</p>
      </div>
      <p className="relative z-[1] mt-4 truncate text-[1.75rem] leading-tight font-semibold tracking-[-0.02em]">{valor}</p>
      {/* O rodapé ocupa a esquerda e o minigráfico a direita, sem um passar por cima do outro. */}
      <div className="relative z-[1] mt-2 max-w-[60%]">{rodape}</div>
      <Minigrafico valores={serie} cor={cor} className="absolute right-0 bottom-0 h-14 w-[38%]" />
    </Painel>
  )
}

export function CardsResumo({ ordem, resumo, transacoes, transacoesAnteriores }: Props) {
  const ind = indicadores(resumo, transacoes, transacoesAnteriores)
  const total = useContagem(ind.total)
  const quantidade = useContagem(ind.quantidade)
  const media = useContagem(ind.mediaPorDia)

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Card
        ordem={ordem + 0}
        icone="tendencia"
        titulo="Total gasto"
        valor={reais(total)}
        rodape={<Variacao comparacao={ind.variacaoTotal} />}
        serie={ind.serieTotal}
        cor={token('spark-1')}
      />
      <Card
        ordem={ordem + 1}
        icone="etiqueta"
        titulo="Maior categoria"
        valor={ind.maior?.categoria ?? '—'}
        rodape={
          <p className="text-sm text-tinta-2">
            {ind.maior ? `${reais(ind.maior.valor)} · ${ind.maior.pct}%` : 'nenhum gasto'}
          </p>
        }
        serie={ind.serieMaior}
        cor={token('spark-2')}
      />
      <Card
        ordem={ordem + 2}
        icone="recibo"
        titulo="Transações"
        valor={String(Math.round(quantidade))}
        rodape={
          <p className="text-sm text-tinta-2">
            {ind.saidas} saídas · {ind.entradas} entradas
          </p>
        }
        serie={ind.serieQuantidade}
        cor={token('spark-1')}
      />
      <Card
        ordem={ordem + 3}
        icone="calendario"
        titulo="Média por dia"
        valor={reais(media)}
        rodape={<Variacao comparacao={ind.variacaoMedia} />}
        serie={ind.seriePorDia}
        cor={token('positivo')}
      />
    </div>
  )
}
