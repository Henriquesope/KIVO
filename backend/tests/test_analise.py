from pathlib import Path

import pandas as pd
import pytest

from src.analise import (
    gastos,
    grafico_evolucao,
    grafico_mes,
    main,
    tabela_mes_categoria,
    top_gastos,
    total_por_categoria,
)
from src.leitor import ler_varios
from src.regras import aplicar_regras

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"

# Conferido à mão nos extratos de exemplo de novembro.
TOTAIS_NOVEMBRO = {
    "Transporte": 222.40,
    "Contas e Serviços": 197.90,
    "Outros": 120.00,
    "Mercado": 119.40,
    "Assinaturas": 77.80,
    "Alimentação": 67.50,
    "Lazer": 48.00,
    "Educação": 0.00,
}


@pytest.fixture(scope="module")
def df():
    return aplicar_regras(ler_varios(EXEMPLOS))


def test_gastos_tira_transferencias_e_entradas_comuns(df):
    g = gastos(df)
    assert "Transferências" not in set(g["categoria"])
    entradas = g[g["tipo"] == "entrada"]
    assert list(entradas["descricao"]) == ['Estorno de "Livraria Imaginaria"']
    assert (entradas["valor_gasto"] < 0).all()
    assert (g.loc[g["tipo"] == "saida", "valor_gasto"] > 0).all()
    assert set(g["mes"].astype(str)) == {"2026-10", "2026-11"}


def test_total_por_categoria_novembro(df):
    totais = total_por_categoria(df, "2026-11")
    assert totais.to_dict() == pytest.approx(TOTAIS_NOVEMBRO)
    assert list(totais.index) == list(TOTAIS_NOVEMBRO)
    assert totais.sum() == pytest.approx(853.00)


def test_estorno_anula_a_compra_na_categoria(df):
    assert total_por_categoria(df, "2026-11")["Educação"] == pytest.approx(0.0)


def test_total_por_categoria_outubro(df):
    assert total_por_categoria(df, "2026-10").sum() == pytest.approx(819.32)


def test_mes_sem_dados_da_vazio(df):
    assert total_por_categoria(df, "2025-01").empty


def test_tabela_mes_categoria(df):
    tabela = tabela_mes_categoria(df)
    assert [str(p) for p in tabela.index] == ["2026-10", "2026-11"]
    assert "Transferências" not in tabela.columns
    assert tabela.loc[pd.Period("2026-10", "M"), "Mercado"] == pytest.approx(312.48)
    assert tabela.loc[pd.Period("2026-10", "M"), "Lazer"] == 0
    assert tabela.loc[pd.Period("2026-11", "M"), "Saúde"] == 0
    assert tabela.sum(axis=1).tolist() == pytest.approx([819.32, 853.00])


def test_top_gastos_novembro(df):
    top = top_gastos(df, "2026-11")
    assert list(top.columns) == ["data", "descricao", "categoria", "valor"]
    assert list(top["descricao"]) == [
        "Posto Combustivel Ficticio",
        "Loja Exemplo - Parcela 3/10",
        "Boleto - INTERNET EXEMPLO TELECOM",
        "Pagamento de conta AGUA E ESGOTO FICTICIA",
        "Livraria Imaginaria",
    ]
    assert list(top["valor"]) == [200.00, 120.00, 99.90, 98.00, 89.90]


def test_graficos_geram_png(df, tmp_path):
    caminho_mes = grafico_mes(df, "2026-11", tmp_path / "sub" / "mes.png")
    caminho_evolucao = grafico_evolucao(df, tmp_path / "evolucao.png")
    for caminho in (caminho_mes, caminho_evolucao):
        assert caminho.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_script_imprime_resumo_e_salva_graficos(tmp_path, capsys):
    main([str(EXEMPLOS), "--mes", "2026-11", "--saida", str(tmp_path)])
    saida = capsys.readouterr().out
    assert "Gastos de 11/2026" in saida
    assert "R$ 853,00" in saida
    assert "Posto Combustivel Ficticio" in saida
    assert "1 de 15 saídas (6,7%)" in saida
    assert (tmp_path / "gastos_2026-11.png").exists()
    assert (tmp_path / "evolucao.png").exists()


def test_script_usa_mes_mais_recente(tmp_path, capsys):
    main([str(EXEMPLOS), "--saida", str(tmp_path)])
    assert "Gastos de 11/2026" in capsys.readouterr().out


def test_script_pasta_vazia(tmp_path):
    with pytest.raises(SystemExit):
        main([str(tmp_path)])
