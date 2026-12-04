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
