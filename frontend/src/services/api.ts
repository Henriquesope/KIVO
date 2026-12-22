import type {
  Aviso,
  Conta,
  EstadoApp,
  NovoRecebimento,
  PainelRecebimentos,
  Perfil,
  Previsao,
  RascunhoRecebimento,
  Recorrentes,
  RelatorioAnomalias,
  ResultadoAviso,
  ResultadoEnvio,
  Resumo,
  Simulacao,
  Transacao,
  Variacao,
} from '../types'

// O Vite repassa para a API (vite.config.ts).
const BASE = '/api'

let perdeuSessao = () => {}
/** Avisa quando a API responde que não há mais sessão. Devolve como parar de avisar. */
export function aoPerderSessao(avisar: () => void) {
  perdeuSessao = avisar
  return () => {
    perdeuSessao = () => {}
  }
}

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

// Resposta crua, já com os erros traduzidos: o chat lê o corpo aos poucos.
export async function abrir(caminho: string, opcoes?: RequestInit): Promise<Response> {
  let resposta: Response
  try {
    resposta = await fetch(`${BASE}${caminho}`, opcoes)
  } catch (erro) {
    if (opcoes?.signal?.aborted) throw erro
    throw new ErroApi('Não consegui falar com a Kivo. O app ainda está rodando no terminal?', 0)
  }
  if (!resposta.ok) {
    if (resposta.status === 401) perdeuSessao()
    const corpo = await resposta.json().catch(() => null)
    throw new ErroApi(mensagemDoErro(corpo, resposta.status), resposta.status)
  }
  return resposta
}

const pedir = async <T>(caminho: string, opcoes?: RequestInit) => (await abrir(caminho, opcoes)).json() as Promise<T>

export const comJson = (corpo: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(corpo),
})

const semResposta = async (caminho: string, opcoes?: RequestInit) => void (await abrir(caminho, opcoes))

const comMes = (mes?: string) => (mes ? `?mes=${encodeURIComponent(mes)}` : '')

export const api = {
  categorias: () => pedir<string[]>('/categorias'),
  resumo: (mes?: string) => pedir<Resumo>(`/resumo${comMes(mes)}`),
  transacoes: (mes?: string) => pedir<Transacao[]>(`/transacoes${comMes(mes)}`),
  recorrentes: (mes?: string) => pedir<Recorrentes>(`/recorrentes${comMes(mes)}`),

  conta: () => pedir<Conta>('/conta'),
  criarConta: (nome: string, email: string, senha: string) => pedir<Conta>('/conta', comJson({ nome, email, senha })),
  entrar: (email: string, senha: string) => pedir<Conta>('/sessao', comJson({ email, senha })),
  sair: () => semResposta('/sessao', { method: 'DELETE' }),
  salvarPerfil: (perfil: Perfil) => pedir<Conta>('/conta/perfil', { ...comJson(perfil), method: 'PUT' }),
  trocarSenha: (atual: string, nova: string) => semResposta('/conta/senha', comJson({ atual, nova })),
  apagarConta: (senha: string) => semResposta('/conta/apagar', comJson({ senha })),

  recebimentos: () => pedir<PainelRecebimentos>('/recebimentos'),
  lerFrase: (frase: string) => pedir<RascunhoRecebimento>('/recebimentos/ler', comJson({ frase })),
  criarRecebimento: (dados: NovoRecebimento) => pedir<PainelRecebimentos>('/recebimentos', comJson(dados)),
  editarRecebimento: (id: number, dados: NovoRecebimento) =>
    pedir<PainelRecebimentos>(`/recebimentos/${id}`, { ...comJson(dados), method: 'PUT' }),
  apagarRecebimento: (id: number) => pedir<PainelRecebimentos>(`/recebimentos/${id}`, { method: 'DELETE' }),
  receber: (id: number, transacao?: number) =>
    pedir<PainelRecebimentos>(`/recebimentos/${id}/receber`, comJson({ transacao })),
  recusarPagamento: (id: number, transacao: number) =>
    pedir<PainelRecebimentos>(`/recebimentos/${id}/recusar`, comJson({ transacao })),
  reabrirRecebimento: (id: number) => pedir<PainelRecebimentos>(`/recebimentos/${id}/reabrir`, { method: 'POST' }),

  estado: () => pedir<EstadoApp>('/estado'),
  anomalias: (mes?: string) => pedir<RelatorioAnomalias>(`/anomalias${comMes(mes)}`),
  previsao: (mes?: string) => pedir<Previsao>(`/previsao${comMes(mes)}`),
  variacao: (mes?: string) => pedir<Variacao>(`/variacao${comMes(mes)}`),
  aviso: (mes?: string) => pedir<Aviso>(`/avisos${comMes(mes)}`),
  enviarAviso: (mes?: string, reenviar = false) => pedir<ResultadoAviso>('/avisos', comJson({ mes, reenviar })),
  simular: (mes: string, cortes: Record<string, number>, cancelar: string[], signal?: AbortSignal) =>
    pedir<Simulacao>('/simulacao', { ...comJson({ mes, cortes, cancelar }), signal }),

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
