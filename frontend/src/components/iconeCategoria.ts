import type { NomeIcone } from './Icone'

const POR_CATEGORIA: Record<string, NomeIcone> = {
  Alimentação: 'cafe',
  Mercado: 'carrinho',
  Transporte: 'carro',
  Moradia: 'casa',
  'Contas e Serviços': 'raio',
  Assinaturas: 'play',
  Saúde: 'coracao',
  Educação: 'livro',
  Lazer: 'ingresso',
  Compras: 'sacola',
  Transferências: 'trocar',
  Outros: 'pontos',
}

export const iconeDaCategoria = (categoria: string): NomeIcone => POR_CATEGORIA[categoria] ?? 'pontos'
