import { useState, type FormEvent } from 'react'
import { emReais, lerReais } from '../formatar'
import { api } from '../services/api'
import type { Conta, Objetivo, Perfil, Renda } from '../types'
import { Campo } from './Campo'

const RENDAS: Record<Renda, string> = {
  salario: 'Salário',
  conta_propria: 'Por conta própria',
  os_dois: 'Os dois',
  estudante: 'Sou estudante',
}
const OBJETIVOS: Record<Objetivo, string> = {
  gastar_menos: 'Gastar menos',
  guardar: 'Guardar dinheiro',
  organizar: 'Organizar as contas',
}

function Opcoes<T extends string>(p: { titulo: string; nome: string; opcoes: Record<T, string>; valor: T | null; aoMudar: (v: T | null) => void }) {
  return (
    <fieldset>
      <legend className="font-medium">{p.titulo}</legend>
      <div className="mt-2 flex flex-wrap gap-2">
        {(Object.entries(p.opcoes) as [T, string][]).map(([id, texto]) => (
          <label
            key={id}
            className="flex min-h-11 cursor-pointer items-center rounded-full bg-suave px-4 text-[0.9375rem] transition-colors duration-150 hover:bg-linha has-checked:bg-botao has-checked:text-white has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-destaque/65"
          >
            <input type="radio" name={p.nome} checked={p.valor === id} onChange={() => p.aoMudar(id)} className="sr-only" />
            {texto}
          </label>
        ))}
        {p.valor && (
          <button type="button" onClick={() => p.aoMudar(null)} className="link min-h-11 px-2 text-[0.9375rem]">
            Limpar
          </button>
        )}
      </div>
    </fieldset>
  )
}

interface Props {
  conta: Conta
  primeiraVez?: boolean
  aoSalvar: (conta: Conta) => void
}

export function FormPerfil({ conta, primeiraVez = false, aoSalvar }: Props) {
  const [renda, setRenda] = useState(conta.renda)
  const [objetivo, setObjetivo] = useState(conta.objetivo)
  const [entra, setEntra] = useState(emReais(conta.renda_mensal))
  const [limite, setLimite] = useState(emReais(conta.limite_mensal))
  const [enviando, setEnviando] = useState(false)
  const [mensagem, setMensagem] = useState<{ texto: string; erro: boolean } | null>(null)

  async function salvar(perfil: Perfil) {
    setEnviando(true)
    setMensagem(null)
    try {
      const nova = await api.salvarPerfil(perfil)
      setMensagem({ texto: 'Perfil salvo.', erro: false })
      setEnviando(false)
      aoSalvar(nova)
    } catch (e) {
      setMensagem({ texto: e instanceof Error ? e.message : 'Erro inesperado.', erro: true })
      setEnviando(false)
    }
  }

  function enviar(evento: FormEvent) {
    evento.preventDefault()
    const renda_mensal = lerReais(entra)
    const limite_mensal = lerReais(limite)
    if (renda_mensal === undefined || limite_mensal === undefined)
      return setMensagem({ texto: 'Escreva os valores só com números, por exemplo 3.500,00.', erro: true })
    salvar({ renda, renda_mensal, limite_mensal, objetivo })
  }

  return (
    <form onSubmit={enviar} className="space-y-8">
      <Opcoes titulo="Como você ganha dinheiro?" nome="renda" opcoes={RENDAS} valor={renda} aoMudar={setRenda} />
      <Opcoes titulo="O que você quer com a Kivo?" nome="objetivo" opcoes={OBJETIVOS} valor={objetivo} aoMudar={setObjetivo} />
      <div className="grid gap-6 sm:grid-cols-2">
        <Campo
          rotulo="Quanto costuma entrar por mês?"
          value={entra}
          onChange={(e) => setEntra(e.target.value)}
          inputMode="decimal"
          placeholder="R$ 0,00"
          ajuda="Para mostrar quanto sobra. Se varia, use uma média."
        />
        <Campo
          rotulo="Quer um limite de gasto por mês?"
          value={limite}
          onChange={(e) => setLimite(e.target.value)}
          inputMode="decimal"
          placeholder="Sem limite"
          ajuda="Sem limite, a Kivo compara com o seu histórico."
        />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={enviando} className="botao">
          {primeiraVez ? 'Continuar' : 'Salvar perfil'}
        </button>
        {primeiraVez && (
          <button
            type="button"
            disabled={enviando}
            onClick={() => salvar({ renda: null, renda_mensal: null, limite_mensal: null, objetivo: null })}
            className="botao-quieto"
          >
            Pular
          </button>
        )}
        <p aria-live="polite" className={mensagem?.erro ? 'text-critico' : 'text-dentro'}>
          {mensagem?.texto}
        </p>
      </div>
    </form>
  )
}
