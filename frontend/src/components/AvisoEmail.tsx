import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { Aviso } from '../types'

export function AvisoEmail({ mes, demo }: { mes: string; demo: boolean }) {
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [mensagem, setMensagem] = useState<{ texto: string; erro: boolean } | null>(null)

  useEffect(() => {
    let vale = true
    api.aviso(mes).then(
      (a) => vale && setAviso(a),
      (e: Error) => vale && setMensagem({ texto: e.message, erro: true }),
    )
    return () => {
      vale = false
    }
  }, [mes])

  async function enviar() {
    setEnviando(true)
    try {
      const r = await api.enviarAviso(mes, true)
      setMensagem(
        r.enviado
          ? { texto: 'Enviado para o seu e-mail.', erro: false }
          : { texto: 'O Gmail não está conectado. Autorize de novo pelo terminal.', erro: true },
      )
      if (r.enviado) setAviso((a) => a && { ...a, ja_enviado: true })
    } catch (e) {
      setMensagem({ texto: e instanceof Error ? e.message : 'Não consegui enviar.', erro: true })
    } finally {
      setEnviando(false)
    }
  }

  if (!aviso) return <p className={mensagem ? 'text-critico' : 'text-tinta-2'}>{mensagem?.texto ?? 'Montando o aviso…'}</p>

  return (
    <div className="grid gap-x-12 gap-y-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <div className="text-[0.9375rem] text-tinta-2">
        <p>
          Depois de cada importação, a Kivo confere o mês mais recente e manda este e-mail para você. Cada situação de um mês
          gera um aviso só.
        </p>
        {aviso.conectado ? (
          <button type="button" onClick={enviar} disabled={enviando} className="botao mt-5">
            {enviando ? 'Enviando…' : aviso.ja_enviado ? 'Enviar de novo' : 'Enviar agora'}
          </button>
        ) : (
          <p className="mt-4">
            {demo ? (
              'Na demonstração, nenhum e-mail é enviado.'
            ) : (
              <>
                Para ligar, coloque o e-mail desta conta em <code className="text-tinta">KIVO_EMAIL</code>, no arquivo .env, e autorize o Gmail. O passo a
                passo está no README.
              </>
            )}
          </p>
        )}
        <p aria-live="polite" className={`mt-3 ${mensagem?.erro ? 'text-critico' : 'text-dentro'}`}>{mensagem?.texto}</p>
      </div>
      <div className="folha p-6">
        <p className="font-semibold">{aviso.assunto}</p>
        <p className="mt-3 text-[0.9375rem] whitespace-pre-line text-tinta-2">{aviso.texto}</p>
      </div>
    </div>
  )
}
