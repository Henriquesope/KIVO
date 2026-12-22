"""Etapa 8, medida contra o gabarito da demo e contra casos pequenos montados à mão."""
import json

import pandas as pd
import pytest

from src.dados.leitor import ler_varios
from src.dominio.anomalias import detectar_anomalias, situacao_do_mes
from src.dominio.previsao import prever_proximo_mes
from src.dominio.regras import aplicar_regras
from src.dominio.simulacao import simular
from src.dominio.variacao import explicar_variacao
from src.gerar_demo import gerar_extratos

SEMENTES = [42, 1, 2, 3, 4]


@pytest.fixture(scope="module")
def demos(tmp_path_factory):
    resultado = {}
    for semente in SEMENTES:
        pasta = tmp_path_factory.mktemp(f"demo{semente}")
        gabarito = gerar_extratos(pasta, semente=semente)
        resultado[semente] = (aplicar_regras(ler_varios(pasta)), gabarito)
    return resultado


@pytest.fixture(scope="module")
def df(demos):
    return demos[42][0]


def _montar(linhas) -> pd.DataFrame:
    base = pd.DataFrame(linhas, columns=["data", "descricao", "valor", "tipo"])
    base["data"] = pd.to_datetime(base["data"])
    base["banco"] = "nubank_cartao"
    return aplicar_regras(base)


# ---------- anomalias ----------

@pytest.mark.parametrize("semente", SEMENTES)
def test_acha_todas_as_anomalias_do_gabarito(demos, semente):
    df, gabarito = demos[semente]
    for esperada in gabarito:
        achadas = {(a.tipo, a.descricao) for a in detectar_anomalias(df, esperada.mes)}
        assert (esperada.tipo, esperada.descricao) in achadas


def test_poucos_alarmes_falsos(demos):
    """Em 5 pessoas x 18 meses, no máximo 1 alarme falso a cada 10 meses."""
    falsos = 0
    for df, gabarito in demos.values():
        esperadas = {(g.mes, g.tipo, g.descricao) for g in gabarito}
        for mes in df["data"].dt.to_period("M").unique():
            falsos += sum((str(mes), a.tipo, a.descricao) not in esperadas for a in detectar_anomalias(df, mes))
    assert falsos <= 9, falsos


def test_nao_olha_para_o_futuro(df):
    ate_junho = df[df["data"] < "2026-07-01"]
    assert detectar_anomalias(df, "2026-06") == detectar_anomalias(ate_junho, "2026-06")


def test_pouco_historico_so_aponta_duplicada():
    df = _montar([("2026-11-03", "Posto X", 100.0, "saida"), ("2026-11-03", "Posto X", 100.0, "saida"),
                  ("2026-11-04", "Kabum", 5000.0, "saida")])
    assert [a.tipo for a in detectar_anomalias(df, "2026-11")] == ["duplicada"]


def test_conta_que_varia_todo_mes_nao_e_reajuste(df):
    for mes in pd.period_range("2025-09", "2026-11", freq="M"):
        assert not [a for a in detectar_anomalias(df, mes) if a.tipo == "reajuste" and "ENERGIA" in a.descricao]


# ---------- situação do mês ----------

def test_situacao_do_mes(df):
    assert situacao_do_mes(df, "2026-11").status == "acima"
    assert situacao_do_mes(df, "2026-05").status == "dentro"
    assert situacao_do_mes(df, "2025-07").status == "sem_historico"
    novembro = situacao_do_mes(df, "2026-11")
    assert novembro.faixa_min < novembro.normal < novembro.faixa_max < novembro.total


# ---------- previsão ----------

def test_previsao_ganha_de_repetir_o_ultimo_mes(demos):
    ganhos = []
    for df, _ in demos.values():
        p = prever_proximo_mes(df, "2026-10")
        assert p.disponivel and p.mes == "2026-11"
        ganhos.append(p.erro_repetir_ultimo_mes - p.erro_medio)
        assert p.minimo < p.total < p.maximo
    assert min(ganhos) >= 0
    assert sum(ganhos) > 0


def test_partes_da_previsao_somam_o_total(df):
    p = prever_proximo_mes(df, "2026-11")
    assert p.recorrentes + p.parcelas + p.variavel == pytest.approx(p.total, abs=0.02)
    assert p.parcelas == pytest.approx(189.90)


def test_previsao_nao_usa_o_mes_previsto(df):
    ate_outubro = df[df["data"] < "2026-11-01"]
    assert prever_proximo_mes(df, "2026-10") == prever_proximo_mes(ate_outubro, "2026-10")


def test_previsao_com_pouco_historico_diz_o_motivo(df):
    p = prever_proximo_mes(df, "2025-08")
    assert (p.disponivel, p.total) == (False, None)
    assert "há 3" in p.motivo


# ---------- variação ----------

def test_variacao_separa_quantidade_de_preco():
    df = _montar([
        ("2026-10-01", "Ifood", 50.0, "saida"), ("2026-10-02", "Ifood", 50.0, "saida"),
        ("2026-11-01", "Ifood", 60.0, "saida"), ("2026-11-02", "Ifood", 60.0, "saida"),
        ("2026-11-03", "Ifood", 60.0, "saida")])
    [c] = explicar_variacao(df, "2026-11")["categorias"]
    assert (c["diferenca"], c["efeito_quantidade"], c["efeito_preco"]) == (80.0, 50.0, 30.0)


def test_variacao_fecha_com_o_total(df):
    v = explicar_variacao(df, "2026-09")
    assert sum(c["diferenca"] for c in v["categorias"]) == pytest.approx(v["diferenca"], abs=0.05)
    for c in v["categorias"]:
        assert c["efeito_quantidade"] + c["efeito_preco"] == pytest.approx(c["diferenca"], abs=0.02)
    assert v["categorias"][0]["categoria"] == "Alimentação"
    assert v["lugares"][0]["descricao"] == "Ifood *Restaurante Modelo"


def test_variacao_sem_mes_anterior(df):
    v = explicar_variacao(df, "2025-06")
    assert (v["total_antes"], v["percentual"]) == (0, None)


# ---------- simulação ----------

def test_simulacao_nao_conta_a_economia_duas_vezes(df):
    tudo = simular(df, "2026-11", cortes={"Assinaturas": 1.0}, cancelar=["Spotify", "Netflix.com"])
    so_corte = simular(df, "2026-11", cortes={"Assinaturas": 1.0})
    assert tudo["economia_mensal"] == pytest.approx(so_corte["economia_mensal"], abs=0.01)
    assert tudo["economia_anual"] == pytest.approx(tudo["economia_mensal"] * 12)


def test_simulacao_aceita_parte_do_nome_se_nao_houver_duvida(df):
    assert simular(df, "2026-11", cancelar=["netflix"])["itens"][0]["alvo"] == "Netflix.com"
    with pytest.raises(ValueError):
        simular(df, "2026-11", cancelar=["exemplo"])


def test_simulacao_recusa_alvo_desconhecido(df):
    for argumentos in ({"cancelar": ["Clube Inexistente"]}, {"cortes": {"Viagens": 0.5}},
                       {"cortes": {"Mercado": 1.5}}):
        with pytest.raises(ValueError):
            simular(df, "2026-11", **argumentos)
