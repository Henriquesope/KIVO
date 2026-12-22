import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ErroApi } from '../services/api'
import type { Previsao, Recorrentes, RelatorioAnomalias, Resumo, Transacao, Variacao } from '../types'

export interface Dados {
  resumo: Resumo
  transacoes: Transacao[]
  /** Do mês anterior, só para saber quantos dias o extrato dele cobre. */
  transacoesAnteriores?: Transacao[]
  recorrentes: Recorrentes
  relatorio: RelatorioAnomalias
  previsao: Previsao
  variacao: Variacao
}

export type Estado = 'carregando' | 'vazio' | 'pronto' | 'erro'

const mensagem = (erro: unknown) => (erro instanceof Error ? erro.message : 'Erro inesperado.')

// Tudo o que vem da API para um mês: carregar, trocar de mês e corrigir categoria.
export function useDadosDoMes() {
  const [estado, setEstado] = useState<Estado>('carregando')
  const [dados, setDados] = useState<Dados | null>(null)
  const [categorias, setCategorias] = useState<string[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [atualizando, setAtualizando] = useState(false)
  const pedido = useRef(0)

  // `silencioso` recarrega sem sinalizar carregamento: usado depois de corrigir uma categoria.
  async function carregar(mes?: string, silencioso = false) {
    const meu = ++pedido.current // descarta respostas de um mês que já foi trocado
    if (!silencioso) setAtualizando(true)
    try {
      if (categorias.length === 0) setCategorias(await api.categorias())
      const resumo = await api.resumo(mes)
      const indice = resumo.evolucao.findIndex((m) => m.mes === resumo.mes)
      const mesAnterior = indice > 0 ? resumo.evolucao[indice - 1].mes : undefined
      const [transacoes, recorrentes, transacoesAnteriores, relatorio, previsao, variacao] = await Promise.all([
        api.transacoes(resumo.mes),
        api.recorrentes(resumo.mes),
        mesAnterior ? api.transacoes(mesAnterior) : Promise.resolve(undefined),
        api.anomalias(resumo.mes),
        api.previsao(resumo.mes),
        api.variacao(resumo.mes),
      ])
      if (meu !== pedido.current) return
      setDados({ resumo, transacoes, transacoesAnteriores, recorrentes, relatorio, previsao, variacao })
      setEstado('pronto')
      setErro(null) // o aviso de erro só sai quando um carregamento dá certo
    } catch (e) {
      if (meu !== pedido.current) return
      if (e instanceof ErroApi && e.status === 404) {
        setDados(null)
        setEstado('vazio')
        setErro(null)
      } else {
        setErro(mensagem(e))
        setEstado((atual) => (atual === 'pronto' ? atual : 'erro'))
      }
    } finally {
      if (meu === pedido.current) setAtualizando(false)
    }
  }

  useEffect(() => {
    // Só no primeiro carregamento; depois quem chama `carregar` é a interface.
    // O efeito sincroniza com a API (sistema externo): os dados chegam depois do await, não em cascata.
    // eslint-disable-next-line react/set-state-in-effect
    carregar()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // A linha muda na hora; o resumo do mês se atualiza em segundo plano.
  // Devolve se salvou: o erro aparece na própria linha, não no topo da página.
  async function corrigir(id: number, categoria: string): Promise<boolean> {
    const mes = dados?.resumo.mes
    const antes = dados?.transacoes.find((t) => t.id === id)
    const trocarLinha = (nova: Partial<Transacao>) =>
      setDados((d) => d && { ...d, transacoes: d.transacoes.map((t) => (t.id === id ? { ...t, ...nova } : t)) })

    trocarLinha({ categoria, corrigida: true })
    try {
      await api.corrigirCategoria(id, categoria)
    } catch {
      if (antes) trocarLinha({ categoria: antes.categoria, corrigida: antes.corrigida })
      return false
    }
    await carregar(mes, true)
    return true
  }

  const meses = useMemo(() => {
    if (!dados) return []
    const todos = new Set(dados.resumo.evolucao.map((m) => m.mes))
    todos.add(dados.resumo.mes)
    return [...todos].sort().reverse()
  }, [dados])

  return { estado, dados, categorias, erro, atualizando, meses, carregar, corrigir }
}
