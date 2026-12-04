import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera PNG sem abrir janela

import matplotlib.pyplot as plt
import pandas as pd

from src.leitor import ler_varios
from src.regras import aplicar_regras, normalizar, resumo_outros

TRANSFERENCIAS = "Transferências"


def _periodo(mes) -> pd.Period:
    return pd.Period(mes, freq="M")


def _reais(valor: float) -> str:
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
    g = g[g["mes"] == _periodo(mes)]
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
    g = g[(g["mes"] == _periodo(mes)) & (g["tipo"] == "saida")]
    top = g.nlargest(n, "valor", keep="first")
    return top[["data", "descricao", "categoria", "valor"]].reset_index(drop=True)


def _salvar(fig, caminho) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(caminho, dpi=120)
    plt.close(fig)
    return caminho


def grafico_mes(df: pd.DataFrame, mes, caminho) -> Path:
    totais = total_por_categoria(df, mes)
    totais = totais[totais > 0].sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    barras = ax.barh(totais.index, totais.values, color="#3b82f6")
    ax.bar_label(barras, labels=[_reais(v) for v in totais.values], padding=4)
    ax.set_title(f"Gastos por categoria — {_periodo(mes).strftime('%m/%Y')}")
    ax.set_xlabel("R$")
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(x=0.2)
    return _salvar(fig, caminho)


def grafico_evolucao(df: pd.DataFrame, caminho) -> Path:
    tabela = tabela_mes_categoria(df)
    meses = [p.strftime("%m/%Y") for p in tabela.index]
    fig, ax = plt.subplots(figsize=(9, 5))
    for categoria in tabela.columns:
        ax.plot(meses, tabela[categoria], marker="o", label=categoria)
    ax.set_title("Evolução dos gastos por categoria")
    ax.set_ylabel("R$")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1), frameon=False)
    return _salvar(fig, caminho)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Resumo dos gastos do mês.")
    parser.add_argument("pasta", help="pasta com os extratos .csv")
    parser.add_argument("--mes", help="AAAA-MM (padrão: o mês mais recente dos extratos)")
    parser.add_argument("--saida", default="saida", help="pasta onde salvar os gráficos")
    args = parser.parse_args(argv)

    df = aplicar_regras(ler_varios(args.pasta))
    if df.empty:
        raise SystemExit(f"Nenhum extrato .csv encontrado em {args.pasta}")
    mes = _periodo(args.mes) if args.mes else df["data"].max().to_period("M")

    totais = total_por_categoria(df, mes)
    print(f"\nGastos de {mes.strftime('%m/%Y')}\n")
    for categoria, valor in totais.items():
        print(f"  {categoria:<20}{_reais(valor):>15}")
    print(f"  {'Total':<20}{_reais(totais.sum()):>15}")

    print("\nTop 5 maiores gastos\n")
    for linha in top_gastos(df, mes).itertuples():
        print(f"  {linha.data:%d/%m}  {linha.descricao[:40]:<40}{_reais(linha.valor):>15}")

    outros = resumo_outros(df[df["data"].dt.to_period("M") == mes])
    print(f"\nSem categoria (Outros): {outros['quantidade']} de {outros['total_saidas']} saídas "
          f"({outros['percentual']:.1f}%)".replace(".", ","))

    pasta_saida = Path(args.saida)
    caminho_mes = grafico_mes(df, mes, pasta_saida / f"gastos_{mes}.png")
    caminho_evolucao = grafico_evolucao(df, pasta_saida / "evolucao.png")
    print(f"\nGráficos salvos em:\n  {caminho_mes}\n  {caminho_evolucao}")


if __name__ == "__main__":
    main()
