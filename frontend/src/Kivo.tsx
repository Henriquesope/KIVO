import { useEffect, useState } from 'react'
import { Topo } from './components/Topo'
import { Upload } from './components/Upload'
import { TODAS } from './filtros'
import { useConversa } from './hooks/useConversa'
import { useDadosDoMes } from './hooks/useDadosDoMes'
import { useTela } from './hooks/useTela'
import { Analises } from './telas/Analises'
import { Conta } from './telas/Conta'
import { Conversar } from './telas/Conversar'
import { Resumo } from './telas/Resumo'
import type { Conta as DadosConta, EstadoApp } from './types'

const TITULOS = { resumo: 'Resumo', analises: 'Análises', conversar: 'Conversar', conta: 'Conta' }

function Esqueleto() {
  return (
    <div className="pensando space-y-14" aria-label="Carregando">
      <div className="grid gap-12 lg:grid-cols-[2fr_3fr]">
        <div className="h-32 rounded-2xl bg-suave" />
        <div className="h-60 rounded-2xl bg-suave" />
      </div>
      <div className="h-64 rounded-2xl bg-suave" />
    </div>
  )
}

interface Props {
  app: EstadoApp
  conta: DadosConta
  aoMudarConta: (conta: DadosConta) => void
  aoSair: (aviso?: string) => void
}

export function Kivo({ app, conta, aoMudarConta, aoSair }: Props) {
  const pedida = useTela()
  const tela = app.demo && pedida === 'conta' ? 'resumo' : pedida
  const { estado, dados, categorias, erro, atualizando, meses, carregar, corrigir } = useDadosDoMes()
  const conversa = useConversa()
  const [importando, setImportando] = useState(false)
  const [categoria, setCategoria] = useState(TODAS)

  useEffect(() => {
    document.title = `${TITULOS[tela]} · Kivo`
  }, [tela])

  const trocarMes = (mes: string) => {
    setCategoria(TODAS)
    carregar(mes)
  }

  return (
    <>
      <Topo
        tela={tela}
        mes={dados?.resumo.mes}
        meses={meses}
        demo={app.demo}
        nome={conta.nome}
        importando={importando}
        aoTrocarMes={trocarMes}
        aoImportar={() => {
          setImportando((v) => !v)
          window.scrollTo({ top: 0, behavior: 'smooth' })
        }}
      />
      <main className="mx-auto max-w-5xl px-4 pt-8 pb-20 sm:px-6 sm:pt-12" aria-busy={atualizando}>
        {/* Sem mês: a API devolve o mais recente, que costuma ser o que acabou de chegar. */}
        <Upload
          aberto={tela !== 'conta' && (importando || estado === 'vazio')}
          primeiro={estado === 'vazio'}
          avisar={conta.gmail}
          aoAbrir={() => setImportando(true)}
          aoFechar={() => setImportando(false)}
          aoEnviar={() => carregar()}
        />

        {erro && (
          <p role="alert" className="mb-8 text-critico">
            {erro}{' '}
            <button type="button" onClick={() => carregar(dados?.resumo.mes)} className="link">Tentar de novo</button>
          </p>
        )}

        {tela === 'conta' && (
          <Conta
            conta={conta}
            aoSair={aoSair}
            aoMudar={(nova) => {
              aoMudarConta(nova)
              carregar(dados?.resumo.mes, true) // limite e renda mudam o resumo
            }}
          />
        )}

        {tela !== 'conta' && estado === 'carregando' && <Esqueleto />}

        {tela !== 'conta' && estado === 'pronto' && dados && (
          <div key={`${tela}-${dados.resumo.mes}`} className="surgir">
            {tela === 'resumo' && (
              <Resumo
                dados={dados}
                objetivo={conta.objetivo}
                categorias={categorias}
                categoria={categoria}
                aoFiltrar={setCategoria}
                aoTrocarMes={trocarMes}
                aoCorrigir={corrigir}
              />
            )}
            {tela === 'analises' && <Analises dados={dados} demo={app.demo} />}
            {tela === 'conversar' && <Conversar conversa={conversa} ligado={app.chat} />}
          </div>
        )}
      </main>
    </>
  )
}
