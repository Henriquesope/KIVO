import type { ReactNode } from 'react'
import { AvisoEmail } from '../components/AvisoEmail'
import { Calendario } from '../components/Calendario'
import { Icone, type NomeIcone } from '../components/Icone'
import { Simulador } from '../components/Simulador'
import { Variacao } from '../components/Variacao'
import { diaMes, mesPorExtenso, porcentagem, reais } from '../formatar'
import type { Dados } from '../hooks/useDadosDoMes'
import { mesParcial } from '../indicadores'
import type { Anomalia, Previsao, Recorrentes } from '../types'

const TIPOS: Record<Anomalia['tipo'], { nome: string; icone: NomeIcone }> = {
  duplicada: { nome: 'Possível cobrança repetida', icone: 'copias' },
  gasto_avulso: { nome: 'Compra muito acima do comum', icone: 'tendencia' },
  categoria_acima: { nome: 'Categoria acima do normal', icone: 'barras' },
  reajuste: { nome: 'Assinatura mais cara', icone: 'subir' },
  nova_assinatura: { nome: 'Assinatura nova', icone: 'repetir' },
}

function Secao({ titulo, id, children }: { titulo: string; id: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id}>
      <h2 id={id} className="titulo-secao mb-4">{titulo}</h2>
      {children}
    </section>
  )
}

function Alertas({ anomalias, semHistorico }: { anomalias: Anomalia[]; semHistorico: boolean }) {
  if (anomalias.length === 0)
    return (
      <p className="flex max-w-prose items-start gap-2 text-tinta-2">
        <Icone nome="ok" className="mt-0.5 h-5 w-5 shrink-0 text-dentro" />
        {semHistorico
          ? 'Nenhuma cobrança repetida. Os outros alertas começam quando houver 4 meses anteriores para comparar.'
          : 'Nada fora do padrão neste mês.'}
      </p>
    )
  return (
    <ul className="folha divide-y divide-linha px-5">
      {anomalias.map((a) => (
        <li key={`${a.tipo}-${a.descricao}-${a.data}-${a.valor}`} className="flex items-start gap-4 py-4">
          <Icone nome={TIPOS[a.tipo].icone} className="mt-0.5 h-5 w-5 shrink-0 text-acima" />
          <div className="min-w-0 flex-1">
            <p className="font-medium break-words">{a.descricao}</p>
            <p className="text-[0.9375rem] text-tinta-2">
              {TIPOS[a.tipo].nome}
              {a.data && ` em ${diaMes(a.data)}`}. {a.explicacao}
            </p>
          </div>
          <p className="font-medium whitespace-nowrap">{reais(a.valor)}</p>
        </li>
      ))}
    </ul>
  )
}

function ProximoMes({ previsao, parcial }: { previsao: Previsao; parcial: boolean }) {
  if (!previsao.disponivel) return <p className="text-tinta-2">Ainda não dá para prever. {previsao.motivo}</p>
  const partes = [
    { nome: 'Assinaturas e contas fixas', valor: previsao.recorrentes!, cor: 'bg-destaque' },
    { nome: 'Parcelas', valor: previsao.parcelas!, cor: 'bg-tinta-2' },
    { nome: 'Dia a dia, estimado', valor: Math.max(0, previsao.variavel!), cor: 'bg-barra' },
  ].filter((p) => p.valor > 0)
  const ganho = 1 - previsao.erro_medio! / previsao.erro_repetir_ultimo_mes!

  return (
    <div>
      <p className="text-4xl font-semibold tracking-[-0.03em]">{reais(previsao.total!)}</p>
      <p className="mt-1 text-tinta-2">
        em {mesPorExtenso(previsao.mes)}, provavelmente entre {reais(previsao.minimo!)} e {reais(previsao.maximo!)}
      </p>
      <div className="mt-6 flex h-3 gap-0.5" aria-hidden>
        {partes.map((p) => (
          <span key={p.nome} className={`${p.cor} first:rounded-l-[4px] last:rounded-r-[4px]`} style={{ flexGrow: p.valor, flexBasis: 0 }} />
        ))}
      </div>
      <dl className="mt-3 space-y-1.5 text-[0.9375rem]">
        {partes.map((p) => (
          <div key={p.nome} className="flex items-center gap-2">
            <span className={`h-2.5 w-2.5 rounded-[3px] ${p.cor}`} aria-hidden />
            <dt className="mr-auto text-tinta-2">{p.nome}</dt>
            <dd>{reais(p.valor)}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-5 text-sm text-tinta-2">
        Testada em {previsao.meses_testados} meses passados, errou em média {reais(previsao.erro_medio!)} (
        {porcentagem(100 * previsao.erro_percentual!)})
        {ganho > 0.01 ? `, ${porcentagem(Math.round(100 * ganho))} menos do que repetir o mês anterior.` : '.'}
        {parcial && ' O mês atual está incompleto, então a previsão tende a ficar baixa.'}
      </p>
    </div>
  )
}

function Compromissos({ recorrentes }: { recorrentes: Recorrentes }) {
  const linhas = [
    ...[...recorrentes.contas_fixas, ...recorrentes.assinaturas].map((r) => ({
      nome: r.descricao, detalhe: `Próxima em ${diaMes(r.proxima_cobranca)}`, valor: r.valor_mensal,
    })),
    ...recorrentes.parcelas.map((p) => ({
      nome: p.descricao, detalhe: `Faltam ${p.faltam}, ${reais(p.valor_restante)} no total; termina em ${mesPorExtenso(p.termina)}`,
      valor: p.valor_parcela,
    })),
    ...recorrentes.possiveis.map((r) => ({
      nome: r.descricao, detalhe: 'Apareceu em 2 meses; pode ser recorrente', valor: r.valor_mensal,
    })),
  ]
  if (linhas.length === 0) return <p className="text-tinta-2">Nenhuma cobrança que se repete foi encontrada até este mês.</p>
  return (
    <>
      {recorrentes.total_mensal > 0 && (
        <p className="text-tinta-2">
          As cobranças confirmadas somam <strong className="font-semibold text-tinta">{reais(recorrentes.total_mensal)}</strong> por mês,{' '}
          {reais(recorrentes.total_anual)} por ano.
        </p>
      )}
      <ul className="mt-3 grid gap-x-12 md:grid-cols-2">
        {linhas.map((l, i) => (
          <li key={i} className="flex items-baseline justify-between gap-4 border-b border-linha py-3">
            <span className="min-w-0 break-words">
              {l.nome}
              <span className="block text-sm text-tinta-2">{l.detalhe}</span>
            </span>
            <span className="whitespace-nowrap">{reais(l.valor)}</span>
          </li>
        ))}
      </ul>
    </>
  )
}

export function Analises({ dados, demo }: { dados: Dados; demo: boolean }) {
  const { resumo, transacoes, transacoesAnteriores, relatorio, previsao, variacao, recorrentes } = dados
  const parcial = mesParcial(transacoes)
  const avisoVariacao = parcial
    ? 'O extrato deste mês ainda está incompleto.'
    : mesParcial(transacoesAnteriores)
      ? 'O extrato do mês anterior está incompleto, então a diferença parece maior do que é.'
      : undefined

  return (
    <div className="space-y-16">
      <h1 className="text-3xl font-semibold tracking-[-0.025em] sm:text-4xl">Análises de {mesPorExtenso(resumo.mes)}</h1>
      <Secao titulo="O que fugiu do normal" id="alertas">
        <Alertas anomalias={relatorio.anomalias} semHistorico={relatorio.situacao.meses_comparados < 4} />
      </Secao>
      <Secao titulo="Por que mudou" id="variacao">
        <Variacao variacao={variacao} aviso={avisoVariacao} />
      </Secao>
      <div className="grid gap-x-14 gap-y-16 lg:grid-cols-2">
        <Secao titulo="Próximo mês" id="previsao">
          <ProximoMes previsao={previsao} parcial={parcial} />
        </Secao>
        <Secao titulo="Dia a dia" id="dias">
          <Calendario key={resumo.mes} mes={resumo.mes} transacoes={transacoes} />
        </Secao>
      </div>
      <Secao titulo="E se você cortasse?" id="simulador">
        <Simulador key={resumo.mes} mes={resumo.mes} porCategoria={resumo.por_categoria} recorrentes={recorrentes} />
      </Secao>
      <Secao titulo="O que se repete todo mês" id="compromissos">
        <Compromissos recorrentes={recorrentes} />
      </Secao>
      <Secao titulo="Aviso por e-mail" id="aviso">
        <AvisoEmail key={resumo.mes} mes={resumo.mes} demo={demo} />
      </Secao>
    </div>
  )
}
