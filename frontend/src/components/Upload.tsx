import { useEffect, useRef, useState, type CSSProperties, type DragEvent } from 'react'
import { api, ErroApi } from '../services/api'
import { Icone } from './Icone'

interface Props {
  ordem: number
  aoEnviar: () => void
  destaque?: boolean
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

// O banner recebe arquivos arrastados, então é uma <section> própria em vez de um Painel.
export function Upload({ ordem, aoEnviar, destaque = false }: Props) {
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
    if (novos.some((r) => r.ok)) aoEnviar()
  }

  // Soltar o arquivo fora do banner faria o navegador abrir o CSV no lugar do app.
  // A página inteira aceita a soltura e manda para cá; o banner trata a dele antes (defaultPrevented).
  const enviarAtual = useRef(enviar)
  useEffect(() => {
    enviarAtual.current = enviar
  })
  useEffect(() => {
    const sobre = (e: globalThis.DragEvent) => {
      if (e.dataTransfer?.types.includes('Files')) e.preventDefault()
    }
    const solta = (e: globalThis.DragEvent) => {
      if (e.defaultPrevented || !e.dataTransfer?.files.length) return
      e.preventDefault()
      document.getElementById('importar')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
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
      className={`vidro assentar relative overflow-hidden p-7 transition-[border-color] duration-200 ${
        arrastando ? 'border-lavanda' : ''
      } ${destaque ? 'min-h-72' : 'min-h-56'}`}
      style={{ '--ordem': ordem } as CSSProperties}
    >
      <Onda />
      <div className="relative max-w-md">
        <h2 className="text-2xl font-semibold tracking-[-0.02em]">
          {enviando ? 'Enviando os extratos…' : arrastando ? 'Pode soltar' : 'Importe novos extratos'}
        </h2>
        <p className="mt-2 text-[15px] text-tinta-2">
          Arraste os CSVs para cá ou escolha os arquivos. Nubank cartão, Nubank conta, Mercado Pago e Inter conta.
        </p>
        <button type="button" disabled={enviando} onClick={() => entrada.current?.click()} className="botao mt-6">
          Escolher arquivos <Icone nome="seta" className="h-4 w-4" />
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
        {resultados.length > 0 && (
          <ul className="mt-4 space-y-1.5 text-sm" aria-live="polite">
            {resultados.map((r) => (
              <li key={r.arquivo} className={`flex items-center gap-2 ${r.ok ? 'text-positivo' : 'text-critico'}`}>
                <Icone nome={r.ok ? 'ok' : 'erro'} className="h-4 w-4 shrink-0" />
                <span>
                  <strong>{r.arquivo}</strong> — {r.texto}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}

// Ondas de luz azul e violeta no lado direito do banner, desenhadas em SVG.
function Onda() {
  return (
    <svg
      viewBox="0 0 600 300"
      preserveAspectRatio="xMaxYMid slice"
      className="pointer-events-none absolute inset-y-0 right-0 h-full w-full sm:w-3/4"
      aria-hidden
    >
      <defs>
        <linearGradient id="onda-a" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0%" stopColor="#3b4fd8" stopOpacity="0" />
          <stop offset="55%" stopColor="#5b6cf0" stopOpacity="0.55" />
          <stop offset="100%" stopColor="#b9c3ff" stopOpacity="0.9" />
        </linearGradient>
        <linearGradient id="onda-b" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0%" stopColor="#7b5cf0" stopOpacity="0" />
          <stop offset="60%" stopColor="#8f6cf5" stopOpacity="0.6" />
          <stop offset="100%" stopColor="#d4c8ff" stopOpacity="0.8" />
        </linearGradient>
        <filter id="onda-desfoque">
          <feGaussianBlur stdDeviation="3" />
        </filter>
      </defs>
      <path className="onda" d="M140 300 C 300 260, 330 120, 460 90 S 580 10, 600 0 L600 300 Z" fill="url(#onda-a)" />
      <path className="onda onda-2" d="M260 300 C 380 250, 420 190, 510 150 S 590 80, 600 60 L600 300 Z" fill="url(#onda-b)" />
      <path d="M150 300 C 300 255, 335 125, 465 92 S 580 12, 600 2" fill="none" stroke="#e4e8ff" strokeOpacity="0.7" strokeWidth="2" filter="url(#onda-desfoque)" />
    </svg>
  )
}
