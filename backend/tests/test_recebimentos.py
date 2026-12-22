from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import criar_app
from src.agente.agente import PERMITIDAS
from src.config import Config, config_demo
from src.dados.banco import salvar_transacoes
from src.dominio.recebimentos import montar_painel, periodo, situacao, sugerir_pagamentos
from src.gerar_demo import gerar_demo
from src.ia.frase import NaoLeu, ler_frase
from src.servicos import recebimentos as servico

HOJE = date(2026, 12, 22)


def _r(id=1, valor=1500.0, previsto="2027-01", recebido_em=None, transacao=None):
    return {"id": id, "trabalho": "Site", "cliente": "Padaria", "valor": valor, "previsto": previsto,
            "recebido_em": recebido_em, "transacao": transacao}


def _entradas(*linhas):
    df = pd.DataFrame([{"id": i, "data": pd.Timestamp(d), "descricao": desc, "valor": v, "tipo": t, "banco": b}
                       for i, (d, desc, v, t, b) in enumerate(linhas, 1)],
                      columns=["id", "data", "descricao", "valor", "tipo", "banco"])
    return df


def _pix(dia, valor=1500.0, tipo="entrada", banco="nubank_conta"):
    return dia, "Pix recebido - PADARIA", valor, tipo, banco


# ---------- datas e situação ----------

@pytest.mark.parametrize("previsto, hoje, esperado", [
    ("2026-12", date(2026, 12, 31), "previsto"),  # combinado só o mês: vale até o último dia
    ("2026-12", date(2027, 1, 1), "atrasado"),
    ("2026-12-22", date(2026, 12, 22), "previsto"),
    ("2026-12-22", date(2026, 12, 23), "atrasado"),
    ("2027-01", HOJE, "previsto"),
])
def test_situacao(previsto, hoje, esperado):
    assert situacao(_r(previsto=previsto), hoje) == esperado
    assert situacao(_r(previsto=previsto, recebido_em="2026-01-01"), hoje) == "recebido"


@pytest.mark.parametrize("ruim", ["", "2027", "2027-13", "2027-02-30", "2027-1-5", "janeiro", "20270115", "2027-W01"])
def test_data_invalida(ruim):
    with pytest.raises(ValueError):
        periodo(ruim)


def test_painel_soma_e_separa():
    p = montar_painel([_r(1, 100, "2027-02"), _r(2, 200, "2026-12-10"), _r(3, 300, "2027-01-05"),
                       _r(4, 400, "2027-01"), _r(5, 999, "2026-11", "2026-11-20")], HOJE)
    assert p["total_a_receber"] == 1000 and p["total_atrasado"] == 200
    assert p["por_mes"] == [{"mes": "2027-01", "total": 700}, {"mes": "2027-02", "total": 100}]
    assert [i["id"] for i in p["abertos"]] == [2, 3, 4, 1] and [i["id"] for i in p["recebidos"]] == [5]


# ---------- depósito no extrato ----------

def test_sugere_deposito_de_mesmo_valor_perto_da_data():
    [s] = sugerir_pagamentos([_r()], _entradas(_pix("2027-01-20")), set())
    assert (s["recebimento"], s["transacao"], s["data"]) == (1, 1, "2027-01-20")


@pytest.mark.parametrize("linha", [
    _pix("2027-01-20", valor=1499.99), _pix("2026-10-01"), _pix("2027-06-01"), _pix("2027-01-20", tipo="saida"),
    _pix("2027-01-20", banco="nubank_cartao")])
def test_nao_sugere_o_que_nao_parece_pagamento(linha):
    assert sugerir_pagamentos([_r()], _entradas(linha), set()) == []


def test_um_deposito_so_para_um_trabalho():
    df = _entradas(_pix("2027-01-20"))
    assert len(sugerir_pagamentos([_r(1), _r(2)], df, set())) == 1
    assert sugerir_pagamentos([_r(1, recebido_em="2027-01-20", transacao=1), _r(2)], df, set()) == []
    [s] = sugerir_pagamentos([_r(1), _r(2)], df, {(1, 1)})
    assert s["recebimento"] == 2


# ---------- API ----------

@pytest.fixture
def config(tmp_path):
    return Config(caminho_banco=tmp_path / "g.db", caminho_rotulados=tmp_path / "r.csv",
                  caminho_modelo=tmp_path / "m", caminho_cache_gemini=tmp_path / "c")


@pytest.fixture
def api(config):
    return TestClient(criar_app(config))


PEDIDO = {"trabalho": " Site  novo ", "cliente": "padaria", "valor": 1500, "previsto": "2099-01"}


def test_criar_editar_receber_reabrir_apagar_sem_nenhum_extrato(api):
    p = api.post("/recebimentos", json=PEDIDO).json()
    assert p["total_a_receber"] == 1500 and p["abertos"][0]["trabalho"] == "Site novo" and p["proximo_mes"] is None
    url = f"/recebimentos/{p['abertos'][0]['id']}"
    assert api.put(url, json={**PEDIDO, "valor": 1800}).json()["total_a_receber"] == 1800
    p = api.post(f"{url}/receber", json={}).json()
    assert p["total_a_receber"] == 0 and p["recebidos"][0]["recebido_em"] == date.today().isoformat()
    assert api.post(f"{url}/receber", json={}).status_code == 404
    assert api.post(f"{url}/reabrir").json()["total_a_receber"] == 1800
    assert api.delete(url).json()["abertos"] == [] and api.delete(url).status_code == 404


@pytest.mark.parametrize("troca", [
    {"valor": 0}, {"valor": 0.001}, {"valor": -5}, {"previsto": "2027-02-30"}, {"trabalho": "  "}, {"trabalho": "x" * 121}])
def test_pedido_invalido(api, troca):
    assert api.post("/recebimentos", json={**PEDIDO, **troca}).status_code == 422


def _depositar(config, dia="2027-01-20", valor=1500.0):
    salvar_transacoes(config.caminho_banco, pd.DataFrame([{
        "data": pd.Timestamp(dia), "descricao": "Pix recebido - PADARIA LTDA", "valor": valor, "tipo": "entrada",
        "banco": "nubank_conta", "categoria": "Transferências", "parcela_atual": pd.NA, "parcela_total": pd.NA}]))


def test_confirmar_ou_recusar_o_deposito(config, api):
    _depositar(config)
    p = api.post("/recebimentos", json={**PEDIDO, "previsto": "2027-01"}).json()
    [s] = p["sugestoes"]
    assert p["abertos"], "sugerir não dá baixa sozinho"
    url = f"/recebimentos/{s['recebimento']}"
    assert api.post(f"{url}/receber", json={"transacao": 999}).status_code == 422
    p = api.post(f"{url}/receber", json={"transacao": s["transacao"]}).json()
    assert p["recebidos"][0]["recebido_em"] == "2027-01-20" and p["sugestoes"] == []
    assert len(api.post(f"{url}/reabrir").json()["sugestoes"]) == 1
    assert api.post(f"{url}/recusar", json={"transacao": s["transacao"]}).json()["sugestoes"] == []


def test_a_receber_nao_muda_os_gastos(config, api):
    _depositar(config)
    antes = api.get("/resumo").json()
    api.post("/recebimentos", json=PEDIDO)
    assert api.get("/resumo").json() == antes


def test_proximo_mes_compara_com_a_previsao(tmp_path):
    gerar_demo(tmp_path)
    p = servico.painel(config_demo(tmp_path), HOJE)["proximo_mes"]
    assert p["mes"] == "2026-12" and p["entra"] == 350
    assert p["diferenca"] == pytest.approx(350 - p["gasto_previsto"])
    # Extrato parado há meses: a previsão já passou, então não compara.
    assert servico.painel(config_demo(tmp_path), date(2027, 3, 1))["proximo_mes"] is None


def test_demo_tem_um_pagamento_para_confirmar(tmp_path):
    gerar_demo(tmp_path)
    p = servico.painel(config_demo(tmp_path), HOJE)
    assert [s["valor"] for s in p["sugestoes"]] == [1500] and len(p["recebidos"]) == 1
    assert p["total_a_receber"] == 4650 and p["total_atrasado"] == 1850


# ---------- frase ----------

class GeminiFalso:
    def __init__(self, resposta):
        self.models, self.resposta, self.pedido = self, resposta, None

    def generate_content(self, *, model, contents, config):
        self.pedido = contents
        if isinstance(self.resposta, Exception):
            raise self.resposta
        return SimpleNamespace(text=self.resposta)


def test_le_a_frase_do_exemplo():
    g = GeminiFalso('{"trabalho":"Site","cliente":"padaria","valor":1500,"previsto":"2027-01"}')
    r = ler_frase("fiz um site pra padaria e vou receber 1500 mês que vem", g, "m", HOJE)
    assert r == {"trabalho": "Site", "cliente": "padaria", "valor": 1500.0, "previsto": "2027-01"}
    assert "sexta 2026-12-25" in g.pedido and "terça 2026-12-29" in g.pedido
    assert '"mês que vem" é 2027-01' in g.pedido  # na virada do ano o modelo não precisa calcular


def test_campo_estranho_fica_vazio():
    g = GeminiFalso('{"trabalho":null,"cliente":5,"valor":-3,"previsto":"2027-02-31"}')
    assert ler_frase("algo", g, "m", HOJE) == {"trabalho": "", "cliente": "", "valor": None, "previsto": None}


@pytest.mark.parametrize("resposta", ["não é json", "[]", OSError("rede")])
def test_falha_ao_ler_vira_aviso(resposta):
    with pytest.raises(NaoLeu, match="Preencha os campos"):
        ler_frase("algo", GeminiFalso(resposta), "m", HOJE)


def test_ler_nao_salva_e_sem_chave_avisa(config, api):
    assert api.post("/recebimentos/ler", json={"frase": "fiz um site"}).status_code == 503
    from dataclasses import replace
    g = GeminiFalso('{"trabalho":"Site","cliente":"","valor":10,"previsto":"2027-01"}')
    com_ia = TestClient(criar_app(replace(config, cliente_agente=g)))
    assert com_ia.post("/recebimentos/ler", json={"frase": "fiz um site"}).json()["valor"] == 10
    assert com_ia.get("/recebimentos").json()["abertos"] == []


# ---------- chat ----------

def test_cliente_vira_apelido_e_o_chat_so_consulta(config, api):
    api.post("/recebimentos", json={**PEDIDO, "cliente": "Joana Teste"})
    api.post("/recebimentos", json={**PEDIDO, "cliente": "Mercado"})
    m = servico.mascara(config)
    escondido = m.ocultar("Quanto a joana teste me deve no Mercado?")
    assert "joana" not in escondido.lower() and "Mercado" in escondido
    assert "Joana Teste" in m.revelar(escondido)
    assert {p for p in PERMITIDAS if "receb" in p} == {"listar_recebimentos"}
