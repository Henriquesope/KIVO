import { useEffect, useMemo, useRef, useState } from 'react'
import { Assinaturas } from './components/Assinaturas'
import { CardsResumo } from './components/CardsResumo'
import { GraficoCategorias } from './components/GraficoCategorias'
import { GraficoEvolucao } from './components/GraficoEvolucao'
import { TabelaTransacoes } from './components/TabelaTransacoes'
import { Upload } from './components/Upload'
import { coresPorCategoria } from './cores'
import { mesPorExtenso } from './formatar'
import { api, ErroApi } from './services/api'
import type { Recorrentes, Resumo, Transacao } from './types'

interface Dados {
  resumo: Resumo
  transacoes: Transacao[]
  recorrentes: Recorrentes
}

type Estado = 'carregando' | 'vazio' | 'pronto' | 'erro'

const mensagem = (erro: unknown) => (erro instanceof Error ? erro.message : 'Erro inesperado.')

function Esqueleto() {
  const bloco = 'animate-pulse rounded-xl bg-linha'
  return (
    <div className="space-y-4" aria-label="Carregando">
      <div className="grid gap-4 sm:grid-cols-3">
        <div className={`${bloco} h-28`} />
        <div className={`${bloco} h-28`} />
        <div className={`${bloco} h-28`} />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className={`${bloco} h-72`} />
        <div className={`${bloco} h-72`} />
      </div>
    </div>
  )
}

export default function App() {
  const [estado, setEstado] = useState<Estado>('carregando')
  const [dados, setDados] = useState<Dados | null>(null)
  const [categorias, setCategorias] = useState<string[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [atualizando, setAtualizando] = useState(false)
  const pedido = useRef(0)

  async function carregar(mes?: string) {
    const meu = ++pedido.current // descarta respostas de um mês que já foi trocado
    setAtualizando(true)
    setErro(null)
    try {
      if (categorias.length === 0) setCategorias(await api.categorias())
      const resumo = await api.resumo(mes)
      const [transacoes, recorrentes] = await Promise.all([
        api.transacoes(resumo.mes),
        api.recorrentes(resumo.mes),
      ])
      if (meu !== pedido.current) return
      setDados({ resumo, transacoes, recorrentes })
      setEstado('pronto')
    } catch (e) {
      if (meu !== pedido.current) return
      if (e instanceof ErroApi && e.status === 404) {
        setDados(null)
        setEstado('vazio')
      } else {
        setErro(mensagem(e))
        setEstado((atual) => (atual === 'pronto' ? atual : 'erro'))
      }
    } finally {
      if (meu === pedido.current) setAtualizando(false)
    }
  }

  useEffect(() => {
    carregar()
  }, [])

  async function corrigir(id: number, categoria: string) {
    try {
      await api.corrigirCategoria(id, categoria)
      await carregar(dados?.resumo.mes)
    } catch (e) {
      setErro(mensagem(e))
    }
  }

  const cores = useMemo(() => coresPorCategoria(dados?.resumo.evolucao ?? []), [dados?.resumo.evolucao])
  const meses = useMemo(() => {
    if (!dados) return []
    const todos = new Set(dados.resumo.evolucao.map((m) => m.mes))
    todos.add(dados.resumo.mes)
    return [...todos].sort().reverse()
  }, [dados])

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6 sm:py-8">
      <header className="flex flex-wrap items-center gap-3">
        <div className="mr-auto">
          <h1 className="text-2xl font-semibold">Organizador de Gastos</h1>
          {dados && <p className="text-sm text-tinta-2 first-letter:uppercase">{mesPorExtenso(dados.resumo.mes)}</p>}
        </div>
        {dados && (
          <select
            value={dados.resumo.mes}
            onChange={(e) => carregar(e.target.value)}
            aria-label="Mês"
            className="rounded-lg border border-linha bg-superficie px-3 py-2 text-sm"
          >
            {meses.map((m) => (
              <option key={m} value={m}>
                {mesPorExtenso(m)}
              </option>
            ))}
          </select>
        )}
      </header>

      {erro && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-lg border border-critico bg-red-50 px-4 py-3 text-sm">
          <span aria-hidden>✕</span>
          <span className="mr-auto">{erro}</span>
          <button type="button" onClick={() => carregar(dados?.resumo.mes)} className="font-medium underline">
            Tentar de novo
          </button>
        </div>
      )}

      {estado === 'carregando' && <Esqueleto />}

      {estado === 'vazio' && (
        <p className="text-tinta-2">
          Ainda não há nenhum gasto salvo. Envie os extratos em CSV exportados do banco para começar.
        </p>
      )}

      {/* Um Upload só para os dois estados: assim o resultado do envio continua na tela
          quando o app sai do estado vazio. */}
      {(estado === 'vazio' || estado === 'pronto') && (
        <Upload aoEnviar={() => carregar(dados?.resumo.mes)} destaque={estado === 'vazio'} />
      )}

      {estado === 'pronto' && dados && (
        <>
          <main className={`space-y-4 transition-opacity ${atualizando ? 'opacity-60' : ''}`}>
            <CardsResumo resumo={dados.resumo} transacoes={dados.transacoes} />
            <div className="grid gap-4 lg:grid-cols-2">
              <GraficoCategorias
                porCategoria={dados.resumo.por_categoria}
                total={dados.resumo.total}
                cores={cores}
              />
              <GraficoEvolucao evolucao={dados.resumo.evolucao} mesSelecionado={dados.resumo.mes} />
            </div>
            <Assinaturas recorrentes={dados.recorrentes} />
            <TabelaTransacoes transacoes={dados.transacoes} categorias={categorias} aoCorrigir={corrigir} />
          </main>
        </>
      )}
    </div>
  )
}
