import { useState } from 'react'
import { diaMes, reais } from '../formatar'
import type { Transacao } from '../types'

interface Props {
  transacoes: Transacao[]
  categorias: string[]
  aoCorrigir: (id: number, categoria: string) => Promise<void>
}

const TODAS = ''

export function TabelaTransacoes({ transacoes, categorias, aoCorrigir }: Props) {
  const [busca, setBusca] = useState('')
  const [filtroCategoria, setFiltroCategoria] = useState(TODAS)
  const [salvando, setSalvando] = useState<number | null>(null)

  const termo = busca.trim().toLowerCase()
  const visiveis = transacoes.filter(
    (t) =>
      (filtroCategoria === TODAS || t.categoria === filtroCategoria) &&
      (termo === '' || t.descricao.toLowerCase().includes(termo)),
  )

  async function trocar(id: number, categoria: string) {
    setSalvando(id)
    try {
      await aoCorrigir(id, categoria)
    } finally {
      setSalvando(null)
    }
  }

  function seletorCategoria(t: Transacao, className = '') {
    return (
      <select
        value={t.categoria}
        disabled={salvando !== null}
        onChange={(e) => trocar(t.id, e.target.value)}
        aria-label={`Categoria de ${t.descricao}`}
        className={`rounded-md border bg-superficie px-2 py-1 ${
          t.categoria === 'Outros' ? 'border-aviso' : 'border-linha'
        } ${className}`}
      >
        {categorias.map((c) => (
          <option key={c}>{c}</option>
        ))}
      </select>
    )
  }

  const valor = (t: Transacao) => (
    <span className={`tabular-nums ${t.tipo === 'entrada' ? 'text-positivo' : ''}`}>
      {t.tipo === 'entrada' ? '+' : '−'} {reais(t.valor)}
    </span>
  )

  const marcaCorrigida = (t: Transacao) =>
    t.corrigida && (
      <span className="text-xs text-tinta-2" title="Categoria corrigida por você">
        ✓ corrigida
      </span>
    )

  return (
    <section className="rounded-xl border border-linha bg-superficie p-5">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="mr-auto font-medium">Transações</h2>
        <input
          type="search"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          placeholder="Buscar descrição"
          aria-label="Buscar descrição"
          className="w-full rounded-lg border border-linha px-3 py-1.5 text-sm sm:w-56"
        />
        <select
          value={filtroCategoria}
          onChange={(e) => setFiltroCategoria(e.target.value)}
          aria-label="Filtrar por categoria"
          className="w-full rounded-lg border border-linha bg-superficie px-3 py-1.5 text-sm sm:w-auto"
        >
          <option value={TODAS}>Todas as categorias</option>
          {categorias.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </div>

      {visiveis.length === 0 ? (
        <p className="py-10 text-center text-sm text-tinta-2">
          {transacoes.length === 0 ? 'Nenhuma transação neste mês.' : 'Nada encontrado com esse filtro.'}
        </p>
      ) : (
        <>
        {/* Celular: um cartão por transação, sem rolagem lateral. */}
        <ul className="-mx-5 mt-4 divide-y divide-linha border-t border-linha text-sm sm:hidden">
          {visiveis.map((t) => (
            <li key={t.id} className={`px-5 py-3 ${salvando === t.id ? 'opacity-50' : ''}`}>
              <p className="truncate font-medium">{t.descricao}</p>
              <div className="mt-1 flex items-center justify-between text-tinta-2">
                <span className="tabular-nums">{diaMes(t.data)}</span>
                {valor(t)}
              </div>
              <div className="mt-2 flex items-center gap-2">
                {seletorCategoria(t, 'flex-1')}
                {marcaCorrigida(t)}
              </div>
            </li>
          ))}
        </ul>

        <div className="-mx-5 mt-4 hidden overflow-x-auto sm:block">
          <table className="w-full min-w-[34rem] text-sm">
            <thead>
              <tr className="border-b border-linha text-left text-tinta-2">
                <th className="py-2 pl-5 font-normal">Data</th>
                <th className="py-2 font-normal">Descrição</th>
                <th className="py-2 font-normal">Categoria</th>
                <th className="py-2 pr-5 text-right font-normal">Valor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-linha">
              {visiveis.map((t) => (
                <tr key={t.id} className={salvando === t.id ? 'opacity-50' : ''}>
                  <td className="py-2 pr-3 pl-5 tabular-nums text-tinta-2">{diaMes(t.data)}</td>
                  <td className="max-w-64 truncate py-2 pr-3" title={t.descricao}>
                    {t.descricao}
                  </td>
                  <td className="py-2 pr-3">
                    <span className="flex items-center gap-2">
                      {seletorCategoria(t)}
                      {marcaCorrigida(t)}
                    </span>
                  </td>
                  <td className="py-2 pr-5 text-right">{valor(t)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </>
      )}
    </section>
  )
}
