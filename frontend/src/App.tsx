import { useState } from 'react'
import { Assinaturas } from './components/Assinaturas'
import { CardsResumo } from './components/CardsResumo'
import { GraficoCategorias } from './components/GraficoCategorias'
import { GraficoEvolucao } from './components/GraficoEvolucao'
import { Icone } from './components/Icone'
import { Lateral } from './components/Lateral'
import { TabelaTransacoes } from './components/TabelaTransacoes'
import { UltimasTransacoes } from './components/UltimasTransacoes'
import { Upload } from './components/Upload'
import { mesPorExtenso } from './formatar'
import { useDadosDoMes } from './hooks/useDadosDoMes'

function Esqueleto() {
  const bloco = 'vidro animate-pulse'
  return (
    <div className="space-y-5" aria-label="Carregando">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className={`${bloco} h-36`} />
        ))}
      </div>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className={`${bloco} h-80 lg:col-span-2`} />
        <div className={`${bloco} h-80`} />
      </div>
    </div>
  )
}

export default function App() {
  const { estado, dados, categorias, erro, atualizando, cores, meses, carregar, corrigir } = useDadosDoMes()
  const [busca, setBusca] = useState('')

  const alertas = dados?.recorrentes.alertas.length ?? 0

  function buscar(texto: string) {
    setBusca(texto)
    if (texto && window.scrollY < 200) document.getElementById('transacoes')?.scrollIntoView()
  }

  return (
    <div className="moldura mx-auto flex max-w-[96rem] flex-col gap-4 p-3 sm:p-6 lg:m-6 lg:flex-row lg:items-start lg:gap-7 lg:p-5 min-[100rem]:mx-auto">
      <Lateral mes={dados?.resumo.mes} meses={meses} aoTrocarMes={(m) => carregar(m)} />

      <div className="min-w-0 flex-1 space-y-6 lg:py-4 lg:pr-2">
        <header id="inicio" className="flex flex-wrap items-center gap-4">
          <div className="mr-auto">
            <h1 className="text-[2rem] leading-tight font-semibold tracking-[-0.02em]">Olá, Henrique!</h1>
            <p className="mt-1 flex items-center gap-2 text-[15px] text-tinta-2" aria-live="polite">
              {dados ? `Aqui está o resumo de ${mesPorExtenso(dados.resumo.mes)}.` : 'Aqui está o resumo dos seus gastos.'}
              {/* Indicador discreto no lugar de esmaecer a página: opacidade num ancestral isolaria o vidro. */}
              {atualizando && dados && (
                <span className="inline-flex items-center gap-1.5 text-[13px] text-lavanda">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-lavanda" aria-hidden />
                  Atualizando…
                </span>
              )}
            </p>
          </div>
          {dados && (
            <label className="vidro flex h-12 w-full items-center gap-3 rounded-full px-4 focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-lavanda sm:w-72">
              <Icone nome="busca" className="h-5 w-5 shrink-0 text-tinta-2" />
              <input
                type="search"
                value={busca}
                onChange={(e) => buscar(e.target.value)}
                placeholder="Buscar transação…"
                aria-label="Buscar transação"
                className="min-w-0 flex-1 bg-transparent text-[15px] placeholder:text-tinta-2 focus:outline-none"
              />
            </label>
          )}
          {dados && (
            <a
              href="#recorrentes"
              className="vidro vidro-clicavel relative grid h-12 w-12 shrink-0 place-items-center rounded-full"
              aria-label={alertas ? `${alertas} alertas de cobrança` : 'Nenhum alerta de cobrança'}
            >
              <Icone nome="sino" className="h-5 w-5" />
              {alertas > 0 && <span className="absolute top-2.5 right-3 h-2.5 w-2.5 rounded-full bg-critico" />}
            </a>
          )}
          <span
            className="hidden h-12 w-12 shrink-0 place-items-center rounded-full bg-gradient-to-br from-lavanda to-violeta text-lg font-semibold text-sobre-claro sm:grid"
            aria-hidden
          >
            H
          </span>
        </header>

        {erro && (
          <div role="alert" className="vidro flex flex-wrap items-center gap-3 border-critico/60 px-4 py-3 text-sm">
            <Icone nome="erro" className="h-4 w-4 text-critico" />
            <span className="mr-auto">{erro}</span>
            <button type="button" onClick={() => carregar(dados?.resumo.mes)} className="font-medium text-lavanda underline underline-offset-4">
              Tentar de novo
            </button>
          </div>
        )}

        {estado === 'carregando' && <Esqueleto />}

        {estado === 'pronto' && dados && (
          // A chave muda a cada mês: o conteúdo remonta e a entrada em sequência roda de novo.
          <main key={dados.resumo.mes} className="space-y-6" aria-busy={atualizando}>
            <CardsResumo
              ordem={0}
              resumo={dados.resumo}
              transacoes={dados.transacoes}
              transacoesAnteriores={dados.transacoesAnteriores}
            />
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <GraficoEvolucao ordem={4} evolucao={dados.resumo.evolucao} mesSelecionado={dados.resumo.mes} />
              <UltimasTransacoes ordem={5} transacoes={dados.transacoes} cores={cores} />
            </div>
            <div id="categorias" className="grid grid-cols-1 gap-6 xl:grid-cols-[1.15fr_1fr]">
              <GraficoCategorias ordem={6} porCategoria={dados.resumo.por_categoria} total={dados.resumo.total} cores={cores} />
              {/* Sem mês: a API devolve o mais recente, que costuma ser o que acabou de chegar. */}
              <Upload ordem={7} aoEnviar={() => carregar()} />
            </div>
            <Assinaturas ordem={8} recorrentes={dados.recorrentes} />
            <TabelaTransacoes
              ordem={9}
              transacoes={dados.transacoes}
              categorias={categorias}
              busca={busca}
              aoCorrigir={corrigir}
            />
          </main>
        )}

        {estado === 'vazio' && <Upload ordem={0} aoEnviar={() => carregar()} destaque />}
      </div>
    </div>
  )
}
