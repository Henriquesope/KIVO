import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { Icone } from '../components/Icone'
import { reais } from '../formatar'
import type { Fala, useConversa } from '../hooks/useConversa'
import { formatar, type Trecho } from '../textoFormatado'

const SUGESTOES = [
  'Por que gastei mais neste mês do que no anterior?',
  'Tem alguma cobrança estranha?',
  'Quanto devo gastar no mês que vem?',
  'Quanto sobra por ano se eu cortar 20% de Alimentação?',
]

const CONSULTAS: Record<string, string> = {
  resumo_do_mes: 'resumo do mês',
  gasto_por_mes: 'histórico mensal',
  buscar_transacoes: 'transações',
  listar_recorrentes: 'cobranças recorrentes',
  detectar_anomalias: 'gastos fora do padrão',
  prever_proximo_mes: 'previsão',
  explicar_variacao: 'comparação entre meses',
  simular_economia: 'simulação de economia',
  listar_recebimentos: 'trabalhos a receber',
  previsualizar_aviso: 'aviso por e-mail',
}

const Linha = ({ trechos }: { trechos: Trecho[] }) =>
  trechos.map((t, i) => (t.negrito ? <strong key={i} className="font-semibold">{t.texto}</strong> : t.texto))

function Resposta({ fala, ativa, aoTentar }: { fala: Fala; ativa: boolean; aoTentar?: () => void }) {
  const fazendo = fala.consultas.some((c) => c.estado === 'fazendo')
  return (
    <div className="max-w-[42rem]">
      {fala.consultas.length > 0 && (
        <p className={`mb-2 text-sm text-tinta-2 ${fazendo ? 'pensando' : ''}`}>
          {fazendo ? 'Consultando ' : 'Consultou '}
          {[...new Set(fala.consultas.map((c) => CONSULTAS[c.nome] ?? c.nome))].join(', ')}
          {!ativa && fala.segundos !== undefined && ` em ${fala.segundos.toLocaleString('pt-BR', { maximumFractionDigits: 1 })} s`}
        </p>
      )}
      {!fala.texto && ativa && !fazendo && <p className="pensando text-tinta-2">Pensando…</p>}
      <div className="space-y-3 text-[1.0625rem] leading-relaxed">
        {formatar(fala.texto).map((b, i) =>
          b.tipo === 'lista' ? (
            <ul key={i} className="list-disc space-y-1.5 pl-5 marker:text-tinta-2">
              {b.itens.map((item, j) => (
                <li key={j}><Linha trechos={item} /></li>
              ))}
            </ul>
          ) : (
            <p key={i}><Linha trechos={b.trechos} /></p>
          ),
        )}
      </div>
      {!!fala.semOrigem?.length && (
        <p className="mt-3 flex items-start gap-2 text-[0.9375rem] text-acima">
          <Icone nome="alerta" className="mt-0.5 h-4.5 w-4.5 shrink-0" />
          Confira {fala.semOrigem.map(reais).join(', ')}: não encontrei esse valor nos dados consultados.
        </p>
      )}
      {fala.erro && (
        <p role="alert" className="mt-2 text-[0.9375rem] text-critico">
          {fala.erro}{' '}
          {aoTentar && <button type="button" onClick={aoTentar} className="link">Tentar de novo</button>}
        </p>
      )}
    </div>
  )
}

interface Props {
  conversa: ReturnType<typeof useConversa>
  ligado: boolean
  empreende: boolean
}

export function Conversar({ conversa, ligado, empreende }: Props) {
  const { falas, respondendo, enviar, parar, limpar, tentarDeNovo } = conversa
  const [texto, setTexto] = useState('')
  const fim = useRef<HTMLDivElement>(null)

  // Acompanha a resposta só se a pessoa já estava no fim: quem subiu para reler não é puxado de volta.
  useEffect(() => {
    const sobra = document.documentElement.scrollHeight - window.innerHeight - window.scrollY
    if (falas.length && sobra < 240) fim.current?.scrollIntoView({ block: 'end' })
  }, [falas])

  function mandar(pergunta: string) {
    if (!pergunta.trim() || respondendo) return
    setTexto('')
    enviar(pergunta)
    requestAnimationFrame(() => fim.current?.scrollIntoView({ block: 'end' }))
  }

  function tecla(e: KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      mandar(texto)
    }
  }

  if (!ligado)
    return (
      <div className="mx-auto max-w-xl py-16">
        <h1 className="text-3xl font-semibold tracking-[-0.025em]">O chat está desligado</h1>
        <p className="mt-3 text-tinta-2">
          Ele precisa de uma chave do Gemini. Coloque <code className="text-tinta">GEMINI_API_KEY</code> no arquivo backend/.env e
          reinicie a API. O resto do app funciona sem isso.
        </p>
      </div>
    )

  return (
    <div className="mx-auto flex min-h-[calc(100dvh-12rem)] max-w-3xl flex-col md:min-h-[calc(100dvh-9rem)]">
      {falas.length === 0 ? (
        <div className="my-auto pb-8">
          <h1 className="text-3xl font-semibold tracking-[-0.025em] text-balance sm:text-4xl">O que você quer saber sobre seus gastos?</h1>
          <ul className="mt-6 divide-y divide-linha border-y border-linha">
            {(empreende ? [...SUGESTOES.slice(0, 3), 'Quanto tenho a receber e quem está atrasado?'] : SUGESTOES).map((s) => (
              <li key={s}>
                <button type="button" onClick={() => mandar(s)} className="group flex min-h-13 w-full cursor-pointer items-center justify-between gap-4 py-2.5 text-left hover:text-destaque">
                  {s}
                  <Icone nome="seta" className="h-4 w-4 shrink-0 text-tinta-2 group-hover:text-destaque" />
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <>
          <h1 className="sr-only">Conversa com a Kivo</h1>
          <button type="button" onClick={limpar} className="link mb-4 min-h-11 self-end text-[0.9375rem]">Nova conversa</button>
          <ol className="flex-1 space-y-8 pb-8">
            {falas.map((f, i) => (
              <li key={f.id} className={f.papel === 'pessoa' ? 'flex justify-end' : ''}>
                {f.papel === 'pessoa' ? (
                  <p className="max-w-[85%] rounded-2xl bg-suave px-4 py-2.5 text-[1.0625rem] break-words whitespace-pre-wrap">{f.texto}</p>
                ) : (
                  <Resposta fala={f} ativa={respondendo && i === falas.length - 1} aoTentar={i === falas.length - 1 && !respondendo ? tentarDeNovo : undefined} />
                )}
              </li>
            ))}
          </ol>
        </>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault()
          mandar(texto)
        }}
        className="sticky bottom-0 bg-fundo pt-2 pb-4"
      >
        <div className="flex items-end gap-2 rounded-3xl bg-folha p-2 ring-1 ring-linha focus-within:ring-2 focus-within:ring-destaque">
          <textarea
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            onKeyDown={tecla}
            rows={1}
            maxLength={2000}
            placeholder="Pergunte sobre seus gastos"
            aria-label="Pergunta"
            className="field-sizing-content max-h-40 min-h-11 flex-1 resize-none bg-transparent px-3 py-2.5 placeholder:text-tinta-2 focus:outline-none"
          />
          {respondendo ? (
            <button type="button" onClick={parar} aria-label="Parar resposta" className="botao w-11 shrink-0 px-0">
              <span className="h-3 w-3 rounded-[2px] bg-white" />
            </button>
          ) : (
            <button type="submit" disabled={!texto.trim()} aria-label="Enviar pergunta" className="botao w-11 shrink-0 px-0">
              <Icone nome="subir" className="h-5 w-5" />
            </button>
          )}
        </div>
        <p className="mt-2 px-3 text-[0.8125rem] text-tinta-2">
          Sua pergunta, os dados consultados e as respostas do seu perfil vão para o Gemini, do Google. Nomes de pessoas em Pix e de clientes viram apelidos antes de sair daqui.
        </p>
      </form>
      <div ref={fim} />
    </div>
  )
}
