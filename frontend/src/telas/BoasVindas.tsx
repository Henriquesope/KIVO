import { FormPerfil } from '../components/FormPerfil'
import type { Conta } from '../types'

export function BoasVindas({ conta, aoSalvar }: { conta: Conta; aoSalvar: (conta: Conta) => void }) {
  return (
    <main className="mx-auto max-w-2xl px-4 py-12 sm:py-20">
      <h1 className="text-3xl font-semibold tracking-[-0.025em] text-balance sm:text-4xl">Oi, {conta.nome}. Conte um pouco sobre você</h1>
      <p className="mt-3 mb-10 max-w-prose text-tinta-2">
        As respostas ajustam o que a Kivo mostra primeiro. Nenhuma é obrigatória, e você muda quando quiser.
        {conta.dados_antigos && ' Seus extratos já estão nesta conta.'}
      </p>
      <FormPerfil conta={conta} primeiraVez aoSalvar={aoSalvar} />
    </main>
  )
}
