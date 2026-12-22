import pandas as pd
from fastapi import APIRouter

from src.dados import banco
from src.dominio import analise
from src.dominio.regras import resumo_outros
from src.esquemas import Mes, Recorrentes, Resumo, TotalCategoria, registros
from src.rotas.comum import ConfigApp, MesOuRecente, escolher_mes

rotas = APIRouter(tags=["análise"])


@rotas.get("/resumo", response_model=Resumo)
def resumo(config: ConfigApp, mes: MesOuRecente = None):
    df = banco.carregar_transacoes(config.caminho_banco)
    periodo = escolher_mes(df, mes)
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
        top_gastos=registros(analise.top_gastos(df, periodo)),
        outros=resumo_outros(do_mes),
    )


@rotas.get("/recorrentes", response_model=Recorrentes)
def recorrentes(config: ConfigApp, mes: MesOuRecente = None):
    df = banco.carregar_transacoes(config.caminho_banco)
    periodo = escolher_mes(df, mes)
    rec = analise.recorrentes(df, periodo)
    confirmadas = rec[rec["status"] == "recorrente"]
    mensal = round(float(confirmadas["valor_mensal"].sum()), 2)
    return Recorrentes(
        mes=str(periodo),
        assinaturas=registros(confirmadas[confirmadas["tipo_recorrente"] == "assinatura"]),
        contas_fixas=registros(confirmadas[confirmadas["tipo_recorrente"] == "conta fixa"]),
        possiveis=registros(rec[rec["status"] == "possível"]),
        parcelas=registros(analise.parcelas(df, periodo)),
        alertas=analise.alertas(df, periodo),
        total_mensal=mensal,
        total_anual=round(mensal * 12, 2),
    )
