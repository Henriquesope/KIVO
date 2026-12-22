import { useEffect, useState, type FormEvent } from 'react'
import { FormTrabalho } from '../components/FormTrabalho'
import { Icone } from '../components/Icone'
import { dataCombinada, mesPorExtenso, reais } from '../formatar'
import { api } from '../services/api'
import type { PainelRecebimentos, RascunhoRecebimento, Recebimento } from '../types'

const VAZIO: RascunhoRecebimento = { trabalho: '', cliente: '', valor: null, previsto: null }
const mensagemDe = (e: unknown) => (e instanceof Error ? e.message : 'Erro inesperado.')
const nomeDe = (r: Recebimento) => (r.cliente ? `${r.trabalho}, ${r.cliente}` : r.trabalho)

/** Faz a mudança e devolve a mensagem de erro, ou null se deu certo. */
type Mudar = (pedido: Promise<PainelRecebimentos>) => Promise<string | null>

function Registrar({ ligado, mudar }: { ligado: boolean; mudar: Mudar }) {
  const [frase, setFrase] = useState('')
  const [rascunho, setRascunho] = useState<RascunhoRecebimento | null>(null)
  const [lendo, setLendo] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function ler(evento: FormEvent) {
    evento.preventDefault()
    setLendo(true)
    setErro(null)
    try {
      setRascunho(await api.lerFrase(frase))
    } catch (e) {
      setErro(mensagemDe(e))
      setRascunho(VAZIO)
    }
    setLendo(false)
  }

  function fechar() {
    setRascunho(null)
    setErro(null)
  }

  return (
    <section aria-labelledby="registrar" className="folha p-5 sm:p-7">
      <h2 id="registrar" className="titulo-secao">Novo trabalho</h2>
      {rascunho ? (
        <div className="mt-4">
          {erro ? (
            <p role="alert" className="mb-5 text-critico">{erro}</p>
          ) : (
            rascunho !== VAZIO && <p className="mb-5 text-tinta-2">Confira antes de salvar. Complete o que ficou vazio.</p>
          )}
          <FormTrabalho
            inicial={rascunho}
            botao="Salvar"
            aoCancelar={fechar}
            aoSalvar={async (dados) => {
              const falha = await mudar(api.criarRecebimento(dados))
              if (!falha) {
                setFrase('')
                fechar()
              }
              return falha
            }}
          />
        </div>
      ) : ligado ? (
        <form onSubmit={ler} className="mt-3">
          <label htmlFor="frase" className="text-tinta-2">Conte do seu jeito o que fez e quando vai receber.</label>
          <div className="mt-3 flex flex-col gap-3 sm:flex-row">
            <input
              id="frase"
              value={frase}
              onChange={(e) => setFrase(e.target.value)}
              minLength={3}
              maxLength={300}
              required
              placeholder="Fiz um site e vou receber 1500 mês que vem"
              className="min-h-12 min-w-0 flex-1 rounded-xl bg-fundo px-4 ring-1 ring-linha placeholder:text-tinta-2 focus:ring-2 focus:ring-destaque focus:outline-none"
            />
            <button type="submit" disabled={lendo} className="botao">{lendo ? 'Lendo…' : 'Preencher'}</button>
          </div>
          <p className="mt-3 text-sm text-tinta-2">
            Esta frase vai para o Gemini, do Google, com o nome do cliente se você escrever.{' '}
            <button type="button" onClick={() => setRascunho(VAZIO)} className="link">Preencher à mão</button>
          </p>
        </form>
      ) : (
        <button type="button" onClick={() => setRascunho(VAZIO)} className="botao mt-4">Registrar trabalho</button>
      )}
    </section>
  )
}

function Item({ r, mudar }: { r: Recebimento; mudar: Mudar }) {
  const [modo, setModo] = useState<'ver' | 'editar' | 'apagar'>('ver')
  const [erro, setErro] = useState<string | null>(null)
  const agir = async (pedido: Promise<PainelRecebimentos>) => setErro(await mudar(pedido))

  if (modo === 'editar')
    return (
      <li className="py-5">
        <FormTrabalho
          inicial={r}
          botao="Salvar"
          aoCancelar={() => setModo('ver')}
          aoSalvar={async (dados) => {
            const falha = await mudar(api.editarRecebimento(r.id, dados))
            if (!falha) setModo('ver')
            return falha
          }}
        />
      </li>
    )

  return (
    <li className="py-3">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-medium break-words">{r.trabalho}</p>
          <p className="text-[0.9375rem] break-words text-tinta-2">
            {r.cliente && `${r.cliente} · `}
            {r.recebido_em ? (
              `recebido em ${dataCombinada(r.recebido_em)}`
            ) : r.situacao === 'atrasado' ? (
              <span className="font-medium text-acima">
                <Icone nome="alerta" className="mr-1 inline h-4 w-4 align-[-0.15em]" />
                atrasado, era para {dataCombinada(r.previsto)}
              </span>
            ) : (
              `para ${dataCombinada(r.previsto)}`
            )}
          </p>
        </div>
        <p className="shrink-0 font-medium">{reais(r.valor)}</p>
      </div>
      <div className="-ml-2 flex flex-wrap text-[0.9375rem]">
        {modo === 'apagar' ? (
          <>
            <span className="self-center px-2 text-tinta-2">Apagar este trabalho?</span>
            <button type="button" onClick={() => agir(api.apagarRecebimento(r.id))} className="link min-h-11 px-2 text-critico">Apagar</button>
            <button type="button" onClick={() => setModo('ver')} className="link min-h-11 px-2">Manter</button>
          </>
        ) : (
          <>
            {r.recebido_em ? (
              <button type="button" onClick={() => agir(api.reabrirRecebimento(r.id))} className="link min-h-11 px-2" aria-label={`Desfazer recebimento: ${nomeDe(r)}`}>Desfazer</button>
            ) : (
              <>
                <button type="button" onClick={() => agir(api.receber(r.id))} className="link min-h-11 px-2" aria-label={`Já recebi: ${nomeDe(r)}`}>Já recebi</button>
                <button type="button" onClick={() => setModo('editar')} className="link min-h-11 px-2" aria-label={`Editar: ${nomeDe(r)}`}>Editar</button>
              </>
            )}
            <button type="button" onClick={() => setModo('apagar')} className="link min-h-11 px-2" aria-label={`Apagar: ${nomeDe(r)}`}>Apagar</button>
          </>
        )}
      </div>
      {erro && <p role="alert" className="text-critico">{erro}</p>}
    </li>
  )
}

function Sugestoes({ painel, mudar }: { painel: PainelRecebimentos; mudar: Mudar }) {
  const [erro, setErro] = useState<string | null>(null)
  const agir = async (pedido: Promise<PainelRecebimentos>) => setErro(await mudar(pedido))
  if (painel.sugestoes.length === 0) return null
  return (
    <section aria-label="Pagamentos para confirmar" className="folha divide-y divide-linha px-5 sm:px-7">
      {painel.sugestoes.map((s) => {
        const r = painel.abertos.find((a) => a.id === s.recebimento)
        if (!r) return null
        return (
          <div key={s.transacao} className="py-5">
            <p className="text-[1.0625rem] font-medium text-balance">
              Este depósito é o pagamento de {r.trabalho}{r.cliente && ` (${r.cliente})`}?
            </p>
            <p className="mt-1 break-words text-tinta-2">{reais(s.valor)} em {dataCombinada(s.data)}, {s.descricao}</p>
            <div className="mt-4 flex flex-wrap gap-3">
              <button type="button" onClick={() => agir(api.receber(r.id, s.transacao))} className="botao">Sim, recebi</button>
              <button type="button" onClick={() => agir(api.recusarPagamento(r.id, s.transacao))} className="botao-quieto">Não é este</button>
            </div>
          </div>
        )
      })}
      {erro && <p role="alert" className="py-4 text-critico">{erro}</p>}
    </section>
  )
}

export function Trabalho({ ligado }: { ligado: boolean }) {
  const [painel, setPainel] = useState<PainelRecebimentos | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  const mudar: Mudar = async (pedido) => {
    try {
      setPainel(await pedido)
      setErro(null)
      return null
    } catch (e) {
      return mensagemDe(e)
    }
  }
  const carregar = async () => setErro(await mudar(api.recebimentos()))

  useEffect(() => {
    // Busca no servidor (sistema externo); o estado muda depois do await.
    // eslint-disable-next-line react/set-state-in-effect, react/exhaustive-deps
    carregar()
  }, [])

  if (!painel)
    return erro ? (
      <p role="alert" className="text-critico">
        {erro} <button type="button" onClick={carregar} className="link">Tentar de novo</button>
      </p>
    ) : (
      <div className="pensando h-40 rounded-2xl bg-suave" aria-label="Carregando" />
    )

  const { proximo_mes: proximo } = painel
  const nenhum = painel.abertos.length + painel.recebidos.length === 0
  return (
    <div className="surgir space-y-12">
      <section aria-labelledby="titulo-trabalho" className="grid gap-x-12 gap-y-8 lg:grid-cols-2 lg:items-end">
        <div>
          <h1 id="titulo-trabalho" className="text-lg font-medium text-tinta-2">A receber</h1>
          <p className="mt-1 text-[2.75rem] leading-none font-semibold tracking-[-0.035em] whitespace-nowrap sm:text-6xl">
            {reais(painel.total_a_receber)}
          </p>
          {painel.total_atrasado > 0 && (
            <p className="mt-4 flex items-start gap-2 text-[1.0625rem] font-medium text-acima">
              <Icone nome="alerta" className="mt-0.5 h-5 w-5 shrink-0" />
              {reais(painel.total_atrasado)} em atraso
            </p>
          )}
          {nenhum && <p className="mt-4 text-tinta-2">Registre um trabalho para acompanhar quando o dinheiro entra.</p>}
        </div>
        {painel.por_mes.length > 0 && (
          <dl className="divide-y divide-linha border-y border-linha">
            {painel.por_mes.map((m) => (
              <div key={m.mes} className="flex justify-between gap-4 py-2.5">
                <dt className="first-letter:uppercase">{mesPorExtenso(m.mes)}</dt>
                <dd className="font-medium">{reais(m.total)}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>

      <Sugestoes painel={painel} mudar={mudar} />
      <Registrar ligado={ligado} mudar={mudar} />

      {proximo && !nenhum && (
        <section aria-labelledby="proximo">
          <h2 id="proximo" className="titulo-secao first-letter:uppercase">{mesPorExtenso(proximo.mes)}</h2>
          <p className="mt-2 max-w-prose text-[1.0625rem]">
            Seus trabalhos trazem {reais(proximo.entra)} e a previsão de gastos é {reais(proximo.gasto_previsto)}.{' '}
            <span className="font-medium">
              {proximo.diferenca >= 0 ? `Sobram ${reais(proximo.diferenca)}.` : `Os outros ${reais(-proximo.diferenca)} precisam vir de outra renda.`}
            </span>
          </p>
          <p className="mt-1 text-[0.9375rem] text-tinta-2">Conta só os trabalhos registrados aqui, sem salário nem atrasados de outros meses.</p>
        </section>
      )}

      {painel.abertos.length > 0 && (
        <section aria-labelledby="abertos">
          <h2 id="abertos" className="titulo-secao">Em aberto</h2>
          <ul className="mt-3 divide-y divide-linha border-y border-linha">
            {painel.abertos.map((r) => <Item key={r.id} r={r} mudar={mudar} />)}
          </ul>
        </section>
      )}
      {painel.recebidos.length > 0 && (
        <section aria-labelledby="recebidos">
          <h2 id="recebidos" className="titulo-secao">Recebidos</h2>
          <ul className="mt-3 divide-y divide-linha border-y border-linha">
            {painel.recebidos.map((r) => <Item key={r.id} r={r} mudar={mudar} />)}
          </ul>
        </section>
      )}
    </div>
  )
}
