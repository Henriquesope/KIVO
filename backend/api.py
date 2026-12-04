from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src import analise, banco
from src.gemini import CACHE_PADRAO, classificar_com_gemini, criar_cliente
from src.leitor import ler_bytes
from src.modelo import (
    CATEGORIAS,
    MODELO_PADRAO,
    ROTULADOS_PADRAO,
    carregar_modelo,
    classificar_com_modelo,
    registrar_correcao,
)
from src.regras import aplicar_regras, resumo_outros

BACKEND = Path(__file__).resolve().parent
BANCO_PADRAO = BACKEND / "data" / "gastos.db"
ORIGENS_FRONT = ["http://localhost:5173", "http://127.0.0.1:5173"]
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
    total_mensal: float
    total_anual: float


def _registros(df: pd.DataFrame) -> list[dict]:
    """DataFrame → lista de dicts com tipos do Python (date, None no lugar de NaN/NA)."""
    df = df.copy()
    for coluna in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[coluna]):
            df[coluna] = df[coluna].dt.date
        elif isinstance(df[coluna].dtype, pd.PeriodDtype):
            df[coluna] = df[coluna].astype(str)
    return df.astype(object).where(df.notna(), None).to_dict("records")


def _escolher_mes(df: pd.DataFrame, mes: str | None) -> pd.Period:
    if mes is not None:
        try:
            return pd.Period(mes, freq="M")
        except ValueError:
            raise HTTPException(422, f"Mês inválido: {mes}. Use AAAA-MM, por exemplo 2026-11.")
    if df.empty:
        raise HTTPException(404, "Nenhuma transação salva. Envie um extrato em POST /extratos.")
    return df["data"].max().to_period("M")


def criar_app(
    caminho_banco=BANCO_PADRAO,
    caminho_rotulados=ROTULADOS_PADRAO,
    caminho_modelo=MODELO_PADRAO,
    cliente_gemini=None,
    caminho_cache_gemini=CACHE_PADRAO,
) -> FastAPI:
    """cliente_gemini=None deixa o Gemini desligado (é o padrão nos testes)."""
    app = FastAPI(
        title="Organizador de Gastos",
        description="Envie extratos CSV (Nubank cartão, Nubank conta, Mercado Pago) e veja o resumo do mês.",
    )
    app.add_middleware(
        CORSMiddleware, allow_origins=ORIGENS_FRONT, allow_methods=["*"], allow_headers=["*"])

    def classificar(df: pd.DataFrame) -> pd.DataFrame:
        # Regras → modelo scikit-learn → Gemini; cada um só mexe no que o anterior deixou em Outros.
        df = aplicar_regras(df)
        if Path(caminho_modelo).exists():
            df = classificar_com_modelo(df, carregar_modelo(caminho_modelo))
        return classificar_com_gemini(df, cliente_gemini, caminho_cache_gemini)

    @app.get("/categorias", response_model=list[str], tags=["transações"])
    def listar_categorias():
        return CATEGORIAS

    @app.post("/extratos", response_model=ResultadoEnvio, status_code=201, tags=["extratos"])
    def enviar_extrato(arquivo: UploadFile = File(..., description="CSV exportado do banco")):
        """Lê o CSV, detecta o banco, classifica e salva. Lançamentos já salvos são ignorados."""
        try:
            df = ler_bytes(arquivo.file.read())
        except (ValueError, KeyError) as erro:
            raise HTTPException(400, f"Não consegui ler {arquivo.filename}: {erro}")
        if df.empty:
            raise HTTPException(400, f"{arquivo.filename} não tem nenhum lançamento.")
        novas, repetidas = banco.salvar_transacoes(caminho_banco, classificar(df))
        return ResultadoEnvio(
            arquivo=arquivo.filename, banco=df["banco"].iloc[0], linhas=len(df), novas=novas, repetidas=repetidas)

    @app.get("/transacoes", response_model=list[Transacao], tags=["transações"])
    def listar_transacoes(mes: str | None = Query(None, pattern=PADRAO_MES, description="AAAA-MM; sem ele, todas")):
        periodo = _escolher_mes(pd.DataFrame(), mes) if mes else None
        return _registros(banco.carregar_transacoes(caminho_banco, periodo))

    @app.patch("/transacoes/{id_transacao}", response_model=Transacao, tags=["transações"])
    def corrigir_categoria(id_transacao: int, correcao: Correcao):
        """Corrige a categoria e grava a descrição em rotulados.csv para o próximo treino."""
        linha = banco.corrigir_categoria(caminho_banco, id_transacao, correcao.categoria)
        if linha is None:
            raise HTTPException(404, f"Transação {id_transacao} não encontrada.")
        registrar_correcao(linha["descricao"], correcao.categoria, caminho_rotulados)
        return Transacao(**linha)

    @app.get("/resumo", response_model=Resumo, tags=["análise"])
    def resumo(mes: str | None = Query(None, pattern=PADRAO_MES, description="AAAA-MM; padrão: o mais recente")):
        df = banco.carregar_transacoes(caminho_banco)
        periodo = _escolher_mes(df, mes)
        totais = analise.total_por_categoria(df, periodo)
        tabela = analise.tabela_mes_categoria(df) if not analise.gastos(df).empty else pd.DataFrame()
        do_mes = df[df["data"].dt.to_period("M") == periodo]
        return Resumo(
            mes=str(periodo),
            total=round(float(totais.sum()), 2),
            por_categoria=[TotalCategoria(categoria=c, valor=v) for c, v in totais.items()],
            evolucao=[
                Mes(mes=str(p), total=round(float(linha.sum()), 2), por_categoria=linha.to_dict())
                for p, linha in tabela.iterrows()
            ],
            top_gastos=_registros(analise.top_gastos(df, periodo)),
            outros=resumo_outros(do_mes),
        )

    @app.get("/recorrentes", response_model=Recorrentes, tags=["análise"])
    def recorrentes(mes: str | None = Query(None, pattern=PADRAO_MES, description="AAAA-MM; padrão: o mais recente")):
        df = banco.carregar_transacoes(caminho_banco)
        periodo = _escolher_mes(df, mes)
        rec = analise.recorrentes(df, periodo)
        confirmadas = rec[rec["status"] == "recorrente"]
        mensal = round(float(confirmadas["valor_mensal"].sum()), 2)
        return Recorrentes(
            mes=str(periodo),
            assinaturas=_registros(confirmadas[confirmadas["tipo_recorrente"] == "assinatura"]),
            contas_fixas=_registros(confirmadas[confirmadas["tipo_recorrente"] == "conta fixa"]),
            possiveis=_registros(rec[rec["status"] == "possível"]),
            parcelas=_registros(analise.parcelas(df, periodo)),
            alertas=analise.alertas(df, periodo),
            total_mensal=mensal,
            total_anual=round(mensal * 12, 2),
        )

    return app


load_dotenv(BACKEND / ".env")
app = criar_app(cliente_gemini=criar_cliente())
