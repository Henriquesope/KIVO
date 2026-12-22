import { useEffect, useState } from 'react'
import { api, aoPerderSessao, ErroApi } from '../services/api'
import type { Conta, EstadoApp } from '../types'

export type Sessao =
  | { etapa: 'carregando' }
  | { etapa: 'erro'; mensagem: string }
  | { etapa: 'fora'; app: EstadoApp; aviso?: string }
  | { etapa: 'dentro'; app: EstadoApp; conta: Conta }

export function useSessao() {
  const [sessao, setSessao] = useState<Sessao>({ etapa: 'carregando' })

  async function abrir() {
    try {
      const app = await api.estado()
      try {
        setSessao({ etapa: 'dentro', app, conta: await api.conta() })
      } catch (e) {
        if (!(e instanceof ErroApi) || e.status !== 401) throw e
        setSessao({ etapa: 'fora', app })
      }
    } catch (e) {
      setSessao({ etapa: 'erro', mensagem: e instanceof Error ? e.message : 'Erro inesperado.' })
    }
  }

  useEffect(() => {
    // A sessão está no servidor (sistema externo); o estado muda depois do await.
    // eslint-disable-next-line react/set-state-in-effect
    abrir()
    // Sessão vencida ou encerrada em outro lugar: volta para a entrada em vez de mostrar erros soltos.
    return aoPerderSessao(() =>
      setSessao((s) => (s.etapa === 'dentro' ? { etapa: 'fora', app: s.app, aviso: 'Sua sessão terminou. Entre de novo.' } : s)),
    )
  }, [])

  const entrou = (conta: Conta) =>
    setSessao((s) => ('app' in s ? { etapa: 'dentro', app: { ...s.app, dados_antigos: false }, conta } : s))
  const saiu = (aviso?: string) => {
    window.location.hash = ''
    setSessao((s) => ('app' in s ? { etapa: 'fora', app: s.app, aviso } : s))
  }
  return { sessao, abrir, entrou, saiu }
}
