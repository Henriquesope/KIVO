const moeda = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const moedaCurta = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  notation: 'compact',
  maximumFractionDigits: 1,
})
const nomeDoMes = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric' })
const mesCurto = new Intl.DateTimeFormat('pt-BR', { month: 'short' })

export const reais = (valor: number) => moeda.format(valor)
export const reaisCurto = (valor: number) => moedaCurta.format(valor)

// "2026-11-05" → "05/11". Sem new Date() para o fuso não puxar o dia para trás.
export function diaMes(data: string) {
  const [, mes, dia] = data.split('-')
  return `${dia}/${mes}`
}

function primeiroDia(mes: string) {
  const [ano, numero] = mes.split('-').map(Number)
  return new Date(ano, numero - 1, 1)
}

// "2026-11" → "novembro de 2026"
export const mesPorExtenso = (mes: string) => nomeDoMes.format(primeiroDia(mes))

// "2026-11" → "nov/26"
export function mesAbreviado(mes: string) {
  const nome = mesCurto.format(primeiroDia(mes)).replace('.', '')
  return `${nome}/${mes.slice(2, 4)}`
}

export const porcentagem = (valor: number) =>
  `${valor.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`

/** "3.500,00", "3500" ou "R$ 3500.5" → número. Vazio → null; texto que não é um valor → undefined. */
export function lerReais(texto: string): number | null | undefined {
  const limpo = texto.replace(/R\$|\s/g, '')
  if (!limpo) return null
  let numero: string
  if (/^\d{1,3}(\.\d{3})+(,\d{1,2})?$|^\d+(,\d{1,2})?$/.test(limpo)) numero = limpo.replaceAll('.', '').replace(',', '.')
  else if (/^\d+\.\d{1,2}$/.test(limpo)) numero = limpo
  else return undefined
  return Number(numero) || null
}

export const emReais = (valor: number | null) =>
  valor === null ? '' : valor.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** "2027-01" → "janeiro de 2027"; "2027-01-15" → "15/01/2027". */
export const dataCombinada = (data: string) =>
  data.length === 7 ? mesPorExtenso(data) : data.split('-').reverse().join('/')

/** Meses "AAAA-MM" em volta de hoje: mesesAPartirDe(hoje, -2, 15) começa dois meses atrás. */
export const mesesAPartirDe = (hoje: Date, inicio: number, quantos: number) =>
  Array.from({ length: quantos }, (_, i) => {
    const d = new Date(hoje.getFullYear(), hoje.getMonth() + inicio + i, 1)
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  })
