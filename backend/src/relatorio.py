"""Relatório do mês no terminal, com gráficos em PNG: python -m src.relatorio PASTA"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera PNG sem abrir janela

import matplotlib.pyplot as plt
import pandas as pd

from src.dados.leitor import ler_varios
from src.dominio.analise import (
    alertas,
    como_periodo,
    parcelas,
    reais,
    recorrentes,
    tabela_mes_categoria,
    top_gastos,
    total_por_categoria,
)
from src.dominio.regras import aplicar_regras, resumo_outros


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
    ax.bar_label(barras, labels=[reais(v) for v in totais.values], padding=4)
    ax.set_title(f"Gastos por categoria — {como_periodo(mes).strftime('%m/%Y')}")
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


def _linha_recorrente(r) -> str:
    return (f"    {r.descricao[:36]:<36}{reais(r.valor_mensal):>13}/mês{reais(r.custo_anual):>15}/ano"
            f"   próxima {r.proxima_cobranca:%d/%m}")


def _imprimir_recorrentes(df: pd.DataFrame, mes: pd.Period) -> None:
    rec = recorrentes(df, mes)
    confirmadas = rec[rec["status"] == "recorrente"]
    print("\nSuas recorrentes")
    if confirmadas.empty:
        print("  Nenhuma (são precisos pelo menos 3 meses de extrato).")
    for tipo, titulo in [("assinatura", "Assinaturas"), ("conta fixa", "Contas fixas")]:
        grupo = confirmadas[confirmadas["tipo_recorrente"] == tipo]
        if grupo.empty:
            continue
        print(f"\n  {titulo}")
        for r in grupo.itertuples():
            print(_linha_recorrente(r))
    if not confirmadas.empty:
        mensal = confirmadas["valor_mensal"].sum()
        print(f"\n  Total: {reais(mensal)}/mês · {reais(mensal * 12)}/ano")

    possiveis = rec[rec["status"] == "possível"]
    if not possiveis.empty:
        print("\nPossíveis recorrentes (só 2 meses de dados)")
        for r in possiveis.itertuples():
            print(_linha_recorrente(r))

    p = parcelas(df, mes)
    if not p.empty:
        print("\nParcelas")
        for r in p.itertuples():
            print(f"    {r.descricao[:36]:<36}{reais(r.valor_parcela):>13}   faltam {r.faltam} "
                  f"({reais(r.valor_restante)}), termina {r.termina.strftime('%m/%Y')}")

    print("\nAlertas")
    mensagens = alertas(df, mes)
    for mensagem in mensagens:
        print(f"  ! {mensagem}")
    if not mensagens:
        print("  Nenhum alerta.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Resumo dos gastos do mês.")
    parser.add_argument("pasta", help="pasta com os extratos .csv")
    parser.add_argument("--mes", help="AAAA-MM (padrão: o mês mais recente dos extratos)")
    parser.add_argument("--saida", default="saida", help="pasta onde salvar os gráficos")
    args = parser.parse_args(argv)

    df = aplicar_regras(ler_varios(args.pasta))
    if df.empty:
        raise SystemExit(f"Nenhum extrato .csv encontrado em {args.pasta}")
    mes = como_periodo(args.mes) if args.mes else df["data"].max().to_period("M")

    totais = total_por_categoria(df, mes)
    print(f"\nGastos de {mes.strftime('%m/%Y')}\n")
    for categoria, valor in totais.items():
        print(f"  {categoria:<20}{reais(valor):>15}")
    print(f"  {'Total':<20}{reais(totais.sum()):>15}")

    print("\nTop 5 maiores gastos\n")
    for linha in top_gastos(df, mes).itertuples():
        print(f"  {linha.data:%d/%m}  {linha.descricao[:40]:<40}{reais(linha.valor):>15}")

    outros = resumo_outros(df[df["data"].dt.to_period("M") == mes])
    print(f"\nSem categoria (Outros): {outros['quantidade']} de {outros['total_saidas']} saídas "
          f"({outros['percentual']:.1f}%)".replace(".", ","))

    _imprimir_recorrentes(df, mes)

    pasta_saida = Path(args.saida)
    caminho_mes = grafico_mes(df, mes, pasta_saida / f"gastos_{mes}.png")
    caminho_evolucao = grafico_evolucao(df, pasta_saida / "evolucao.png")
    print(f"\nGráficos salvos em:\n  {caminho_mes}\n  {caminho_evolucao}")


if __name__ == "__main__":
    main()
