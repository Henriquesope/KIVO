import { useRef, useState, type DragEvent } from 'react'
import { api, ErroApi } from '../services/api'

interface Props {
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
}

export function Upload({ aoEnviar, destaque = false }: Props) {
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

  function soltar(evento: DragEvent) {
    evento.preventDefault()
    setArrastando(false)
    enviar([...evento.dataTransfer.files])
  }

  const borda = arrastando ? 'border-serie-1 bg-blue-50' : 'border-eixo bg-superficie'

  return (
    <section aria-label="Enviar extratos">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setArrastando(true)
        }}
        onDragLeave={() => setArrastando(false)}
        onDrop={soltar}
        className={`rounded-xl border-2 border-dashed transition-colors ${borda} ${
          destaque ? 'px-6 py-14 text-center' : 'flex flex-wrap items-center gap-3 px-4 py-3'
        }`}
      >
        <p className={destaque ? 'text-lg font-medium' : 'text-sm text-tinta-2'}>
          {enviando ? 'Enviando…' : 'Arraste os CSVs do banco para cá'}
        </p>
        {destaque && (
          <p className="mt-1 text-sm text-tinta-2">Nubank cartão, Nubank conta ou Mercado Pago</p>
        )}
        <button
          type="button"
          disabled={enviando}
          onClick={() => entrada.current?.click()}
          className={`rounded-lg bg-serie-1 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50 ${
            destaque ? 'mt-5' : 'ml-auto'
          }`}
        >
          Escolher arquivos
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
      </div>

      {resultados.length > 0 && (
        <ul className="mt-2 space-y-1 text-sm" aria-live="polite">
          {resultados.map((r) => (
            <li key={r.arquivo} className={r.ok ? 'text-positivo' : 'text-critico'}>
              <span aria-hidden>{r.ok ? '✓' : '✕'}</span> <strong>{r.arquivo}</strong> — {r.texto}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
