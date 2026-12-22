import { useState, type FormEvent } from 'react'
import { Campo } from '../components/Campo'
import { FormPerfil } from '../components/FormPerfil'
import { api } from '../services/api'
import type { Conta as Dados } from '../types'

interface Props {
  conta: Dados
  aoMudar: (conta: Dados) => void
  aoSair: (aviso?: string) => void
}

const mensagemDe = (e: unknown) => (e instanceof Error ? e.message : 'Erro inesperado.')

function TrocarSenha() {
  const [mensagem, setMensagem] = useState<{ texto: string; erro: boolean } | null>(null)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const formulario = evento.currentTarget
    const campos = new FormData(formulario)
    try {
      await api.trocarSenha(String(campos.get('atual')), String(campos.get('nova')))
      formulario.reset()
      setMensagem({ texto: 'Senha trocada. Outros navegadores precisam entrar de novo.', erro: false })
    } catch (e) {
      setMensagem({ texto: mensagemDe(e), erro: true })
    }
  }

  return (
    <form onSubmit={enviar} className="max-w-sm space-y-5">
      <Campo rotulo="Senha atual" name="atual" type="password" autoComplete="current-password" required />
      <Campo rotulo="Senha nova" name="nova" type="password" autoComplete="new-password" minLength={10} maxLength={200} ajuda="Pelo menos 10 caracteres." required />
      <button type="submit" className="botao-quieto">Trocar senha</button>
      <p aria-live="polite" className={mensagem?.erro ? 'text-critico' : 'text-dentro'}>{mensagem?.texto}</p>
    </form>
  )
}

function Apagar({ conta, aoApagar }: { conta: Dados; aoApagar: () => void }) {
  const [aberto, setAberto] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    try {
      await api.apagarConta(String(new FormData(evento.currentTarget).get('senha')))
      aoApagar()
    } catch (e) {
      setErro(mensagemDe(e))
    }
  }

  return (
    <>
      <p className="max-w-prose text-tinta-2">
        Apaga a conta, os extratos, as correções e o perfil. Não tem volta.
        {conta.dados_antigos &&
          ' A cópia de antes das contas, em backend/data, não é apagada: ela tem os extratos que já estavam na Kivo.'}
      </p>
      {aberto ? (
        <form onSubmit={enviar} className="mt-5 max-w-sm space-y-5">
          <Campo rotulo="Digite sua senha para confirmar" name="senha" type="password" autoComplete="current-password" autoFocus required />
          {erro && <p role="alert" className="text-critico">{erro}</p>}
          <div className="flex flex-wrap gap-3">
            <button type="submit" className="botao bg-critico hover:bg-critico active:bg-critico dark:text-fundo">Apagar tudo</button>
            <button type="button" onClick={() => setAberto(false)} className="botao-quieto">Cancelar</button>
          </div>
        </form>
      ) : (
        <button type="button" onClick={() => setAberto(true)} className="botao-quieto mt-5 text-critico">Apagar conta</button>
      )}
    </>
  )
}

export function Conta({ conta, aoMudar, aoSair }: Props) {
  const [erro, setErro] = useState<string | null>(null)

  async function sair() {
    try {
      await api.sair()
      aoSair()
    } catch (e) {
      setErro(mensagemDe(e))
    }
  }

  return (
    <div className="max-w-2xl space-y-14">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-3xl font-semibold tracking-[-0.025em] break-words sm:text-4xl">{conta.nome}</h1>
          <p className="mt-1 break-words text-tinta-2">{conta.email}</p>
        </div>
        <button type="button" onClick={sair} className="botao-quieto">Sair</button>
      </header>
      {erro && <p role="alert" className="text-critico">{erro}</p>}
      <section aria-labelledby="perfil">
        <h2 id="perfil" className="titulo-secao mb-5">Seu perfil</h2>
        <FormPerfil conta={conta} aoSalvar={aoMudar} />
      </section>
      <section aria-labelledby="senha">
        <h2 id="senha" className="titulo-secao mb-5">Senha</h2>
        <TrocarSenha />
      </section>
      <section aria-labelledby="apagar">
        <h2 id="apagar" className="titulo-secao mb-3">Apagar conta</h2>
        <Apagar conta={conta} aoApagar={() => aoSair('Sua conta foi apagada.')} />
      </section>
    </div>
  )
}
