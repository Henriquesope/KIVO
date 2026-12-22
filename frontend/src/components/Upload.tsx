import { useEffect, useRef, useState, type DragEvent } from 'react'
import { api, ErroApi } from '../services/api'
import type { StatusMes } from '../types'
import { Icone } from './Icone'

interface Props {
  aberto: boolean
  /** Ainda não há dados: a importação é a tela inteira. */
  primeiro: boolean
  /** Gmail ligado: confere o mês e avisa por e-mail depois de importar. */
  avisar: boolean
  aoAbrir: () => void
  aoFechar: () => void
  aoEnviar: () => void
}

interface Resultado {
  arquivo: string
  texto: string
  ok: boolean
}

const NOMES_BANCO: Record<string, string> = {
  nubank_cartao: 'Nubank cartão',
  nubank_conta: 'Nubank conta',
  mercadopago: 'Mercado Pago',
  inter_conta: 'Inter conta',
}

const AVISOS: Record<StatusMes, string> = {
  acima: 'gastos acima do esperado',
  dentro: 'gastos dentro do esperado',
  abaixo: 'gastos abaixo do normal',
  sem_historico: 'resumo do mês',
}

export function Upload({ aberto, primeiro, avisar, aoAbrir, aoFechar, aoEnviar }: Props) {
  const entrada = useRef<HTMLInputElement>(null)
  const [arrastando, setArrastando] = useState(false)
  const [enviando, setEnviando] = useState(false)
  const [resultados, setResultados] = useState<Resultado[]>([])

  async function enviar(arquivos: File[]) {
    if (arquivos.length === 0 || enviando) return
    setEnviando(true)
    const novos: Resultado[] = []
    for (const arquivo of arquivos) {
      try {
        const r = await api.enviarExtrato(arquivo)
        const repetidas = r.repetidas ? `, ${r.repetidas} já estavam salvas` : ''
        novos.push({
          arquivo: arquivo.name,
          texto: `${NOMES_BANCO[r.banco] ?? r.banco}: ${r.novas} novas${repetidas}`,
          ok: true,
        })
      } catch (erro) {
        novos.push({
          arquivo: arquivo.name,
          texto: erro instanceof ErroApi ? erro.message : 'Erro inesperado ao enviar.',
          ok: false,
        })
      }
    }
    setResultados(novos)
    setEnviando(false)
    if (!novos.some((r) => r.ok)) return
    aoEnviar()
    if (!avisar) return
    // Um aviso por lote, e não por arquivo: no meio do lote o mês ainda está incompleto.
    try {
      const r = await api.enviarAviso()
      if (r.enviado) setResultados([...novos, { arquivo: '', texto: `Aviso enviado para o seu e-mail: ${AVISOS[r.status]}.`, ok: true }])
    } catch {
      setResultados([...novos, { arquivo: '', texto: 'Os extratos foram salvos, mas o aviso por e-mail não saiu.', ok: false }])
    }
  }

  // Soltar o arquivo fora do painel faria o navegador abrir o CSV no lugar do app.
  // A página inteira aceita a soltura e manda para cá; o painel trata a dele antes (defaultPrevented).
  const enviarAtual = useRef(enviar)
  const abrirAtual = useRef(aoAbrir)
  useEffect(() => {
    enviarAtual.current = enviar
    abrirAtual.current = aoAbrir
  })
  useEffect(() => {
    const sobre = (e: globalThis.DragEvent) => {
      if (e.dataTransfer?.types.includes('Files')) e.preventDefault()
    }
    const solta = (e: globalThis.DragEvent) => {
      if (e.defaultPrevented || !e.dataTransfer?.files.length) return
      e.preventDefault()
      abrirAtual.current()
      window.scrollTo({ top: 0, behavior: 'smooth' })
      enviarAtual.current([...e.dataTransfer.files])
    }
    window.addEventListener('dragover', sobre)
    window.addEventListener('drop', solta)
    return () => {
      window.removeEventListener('dragover', sobre)
      window.removeEventListener('drop', solta)
    }
  }, [])

  function soltar(evento: DragEvent) {
    evento.preventDefault()
    setArrastando(false)
    enviar([...evento.dataTransfer.files])
  }

  if (!aberto) return null

  return (
    <section
      id="importar"
      aria-label="Importar extratos"
      onDragOver={(e) => {
        e.preventDefault()
        setArrastando(true)
      }}
      onDragLeave={() => setArrastando(false)}
      onDrop={soltar}
      className={`mb-12 rounded-2xl bg-folha p-6 outline-2 -outline-offset-2 transition-[outline-color] duration-150 sm:p-8 ${
        arrastando ? 'outline-destaque' : 'outline-transparent'
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="max-w-prose">
          {primeiro ? (
            <h1 className="text-3xl font-semibold tracking-[-0.025em]">Importe seu primeiro extrato</h1>
          ) : (
            <h2 className="titulo-secao">Importar extratos</h2>
          )}
          <p className="mt-2 text-tinta-2">
            Baixe o CSV no site do banco e solte aqui. Funciona com Nubank (cartão e conta), Mercado Pago e Inter. Os extratos
            ficam neste computador. Com uma chave do Gemini, só a descrição do que a Kivo não souber classificar vai para o Google.
          </p>
        </div>
        {!primeiro && (
          <button type="button" onClick={aoFechar} aria-label="Fechar importação" className="botao-quieto w-11 shrink-0 px-0">
            <Icone nome="erro" className="h-4 w-4" />
          </button>
        )}
      </div>
      <button type="button" disabled={enviando} onClick={() => entrada.current?.click()} className="botao mt-5">
        {enviando ? 'Lendo os extratos…' : arrastando ? 'Pode soltar' : 'Escolher arquivos'}
      </button>
      <input
        ref={entrada}
        type="file"
        accept=".csv,text/csv"
        multiple
        hidden
        onChange={(e) => {
          enviar([...(e.target.files ?? [])])
          e.target.value = ''
        }}
      />
      <ul className="mt-4 space-y-1.5 text-[0.9375rem]" aria-live="polite">
        {resultados.map((r, i) => (
          <li key={i} className="flex items-start gap-2">
            <Icone nome={r.ok ? 'ok' : 'erro'} className={`mt-0.5 h-4.5 w-4.5 shrink-0 ${r.ok ? 'text-dentro' : 'text-critico'}`} />
            <span className="min-w-0 break-words">
              {r.arquivo && <strong className="font-medium">{r.arquivo}: </strong>}
              {r.texto}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
