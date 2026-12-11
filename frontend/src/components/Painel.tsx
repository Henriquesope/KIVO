import type { CSSProperties, ReactNode } from 'react'

interface Props {
  /** Posição na entrada em sequência: quem chama decide, o componente não sabe onde está na página. */
  ordem: number
  as?: 'section' | 'div'
  id?: string
  titulo?: ReactNode
  subtitulo?: ReactNode
  /** Ação no canto do cabeçalho (link "Ver todas", filtros, pílulas). */
  acao?: ReactNode
  className?: string
  children?: ReactNode
  'aria-label'?: string
}

// O painel de vidro padrão: vidro + entrada em sequência + cabeçalho opcional.
export function Painel({ ordem, as: Tag = 'section', id, titulo, subtitulo, acao, className = 'p-6', children, ...aria }: Props) {
  return (
    <Tag id={id} className={`vidro assentar ${className}`} style={{ '--ordem': ordem } as CSSProperties} {...aria}>
      {(titulo || acao) && (
        <div className={`flex flex-wrap justify-between gap-3 ${subtitulo ? 'items-start' : 'items-center'}`}>
          <div className="min-w-0">
            {titulo && <h2 className="text-xl font-semibold tracking-[-0.01em]">{titulo}</h2>}
            {subtitulo && <p className="mt-1 text-[15px] text-tinta-2">{subtitulo}</p>}
          </div>
          {acao}
        </div>
      )}
      {children}
    </Tag>
  )
}
