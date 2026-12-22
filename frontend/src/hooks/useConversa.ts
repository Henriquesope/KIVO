import { useRef, useState } from 'react'
import { perguntar } from '../services/conversa'

export interface Consulta {
  nome: string
  estado: 'fazendo' | 'ok' | 'falhou'
}

export interface Fala {
  id: number
  papel: 'pessoa' | 'kivo'
  texto: string
  consultas: Consulta[]
  erro?: string
  segundos?: number
  /** Valores que a resposta cita e nenhuma consulta devolveu. */
  semOrigem?: number[]
}

const MAXIMO_ENVIADO = 20

// Fica no App, e não na tela do chat: trocar de aba não apaga a conversa nem corta a resposta.
export function useConversa() {
  const [falas, setFalas] = useState<Fala[]>([])
  const [respondendo, setRespondendo] = useState(false)
  const controle = useRef<AbortController | null>(null)
  const proximoId = useRef(1)

  async function enviar(texto: string, anteriores = falas) {
    const pergunta = texto.trim()
    if (!pergunta || respondendo) return
    const minha: Fala = { id: proximoId.current++, papel: 'pessoa', texto: pergunta, consultas: [] }
    const id = proximoId.current++
    setFalas([...anteriores, minha, { id, papel: 'kivo', texto: '', consultas: [] }])
    setRespondendo(true)
    const mudar = (como: (f: Fala) => Partial<Fala>) =>
      setFalas((todas) => todas.map((f) => (f.id === id ? { ...f, ...como(f) } : f)))

    const aborto = (controle.current = new AbortController())
    // Pergunta sem resposta fica de fora: o modelo não deve responder duas de uma vez.
    const historico = [...anteriores.filter((f, i) => f.texto && !anteriores[i + 1]?.erro && !f.erro), minha]
      .slice(-MAXIMO_ENVIADO)
      .map(({ papel, texto }) => ({ papel, texto: texto.slice(0, 4000) }))
    try {
      for await (const e of perguntar(historico, aborto.signal)) {
        if (e.tipo === 'texto') mudar((f) => ({ texto: f.texto + e.texto }))
        else if (e.tipo === 'ferramenta')
          mudar((f) => ({ consultas: [...f.consultas, { nome: e.nome, estado: 'fazendo' }] }))
        else if (e.tipo === 'resultado')
          mudar((f) => {
            const i = f.consultas.findIndex((c) => c.nome === e.nome && c.estado === 'fazendo')
            return { consultas: f.consultas.map((c, j) => (j === i ? { ...c, estado: e.ok ? 'ok' : 'falhou' } : c)) }
          })
        else if (e.tipo === 'erro') mudar(() => ({ erro: e.mensagem }))
        else mudar(() => ({ segundos: e.milissegundos / 1000, semOrigem: e.sem_origem }))
      }
    } catch (erro) {
      const parou = aborto.signal.aborted
      mudar(() => ({ erro: parou ? 'Resposta interrompida.' : erro instanceof Error ? erro.message : 'Erro inesperado.' }))
    } finally {
      setRespondendo(false)
    }
  }

  function tentarDeNovo() {
    const ultima = falas.findLastIndex((f) => f.papel === 'pessoa')
    if (ultima >= 0) enviar(falas[ultima].texto, falas.slice(0, ultima))
  }

  return {
    falas,
    respondendo,
    enviar: (texto: string) => enviar(texto),
    tentarDeNovo,
    parar: () => controle.current?.abort(),
    limpar: () => {
      controle.current?.abort()
      setFalas([])
    },
  }
}
