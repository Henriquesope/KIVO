import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import config_do_ambiente, criar_app
from src.config import BANCO_PADRAO, PASTA_DEMO, config_demo
from src.dados.banco import carregar_transacoes
from src.dominio.analise import TRANSFERENCIAS, alertas, gastos, parcelas, recorrentes, total_por_categoria
from src.gerar_demo import MESES, gerar_demo, gerar_extratos


@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("demo")
    gerar_demo(pasta)
    return pasta


@pytest.fixture(scope="module")
def df(pasta):
    return carregar_transacoes(config_demo(pasta).caminho_banco)


@pytest.fixture(scope="module")
def gabarito(pasta):
    itens = json.loads((pasta / "gabarito.json").read_text(encoding="utf-8"))
    return {item["tipo"]: item for item in itens}


def _conteudos(pasta):
    return {a.name: a.read_bytes() for a in pasta.glob("*.csv")}


def test_mesma_semente_gera_os_mesmos_arquivos(tmp_path):
    for nome, semente in (("a", 1), ("b", 1), ("c", 2)):
        gerar_extratos(tmp_path / nome, semente=semente)
    a, b, c = (_conteudos(tmp_path / nome) for nome in "abc")
    assert len(a) == 2 * MESES
    assert a == b
    assert a != c


def test_gerar_de_novo_nao_acumula(tmp_path):
    assert gerar_demo(tmp_path, "2026-11") == gerar_demo(tmp_path, "2026-11")
    gerar_demo(tmp_path, "2026-10")
    datas = carregar_transacoes(config_demo(tmp_path).caminho_banco)["data"]
    assert str(datas.max().to_period("M")) == "2026-10"


def test_cobre_18_meses_sem_buracos(df):
    meses = df["data"].dt.to_period("M")
    assert meses.nunique() == MESES
    assert (str(meses.min()), str(meses.max())) == ("2025-06", "2026-11")


def test_fatura_nao_conta_como_gasto(df):
    pagas = df[df["descricao"] == "Pagamento de fatura"].set_index("data")["valor"]
    recebidas = df[df["descricao"] == "Pagamento recebido"].set_index("data")["valor"]
    assert len(pagas) == MESES - 1
    pd.testing.assert_series_equal(pagas, recebidas)
    assert TRANSFERENCIAS not in set(gastos(df)["categoria"])


def test_fatura_e_a_soma_do_cartao_do_mes_anterior(df):
    compras = df[(df["banco"] == "nubank_cartao") & (df["tipo"] == "saida")]
    outubro = compras.loc[compras["data"].dt.to_period("M") == "2026-10", "valor"].sum()
    paga = df[(df["descricao"] == "Pagamento de fatura") & (df["data"] == "2026-11-10")]["valor"].item()
    assert paga == pytest.approx(outubro)


def test_recorrentes_e_parcelas_sao_reconhecidas(df):
    rec = recorrentes(df)
    confirmadas = set(rec.loc[rec["status"] == "recorrente", "descricao"])
    assert {"Netflix.com", "Spotify", "Academia Exemplo", "Boleto - ALUGUEL IMOBILIARIA FICTICIA",
            "Boleto - INTERNET EXEMPLO TELECOM"} <= confirmadas
    assert parcelas(df)["parcela_atual"].tolist() == [5]


def test_energia_sobe_no_calor(df):
    energia = df[df["descricao"].str.contains("ENERGIA")].set_index("data")["valor"]
    assert energia[energia.index.month == 1].mean() > 1.3 * energia[energia.index.month == 7].mean()


# ---------- anomalias do gabarito estão mesmo nos dados ----------

def test_reajuste_e_nova_assinatura_geram_alerta(df, gabarito):
    assert "Spotify mudou de preço: R$ 21,90 → R$ 23,90" in alertas(df, gabarito["reajuste"]["mes"])
    novas = alertas(df, gabarito["nova_assinatura"]["mes"])
    assert any(a.startswith("Nova assinatura: ChatGPT Plus Exemplo") for a in novas)


def test_categoria_acima_do_normal(df, gabarito):
    mes = pd.Period(gabarito["categoria_acima"]["mes"], freq="M")
    anteriores = [total_por_categoria(df, mes - i)["Alimentação"] for i in range(1, 13)]
    assert total_por_categoria(df, mes)["Alimentação"] > 1.4 * max(anteriores)


def test_cobranca_duplicada(df, gabarito):
    saidas = df[df["tipo"] == "saida"]
    repetidas = saidas[saidas.duplicated(["data", "descricao", "valor"], keep=False)]
    assert set(repetidas["descricao"]) == {gabarito["duplicada"]["descricao"]}
    assert len(repetidas) == 2


def test_gasto_avulso_e_o_maior_do_periodo(df, gabarito):
    maior = gastos(df).nlargest(1, "valor_gasto").iloc[0]
    assert (maior["descricao"], maior["valor"]) == (
        gabarito["gasto_avulso"]["descricao"], gabarito["gasto_avulso"]["valor"])


# ---------- modo demo da API ----------

def test_api_abre_com_os_dados_da_demo(pasta):
    resumo = TestClient(criar_app(config_demo(pasta))).get("/resumo").json()
    assert resumo["mes"] == "2026-11"
    assert len(resumo["evolucao"]) == MESES


def test_kivo_demo_troca_todos_os_caminhos(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    monkeypatch.setenv("KIVO_DEMO", "1")
    demo = config_do_ambiente()
    assert demo.caminho_banco != BANCO_PADRAO
    assert demo.cliente_gemini is None
    for caminho in (demo.caminho_banco, demo.caminho_rotulados, demo.caminho_modelo, demo.caminho_cache_gemini):
        assert caminho.parent == PASTA_DEMO

    monkeypatch.delenv("KIVO_DEMO")
    assert config_do_ambiente().caminho_banco == BANCO_PADRAO
