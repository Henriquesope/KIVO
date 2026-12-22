import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from mcp import Client

from api import criar_app
from src.agente.agente import PERMITIDAS
from src.config import Config, config_demo, config_do_ambiente
from src.dados.banco import salvar_transacoes
from src.dados.gmail import ESCOPOS, Gmail, GmailDesconectado
from src.dados.leitor import ler_bytes
from src.dominio.regras import aplicar_regras
from src.gerar_demo import gerar_demo
from src.mcp_gmail.servidor import criar_servidor
from src.servicos.avisos import enviar_aviso, montar_aviso


class GmailFalso:
    def __init__(self, ligado=True, erro=None):
        self.ligado, self.erro, self.enviados = ligado, erro, []

    def conectado(self):
        return self.ligado

    def enviar(self, para, assunto, texto):
        if self.erro:
            raise self.erro
        self.enviados.append((para, assunto, texto))


@pytest.fixture
def config(tmp_path):
    gerar_demo(tmp_path)
    return replace(config_demo(tmp_path), gmail=GmailFalso(), email_aviso="eu@exemplo.com")


def test_aviso_de_mes_acima(config):
    aviso = montar_aviso(config, "2026-11")
    assert aviso["assunto"] == "Kivo: você gastou acima do esperado em novembro de 2026"
    assert "R$ 6.373,73" in aviso["texto"]
    assert "Kabum Exemplo, R$ 2.349,00" in aviso["texto"]
    assert "Previsão para dezembro de 2026" in aviso["texto"]


def test_aviso_de_mes_normal(config):
    assert montar_aviso(config, "2026-05")["assunto"] == \
        "Kivo: seus gastos de maio de 2026 estão dentro do esperado"


def test_envia_uma_vez_so_para_o_endereco_fixo(config):
    assert enviar_aviso(config)["enviado"]
    assert enviar_aviso(config) == {
        "enviado": False, "motivo": "ja_enviado", "mes": "2026-11", "status": "acima"}
    assert [e[0] for e in config.gmail.enviados] == ["eu@exemplo.com"]
    assert enviar_aviso(config, reenviar=True)["enviado"]
    assert len(config.gmail.enviados) == 2


def test_pedidos_simultaneos_geram_um_email(config):
    with ThreadPoolExecutor(4) as grupo:
        resultados = list(grupo.map(lambda _: enviar_aviso(config), range(4)))
    assert sum(r["enviado"] for r in resultados) == 1
    assert len(config.gmail.enviados) == 1


def test_falha_no_envio_permite_tentar_de_novo(config):
    config.gmail.erro = OSError("sem rede")
    with pytest.raises(OSError):
        enviar_aviso(config)
    config.gmail.erro = GmailDesconectado("venceu")
    assert enviar_aviso(config)["motivo"] == "gmail_desconectado"
    config.gmail.erro = None
    assert enviar_aviso(config)["enviado"]


def test_sem_gmail_ou_sem_endereco_nao_envia(config):
    for desligada in (replace(config, gmail=None), replace(config, gmail=GmailFalso(False)),
                      replace(config, email_aviso="")):
        assert enviar_aviso(desligada)["motivo"] == "gmail_desconectado"


def test_pouco_historico_so_avisa_com_limite(tmp_path):
    config = Config(caminho_banco=tmp_path / "g.db", gmail=GmailFalso(), email_aviso="eu@exemplo.com")
    csv = b"date,title,amount\n2026-11-05,Supermercado Exemplo,900.00\n"
    salvar_transacoes(config.caminho_banco, aplicar_regras(ler_bytes(csv)))
    assert enviar_aviso(config)["motivo"] == "sem_historico"
    assert montar_aviso(replace(config, limite_mensal=1000.0))["status"] == "dentro"
    com_limite = replace(config, limite_mensal=800.0)
    assert enviar_aviso(com_limite)["status"] == "acima"
    assert "R$ 100,00 acima" in config.gmail.enviados[0][2]


# ---------- Gmail ----------

def test_pede_so_permissao_de_envio():
    assert ESCOPOS == ["https://www.googleapis.com/auth/gmail.send"]


def test_gmail_sem_token(tmp_path):
    gmail = Gmail(tmp_path / "token.json")
    assert not gmail.conectado()
    with pytest.raises(GmailDesconectado):
        gmail.enviar("a@b.c", "x", "y")


def test_demo_nunca_envia_email(monkeypatch):
    monkeypatch.setenv("KIVO_DEMO", "1")
    monkeypatch.setenv("KIVO_EMAIL", "eu@exemplo.com")
    assert config_do_ambiente().gmail is None


# ---------- API e MCP ----------

def test_rotas(config):
    api = TestClient(criar_app(config))
    assert api.get("/estado").json() == {"demo": True, "chat": False, "dados_antigos": False}
    assert api.get("/avisos").json()["ja_enviado"] is False
    assert api.post("/avisos", json={}).json()["enviado"] is True
    assert api.get("/avisos").json()["ja_enviado"] is True
    config.gmail.erro = OSError("sem rede")
    assert api.post("/avisos", json={"reenviar": True}).status_code == 502


def test_mcp_nao_deixa_escolher_destinatario_nem_texto(config):
    async def executar():
        async with Client(criar_servidor(config)) as cliente:
            ferramentas = {f.name: f for f in (await cliente.list_tools()).tools}
            return ferramentas, await cliente.call_tool("enviar_aviso", {"mes": "2026-11"})
    ferramentas, resposta = asyncio.run(executar())
    assert set(ferramentas["enviar_aviso"].input_schema["properties"]) == {"mes"}
    assert not ferramentas["enviar_aviso"].annotations.read_only_hint
    assert resposta.structured_content["enviado"]
    assert set(ferramentas) & PERMITIDAS == {"previsualizar_aviso"}
