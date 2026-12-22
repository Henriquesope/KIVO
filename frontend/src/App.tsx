import { useEffect, useState } from 'react'
import { Topo } from './components/Topo'
import { Upload } from './components/Upload'
import { TODAS } from './filtros'
import { useConversa } from './hooks/useConversa'
import { useDadosDoMes } from './hooks/useDadosDoMes'
import { useTela } from './hooks/useTela'
import { api } from './services/api'
import { Analises } from './telas/Analises'
import { Conversar } from './telas/Conversar'
import { Resumo } from './telas/Resumo'
import type { EstadoApp } from './types'

const TITULOS = { resumo: 'Resumo', analises: 'Análises', conversar: 'Conversar' }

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

export default function App() {
  const tela = useTela()
  const { estado, dados, categorias, erro, atualizando, meses, carregar, corrigir } = useDadosDoMes()
  const conversa = useConversa()
  const [ligado, setLigado] = useState<EstadoApp | null>(null)
  const [importando, setImportando] = useState(false)
  const [categoria, setCategoria] = useState(TODAS)

  useEffect(() => {
    // Sem resposta, `erro` do carregamento principal já avisa que a API está fora.
    api.estado().then(setLigado, () => {})
  }, [])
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
        demo={ligado?.demo ?? false}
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
          aberto={importando || estado === 'vazio'}
          primeiro={estado === 'vazio'}
          avisar={ligado?.gmail ?? false}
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

        {estado === 'carregando' && <Esqueleto />}

        {estado === 'pronto' && dados && (
          <div key={`${tela}-${dados.resumo.mes}`} className="surgir">
            {tela === 'resumo' && (
              <Resumo
                dados={dados}
                categorias={categorias}
                categoria={categoria}
                aoFiltrar={setCategoria}
                aoTrocarMes={trocarMes}
                aoCorrigir={corrigir}
              />
            )}
            {tela === 'analises' && <Analises dados={dados} demo={ligado?.demo ?? false} />}
            {tela === 'conversar' && ligado && <Conversar conversa={conversa} ligado={ligado.chat} />}
          </div>
        )}
      </main>
    </>
  )
}
