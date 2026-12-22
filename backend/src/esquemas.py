"""Formatos de entrada e saída da API."""
from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel

from src.dominio.perfil import Objetivo, Renda
from src.dominio.regras import CATEGORIAS

PADRAO_MES = r"^\d{4}-\d{2}$"

Categoria = Literal[tuple(CATEGORIAS)]


class Transacao(BaseModel):
    id: int
    data: date
    descricao: str
    valor: float
    tipo: Literal["saida", "entrada"]
    banco: str
    categoria: str
    parcela_atual: int | None
    parcela_total: int | None
    corrigida: bool


class ResultadoEnvio(BaseModel):
    arquivo: str
    banco: str
    linhas: int
    novas: int
    repetidas: int


class Correcao(BaseModel):
    categoria: Categoria


class TotalCategoria(BaseModel):
    categoria: str
    valor: float


class Mes(BaseModel):
    mes: str
    total: float
    por_categoria: dict[str, float]


class Gasto(BaseModel):
    data: date
    descricao: str
    categoria: str
    valor: float


class Outros(BaseModel):
    quantidade: int
    total_saidas: int
    percentual: float


class Resumo(BaseModel):
    mes: str
    total: float
    sobra: float | None
    por_categoria: list[TotalCategoria]
    evolucao: list[Mes]
    top_gastos: list[Gasto]
    outros: Outros


class Recorrente(BaseModel):
    descricao: str
    categoria: str
    tipo_recorrente: Literal["assinatura", "conta fixa"]
    status: Literal["recorrente", "possível"]
    meses: int
    intervalo_medio: float
    variacao: float
    valor_mensal: float
    custo_anual: float
    ultima_cobranca: date
    proxima_cobranca: date


class Parcela(BaseModel):
    descricao: str
    parcela_atual: int
    parcela_total: int
    valor_parcela: float
    faltam: int
    valor_restante: float
    termina: str


class Recorrentes(BaseModel):
    mes: str
    assinaturas: list[Recorrente]
    contas_fixas: list[Recorrente]
    possiveis: list[Recorrente]
    parcelas: list[Parcela]
    alertas: list[str]
    total_assinaturas: float
    total_assinaturas_anual: float
    total_contas_fixas: float
    total_restante_parcelas: float
    total_mensal: float
    total_anual: float


class ItemAnomalia(BaseModel):
    tipo: Literal["duplicada", "gasto_avulso", "categoria_acima", "reajuste", "nova_assinatura"]
    descricao: str
    categoria: str
    data: date | None
    valor: float
    referencia: float | None
    excesso: float
    explicacao: str


class SituacaoMes(BaseModel):
    mes: str
    status: Literal["acima", "dentro", "abaixo", "sem_historico"]
    total: float
    normal: float | None
    faixa_min: float | None
    faixa_max: float | None
    meses_comparados: int
    limite: float | None


class RelatorioAnomalias(BaseModel):
    mes: str
    situacao: SituacaoMes
    anomalias: list[ItemAnomalia]


class PrevisaoMes(BaseModel):
    mes: str
    disponivel: bool
    motivo: str | None
    total: float | None
    minimo: float | None
    maximo: float | None
    recorrentes: float | None
    parcelas: float | None
    variavel: float | None
    modelo: str | None
    erro_medio: float | None
    erro_percentual: float | None
    erro_repetir_ultimo_mes: float | None
    meses_testados: int


class VariacaoCategoria(BaseModel):
    categoria: str
    antes: float
    depois: float
    diferenca: float
    compras_antes: int
    compras_depois: int
    efeito_quantidade: float
    efeito_preco: float


class VariacaoLugar(BaseModel):
    descricao: str
    antes: float
    depois: float
    diferenca: float


class Variacao(BaseModel):
    mes: str
    comparado_com: str
    total_antes: float
    total_depois: float
    diferenca: float
    percentual: float | None
    categorias: list[VariacaoCategoria]
    lugares: list[VariacaoLugar]


class ItemSimulado(BaseModel):
    acao: Literal["cortar", "cancelar"]
    alvo: str
    economia_mensal: float
    percentual: float | None = None


class ResultadoSimulacao(BaseModel):
    meses_de_base: list[str]
    gasto_mensal_atual: float
    gasto_mensal_simulado: float
    economia_mensal: float
    economia_anual: float
    itens: list[ItemSimulado]


class Aviso(BaseModel):
    mes: str
    status: Literal["acima", "dentro", "abaixo", "sem_historico"]
    assunto: str
    texto: str
    conectado: bool
    ja_enviado: bool


class ResultadoAviso(BaseModel):
    enviado: bool
    motivo: Literal["gmail_desconectado", "sem_historico", "ja_enviado"] | None
    mes: str
    status: str


class Estado(BaseModel):
    demo: bool
    chat: bool
    dados_antigos: bool


class Conta(BaseModel):
    nome: str
    email: str
    dados_antigos: bool
    perfil_visto: bool
    gmail: bool
    renda: Renda | None
    renda_mensal: float | None
    limite_mensal: float | None
    objetivo: Objetivo | None


class RascunhoRecebimento(BaseModel):
    trabalho: str
    cliente: str
    valor: float | None
    previsto: str | None


class Recebimento(BaseModel):
    id: int
    trabalho: str
    cliente: str
    valor: float
    previsto: str
    recebido_em: str | None
    transacao: int | None
    situacao: Literal["previsto", "atrasado", "recebido"]


class PagamentoSugerido(BaseModel):
    recebimento: int
    transacao: int
    data: str
    descricao: str
    valor: float


class TotalMes(BaseModel):
    mes: str
    total: float


class ProximoMes(BaseModel):
    mes: str
    entra: float
    gasto_previsto: float
    diferenca: float


class PainelRecebimentos(BaseModel):
    total_a_receber: float
    total_atrasado: float
    por_mes: list[TotalMes]
    abertos: list[Recebimento]
    recebidos: list[Recebimento]
    proximo_mes: ProximoMes | None
    sugestoes: list[PagamentoSugerido]


def registros(df: pd.DataFrame) -> list[dict]:
    """DataFrame → lista de dicts com tipos do Python (date, None no lugar de NaN/NA)."""
    df = df.copy()
    for coluna in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[coluna]):
            df[coluna] = df[coluna].dt.date
        elif isinstance(df[coluna].dtype, pd.PeriodDtype):
            df[coluna] = df[coluna].astype(str)
    return df.astype(object).where(df.notna(), None).to_dict("records")
