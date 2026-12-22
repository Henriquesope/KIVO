"""E se eu cortar X? Compara com a média dos últimos meses."""
import pandas as pd

from src.dominio.analise import como_periodo, gastos, recorrentes
from src.dominio.regras import normalizar

MESES_DE_BASE = 3


def simular(df: pd.DataFrame, mes, cortes: dict[str, float] | None = None,
            cancelar: list[str] | None = None) -> dict:
    """cortes: {categoria: fração de 0 a 1}. cancelar: nomes de cobranças recorrentes."""
    mes = como_periodo(mes)
    cortes, cancelar = cortes or {}, cancelar or []
    g = gastos(df)
    g = g[g["mes"] <= mes]
    meses = sorted(g["mes"].unique())[-MESES_DE_BASE:]
    if not meses:
        raise ValueError("Não há gastos para simular.")
    g = g[g["mes"].isin(meses)]
    base = g.groupby("categoria")["valor_gasto"].sum() / len(meses)

    rec = recorrentes(df, mes)
    chaves = rec["descricao"].map(normalizar)
    itens, cancelado = [], {}
    for nome in dict.fromkeys(cancelar):
        procurado = normalizar(nome)
        achada = rec[chaves == procurado]
        if achada.empty and procurado:  # "Netflix" acha "Netflix.com", desde que não haja dúvida
            achada = rec[chaves.map(lambda chave: procurado in chave).astype(bool)]
        if len(achada) != 1:
            raise ValueError(f"'{nome}' não é uma cobrança recorrente. Opções: {', '.join(rec['descricao'])}")
        linha = achada.iloc[0]
        valor = float(linha["valor_mensal"])
        cancelado[linha["categoria"]] = cancelado.get(linha["categoria"], 0) + valor
        itens.append({"acao": "cancelar", "alvo": linha["descricao"], "economia_mensal": round(valor, 2)})

    for categoria, fracao in cortes.items():
        if categoria not in base.index:
            raise ValueError(f"Sem gastos recentes em '{categoria}'. Opções: {', '.join(base.index)}")
        if not 0 <= fracao <= 1:
            raise ValueError("O corte precisa ficar entre 0 e 1 (0.2 = 20%).")
        # O que já foi cancelado não pode ser economizado de novo pelo corte da categoria.
        resto = max(0.0, float(base[categoria]) - cancelado.get(categoria, 0))
        itens.append({"acao": "cortar", "alvo": categoria, "percentual": fracao,
                      "economia_mensal": round(resto * fracao, 2)})

    economia = round(sum(i["economia_mensal"] for i in itens), 2)
    atual = round(float(base.sum()), 2)
    return {
        "meses_de_base": [str(m) for m in meses], "gasto_mensal_atual": atual,
        "gasto_mensal_simulado": round(atual - economia, 2),
        "economia_mensal": economia, "economia_anual": round(economia * 12, 2), "itens": itens,
    }
