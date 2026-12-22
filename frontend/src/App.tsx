import { Kivo } from './Kivo'
import { useSessao } from './hooks/useSessao'
import { BoasVindas } from './telas/BoasVindas'
import { Entrar } from './telas/Entrar'

// Decide quem está usando. A Kivo só é montada com uma conta aberta, e desmontada ao sair:
// extratos e conversa de uma pessoa não ficam na memória para a próxima.
export default function App() {
  const { sessao, abrir, entrou, saiu } = useSessao()

  if (sessao.etapa === 'carregando') return null
  if (sessao.etapa === 'erro')
    return (
      <main className="mx-auto max-w-prose px-4 py-20">
        <p role="alert" className="text-critico">
          {sessao.mensagem}{' '}
          <button type="button" onClick={abrir} className="link">Tentar de novo</button>
        </p>
      </main>
    )
  if (sessao.etapa === 'fora') return <Entrar dadosAntigos={sessao.app.dados_antigos} aviso={sessao.aviso} aoEntrar={entrou} />
  if (!sessao.conta.perfil_visto) return <BoasVindas conta={sessao.conta} aoSalvar={entrou} />
  return <Kivo key={sessao.conta.email} app={sessao.app} conta={sessao.conta} aoMudarConta={entrou} aoSair={saiu} />
}
