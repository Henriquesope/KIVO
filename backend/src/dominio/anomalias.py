"""O que fugiu do padrão num mês, comparado só com os meses anteriores a ele.

Usa mediana e MAD no lugar de média e desvio: um mês atípico no histórico não estica o "normal".
"""
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.dominio.analise import (
    TRANSFERENCIAS,
    _cobrancas,
    como_periodo,
    gastos,
    reais,
    recorrentes,
)
from src.dominio.regras import normalizar

MIN_MESES_HISTORICO = 4
MAX_MESES_HISTORICO = 12
MAD_PARA_DESVIO = 1.4826
Z_MINIMO = 3.5

MIN_COMPRAS_NO_LUGAR = 5
EXCESSO_MINIMO_COMPRA = 50.0
VEZES_ACIMA_DO_NORMAL = 2.0  # abaixo disso costuma ser sazonal, como a conta de luz no verão
VEZES_ACIMA_DO_P95 = 3.0

# Um ponto por mês: com poucos meses o MAD sai pequeno por acaso e tudo parece anormal.
MIN_MESES_CATEGORIA = 6
DESVIO_MINIMO_CATEGORIA = 0.15  # do normal
EXCESSO_MINIMO_CATEGORIA = 150.0

VALOR_MINIMO_DUPLICADA = 30.0
COBRANCAS_ESTAVEIS = 3

FAIXA_MINIMA_DO_MES = 0.10
DESVIOS_NA_FAIXA = 1.5


@dataclass
class Anomalia:
    tipo: str  # duplicada, gasto_avulso, categoria_acima, reajuste, nova_assinatura
    descricao: str
    categoria: str
    data: date | None  # vazio quando a anomalia é do mês inteiro
    valor: float
    referencia: float | None  # o "normal" com que o valor foi comparado
    excesso: float  # quanto passou do normal, em reais; ordena a lista
    explicacao: str


def _robusto(serie: pd.Series) -> tuple[float, float]:
    """(mediana, desvio pelo MAD)."""
    mediana = float(serie.median())
    return mediana, float((serie - mediana).abs().median()) * MAD_PARA_DESVIO


def _compras(df: pd.DataFrame, mes: pd.Period) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(anteriores, do mês), sem transferências, estornos, parcelas nem cobranças recorrentes."""
    ate_o_mes = df[df["data"].dt.to_period("M") <= mes]
    fixas = set(recorrentes(ate_o_mes, mes)["descricao"].map(normalizar))
    c = ate_o_mes[(ate_o_mes["tipo"] == "saida") & (ate_o_mes["categoria"] != TRANSFERENCIAS)
                  & ate_o_mes["parcela_atual"].isna()].copy()
    c["chave"] = c["descricao"].map(normalizar).astype(object)
    c["mes"] = c["data"].dt.to_period("M")
    c = c[~c["chave"].isin(fixas)]
    return c[c["mes"] < mes], c[c["mes"] == mes]


def _duplicadas(do_mes: pd.DataFrame) -> list[Anomalia]:
    grandes = do_mes[do_mes["valor"] >= VALOR_MINIMO_DUPLICADA]
    achadas = []
    for (_, dia, _, valor), grupo in grandes.groupby(["banco", "data", "chave", "valor"], sort=False):
        if len(grupo) < 2:
            continue
        linha = grupo.iloc[0]
        achadas.append(Anomalia(
            "duplicada", linha["descricao"], linha["categoria"], dia.date(), float(valor), None,
            round(float(valor) * (len(grupo) - 1), 2),
            f"{len(grupo)} cobranças de {reais(valor)} no mesmo dia e no mesmo lugar."))
    return achadas


def _avulsos(antes: pd.DataFrame, do_mes: pd.DataFrame) -> tuple[list[Anomalia], list[int]]:
    achadas, indices = [], []
    p95 = float(antes["valor"].quantile(0.95))
    por_lugar = {chave: grupo["valor"] for chave, grupo in antes.groupby("chave")}
    for linha in do_mes.itertuples():
        historico = por_lugar.get(linha.chave)
        if historico is not None and len(historico) >= MIN_COMPRAS_NO_LUGAR:
            normal, desvio = _robusto(historico)
            limite = max(normal + Z_MINIMO * desvio, normal + EXCESSO_MINIMO_COMPRA, VEZES_ACIMA_DO_NORMAL * normal)
            texto = f"Você costuma gastar {reais(normal)} por compra nesse lugar."
        else:
            normal, limite = p95, VEZES_ACIMA_DO_P95 * p95
            texto = f"95% das suas compras ficam abaixo de {reais(p95)}."
        if linha.valor > limite:
            achadas.append(Anomalia(
                "gasto_avulso", linha.descricao, linha.categoria, linha.data.date(), linha.valor,
                round(normal, 2), round(linha.valor - normal, 2), texto))
            indices.append(linha.Index)
    return achadas, indices


def _categorias_acima(antes: pd.DataFrame, do_mes: pd.DataFrame, meses: pd.PeriodIndex) -> list[Anomalia]:
    historico = pd.pivot_table(antes, index="mes", columns="categoria", values="valor", aggfunc="sum")
    historico = historico.reindex(meses).fillna(0).tail(MAX_MESES_HISTORICO)
    achadas = []
    if len(historico) < MIN_MESES_CATEGORIA:
        return achadas
    for categoria, total in do_mes.groupby("categoria")["valor"].sum().items():
        # Categoria que aparece de vez em quando não tem um "normal" mensal.
        if categoria not in historico or (historico[categoria] > 0).mean() < 0.5:
            continue
        normal, desvio = _robusto(historico[categoria])
        desvio = max(desvio, DESVIO_MINIMO_CATEGORIA * normal)
        excesso = total - normal
        if excesso >= EXCESSO_MINIMO_CATEGORIA and excesso > Z_MINIMO * desvio:
            achadas.append(Anomalia(
                "categoria_acima", categoria, categoria, None, round(float(total), 2), round(normal, 2),
                round(float(excesso), 2),
                f"{reais(total)} no mês, contra {reais(normal)} num mês normal."))
    return achadas


def _mudancas_de_assinatura(df: pd.DataFrame, mes: pd.Period) -> list[Anomalia]:
    c = _cobrancas(df[df["data"].dt.to_period("M") <= mes])
    antes = recorrentes(df, mes - 1)
    recorrentes_antes = set(antes.loc[antes["status"] == "recorrente", "descricao"].map(normalizar))
    achadas = []
    for chave, grupo in c[c["mes"] == mes].groupby("chave", sort=False):
        linha = grupo.iloc[-1]
        anteriores = c[(c["chave"] == chave) & (c["mes"] < mes)]["valor"]
        if anteriores.empty:
            if linha["categoria"] == "Assinaturas":
                achadas.append(Anomalia(
                    "nova_assinatura", linha["descricao"], linha["categoria"], linha["data"].date(),
                    float(linha["valor"]), None, float(linha["valor"]), "Primeira vez que essa cobrança aparece."))
            continue
        ultimas = anteriores.tail(COBRANCAS_ESTAVEIS)
        preco = float(ultimas.iloc[-1])
        # Só é reajuste se o preço era fixo: conta de luz muda todo mês e não entra.
        estavel = len(ultimas) == COBRANCAS_ESTAVEIS and ultimas.nunique() == 1
        if chave in recorrentes_antes and estavel and linha["valor"] > preco:
            achadas.append(Anomalia(
                "reajuste", linha["descricao"], linha["categoria"], linha["data"].date(), float(linha["valor"]),
                preco, round(float(linha["valor"]) - preco, 2),
                f"Subiu de {reais(preco)} para {reais(linha['valor'])}, "
                f"{reais((linha['valor'] - preco) * 12)} a mais por ano."))
    return achadas


def detectar_anomalias(df: pd.DataFrame, mes) -> list[Anomalia]:
    mes = como_periodo(mes)
    antes, do_mes = _compras(df, mes)
    achadas = _duplicadas(do_mes)
    anteriores = gastos(df)["mes"]
    anteriores = anteriores[anteriores < mes]
    if anteriores.nunique() and not antes.empty:
        achadas += _mudancas_de_assinatura(df, mes)
    if anteriores.nunique() >= MIN_MESES_HISTORICO and not antes.empty:
        avulsos, indices = _avulsos(antes, do_mes)
        achadas += avulsos
        # Sem os avulsos e as repetidas: o que já foi apontado não vira também "categoria acima".
        sem_repetidas = do_mes.drop(index=indices)
        repetida = sem_repetidas.duplicated(["banco", "data", "chave", "valor"])
        sem_repetidas = sem_repetidas[~(repetida & (sem_repetidas["valor"] >= VALOR_MINIMO_DUPLICADA))]
        meses = pd.period_range(anteriores.min(), mes - 1, freq="M")
        achadas += _categorias_acima(antes, sem_repetidas, meses)
    return sorted(achadas, key=lambda a: a.excesso, reverse=True)


@dataclass
class Situacao:
    mes: str
    status: str  # acima, dentro, abaixo, sem_historico
    total: float
    normal: float | None
    faixa_min: float | None
    faixa_max: float | None
    meses_comparados: int
    limite: float | None = None


def situacao_do_mes(df: pd.DataFrame, mes, limite: float | None = None) -> Situacao:
    """O mês ficou dentro do esperado? É esta regra, e não a IA, que decide os avisos.

    Um limite definido pela pessoa vale mais que o histórico e funciona desde o primeiro mês.
    """
    mes = como_periodo(mes)
    totais = gastos(df).groupby("mes")["valor_gasto"].sum()
    total = round(float(totais.get(mes, 0.0)), 2)
    anteriores = totais[totais.index < mes].tail(MAX_MESES_HISTORICO)
    if len(anteriores) < MIN_MESES_HISTORICO:
        status = "sem_historico" if limite is None else "acima" if total > limite else "dentro"
        return Situacao(str(mes), status, total, None, None, None, len(anteriores), limite)
    normal, desvio = _robusto(anteriores)
    folga = max(DESVIOS_NA_FAIXA * desvio, FAIXA_MINIMA_DO_MES * normal)
    teto = limite if limite is not None else normal + folga
    status = "acima" if total > teto else "abaixo" if total < normal - folga else "dentro"
    return Situacao(str(mes), status, total, round(normal, 2), round(normal - folga, 2),
                    round(normal + folga, 2), len(anteriores), limite)
