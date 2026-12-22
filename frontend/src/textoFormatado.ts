export type Trecho = { texto: string; negrito: boolean }
export type Bloco = { tipo: 'paragrafo'; trechos: Trecho[] } | { tipo: 'lista'; itens: Trecho[][] }

function trechos(linha: string): Trecho[] {
  return linha
    .split(/\*\*(.+?)\*\*/g)
    .map((texto, i) => ({ texto, negrito: i % 2 === 1 }))
    .filter((t) => t.texto)
}

/**
 * Só parágrafos, listas e negrito. Links, imagens e HTML saem como texto comum: a resposta é escrita por
 * um modelo que leu descrições de terceiros, e um link ou imagem poderia levar dados para fora.
 */
export function formatar(texto: string): Bloco[] {
  const blocos: Bloco[] = []
  for (const bruta of texto.split('\n')) {
    const linha = bruta.trim()
    if (!linha) continue
    const item = /^(?:[-*•]|\d+\.)\s+(.*)$/.exec(linha)
    const ultimo = blocos.at(-1)
    if (!item) blocos.push({ tipo: 'paragrafo', trechos: trechos(linha.replace(/^#+\s*/, '')) })
    else if (ultimo?.tipo === 'lista') ultimo.itens.push(trechos(item[1]))
    else blocos.push({ tipo: 'lista', itens: [trechos(item[1])] })
  }
  return blocos
}
