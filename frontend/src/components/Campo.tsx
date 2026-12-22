import { useId, type InputHTMLAttributes, type ReactNode } from 'react'

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  rotulo: string
  ajuda?: ReactNode
}

export function Campo({ rotulo, ajuda, ...entrada }: Props) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="font-medium">
        {rotulo}
      </label>
      <input
        id={id}
        aria-describedby={ajuda ? `${id}-ajuda` : undefined}
        className="mt-1.5 block min-h-12 w-full rounded-xl bg-folha px-4 ring-1 ring-linha placeholder:text-tinta-2 focus:ring-2 focus:ring-destaque focus:outline-none"
        {...entrada}
      />
      {ajuda && (
        <p id={`${id}-ajuda`} className="mt-1.5 text-sm text-tinta-2">
          {ajuda}
        </p>
      )}
    </div>
  )
}
