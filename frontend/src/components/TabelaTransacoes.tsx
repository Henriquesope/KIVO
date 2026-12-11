import { useEffect, useState } from 'react'
import { ehTransferencia, filtrarTransacoes, precisaRevisar, TODAS } from '../filtros'
import { diaMes, reais } from '../formatar'
import type { Transacao } from '../types'
import { Icone } from './Icone'
import { Painel } from './Painel'

interface Props {
  ordem: number
  transacoes: Transacao[]
  categorias: string[]
  busca: string
  /** Devolve se salvou. */
  aoCorrigir: (id: number, categoria: string) => Promise<boolean>
}

interface Correcao {
  id: number
  de: string
  para: string
}

const TEMPO_DESFAZER = 6000

export function TabelaTransacoes({ ordem, transacoes, categorias, busca, aoCorrigir }: Props) {
  const [filtroCategoria, setFiltroCategoria] = useState(TODAS)
  const [soRevisar, setSoRevisar] = useState(false)
  const [mostrarTransferencias, setMostrarTransferencias] = useState(false)
  const [salvando, setSalvando] = useState<number | null>(null)
  const [recemCorrigida, setRecemCorrigida] = useState<number | null>(null)
  /** Categoria que não salvou, por transação: o "Tentar de novo" manda ela outra vez. */
  const [falhas, setFalhas] = useState<Record<number, string>>({})
  const [ultima, setUltima] = useState<Correcao | null>(null)

  // O brilho da linha corrigida some sozinho depois da animação.
  useEffect(() => {
    if (recemCorrigida === null) return
    const t = setTimeout(() => setRecemCorrigida(null), 1300)
    return () => clearTimeout(t)
  }, [recemCorrigida])

  // O "Desfazer" fica um tempo e some; uma correção nova reinicia o prazo.
  useEffect(() => {
    if (ultima === null) return
    const t = setTimeout(() => setUltima(null), TEMPO_DESFAZER)
    return () => clearTimeout(t)
  }, [ultima])

  const { visiveis, aRevisar, transferencias } = filtrarTransacoes(transacoes, {
    categoria: filtroCategoria,
    busca,
    soRevisar,
    mostrarTransferencias,
  })

  async function trocar(id: number, de: string, para: string, oferecerDesfazer = true) {
    setSalvando(id)
    const ok = await aoCorrigir(id, para)
    setSalvando(null)
    setFalhas((atual) => {
      const resto = { ...atual }
      delete resto[id]
      return ok ? resto : { ...resto, [id]: para }
    })
    if (!ok) return
    setRecemCorrigida(id)
    setUltima(oferecerDesfazer ? { id, de, para } : null)
  }

  // Desfazer é só corrigir de volta: a transação continua marcada como corrigida
  // e o rotulados.csv ganha mais uma linha, mas o treino usa a mais recente.
  function desfazer() {
    if (!ultima) return
    trocar(ultima.id, ultima.para, ultima.de, false)
  }

  const estadoLinha = (t: Transacao) =>
    [recemCorrigida === t.id && 'pulso', ehTransferencia(t) && 'text-tinta-2'].filter(Boolean).join(' ')

  function seletorCategoria(t: Transacao, className = '') {
    return (
      <select
        value={t.categoria}
        disabled={salvando === t.id}
        onChange={(e) => trocar(t.id, t.categoria, e.target.value)}
        aria-label={`Categoria de ${t.descricao}`}
        className={`campo-quieto ${className}`}
      >
        {categorias.map((c) => (
          <option key={c}>{c}</option>
        ))}
      </select>
    )
  }

  const valor = (t: Transacao) => (
    <span className={`whitespace-nowrap ${t.tipo === 'entrada' ? 'text-positivo' : ''}`}>
      {t.tipo === 'entrada' ? '+' : '−'} {reais(t.valor)}
    </span>
  )

  // Erro primeiro; depois "corrigida por você"; sem correção, "Outros" é o que o classificador não soube dizer.
  const marca = (t: Transacao) => {
    const falhou = falhas[t.id]
    if (falhou)
      return (
        <span role="alert" className="inline-flex items-center gap-1.5 text-[13px] text-critico">
          <Icone nome="erro" className="h-3.5 w-3.5" />
          Não salvou
          <button
            type="button"
            onClick={() => trocar(t.id, t.categoria, falhou)}
            className="alvo-ampliado font-medium text-lavanda underline underline-offset-4"
          >
            Tentar de novo
          </button>
        </span>
      )
    if (t.corrigida)
      return (
        <span className="inline-flex items-center gap-1 text-[13px] text-tinta-3" title="Categoria corrigida por você">
          <Icone nome="lapis" className="h-3.5 w-3.5" />
          corrigida
        </span>
      )
    if (precisaRevisar(t))
      return (
        <span
          className="inline-flex items-center gap-1 rounded-full bg-aviso/15 px-2 py-0.5 text-[13px] text-aviso"
          title="O app não soube classificar"
        >
          <Icone nome="alerta" className="h-3 w-3" />
          revisar
        </span>
      )
    return null
  }

  const vazio =
    transacoes.length === 0
      ? 'Nenhuma transação neste mês.'
      : soRevisar && aRevisar === 0
        ? 'Tudo revisado: nenhuma transação em "Outros" sem correção.'
        : 'Nada encontrado com esse filtro.'

  return (
    <Painel
      ordem={ordem}
      id="transacoes"
      titulo="Transações"
      acao={
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
          <button
            type="button"
            aria-pressed={soRevisar}
            onClick={() => setSoRevisar((v) => !v)}
            className="pilula alvo-ampliado inline-flex items-center gap-1.5"
          >
            {aRevisar > 0 ? (
              <>
                <span className="h-2 w-2 rounded-full bg-aviso" aria-hidden />
                Revisar · {aRevisar}
              </>
            ) : (
              <>
                <Icone nome="ok" className="h-3.5 w-3.5" />
                Tudo revisado
              </>
            )}
          </button>
          {transferencias > 0 && (
            <button
              type="button"
              aria-pressed={mostrarTransferencias}
              onClick={() => setMostrarTransferencias((v) => !v)}
              className="pilula alvo-ampliado"
              title="Pagamento de fatura e Pix entre contas ficam fora do total de gastos"
            >
              Transferências · {transferencias}
            </button>
          )}
          <select
            value={filtroCategoria}
            onChange={(e) => setFiltroCategoria(e.target.value)}
            aria-label="Filtrar por categoria"
            className="campo w-full sm:w-auto"
          >
            <option value={TODAS}>Todas as categorias</option>
            {categorias.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </div>
      }
    >
      {visiveis.length === 0 ? (
        <p className="py-10 text-center text-sm text-tinta-2">{vazio}</p>
      ) : (
        <>
          {/* Celular: um cartão por transação, sem rolagem lateral. */}
          <ul className="-mx-6 mt-4 divide-y divide-linha border-t border-linha text-sm sm:hidden">
            {visiveis.map((t) => (
              <li key={t.id} className={`px-6 py-3 ${estadoLinha(t)}`}>
                <p className="truncate font-medium">{t.descricao}</p>
                <div className="mt-1 flex items-center justify-between text-tinta-2">
                  <span>{diaMes(t.data)}</span>
                  {valor(t)}
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  {seletorCategoria(t, 'flex-1')}
                  {marca(t)}
                </div>
              </li>
            ))}
          </ul>

          <div className="-mx-6 mt-4 hidden overflow-x-auto sm:block">
            <table className="w-full min-w-[34rem] text-sm">
              <thead>
                <tr className="border-b border-linha text-left text-tinta-2">
                  <th className="py-2.5 pl-6 font-medium">Data</th>
                  <th className="py-2.5 font-medium">Descrição</th>
                  <th className="py-2.5 font-medium">Categoria</th>
                  <th className="py-2.5 pr-6 text-right font-medium">Valor</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-linha">
                {visiveis.map((t) => (
                  <tr key={t.id} className={`transition-colors hover:bg-vidro ${estadoLinha(t)}`}>
                    <td className="py-2 pr-3 pl-6 text-tinta-2">{diaMes(t.data)}</td>
                    <td className="max-w-64 truncate py-2 pr-3" title={t.descricao}>
                      {t.descricao}
                    </td>
                    <td className="py-2 pr-3">
                      <span className="flex items-center gap-2">
                        {seletorCategoria(t)}
                        {marca(t)}
                      </span>
                    </td>
                    <td className="py-2 pr-6 text-right">{valor(t)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* Fica sempre no DOM para o leitor de tela anunciar quando o texto aparece. */}
      <div aria-live="polite" className="sticky bottom-4 z-10 flex justify-center">
        {ultima && (
          <p className="vidro mt-4 flex items-center gap-3 rounded-full px-4 py-2 text-sm">
            <Icone nome="ok" className="h-4 w-4 text-positivo" />
            <span>
              {ultima.de} → <strong className="font-semibold">{ultima.para}</strong>
            </span>
            <button
              type="button"
              onClick={desfazer}
              className="alvo-ampliado font-medium text-lavanda underline underline-offset-4"
            >
              Desfazer
            </button>
          </p>
        )}
      </div>
    </Painel>
  )
}
