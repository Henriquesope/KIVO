// Ponte entre os tokens do CSS (@theme em index.css) e o que é desenhado em JS/SVG,
// como os gráficos do Recharts, que recebem cor por atributo e não por classe.
// A fonte da verdade continua sendo o CSS: aqui só se lê o valor calculado.

export type Token =
  | 'tinta'
  | 'tinta-2'
  | 'tinta-3'
  | 'lavanda'
  | 'linha'
  | 'menu'
  | 'grafico'
  | 'spark-1'
  | 'spark-2'
  | 'positivo'
  | 'serie-1'
  | 'serie-2'
  | 'serie-3'
  | 'serie-4'
  | 'serie-5'
  | 'serie-6'

const cache = new Map<Token, string>()

export function cor(nome: Token): string {
  let valor = cache.get(nome)
  if (valor === undefined) {
    valor = getComputedStyle(document.documentElement).getPropertyValue(`--color-${nome}`).trim()
    cache.set(nome, valor)
  }
  return valor
}
