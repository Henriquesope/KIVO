import { useState, type FormEvent } from 'react'
import { emReais, lerReais, mesPorExtenso, mesesAPartirDe } from '../formatar'
import type { NovoRecebimento, RascunhoRecebimento } from '../types'
import { Campo } from './Campo'

interface Props {
  inicial: RascunhoRecebimento
  botao: string
  aoSalvar: (dados: NovoRecebimento) => Promise<string | null>
  aoCancelar: () => void
}

/** O mês é obrigatório e o dia é opcional: muita gente combina só "mês que vem". */
export function FormTrabalho({ inicial, botao, aoSalvar, aoCancelar }: Props) {
  const [trabalho, setTrabalho] = useState(inicial.trabalho)
  const [cliente, setCliente] = useState(inicial.cliente)
  const [valor, setValor] = useState(emReais(inicial.valor))
  const [mes, setMes] = useState(inicial.previsto?.slice(0, 7) ?? '')
  const [dia, setDia] = useState(inicial.previsto?.slice(8) ?? '')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [proximos] = useState(() => mesesAPartirDe(new Date(), -2, 15))
  const meses = mes && !proximos.includes(mes) ? [mes, ...proximos] : proximos

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    const numero = lerReais(valor)
    if (!numero) return setErro('Escreva o valor só com números, por exemplo 1.500,00.')
    setEnviando(true)
    const falha = await aoSalvar({ trabalho, cliente, valor: numero, previsto: dia ? `${mes}-${dia.padStart(2, '0')}` : mes })
    // Se deu certo, quem chamou já fechou este formulário.
    if (falha) {
      setErro(falha)
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} className="space-y-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <Campo rotulo="Trabalho" value={trabalho} onChange={(e) => setTrabalho(e.target.value)} maxLength={120} placeholder="Site, aula, conserto" required />
        <Campo rotulo="Cliente (opcional)" value={cliente} onChange={(e) => setCliente(e.target.value)} maxLength={80} />
        <Campo rotulo="Valor" value={valor} onChange={(e) => setValor(e.target.value)} inputMode="decimal" placeholder="R$ 0,00" required />
        <div className="grid grid-cols-[minmax(0,1fr)_7rem] gap-3">
          <label className="block font-medium">
            Quando
            <select
              value={mes}
              onChange={(e) => setMes(e.target.value)}
              required
              className="mt-1.5 block min-h-12 w-full cursor-pointer rounded-xl bg-folha px-3 font-normal ring-1 ring-linha focus:ring-2 focus:ring-destaque focus:outline-none"
            >
              <option value="" disabled>Escolha o mês</option>
              {meses.map((m) => (
                <option key={m} value={m}>{mesPorExtenso(m)}</option>
              ))}
            </select>
          </label>
          <Campo rotulo="Dia" type="number" min={1} max={31} value={dia} onChange={(e) => setDia(e.target.value)} placeholder="Opcional" />
        </div>
      </div>
      {erro && <p role="alert" className="text-critico">{erro}</p>}
      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={enviando} className="botao">{botao}</button>
        <button type="button" onClick={aoCancelar} className="botao-quieto">Cancelar</button>
      </div>
    </form>
  )
}
