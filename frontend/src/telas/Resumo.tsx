import { Icone, type NomeIcone } from '../components/Icone'
import { Meses } from '../components/Meses'
import { TabelaTransacoes } from '../components/TabelaTransacoes'
import { precisaRevisar } from '../filtros'
import { mesPorExtenso, reais } from '../formatar'
import type { Dados } from '../hooks/useDadosDoMes'
import { mesParcial } from '../indicadores'
import type { Objetivo, Situacao } from '../types'

interface Props {
  dados: Dados
  objetivo: Objetivo | null
  categorias: string[]
  categoria: string
  aoFiltrar: (categoria: string) => void
  aoTrocarMes: (mes: string) => void
  aoCorrigir: (id: number, categoria: string) => Promise<boolean>
}

function leitura(s: Situacao): { icone: NomeIcone; cor: string; texto: string } {
  if (s.limite !== null) {
    const sobra = s.limite - s.total
    return sobra < 0
      ? { icone: 'subir', cor: 'text-acima', texto: `${reais(-sobra)} acima do seu limite` }
      : { icone: 'ok', cor: 'text-dentro', texto: `${reais(sobra)} abaixo do seu limite` }
  }
  if (s.status === 'acima') return { icone: 'subir', cor: 'text-acima', texto: `${reais(s.total - s.normal!)} acima do seu mês normal` }
  if (s.status === 'abaixo') return { icone: 'descer', cor: 'text-dentro', texto: `${reais(s.normal! - s.total)} abaixo do seu mês normal` }
  if (s.status === 'dentro') return { icone: 'ok', cor: 'text-dentro', texto: 'Dentro do seu normal' }
  return { icone: 'calendario', cor: 'text-tinta-2', texto: 'Com 4 meses anteriores, a Kivo passa a dizer se isso é normal' }
}

// O perfil escolhe qual próximo passo aparece junto do total.
function Foco({ dados, objetivo }: { dados: Dados; objetivo: Objetivo | null }) {
  const { resumo, transacoes } = dados
  const aRevisar = transacoes.filter(precisaRevisar).length
  return (
    <>
      {resumo.sobra !== null && (
        <p className={`mt-2 ${objetivo === 'guardar' ? 'text-[1.0625rem] font-medium' : 'text-[0.9375rem] text-tinta-2'}`}>
          {resumo.sobra >= 0
            ? `Sobram ${reais(resumo.sobra)} do que costuma entrar`
            : `${reais(-resumo.sobra)} a mais do que costuma entrar`}
        </p>
      )}
      {(objetivo === 'gastar_menos' || objetivo === 'guardar') && (
        <p className="mt-2 text-[0.9375rem]">
          <a href="#/analises" className="link">
            {objetivo === 'guardar' ? 'Simular quanto dá para guardar' : 'Simular onde dá para cortar'}
          </a>
        </p>
      )}
      {objetivo === 'organizar' && (
        <p className="mt-2 text-[0.9375rem] text-tinta-2">
          {aRevisar === 0
            ? 'Todas as transações do mês têm categoria.'
            : `${aRevisar} ${aRevisar === 1 ? 'transação está' : 'transações estão'} sem categoria, mais abaixo.`}
        </p>
      )}
    </>
  )
}

export function Resumo({ dados, objetivo, categorias, categoria, aoFiltrar, aoTrocarMes, aoCorrigir }: Props) {
  const { resumo, transacoes, relatorio, previsao } = dados
  const { situacao, anomalias } = relatorio
  const status = leitura(situacao)
  const positivas = resumo.por_categoria.filter((c) => c.valor > 0)
  const maior = positivas[0]?.valor ?? 1

  return (
    <div className="space-y-14">
      <section aria-labelledby="titulo-mes" className="grid grid-cols-[minmax(0,1fr)] gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:items-end">
        <div>
          <h1 id="titulo-mes" className="text-lg font-medium text-tinta-2">
            Gastos de {mesPorExtenso(resumo.mes)}
          </h1>
          <p className="mt-1 text-[2.75rem] leading-none font-semibold tracking-[-0.035em] whitespace-nowrap sm:text-6xl">
            {reais(resumo.total)}
          </p>
          <p className={`mt-4 flex items-start gap-2 text-[1.0625rem] font-medium ${status.cor}`}>
            <Icone nome={status.icone} className="mt-0.5 h-5 w-5 shrink-0" />
            {status.texto}
          </p>
          <Foco dados={dados} objetivo={objetivo} />
          {mesParcial(transacoes) && (
            <p className="mt-2 text-sm text-tinta-2">O extrato deste mês cobre poucos dias, então o total ainda deve subir.</p>
          )}
          {anomalias.length > 0 && (
            <p className="mt-5 text-[0.9375rem] text-tinta-2">
              <span className="text-tinta">{anomalias[0].descricao}</span> chamou atenção: {reais(anomalias[0].valor)}.{' '}
              <a href="#/analises" className="link whitespace-nowrap">
                {anomalias.length > 1 ? `Ver ${anomalias.length} alertas` : 'Ver o alerta'}
              </a>
            </p>
          )}
        </div>
        <Meses evolucao={resumo.evolucao} mes={resumo.mes} situacao={situacao} previsao={previsao} aoTrocarMes={aoTrocarMes} />
      </section>

      <section aria-labelledby="titulo-categorias">
        <h2 id="titulo-categorias" className="titulo-secao">Para onde foi</h2>
        {positivas.length === 0 ? (
          <p className="mt-4 text-tinta-2">Nenhum gasto neste mês.</p>
        ) : (
          <ul className="mt-4 grid gap-x-12 md:grid-cols-2">
            {positivas.map((c) => (
              <li key={c.categoria}>
                <button
                  type="button"
                  aria-pressed={categoria === c.categoria}
                  onClick={() => {
                    aoFiltrar(categoria === c.categoria ? '' : c.categoria)
                    if (categoria !== c.categoria) document.getElementById('transacoes')?.scrollIntoView({ behavior: 'smooth' })
                  }}
                  className="group w-full cursor-pointer rounded-lg py-2.5 text-left"
                >
                  <span className="flex items-baseline justify-between gap-4">
                    <span className="group-hover:text-destaque">{c.categoria}</span>
                    <span className="whitespace-nowrap">
                      <span className="mr-3 text-sm text-tinta-2">{Math.round((100 * c.valor) / resumo.total)}%</span>
                      {reais(c.valor)}
                    </span>
                  </span>
                  <span className="mt-1.5 block h-1.5 rounded-full bg-suave">
                    <span
                      className={`block h-full rounded-full transition-[width] duration-300 ease-saida ${
                        categoria === c.categoria ? 'bg-destaque' : 'bg-tinta-2 group-hover:bg-destaque'
                      }`}
                      style={{ width: `${Math.max(1.5, (100 * c.valor) / maior)}%` }}
                    />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <TabelaTransacoes transacoes={transacoes} categorias={categorias} categoria={categoria} aoFiltrar={aoFiltrar} aoCorrigir={aoCorrigir} />
    </div>
  )
}
