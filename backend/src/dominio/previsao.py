"""Previsão do total do mês seguinte: compromissos já conhecidos + estimativa do gasto variável.

O modelo do gasto variável é escolhido por backtest: em cada mês passado, prevê o seguinte só com
o que se sabia até ali. Os erros desse teste também dão a margem da previsão.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.dominio.analise import TRANSFERENCIAS, como_periodo, gastos, parcelas, recorrentes
from src.dominio.regras import normalizar

MIN_MESES = 6
COBERTURA = 0.80


@dataclass
class Previsao:
    mes: str
    disponivel: bool
    motivo: str | None = None
    total: float | None = None
    minimo: float | None = None
    maximo: float | None = None
    recorrentes: float | None = None
    parcelas: float | None = None
    variavel: float | None = None
    modelo: str | None = None
    erro_medio: float | None = None  # reais, no backtest
    erro_percentual: float | None = None
    erro_repetir_ultimo_mes: float | None = None  # referência: prever "igual ao mês passado"
    meses_testados: int = 0


def _ultimo(serie: pd.Series) -> float:
    return float(serie.iloc[-1])


def _media_3(serie: pd.Series) -> float:
    return float(serie.tail(3).mean())


def _mediana_6(serie: pd.Series) -> float:
    return float(serie.tail(6).median())


def _suavizacao(serie: pd.Series) -> float:
    return float(serie.ewm(alpha=0.3).mean().iloc[-1])


MODELOS = {
    "último mês": _ultimo,
    "média de 3 meses": _media_3,
    "mediana de 6 meses": _mediana_6,
    "suavização exponencial": _suavizacao,
}


def _partes(df: pd.DataFrame, mes: pd.Period) -> tuple[float, float, pd.Series]:
    """(recorrentes, parcelas) do mês seguinte e o histórico mensal do variável, vistos em `mes`."""
    ate = df[df["data"].dt.to_period("M") <= mes]
    rec = recorrentes(ate, mes)
    rec = rec[(rec["status"] == "recorrente") & (rec["categoria"] != TRANSFERENCIAS)]
    ativas = rec[rec["ultima_cobranca"].dt.to_period("M") == mes] if not rec.empty else rec
    a_vencer = parcelas(ate, mes)
    a_vencer = a_vencer[a_vencer["termina"] > mes] if not a_vencer.empty else a_vencer

    g = gastos(ate)
    fixas = set(rec["descricao"].map(normalizar))
    variavel = g[~g["descricao"].map(normalizar).isin(fixas) & g["parcela_atual"].isna()]
    meses = pd.period_range(g["mes"].min(), mes, freq="M")
    serie = variavel.groupby("mes")["valor_gasto"].sum().reindex(meses, fill_value=0.0)
    return float(ativas["valor_mensal"].sum()), float(a_vencer["valor_parcela"].sum()), serie


def prever_proximo_mes(df: pd.DataFrame, mes) -> Previsao:
    """`mes` é o último mês conhecido; a previsão é do seguinte."""
    mes = como_periodo(mes)
    alvo = str(mes + 1)
    totais = gastos(df).groupby("mes")["valor_gasto"].sum()
    totais = totais[totais.index <= mes]
    if len(totais) < MIN_MESES:
        return Previsao(alvo, False, f"São precisos {MIN_MESES} meses de extrato; há {len(totais)}.")

    totais = totais.reindex(pd.period_range(totais.index.min(), mes, freq="M"), fill_value=0.0)
    erros = {nome: [] for nome in MODELOS}
    repetir, reais_testados = [], []
    # Começa no 3º mês: antes disso nada é "recorrente" ainda.
    for origem in totais.index[2:-1]:
        fixo, parcelado, serie = _partes(df, origem)
        real = totais[origem + 1]
        for nome, modelo in MODELOS.items():
            erros[nome].append(fixo + parcelado + modelo(serie) - real)
        repetir.append(totais[origem] - real)
        reais_testados.append(real)

    erro_medio = {nome: float(np.mean(np.abs(e))) for nome, e in erros.items()}
    melhor = min(erro_medio, key=erro_medio.get)
    margem = float(np.quantile(np.abs(erros[melhor]), COBERTURA))
    fixo, parcelado, serie = _partes(df, mes)
    variavel = MODELOS[melhor](serie)
    total = fixo + parcelado + variavel
    return Previsao(
        mes=alvo, disponivel=True, total=round(total, 2),
        minimo=round(max(0.0, total - margem), 2), maximo=round(total + margem, 2),
        recorrentes=round(fixo, 2), parcelas=round(parcelado, 2), variavel=round(variavel, 2),
        modelo=melhor, erro_medio=round(erro_medio[melhor], 2),
        erro_percentual=round(erro_medio[melhor] / float(np.mean(reais_testados)), 3),
        erro_repetir_ultimo_mes=round(float(np.mean(np.abs(repetir))), 2),
        meses_testados=len(reais_testados),
    )
