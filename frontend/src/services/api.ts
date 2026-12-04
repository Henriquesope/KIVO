import type { Recorrentes, ResultadoEnvio, Resumo, Transacao } from '../types'

const BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export class ErroApi extends Error {
  status: number

  constructor(mensagem: string, status: number) {
    super(mensagem)
    this.status = status
  }
}

// FastAPI devolve "detail" como texto (HTTPException) ou como lista (erro de validação 422).
function mensagemDoErro(corpo: unknown, status: number): string {
  const detail = (corpo as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join('; ')
  return `A API respondeu com erro ${status}.`
}

async function pedir<T>(caminho: string, opcoes?: RequestInit): Promise<T> {
  let resposta: Response
  try {
    resposta = await fetch(`${BASE}${caminho}`, opcoes)
  } catch {
    throw new ErroApi(`Não consegui falar com a API em ${BASE}. O back-end está rodando?`, 0)
  }
  if (!resposta.ok) {
    const corpo = await resposta.json().catch(() => null)
    throw new ErroApi(mensagemDoErro(corpo, resposta.status), resposta.status)
  }
  return resposta.json() as Promise<T>
}

const comMes = (mes?: string) => (mes ? `?mes=${encodeURIComponent(mes)}` : '')

export const api = {
  categorias: () => pedir<string[]>('/categorias'),
  resumo: (mes?: string) => pedir<Resumo>(`/resumo${comMes(mes)}`),
  transacoes: (mes?: string) => pedir<Transacao[]>(`/transacoes${comMes(mes)}`),
  recorrentes: (mes?: string) => pedir<Recorrentes>(`/recorrentes${comMes(mes)}`),

  enviarExtrato(arquivo: File) {
    const corpo = new FormData()
    corpo.append('arquivo', arquivo)
    return pedir<ResultadoEnvio>('/extratos', { method: 'POST', body: corpo })
  },

  corrigirCategoria(id: number, categoria: string) {
    return pedir<Transacao>(`/transacoes/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ categoria }),
    })
  },
}
