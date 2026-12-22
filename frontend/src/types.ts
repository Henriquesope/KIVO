// Espelham os modelos Pydantic de backend/src/esquemas.py.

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
  /** Renda informada no perfil menos o total. */
  sobra: number | null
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
  total_assinaturas: number
  total_assinaturas_anual: number
  total_contas_fixas: number
  total_restante_parcelas: number
  total_mensal: number
  total_anual: number
}

export type StatusMes = 'acima' | 'dentro' | 'abaixo' | 'sem_historico'

export interface Situacao {
  mes: string
  status: StatusMes
  total: number
  normal: number | null
  faixa_min: number | null
  faixa_max: number | null
  meses_comparados: number
  limite: number | null
}

export interface Anomalia {
  tipo: 'duplicada' | 'gasto_avulso' | 'categoria_acima' | 'reajuste' | 'nova_assinatura'
  descricao: string
  categoria: string
  data: string | null
  valor: number
  referencia: number | null
  excesso: number
  explicacao: string
}

export interface RelatorioAnomalias {
  mes: string
  situacao: Situacao
  anomalias: Anomalia[]
}

export interface Previsao {
  mes: string
  disponivel: boolean
  motivo: string | null
  total: number | null
  minimo: number | null
  maximo: number | null
  recorrentes: number | null
  parcelas: number | null
  variavel: number | null
  modelo: string | null
  erro_medio: number | null
  erro_percentual: number | null
  erro_repetir_ultimo_mes: number | null
  meses_testados: number
}

export interface VariacaoCategoria {
  categoria: string
  antes: number
  depois: number
  diferenca: number
  compras_antes: number
  compras_depois: number
  efeito_quantidade: number
  efeito_preco: number
}

export interface Variacao {
  mes: string
  comparado_com: string
  total_antes: number
  total_depois: number
  diferenca: number
  percentual: number | null
  categorias: VariacaoCategoria[]
  lugares: { descricao: string; antes: number; depois: number; diferenca: number }[]
}

export interface Simulacao {
  meses_de_base: string[]
  gasto_mensal_atual: number
  gasto_mensal_simulado: number
  economia_mensal: number
  economia_anual: number
}

export interface Aviso {
  mes: string
  status: StatusMes
  assunto: string
  texto: string
  conectado: boolean
  ja_enviado: boolean
}

export interface ResultadoAviso {
  enviado: boolean
  motivo: 'gmail_desconectado' | 'sem_historico' | 'ja_enviado' | null
  mes: string
  status: StatusMes
}

export interface EstadoApp {
  demo: boolean
  chat: boolean
  /** Extratos de antes das contas, esperando a primeira conta. */
  dados_antigos: boolean
}

export type Renda = 'salario' | 'conta_propria' | 'os_dois' | 'estudante'
export type Objetivo = 'gastar_menos' | 'guardar' | 'organizar'

export interface Perfil {
  renda: Renda | null
  renda_mensal: number | null
  limite_mensal: number | null
  objetivo: Objetivo | null
}

export interface Conta extends Perfil {
  nome: string
  email: string
  dados_antigos: boolean
  perfil_visto: boolean
  /** O aviso por e-mail está ligado para esta conta. */
  gmail: boolean
}

export interface NovoRecebimento {
  trabalho: string
  cliente: string
  valor: number
  /** Só o mês ("2027-01") ou um dia ("2027-01-15"). */
  previsto: string
}

/** O que o Gemini entendeu da frase; o que ele não achou vem vazio. */
export interface RascunhoRecebimento {
  trabalho: string
  cliente: string
  valor: number | null
  previsto: string | null
}

export interface Recebimento extends NovoRecebimento {
  id: number
  recebido_em: string | null
  transacao: number | null
  situacao: 'previsto' | 'atrasado' | 'recebido'
}

export interface PainelRecebimentos {
  total_a_receber: number
  total_atrasado: number
  por_mes: { mes: string; total: number }[]
  abertos: Recebimento[]
  recebidos: Recebimento[]
  proximo_mes: { mes: string; entra: number; gasto_previsto: number; diferenca: number } | null
  /** Depósitos do extrato que parecem ser o pagamento de um trabalho em aberto. */
  sugestoes: { recebimento: number; transacao: number; data: string; descricao: string; valor: number }[]
}
