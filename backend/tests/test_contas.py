from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import criar_app
from src.config import Config, config_demo, config_do_ambiente
from src.dados.banco import carregar_transacoes, salvar_transacoes
from src.dados.leitor import ler_bytes
from src.dominio.perfil import Perfil
from src.dominio.regras import aplicar_regras
from src.servicos import contas

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"
SENHA = "uma senha longa"
FORA_DO_LOGIN = {("GET", "/estado"), ("POST", "/conta"), ("GET", "/conta"), ("POST", "/sessao"),
                 ("DELETE", "/sessao"), ("GET", "/categorias")}


class GmailFalso:
    def conectado(self):
        return True


@pytest.fixture(autouse=True)
def senha_barata(monkeypatch):
    monkeypatch.setattr(contas, "CUSTO_N", 16)
    monkeypatch.setattr(contas, "_HASH_VAZIO", contas.gerar_hash("x"))


@pytest.fixture
def config(tmp_path):
    return Config(
        caminho_banco=tmp_path / "gastos.db", caminho_rotulados=tmp_path / "rotulados.csv",
        caminho_modelo=tmp_path / "m.joblib", caminho_cache_gemini=tmp_path / "cache.json",
        pasta_contas=tmp_path / "contas", gmail=GmailFalso(), email_aviso="ana@exemplo.com")


@pytest.fixture
def app(config):
    return criar_app(config)


def _pessoa(app, nome="ana", senha=SENHA) -> TestClient:
    cliente = TestClient(app)
    r = cliente.post("/conta", json={"nome": nome, "email": f"{nome}@exemplo.com", "senha": senha})
    assert r.status_code == 201, r.text
    return cliente


def _importar(cliente, nome="nubank_cartao_2026-11.csv"):
    r = cliente.post("/extratos", files={"arquivo": (nome, (EXEMPLOS / nome).read_bytes(), "text/csv")})
    assert r.status_code == 201


def _entrar(app, email="ana@exemplo.com", senha=SENHA):
    cliente = TestClient(app)
    return cliente, cliente.post("/sessao", json={"email": email, "senha": senha})


# ---------- isolamento ----------

def test_toda_rota_de_dados_exige_login(app):
    """Percorre as rotas do próprio app: uma rota nova sem login faz este teste falhar."""
    cliente, vistas = TestClient(app), 0
    for caminho, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            if (metodo.upper(), caminho) in FORA_DO_LOGIN:
                continue
            r = cliente.request(metodo, caminho.replace("{id_transacao}", "1").replace("{id_recebimento}", "1"))
            assert r.status_code == 401, (metodo, caminho, r.status_code)
            vistas += 1
    assert vistas >= 22


def test_uma_conta_nao_ve_nem_altera_a_outra(app):
    ana, bia = _pessoa(app), _pessoa(app, "bia")
    _importar(ana)
    lancamentos = ana.get("/transacoes").json()
    assert lancamentos and bia.get("/transacoes").json() == []
    assert bia.get("/resumo").status_code == 404
    id_da_ana = lancamentos[0]["id"]
    assert bia.patch(f"/transacoes/{id_da_ana}", json={"categoria": "Lazer"}).status_code == 404
    assert ana.get("/transacoes").json() == lancamentos


def test_mesmo_extrato_em_duas_contas_nao_conta_como_repetido(app):
    ana, bia = _pessoa(app), _pessoa(app, "bia")
    _importar(ana)
    _importar(bia)
    corrigir = bia.get("/transacoes").json()[0]["id"]
    bia.patch(f"/transacoes/{corrigir}", json={"categoria": "Lazer"})
    assert not any(t["corrigida"] for t in ana.get("/transacoes").json())


def test_config_da_conta_nao_aponta_para_nada_fora_da_pasta_dela(config, app):
    _pessoa(app)
    conta = contas.BancoContas(config.pasta_contas).por_id(1)
    da_ana = contas.config_da_conta(config, conta)
    for campo in ("caminho_banco", "caminho_rotulados", "caminho_modelo", "caminho_cache_gemini"):
        assert getattr(da_ana, campo).parent == config.pasta_contas / "1", campo


def test_app_de_verdade_exige_login_e_a_demo_nao(monkeypatch, tmp_path):
    monkeypatch.delenv("KIVO_DEMO", raising=False)
    assert config_do_ambiente().pasta_contas is not None
    monkeypatch.setenv("KIVO_DEMO", "1")
    assert config_do_ambiente().pasta_contas is None


def test_site_que_aponta_o_dominio_para_ca_nao_entra(config, app):
    """DNS rebinding: Origin e Host são iguais, então só a lista de endereços barra."""
    _com_dados_antigos(config)
    invasor = TestClient(app, base_url="http://site-malicioso.com:8000")
    corpo = {"nome": "x", "email": "x@exemplo.com", "senha": SENHA}
    r = invasor.post("/conta", json=corpo, headers={"Origin": "http://site-malicioso.com:8000"})
    assert r.status_code == 400
    assert invasor.get("/estado").status_code == 400
    assert not contas.BancoContas(config.pasta_contas).ja_teve_conta()
    for local in ("http://localhost:5173", "http://127.0.0.1:8000"):
        assert TestClient(app, base_url=local).get("/estado").status_code == 200


# ---------- dados de antes das contas ----------

def _com_dados_antigos(config):
    salvar_transacoes(config.caminho_banco, aplicar_regras(ler_bytes((EXEMPLOS / "nubank_cartao_2026-11.csv").read_bytes())))
    config.caminho_rotulados.write_text("descricao;categoria\nx;Lazer\n", encoding="utf-8")


def test_so_a_primeira_conta_recebe_os_dados_antigos(config, app):
    _com_dados_antigos(config)
    antes = len(carregar_transacoes(config.caminho_banco))
    assert TestClient(app).get("/estado").json()["dados_antigos"] is True
    ana, bia = _pessoa(app), _pessoa(app, "bia")
    assert len(ana.get("/transacoes").json()) == antes and ana.get("/conta").json()["dados_antigos"] is True
    assert bia.get("/transacoes").json() == [] and bia.get("/conta").json()["dados_antigos"] is False
    assert (config.pasta_contas / "1" / "rotulados.csv").exists()
    assert len(carregar_transacoes(config.caminho_banco)) == antes  # o original não muda
    assert TestClient(app).get("/estado").json()["dados_antigos"] is False


def test_apagar_a_primeira_conta_nao_entrega_os_dados_para_a_proxima(config, app):
    _com_dados_antigos(config)
    assert _pessoa(app).post("/conta/apagar", json={"senha": SENHA}).status_code == 204
    assert _pessoa(app, "bia").get("/transacoes").json() == []


def test_se_a_copia_falha_a_conta_nao_e_criada(config, app, monkeypatch):
    _com_dados_antigos(config)
    with monkeypatch.context() as m:
        m.setattr(contas, "_copiar_dados_antigos", lambda *_: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            _pessoa(app)
    assert _pessoa(app).get("/transacoes").json()  # tentar de novo ainda recebe os dados


# ---------- senha e sessão ----------

def test_senha_e_sessao_nao_ficam_legiveis_no_banco(config, app):
    ana = _pessoa(app)
    [token] = [c.value for c in ana.cookies.jar]
    conteudo = (config.pasta_contas / "contas.db").read_bytes()
    assert SENHA.encode() not in conteudo and token.encode() not in conteudo


def test_cookie_fora_do_alcance_do_javascript(app):
    r = TestClient(app).post("/conta", json={"nome": "Ana", "email": "ana@exemplo.com", "senha": SENHA})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert "senha" not in r.json()


def test_entrar_e_sair(app):
    _pessoa(app)
    cliente, r = _entrar(app, " ANA@Exemplo.com ")
    assert r.status_code == 200 and cliente.get("/conta").json()["nome"] == "ana"
    token = cliente.cookies["kivo_sessao"]
    assert cliente.delete("/sessao").status_code == 204
    # O token antigo não vale mais nem se alguém o guardou.
    assert TestClient(app, cookies={"kivo_sessao": token}).get("/conta").status_code == 401


def test_erro_de_login_nao_diz_se_a_conta_existe(app):
    _pessoa(app)
    errada, inexistente = _entrar(app, senha="outra senha qualquer")[1], _entrar(app, "z@exemplo.com")[1]
    assert errada.status_code == inexistente.status_code == 401 and errada.json() == inexistente.json()


def test_limite_de_tentativas_mesmo_ao_mesmo_tempo(app):
    _pessoa(app)
    with ThreadPoolExecutor(8) as grupo:
        codigos = list(grupo.map(lambda _: _entrar(app, senha="senha errada!")[1].status_code, range(12)))
    assert codigos.count(401) == contas.MAX_TENTATIVAS and codigos.count(429) == 12 - contas.MAX_TENTATIVAS
    assert _entrar(app)[1].status_code == 429  # nem a senha certa passa durante a espera


def test_sessao_vence(app, monkeypatch):
    ana = _pessoa(app)
    agora = contas.time.time()
    monkeypatch.setattr(contas.time, "time", lambda: agora + contas.DIAS_DE_SESSAO * 86400 + 1)
    assert ana.get("/conta").status_code == 401


@pytest.mark.parametrize("campo, valor, trecho", [
    ("senha", "curta", "10 caracteres"), ("email", "sem-arroba", "e-mail"), ("nome", "   ", "nome")])
def test_cadastro_invalido(app, campo, valor, trecho):
    corpo = {"nome": "Ana", "email": "ana@exemplo.com", "senha": SENHA, campo: valor}
    r = TestClient(app).post("/conta", json=corpo)
    assert r.status_code == 422 and trecho in r.json()["detail"]


def test_email_repetido(app):
    _pessoa(app)
    r = TestClient(app).post("/conta", json={"nome": "Outra", "email": "ANA@exemplo.com", "senha": SENHA})
    assert r.status_code == 422 and "Já existe" in r.json()["detail"]


def test_trocar_senha_derruba_as_outras_sessoes(app):
    ana = _pessoa(app)
    outro, _ = _entrar(app)
    assert ana.post("/conta/senha", json={"atual": "errada", "nova": "outra senha longa"}).status_code == 400
    assert ana.post("/conta/senha", json={"atual": SENHA, "nova": "outra senha longa"}).status_code == 204
    assert ana.get("/conta").status_code == 200 and outro.get("/conta").status_code == 401
    assert _entrar(app)[1].status_code == 401 and _entrar(app, senha="outra senha longa")[1].status_code == 200


def test_redefinir_senha_esquecida(config, app):
    ana = _pessoa(app)
    contas.redefinir_senha(config, "ana@exemplo.com", "senha redefinida")
    assert ana.get("/conta").status_code == 401 and _entrar(app, senha="senha redefinida")[1].status_code == 200


def test_apagar_conta_leva_os_arquivos(config, app):
    ana, bia = _pessoa(app), _pessoa(app, "bia")
    _importar(ana)
    _importar(bia)
    assert ana.post("/conta/apagar", json={"senha": "errada"}).status_code == 400
    assert ana.post("/conta/apagar", json={"senha": SENHA}).status_code == 204
    assert not (config.pasta_contas / "1").exists() and ana.get("/conta").status_code == 401
    assert bia.get("/transacoes").json()


# ---------- perfil ----------

def test_perfil_muda_limite_e_sobra(app):
    ana = _pessoa(app)
    _importar(ana)
    assert ana.get("/conta").json()["perfil_visto"] is False and ana.get("/resumo").json()["sobra"] is None
    perfil = {"renda": "os_dois", "renda_mensal": 5000, "limite_mensal": 10, "objetivo": "guardar"}
    r = ana.put("/conta/perfil", json=perfil)
    assert r.status_code == 200 and r.json()["perfil_visto"] is True and r.json().items() >= perfil.items()
    resumo = ana.get("/resumo").json()
    assert resumo["sobra"] == pytest.approx(5000 - resumo["total"])
    assert ana.get("/anomalias").json()["situacao"] | {"status": "acima", "limite": 10} == \
        ana.get("/anomalias").json()["situacao"]
    assert ana.put("/conta/perfil", json={}).json()["renda_mensal"] is None  # pular é uma resposta


def test_perfil_no_chat_nao_leva_nome_nem_email():
    texto = Perfil("conta_propria", 4000, 3000, "gastar_menos").descrever()
    assert "por conta própria" in texto and "R$ 4.000,00" in texto and Perfil().descrever() == ""


def test_aviso_por_email_so_para_o_dono_do_gmail(app):
    assert _pessoa(app).get("/conta").json()["gmail"] is True
    assert _pessoa(app, "bia").get("/conta").json()["gmail"] is False


# ---------- demo e uso fora do navegador ----------

def test_demo_entra_direto_e_nao_cria_conta(tmp_path):
    demo = TestClient(criar_app(config_demo(tmp_path)))
    assert demo.get("/conta").json()["nome"] == "Pessoa de exemplo"
    for metodo, caminho, corpo in (("post", "/conta", {"nome": "a", "email": "a@b.c", "senha": SENHA}),
                                   ("put", "/conta/perfil", {}), ("post", "/conta/apagar", {"senha": SENHA})):
        assert getattr(demo, metodo)(caminho, json=corpo).status_code == 403


def test_mcp_pede_a_conta(config, app, monkeypatch):
    _pessoa(app)
    monkeypatch.setattr(contas, "config_do_ambiente", lambda: config)
    monkeypatch.delenv("KIVO_CONTA", raising=False)
    with pytest.raises(SystemExit, match="KIVO_CONTA"):
        contas.config_do_mcp()
    monkeypatch.setenv("KIVO_CONTA", "ninguem@exemplo.com")
    with pytest.raises(SystemExit, match="Não existe"):
        contas.config_do_mcp()
    monkeypatch.setenv("KIVO_CONTA", "Ana@exemplo.com")
    assert contas.config_do_mcp().caminho_banco == config.pasta_contas / "1" / "gastos.db"
