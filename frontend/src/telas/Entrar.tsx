import { useEffect, useState, type FormEvent } from 'react'
import { Campo } from '../components/Campo'
import { Marca } from '../components/Topo'
import { api } from '../services/api'
import type { Conta } from '../types'

interface Props {
  dadosAntigos: boolean
  aviso?: string
  aoEntrar: (conta: Conta) => void
}

export function Entrar({ dadosAntigos, aviso, aoEntrar }: Props) {
  // Com extratos esperando a primeira conta, ainda não existe conta para entrar.
  const [criando, setCriando] = useState(dadosAntigos)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    document.title = criando ? 'Criar conta · Kivo' : 'Entrar · Kivo'
  }, [criando])

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const campos = new FormData(evento.currentTarget)
    const texto = (nome: string) => String(campos.get(nome) ?? '')
    setEnviando(true)
    setErro(null)
    try {
      aoEntrar(
        criando
          ? await api.criarConta(texto('nome'), texto('email'), texto('senha'))
          : await api.entrar(texto('email'), texto('senha')),
      )
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro inesperado.')
      setEnviando(false)
    }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-4 py-12">
      <Marca className="h-9 w-12 text-destaque" />
      <h1 className="mt-6 text-3xl font-semibold tracking-[-0.025em]">{criando ? 'Crie sua conta' : 'Entre na Kivo'}</h1>
      {criando && dadosAntigos && (
        <p className="mt-2 text-tinta-2">Os extratos que já estão neste computador vão para esta primeira conta.</p>
      )}
      {aviso && !erro && <p role="status" className="mt-2 text-tinta-2">{aviso}</p>}

      <form onSubmit={enviar} className="mt-7 space-y-5">
        {criando && <Campo rotulo="Nome" name="nome" autoComplete="given-name" maxLength={80} required />}
        <Campo rotulo="E-mail" name="email" type="email" autoComplete="username" maxLength={200} required />
        <Campo
          key={criando ? 'nova' : 'atual'}
          rotulo="Senha"
          name="senha"
          type="password"
          autoComplete={criando ? 'new-password' : 'current-password'}
          minLength={criando ? 10 : undefined}
          maxLength={200}
          ajuda={criando ? 'Pelo menos 10 caracteres. Uma frase curta funciona bem.' : undefined}
          required
        />
        {erro && <p role="alert" className="text-critico">{erro}</p>}
        <button type="submit" disabled={enviando} className="botao w-full">
          {criando ? (enviando ? 'Criando…' : 'Criar conta') : enviando ? 'Entrando…' : 'Entrar'}
        </button>
      </form>

      <p className="mt-6 text-[0.9375rem] text-tinta-2">
        {criando ? 'Já tem conta?' : 'Primeira vez aqui?'}{' '}
        <button
          type="button"
          onClick={() => {
            setCriando(!criando)
            setErro(null)
          }}
          className="link min-h-11"
        >
          {criando ? 'Entrar' : 'Criar conta'}
        </button>
      </p>
      <p className="mt-6 border-t border-linha pt-4 text-sm text-tinta-2">
        Sua conta e seus extratos ficam neste computador.
        {!criando && ' Esqueceu a senha? O README mostra como trocar pelo terminal.'}
      </p>
    </main>
  )
}
