import pandas as pd

from src.dominio.regras import normalizar

TRANSFERENCIAS = "Transferências"
MESES_POR_EXTENSO = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

# Etapa 3B: recorrente = 3+ meses, intervalo de 25 a 35 dias e valor variando menos de 10%.
MIN_MESES = 3
MIN_MESES_POSSIVEL = 2
INTERVALO_DIAS = (25, 35)
VARIACAO_MAX = 0.10
CONTAS_FIXAS = {"Moradia", "Contas e Serviços", TRANSFERENCIAS}
FORA_DAS_RECORRENTES = {"pagamento de fatura"}

COLUNAS_RECORRENTES = [
    "descricao", "categoria", "tipo_recorrente", "status", "meses", "intervalo_medio",
    "variacao", "valor_mensal", "custo_anual", "ultima_cobranca", "proxima_cobranca",
]
COLUNAS_PARCELAS = [
    "descricao", "parcela_atual", "parcela_total", "valor_parcela", "faltam",
    "valor_restante", "termina",
]


def como_periodo(mes) -> pd.Period:
    return pd.Period(mes, freq="M")


def reais(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _eh_estorno(descricao: str) -> bool:
    return normalizar(descricao).startswith("estorno")


def gastos(df: pd.DataFrame) -> pd.DataFrame:
    """Saídas fora de Transferências, mais estornos com valor negativo."""
    df = df[df["categoria"] != TRANSFERENCIAS]
    estorno = (df["tipo"] == "entrada") & df["descricao"].map(_eh_estorno).astype(bool)
    df = df[(df["tipo"] == "saida") | estorno].copy()
    df["valor_gasto"] = df["valor"].where(df["tipo"] == "saida", -df["valor"])
    df["mes"] = df["data"].dt.to_period("M")
    return df


def total_por_categoria(df: pd.DataFrame, mes) -> pd.Series:
    g = gastos(df)
    g = g[g["mes"] == como_periodo(mes)]
    totais = g.groupby("categoria")["valor_gasto"].sum().round(2)
    return totais.sort_values(ascending=False, kind="stable")


def tabela_mes_categoria(df: pd.DataFrame) -> pd.DataFrame:
    g = gastos(df)
    tabela = pd.pivot_table(
        g, index="mes", columns="categoria", values="valor_gasto", aggfunc="sum", fill_value=0
    )
    return tabela.round(2)


def top_gastos(df: pd.DataFrame, mes, n: int = 5) -> pd.DataFrame:
    g = gastos(df)
    g = g[(g["mes"] == como_periodo(mes)) & (g["tipo"] == "saida")]
    top = g.nlargest(n, "valor", keep="first")
    return top[["data", "descricao", "categoria", "valor"]].reset_index(drop=True)


def _ate_o_mes(df: pd.DataFrame, mes) -> pd.DataFrame:
    if mes is None:
        return df
    return df[df["data"].dt.to_period("M") <= como_periodo(mes)]


def _cobrancas(df: pd.DataFrame) -> pd.DataFrame:
    """Saídas que podem ser recorrentes: sem pagamento de fatura e sem parcelas."""
    c = df[df["tipo"] == "saida"].copy()
    c["chave"] = c["descricao"].map(normalizar)
    c = c[~c["chave"].isin(FORA_DAS_RECORRENTES) & c["parcela_atual"].isna()]
    c["mes"] = c["data"].dt.to_period("M")
    return c.sort_values("data", kind="stable")


def _recorrentes_por_chave(df: pd.DataFrame, mes) -> pd.DataFrame:
    c = _cobrancas(_ate_o_mes(df, mes))
    if c.empty:
        return pd.DataFrame(columns=COLUNAS_RECORRENTES)
    c["intervalo"] = c.groupby("chave")["data"].diff().dt.days
    grupos = c.groupby("chave").agg(
        descricao=("descricao", "last"),
        categoria=("categoria", "last"),
        meses=("mes", "nunique"),
        intervalo_medio=("intervalo", "mean"),
        media=("valor", "mean"),
        desvio=("valor", "std"),
        valor_mensal=("valor", "last"),
        ultima_cobranca=("data", "last"),
    )
    grupos["variacao"] = (grupos["desvio"] / grupos["media"]).fillna(0)
    regular = (
        grupos["intervalo_medio"].between(*INTERVALO_DIAS)
        & (grupos["variacao"] < VARIACAO_MAX)
        & (grupos["meses"] >= MIN_MESES_POSSIVEL)
    )
    grupos = grupos[regular].copy()
    grupos["status"] = grupos["meses"].map(lambda m: "recorrente" if m >= MIN_MESES else "possível")
    grupos["tipo_recorrente"] = grupos["categoria"].map(
        lambda cat: "conta fixa" if cat in CONTAS_FIXAS else "assinatura")
    grupos["custo_anual"] = (grupos["valor_mensal"] * 12).round(2)
    grupos["proxima_cobranca"] = grupos["ultima_cobranca"] + pd.to_timedelta(
        grupos["intervalo_medio"].round(), unit="D")
    grupos["intervalo_medio"] = grupos["intervalo_medio"].round(1)
    grupos["variacao"] = grupos["variacao"].round(3)
    grupos = grupos.sort_values(
        ["status", "tipo_recorrente", "valor_mensal"], ascending=[False, True, False], kind="stable")
    return grupos[COLUNAS_RECORRENTES]


def recorrentes(df: pd.DataFrame, mes=None) -> pd.DataFrame:
    return _recorrentes_por_chave(df, mes).reset_index(drop=True)


def parcelas(df: pd.DataFrame, mes=None) -> pd.DataFrame:
    p = _ate_o_mes(df, mes)
    p = p[(p["tipo"] == "saida") & p["parcela_atual"].notna()].copy()
    if p.empty:
        return pd.DataFrame(columns=COLUNAS_PARCELAS)
    p["chave"] = p["descricao"].map(normalizar)
    # Mês da 1ª parcela: separa duas compras parceladas na mesma loja.
    p["inicio"] = [d.to_period("M") - (int(a) - 1) for d, a in zip(p["data"], p["parcela_atual"])]
    ultimas = p.sort_values("data", kind="stable").groupby(["chave", "parcela_total", "inicio"]).tail(1)
    faltam = (ultimas["parcela_total"] - ultimas["parcela_atual"]).astype(int)
    resultado = pd.DataFrame({
        "descricao": ultimas["descricao"],
        "parcela_atual": ultimas["parcela_atual"].astype(int),
        "parcela_total": ultimas["parcela_total"].astype(int),
        "valor_parcela": ultimas["valor"],
        "faltam": faltam,
        "valor_restante": (faltam * ultimas["valor"]).round(2),
        "termina": [d.to_period("M") + int(f) for d, f in zip(ultimas["data"], faltam)],
    })
    resultado = resultado[resultado["faltam"] > 0]
    return resultado.sort_values("termina", kind="stable").reset_index(drop=True)[COLUNAS_PARCELAS]


def alertas(df: pd.DataFrame, mes) -> list[str]:
    mes = como_periodo(mes)
    c = _cobrancas(_ate_o_mes(df, mes))
    do_mes = c[c["mes"] == mes]
    mensagens = []

    # Compara com o que já era recorrente até o mês anterior; assim um aumento grande
    # (que tiraria a cobrança da regra de variação) ainda gera alerta.
    antes = _recorrentes_por_chave(df, mes - 1)
    for chave, cobrancas in do_mes.groupby("chave", sort=False):
        if chave not in antes.index:
            continue
        anterior = antes.loc[chave, "valor_mensal"]
        atual = cobrancas["valor"].iloc[-1]
        if round(atual - anterior, 2) != 0:
            mensagens.append(
                f"{cobrancas['descricao'].iloc[-1]} mudou de preço: {reais(anterior)} → {reais(atual)}")

    # No primeiro mês de dados não há histórico: tudo pareceria "novo".
    if not (df["data"].dt.to_period("M") < mes).any():
        return mensagens
    vistas_antes = set(c.loc[c["mes"] < mes, "chave"])
    novas = do_mes[(do_mes["categoria"] == "Assinaturas") & ~do_mes["chave"].isin(vistas_antes)]
    for linha in novas.drop_duplicates("chave").itertuples():
        mensagens.append(f"Nova assinatura: {linha.descricao} {reais(linha.valor)} em {linha.data:%d/%m}")
    return mensagens
