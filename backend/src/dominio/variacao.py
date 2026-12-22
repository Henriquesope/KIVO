"""Por que um mês custou mais (ou menos) que outro."""
import pandas as pd

from src.dominio.analise import como_periodo, gastos
from src.dominio.regras import normalizar


def _por(g: pd.DataFrame, coluna: str) -> pd.DataFrame:
    grupo = g.groupby(coluna)
    return pd.DataFrame({
        "total": grupo["valor_gasto"].sum(),
        "compras": g[g["tipo"] == "saida"].groupby(coluna).size(),
    }).fillna(0)


def _efeitos(antes: pd.Series, depois: pd.Series) -> tuple[float, float]:
    """Separa a diferença em (comprou mais vezes, cada compra saiu mais cara). A soma é exata."""
    diferenca = depois["total"] - antes["total"]
    if not antes["compras"] or not depois["compras"]:
        return diferenca, 0.0
    quantidade = (depois["compras"] - antes["compras"]) * antes["total"] / antes["compras"]
    return quantidade, diferenca - quantidade


def explicar_variacao(df: pd.DataFrame, mes, comparar_com=None, n_lugares: int = 6) -> dict:
    mes = como_periodo(mes)
    base = como_periodo(comparar_com) if comparar_com is not None else mes - 1
    g = gastos(df)
    g["chave"] = g["descricao"].map(normalizar).astype(object)
    antes, depois = g[g["mes"] == base], g[g["mes"] == mes]

    def comparar(coluna: str) -> pd.DataFrame:
        a, d = _por(antes, coluna).add_suffix("_antes"), _por(depois, coluna).add_suffix("_depois")
        return a.join(d, how="outer").fillna(0)

    categorias = []
    for nome, linha in comparar("categoria").iterrows():
        a = pd.Series({"total": linha["total_antes"], "compras": linha["compras_antes"]})
        d = pd.Series({"total": linha["total_depois"], "compras": linha["compras_depois"]})
        quantidade, preco = _efeitos(a, d)
        categorias.append({
            "categoria": nome, "antes": round(a["total"], 2), "depois": round(d["total"], 2),
            "diferenca": round(d["total"] - a["total"], 2),
            "compras_antes": int(a["compras"]), "compras_depois": int(d["compras"]),
            "efeito_quantidade": round(quantidade, 2), "efeito_preco": round(preco, 2),
        })
    categorias.sort(key=lambda c: abs(c["diferenca"]), reverse=True)

    nomes = pd.concat([antes, depois]).drop_duplicates("chave", keep="last").set_index("chave")["descricao"]
    lugares = [
        {"descricao": nomes[chave], "antes": round(linha["total_antes"], 2),
         "depois": round(linha["total_depois"], 2),
         "diferenca": round(linha["total_depois"] - linha["total_antes"], 2)}
        for chave, linha in comparar("chave").iterrows()
    ]
    lugares.sort(key=lambda l: abs(l["diferenca"]), reverse=True)

    total_antes, total_depois = float(antes["valor_gasto"].sum()), float(depois["valor_gasto"].sum())
    return {
        "mes": str(mes), "comparado_com": str(base),
        "total_antes": round(total_antes, 2), "total_depois": round(total_depois, 2),
        "diferenca": round(total_depois - total_antes, 2),
        "percentual": round((total_depois - total_antes) / total_antes, 3) if total_antes else None,
        "categorias": categorias, "lugares": [l for l in lugares if l["diferenca"]][:n_lugares],
    }
