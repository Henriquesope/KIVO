from pathlib import Path

import pandas as pd
import pytest

from src.dados.leitor import COLUNAS, ler_varios
from src.dominio.analise import (
    alertas,
    gastos,
    parcelas,
    recorrentes,
    tabela_mes_categoria,
    top_gastos,
    total_por_categoria,
)
from src.dominio.regras import aplicar_regras
from src.relatorio import grafico_evolucao, grafico_mes, main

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


def _df(linhas: list[tuple[str, str, float]]) -> pd.DataFrame:
    """Saídas de cartão montadas à mão: (data, descrição, valor)."""
    base = pd.DataFrame(linhas, columns=["data", "descricao", "valor"])
    base["data"] = pd.to_datetime(base["data"])
    base["tipo"] = "saida"
    base["banco"] = "nubank_cartao"
    base["categoria"] = ""
    return aplicar_regras(base[COLUNAS])


def _por_descricao(tabela: pd.DataFrame) -> dict:
    return {linha["descricao"]: linha for _, linha in tabela.iterrows()}


def test_gastos_tira_transferencias_e_entradas_comuns(df):
    g = gastos(df)
    assert "Transferências" not in set(g["categoria"])
    entradas = g[g["tipo"] == "entrada"]
    assert list(entradas["descricao"]) == ['Estorno de "Livraria Imaginaria"']
    assert (entradas["valor_gasto"] < 0).all()
    assert (g.loc[g["tipo"] == "saida", "valor_gasto"] > 0).all()
    assert set(g["mes"].astype(str)) == {"2026-09", "2026-10", "2026-11"}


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
    assert [str(p) for p in tabela.index] == ["2026-09", "2026-10", "2026-11"]
    assert "Transferências" not in tabela.columns
    assert tabela.loc[pd.Period("2026-10", "M"), "Mercado"] == pytest.approx(312.48)
    assert tabela.loc[pd.Period("2026-10", "M"), "Lazer"] == 0
    assert tabela.loc[pd.Period("2026-11", "M"), "Saúde"] == 0
    assert tabela.sum(axis=1).tolist() == pytest.approx([493.10, 819.32, 853.00])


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


# ---------- Etapa 3B: recorrentes, parcelas e alertas ----------

def test_recorrentes_nos_exemplos(df):
    rec = _por_descricao(recorrentes(df, "2026-11"))
    assert set(rec) == {
        "Netflix.com", "Spotify", "Pix enviado - FULANO DE TAL",
        "Boleto - COMPANHIA DE ENERGIA EXEMPLO",
    }
    netflix = rec["Netflix.com"]
    assert (netflix["status"], netflix["tipo_recorrente"], netflix["meses"]) == (
        "recorrente", "assinatura", 3)
    assert netflix["valor_mensal"] == pytest.approx(55.90)
    assert netflix["custo_anual"] == pytest.approx(670.80)
    assert netflix["proxima_cobranca"] == pd.Timestamp("2026-12-05")
    assert netflix["intervalo_medio"] == pytest.approx(30.5)

    pix = rec["Pix enviado - FULANO DE TAL"]
    assert (pix["status"], pix["tipo_recorrente"]) == ("recorrente", "conta fixa")
    assert pix["custo_anual"] == pytest.approx(14400.00)

    energia = rec["Boleto - COMPANHIA DE ENERGIA EXEMPLO"]
    assert (energia["status"], energia["tipo_recorrente"], energia["meses"]) == (
        "possível", "conta fixa", 2)


def test_recorrentes_ignora_fatura_parcela_e_valor_que_varia(df):
    descricoes = set(recorrentes(df, "2026-11")["descricao"])
    # Uber aparece nos 3 meses, mas o valor varia ~14%.
    assert not any("Uber" in d for d in descricoes)
    assert "Pagamento de fatura" not in descricoes
    assert not any("Parcela" in d for d in descricoes)


def test_recorrentes_ordem_recorrente_antes_de_possivel(df):
    assert list(recorrentes(df, "2026-11")["status"]) == [
        "recorrente", "recorrente", "recorrente", "possível"]


def test_recorrentes_so_usa_dados_ate_o_mes(df):
    rec = _por_descricao(recorrentes(df, "2026-10"))
    assert rec["Netflix.com"]["status"] == "possível"
    assert rec["Netflix.com"]["proxima_cobranca"] == pd.Timestamp("2026-11-04")


def test_recorrentes_duas_cobrancas_no_mesmo_mes_quebram_o_intervalo():
    df = _df([
        ("2026-09-05", "Academia Ficticia", 99.90),
        ("2026-09-06", "Academia Ficticia", 99.90),
        ("2026-10-05", "Academia Ficticia", 99.90),
        ("2026-11-05", "Academia Ficticia", 99.90),
    ])
    assert recorrentes(df, "2026-11").empty


def test_recorrentes_academia_e_assinatura():
    df = _df([(f"2026-{m:02d}-10", "Smart Fit", 129.90) for m in (9, 10, 11)])
    linha = recorrentes(df, "2026-11").iloc[0]
    assert (linha["categoria"], linha["tipo_recorrente"]) == ("Saúde", "assinatura")


def test_recorrentes_sem_dados():
    assert recorrentes(_df([]), "2026-11").empty


def test_parcelas_nos_exemplos(df):
    p = parcelas(df, "2026-11")
    assert len(p) == 1
    loja = p.iloc[0]
    assert (loja["parcela_atual"], loja["parcela_total"], loja["faltam"]) == (3, 10, 7)
    assert loja["valor_restante"] == pytest.approx(840.00)
    assert loja["termina"] == pd.Period("2027-06", "M")


def test_parcelas_olham_so_ate_o_mes(df):
    loja = parcelas(df, "2026-09").iloc[0]
    assert (loja["parcela_atual"], loja["faltam"]) == (1, 9)
    assert loja["termina"] == pd.Period("2027-06", "M")


def test_parcelas_duas_compras_na_mesma_loja_e_parcela_final():
    df = _df([
        ("2026-10-08", "Loja X - Parcela 1/3", 50.00),
        ("2026-11-08", "Loja X - Parcela 2/3", 50.00),
        ("2026-11-20", "Loja X - Parcela 1/5", 200.00),
        ("2026-11-15", "Loja Y - Parcela 6/6", 30.00),
    ])
    p = parcelas(df, "2026-11")
    assert len(p) == 2, "a parcela 6/6 já terminou e não aparece"
    assert list(p["faltam"]) == [1, 4]
    assert list(p["termina"].astype(str)) == ["2026-12", "2027-03"]


def test_alerta_preco_mudou():
    df = _df([
        ("2026-09-27", "Spotify", 19.90),
        ("2026-10-27", "Spotify", 19.90),
        ("2026-11-27", "Spotify", 21.90),
    ])
    assert alertas(df, "2026-11") == ["Spotify mudou de preço: R$ 19,90 → R$ 21,90"]


def test_alerta_aumento_grande_ainda_avisa():
    df = _df([
        ("2026-09-05", "Netflix.com", 39.90),
        ("2026-10-05", "Netflix.com", 39.90),
        ("2026-11-05", "Netflix.com", 59.90),
    ])
    assert recorrentes(df, "2026-11").empty  # variação passa de 10%
    assert alertas(df, "2026-11") == ["Netflix.com mudou de preço: R$ 39,90 → R$ 59,90"]


def test_alerta_nova_assinatura():
    df = _df([
        ("2026-10-05", "Netflix.com", 55.90),
        ("2026-11-05", "Netflix.com", 55.90),
        ("2026-11-20", "Disney Plus", 33.90),
        ("2026-11-21", "Padaria Nova", 12.00),
    ])
    assert alertas(df, "2026-11") == ["Nova assinatura: Disney Plus R$ 33,90 em 20/11"]


def test_sem_alertas_nos_exemplos(df):
    assert alertas(df, "2026-11") == []


def test_primeiro_mes_de_dados_nao_tem_assinatura_nova(df):
    assert alertas(df, "2026-09") == []


def test_script_mostra_recorrentes(tmp_path, capsys):
    main([str(EXEMPLOS), "--mes", "2026-11", "--saida", str(tmp_path)])
    saida = capsys.readouterr().out
    assert "Suas recorrentes" in saida
    assert "R$ 670,80/ano" in saida
    assert "Total: R$ 1.277,80/mês · R$ 15.333,60/ano" in saida
    assert "Possíveis recorrentes" in saida
    assert "faltam 7 (R$ 840,00), termina 06/2027" in saida
    assert "Nenhum alerta." in saida
