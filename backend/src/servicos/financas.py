from dataclasses import asdict

import pandas as pd

from src.config import Config
from src.dados import banco
from src.dominio import analise
from src.dominio.anomalias import detectar_anomalias, situacao_do_mes
from src.dominio.previsao import prever_proximo_mes
from src.dominio.regras import CATEGORIAS, normalizar, resumo_outros
from src.dominio.simulacao import simular
from src.dominio.variacao import explicar_variacao
from src.esquemas import registros


class SemDados(Exception):
    pass


def ler_mes(mes: str) -> pd.Period:
    try:
        return pd.Period(mes, freq="M")
    except ValueError:
        raise ValueError(f"Mês inválido: {mes}. Use AAAA-MM, por exemplo 2026-11.")


def _carregar(config: Config, mes: str | None) -> tuple[pd.DataFrame, pd.Period]:
    """Sem mês, usa o mais recente com lançamentos."""
    periodo = ler_mes(mes) if mes is not None else None
    df = banco.carregar_transacoes(config.caminho_banco)
    if periodo is None:
        if df.empty:
            raise SemDados("Nenhuma transação salva. Envie um extrato em POST /extratos.")
        periodo = df["data"].max().to_period("M")
    return df, periodo


def _tabela(df: pd.DataFrame) -> pd.DataFrame:
    return analise.tabela_mes_categoria(df) if not analise.gastos(df).empty else pd.DataFrame()


def resumo(config: Config, mes: str | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    totais = analise.total_por_categoria(df, periodo)
    return {
        "mes": str(periodo),
        "total": round(float(totais.sum()), 2),
        "sobra": round(renda - float(totais.sum()), 2) if (renda := config.perfil.renda_mensal) else None,
        "por_categoria": [{"categoria": c, "valor": float(v)} for c, v in totais.items()],
        "evolucao": [
            {"mes": str(p), "total": round(float(linha.sum()), 2), "por_categoria": linha.to_dict()}
            for p, linha in _tabela(df).iterrows()
        ],
        "top_gastos": registros(analise.top_gastos(df, periodo)),
        "outros": resumo_outros(df[df["data"].dt.to_period("M") == periodo]),
    }


def recorrentes(config: Config, mes: str | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    rec = analise.recorrentes(df, periodo)
    confirmadas = rec[rec["status"] == "recorrente"]
    parcelas = analise.parcelas(df, periodo)
    mensal = round(float(confirmadas["valor_mensal"].sum()), 2)
    por_tipo = confirmadas.groupby("tipo_recorrente")["valor_mensal"].sum()
    return {
        "mes": str(periodo),
        "assinaturas": registros(confirmadas[confirmadas["tipo_recorrente"] == "assinatura"]),
        "contas_fixas": registros(confirmadas[confirmadas["tipo_recorrente"] == "conta fixa"]),
        "possiveis": registros(rec[rec["status"] == "possível"]),
        "parcelas": registros(parcelas),
        "alertas": analise.alertas(df, periodo),
        "total_assinaturas": round(float(por_tipo.get("assinatura", 0)), 2),
        "total_assinaturas_anual": round(float(por_tipo.get("assinatura", 0)) * 12, 2),
        "total_contas_fixas": round(float(por_tipo.get("conta fixa", 0)), 2),
        "total_restante_parcelas": round(float(parcelas["valor_restante"].sum()), 2),
        "total_mensal": mensal,
        "total_anual": round(mensal * 12, 2),
    }


def anomalias(config: Config, mes: str | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    return {
        "mes": str(periodo),
        "situacao": asdict(situacao_do_mes(df, periodo, config.limite_mensal)),
        "anomalias": [asdict(a) for a in detectar_anomalias(df, periodo)],
    }


def previsao(config: Config, mes: str | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    return asdict(prever_proximo_mes(df, periodo))


def variacao(config: Config, mes: str | None = None, comparar_com: str | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    return explicar_variacao(df, periodo, ler_mes(comparar_com) if comparar_com else None)


def simulacao(config: Config, mes: str | None = None, cortes: dict[str, float] | None = None,
              cancelar: list[str] | None = None) -> dict:
    df, periodo = _carregar(config, mes)
    return simular(df, periodo, cortes, cancelar)


def gasto_por_mes(config: Config, categoria: str | None = None) -> list[dict]:
    if categoria is not None and categoria not in CATEGORIAS:
        raise ValueError(f"Categoria desconhecida: {categoria}. Use uma destas: {', '.join(CATEGORIAS)}")
    df, _ = _carregar(config, None)
    tabela = _tabela(df)
    if categoria is None:
        serie = tabela.sum(axis=1)
    else:
        serie = tabela[categoria] if categoria in tabela else pd.Series(0.0, index=tabela.index)
    return [{"mes": str(m), "total": round(float(v), 2)} for m, v in serie.items()]


def buscar_transacoes(config: Config, texto: str | None = None, categoria: str | None = None,
                      mes_inicio: str | None = None, mes_fim: str | None = None,
                      valor_minimo: float | None = None, limite: int = 20) -> dict:
    """Totais de tudo que bateu com o filtro; a lista traz só as maiores."""
    df, _ = _carregar(config, None)
    meses = df["data"].dt.to_period("M")
    filtro = pd.Series(True, index=df.index)
    if texto:
        procurado = normalizar(texto)
        filtro &= df["descricao"].map(lambda d: procurado in normalizar(d)).astype(bool)
    if categoria:
        filtro &= df["categoria"] == categoria
    if mes_inicio:
        filtro &= meses >= ler_mes(mes_inicio)
    if mes_fim:
        filtro &= meses <= ler_mes(mes_fim)
    if valor_minimo is not None:
        filtro &= df["valor"] >= valor_minimo
    achadas = df[filtro]
    por_tipo = achadas.groupby("tipo")["valor"].sum()
    maiores = achadas.nlargest(max(1, min(limite, 50)), "valor")
    return {
        "quantidade": len(achadas),
        "total_saidas": round(float(por_tipo.get("saida", 0)), 2),
        "total_entradas": round(float(por_tipo.get("entrada", 0)), 2),
        "transacoes": registros(maiores[["data", "descricao", "valor", "tipo", "categoria"]]),
    }
