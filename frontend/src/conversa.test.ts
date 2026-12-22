import { describe, expect, it } from 'vitest'
import { criarLeitor } from './services/conversa'
import { formatar } from './textoFormatado'

describe('leitor de eventos', () => {
  it('espera o evento terminar de chegar', () => {
    const ler = criarLeitor()
    expect(ler('data: {"tipo":"tex')).toEqual([])
    expect(ler('to","texto":"oi"}\n\ndata: {"tipo":"erro","mensagem":"x"}\n\n')).toEqual([
      { tipo: 'texto', texto: 'oi' },
      { tipo: 'erro', mensagem: 'x' },
    ])
  })
})

describe('texto da resposta', () => {
  it('separa parágrafos, listas e negrito', () => {
    expect(formatar('Total: **R$ 10**\n\n- um\n- dois')).toEqual([
      { tipo: 'paragrafo', trechos: [{ texto: 'Total: ', negrito: false }, { texto: 'R$ 10', negrito: true }] },
      { tipo: 'lista', itens: [[{ texto: 'um', negrito: false }], [{ texto: 'dois', negrito: false }]] },
    ])
  })

  it('link e imagem continuam sendo texto', () => {
    const [bloco] = formatar('![x](http://mau.com?d=1) <img src=x>')
    expect(bloco).toEqual({ tipo: 'paragrafo', trechos: [{ texto: '![x](http://mau.com?d=1) <img src=x>', negrito: false }] })
  })
})
