// Espelham os modelos Pydantic de backend/api.py.

export type Tipo = 'saida' | 'entrada'

export interface Transacao {
  id: number
  data: string
  descricao: string
  valor: number
  tipo: Tipo
  banco: string
  categoria: string
  parcela_atual: number | null
  parcela_total: number | null
  corrigida: boolean
}

export interface ResultadoEnvio {
  arquivo: string
  banco: string
  linhas: number
  novas: number
  repetidas: number
}

export interface TotalCategoria {
  categoria: string
  valor: number
}

export interface MesEvolucao {
  mes: string
  total: number
  por_categoria: Record<string, number>
}

export interface Gasto {
  data: string
  descricao: string
  categoria: string
  valor: number
}

export interface Resumo {
  mes: string
  total: number
  por_categoria: TotalCategoria[]
  evolucao: MesEvolucao[]
  top_gastos: Gasto[]
  outros: { quantidade: number; total_saidas: number; percentual: number }
}

export interface Recorrente {
  descricao: string
  categoria: string
  tipo_recorrente: 'assinatura' | 'conta fixa'
  status: 'recorrente' | 'possível'
  meses: number
  intervalo_medio: number
  variacao: number
  valor_mensal: number
  custo_anual: number
  ultima_cobranca: string
  proxima_cobranca: string
}

export interface Parcela {
  descricao: string
  parcela_atual: number
  parcela_total: number
  valor_parcela: number
  faltam: number
  valor_restante: number
  termina: string
}

export interface Recorrentes {
  mes: string
  assinaturas: Recorrente[]
  contas_fixas: Recorrente[]
  possiveis: Recorrente[]
  parcelas: Parcela[]
  alertas: string[]
  total_mensal: number
  total_anual: number
}
