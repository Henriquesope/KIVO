import asyncio
import os
import sys

import pytest
from fastapi.testclient import TestClient
from mcp import Client, StdioServerParameters

from api import criar_app
from src.caminhos import BACKEND
from src.config import Config, config_demo
from src.dados.banco import salvar_transacoes
from src.dados.leitor import ler_varios
from src.dominio.privacidade import Mascara
from src.dominio.regras import aplicar_regras
from src.gerar_demo import gerar_demo
from src.mcp_financas.servidor import criar_servidor

FERRAMENTAS = {
    "resumo_do_mes", "gasto_por_mes", "buscar_transacoes", "listar_recorrentes", "detectar_anomalias",
    "prever_proximo_mes", "explicar_variacao", "simular_economia", "listar_recebimentos",
}


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("demo")
    gerar_demo(pasta)
    return config_demo(pasta)


@pytest.fixture(scope="module")
def api(config):
    return TestClient(criar_app(config))


def _chamar(config, nome, argumentos=None):
    async def executar():
        async with Client(criar_servidor(config)) as cliente:
            return await cliente.call_tool(nome, argumentos or {})
    return asyncio.run(executar())


def test_todas_as_ferramentas_sao_so_de_leitura(config):
    async def listar():
        async with Client(criar_servidor(config)) as cliente:
            return (await cliente.list_tools()).tools
    ferramentas = asyncio.run(listar())
    assert {f.name for f in ferramentas} == FERRAMENTAS
    assert all(f.annotations.read_only_hint and f.description for f in ferramentas)


@pytest.mark.parametrize("ferramenta, rota", [
    ("detectar_anomalias", "/anomalias"), ("prever_proximo_mes", "/previsao"),
    ("explicar_variacao", "/variacao"), ("listar_recorrentes", "/recorrentes"),
])
def test_mcp_e_api_dao_a_mesma_resposta(config, api, ferramenta, rota):
    resposta = _chamar(config, ferramenta, {"mes": "2026-09"})
    assert not resposta.is_error
    assert resposta.structured_content == api.get(rota, params={"mes": "2026-09"}).json()


def test_busca_soma_tudo_mesmo_com_limite(config):
    tudo = _chamar(config, "buscar_transacoes", {"texto": "ifood", "limite": 50}).structured_content
    pouco = _chamar(config, "buscar_transacoes", {"texto": "ifood", "limite": 2}).structured_content
    assert len(pouco["transacoes"]) == 2
    assert pouco["quantidade"] == tudo["quantidade"] > 50
    assert pouco["total_saidas"] == tudo["total_saidas"]


def test_simular_economia(config):
    r = _chamar(config, "simular_economia", {
        "cortes": [{"categoria": "Alimentação", "percentual": 20}], "cancelar": ["Netflix.com"]})
    assert r.structured_content["itens"][0] == {
        "acao": "cancelar", "alvo": "Netflix.com", "economia_mensal": 44.9}
    assert len(r.structured_content["itens"]) == 2


@pytest.mark.parametrize("nome, argumentos, trecho", [
    ("resumo_do_mes", {"mes": "novembro"}, "AAAA-MM"),
    ("gasto_por_mes", {"categoria": "Viagens"}, "Alimentação"),
    ("simular_economia", {"cancelar": ["Clube"]}, "Spotify"),
])
def test_erro_ensina_a_corrigir(config, nome, argumentos, trecho):
    r = _chamar(config, nome, argumentos)
    assert r.is_error
    assert trecho in r.content[0].text


def test_nomes_de_pix_nao_saem_do_servidor(tmp_path):
    config = Config(caminho_banco=tmp_path / "g.db")
    salvar_transacoes(config.caminho_banco, aplicar_regras(ler_varios(BACKEND / "data" / "exemplos")))
    r = _chamar(config, "buscar_transacoes", {"texto": "pix"})
    assert r.structured_content["quantidade"] > 0
    assert "FULANO" not in str(r) and "Pessoa-" in str(r)
    assert "FULANO" not in str(_chamar(config, "listar_recorrentes"))
    erro = _chamar(config, "simular_economia", {"cancelar": ["Clube"]})
    assert erro.is_error and "FULANO" not in str(erro) and "Pessoa-" in str(erro)


def test_mascara_vai_e_volta():
    m = Mascara(["Pix enviado - ANA MARIA", "Pix recebido - ANA", "Ifood - ANA"])
    oculto = m.ocultar({"t": ["Pix enviado - ANA MARIA", "quanto mandei para ana?", "BANANA"]})
    assert "ana" not in " ".join(oculto["t"][:2]).lower()
    assert oculto["t"][2] == "BANANA"
    assert m.revelar(oculto["t"][0]) == "Pix enviado - ANA MARIA"
    assert m.ocultar("sem nomes") == Mascara().ocultar("sem nomes")


def test_roda_como_processo_por_stdio():
    """É assim que o Claude Desktop conecta."""
    async def listar():
        parametros = StdioServerParameters(
            command=sys.executable, args=["-m", "src.mcp_financas"], cwd=str(BACKEND),
            env={**os.environ, "KIVO_DEMO": "1"})
        async with Client(parametros) as cliente:
            return {f.name for f in (await cliente.list_tools()).tools}
    assert asyncio.run(listar()) == FERRAMENTAS


# ---------- rotas novas ----------

def test_rota_de_simulacao(api):
    r = api.post("/simulacao", json={"cortes": {"Mercado": 0.5}, "cancelar": ["Spotify"]})
    assert r.status_code == 200 and r.json()["economia_mensal"] > 23.9
    assert api.post("/simulacao", json={"cancelar": ["Clube"]}).status_code == 422
    assert api.post("/simulacao", json={"mes": "x"}).status_code == 422


def test_rotas_novas_sem_dados_dao_404(tmp_path):
    vazia = TestClient(criar_app(Config(caminho_banco=tmp_path / "vazio.db")))
    for rota in ("/anomalias", "/previsao", "/variacao"):
        assert vazia.get(rota).status_code == 404
