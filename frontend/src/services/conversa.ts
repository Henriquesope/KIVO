import { abrir, comJson } from './api'

export type Evento =
  | { tipo: 'ferramenta'; nome: string; argumentos: Record<string, unknown> }
  | { tipo: 'resultado'; nome: string; ok: boolean }
  | { tipo: 'texto'; texto: string }
  | { tipo: 'fim'; passos: number; tokens_entrada: number; tokens_saida: number; milissegundos: number; sem_origem: number[] }
  | { tipo: 'erro'; mensagem: string }

/** Junta os pedaços da rede e devolve só eventos completos; um evento pode chegar cortado ao meio. */
export function criarLeitor() {
  let resto = ''
  return (pedaco: string): Evento[] => {
    const blocos = (resto + pedaco).split('\n\n')
    resto = blocos.pop() ?? ''
    return blocos.filter((b) => b.startsWith('data: ')).map((b) => JSON.parse(b.slice(6)) as Evento)
  }
}

export async function* perguntar(
  mensagens: { papel: 'pessoa' | 'kivo'; texto: string }[],
  signal: AbortSignal,
): AsyncGenerator<Evento> {
  const resposta = await abrir('/conversa', { ...comJson({ mensagens }), signal })
  const leitor = resposta.body!.pipeThrough(new TextDecoderStream()).getReader()
  const ler = criarLeitor()
  for (;;) {
    const { done, value } = await leitor.read()
    if (done) return
    yield* ler(value)
  }
}
