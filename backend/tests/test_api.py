from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import criar_app
from src.config import Config
from src.ia.modelo import carregar_rotulados, salvar_modelo, treinar

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"
ROTULADOS_EXEMPLO = EXEMPLOS / "rotulados" / "rotulados_exemplo.csv"
FRONT = "http://localhost:5173"


def _cliente(tmp_path, modelo=None) -> TestClient:
    app = criar_app(Config(
        caminho_banco=tmp_path / "gastos.db",
        caminho_rotulados=tmp_path / "rotulados.csv",
        caminho_modelo=modelo or tmp_path / "sem_modelo.joblib",
    ))
    return TestClient(app)


def _enviar(cliente: TestClient, caminho: Path, conteudo: bytes | None = None):
    dados = caminho.read_bytes() if conteudo is None else conteudo
    return cliente.post("/extratos", files={"arquivo": (caminho.name, dados, "text/csv")})


@pytest.fixture
def cliente(tmp_path):
    return _cliente(tmp_path)


@pytest.fixture
def com_dados(cliente):
    for caminho in sorted(EXEMPLOS.glob("*.csv")):
        assert _enviar(cliente, caminho).status_code == 201, caminho.name
    return cliente


def _transacao(cliente, descricao: str, mes: str) -> dict:
    achadas = [t for t in cliente.get("/transacoes", params={"mes": mes}).json() if t["descricao"] == descricao]
    assert len(achadas) == 1
    return achadas[0]


# ---------- POST /extratos ----------

def test_enviar_extrato(cliente):
    resposta = _enviar(cliente, EXEMPLOS / "nubank_cartao_2026-11.csv")
    assert resposta.status_code == 201
    assert resposta.json() == {
        "arquivo": "nubank_cartao_2026-11.csv", "banco": "nubank_cartao",
        "linhas": 10, "novas": 10, "repetidas": 0,
    }


def test_enviar_o_mesmo_extrato_de_novo_nao_duplica(cliente):
    caminho = EXEMPLOS / "mercadopago_2026-11.csv"
    _enviar(cliente, caminho)
    resposta = _enviar(cliente, caminho)
    assert (resposta.json()["novas"], resposta.json()["repetidas"]) == (0, 5)
    assert len(cliente.get("/transacoes").json()) == 5


def test_lancamentos_identicos_no_mesmo_arquivo_sao_mantidos(cliente, tmp_path):
    conteudo = b"date,title,amount\n2026-11-01,Uber *Trip,15.00\n2026-11-01,Uber *Trip,15.00\n"
    caminho = tmp_path / "duas_corridas.csv"
    assert _enviar(cliente, caminho, conteudo).json()["novas"] == 2
    assert _enviar(cliente, caminho, conteudo).json()["novas"] == 0


def test_arquivo_desconhecido_da_400(cliente, tmp_path):
    resposta = _enviar(cliente, tmp_path / "planilha.csv", b"nome,idade\nAna,30\n")
    assert resposta.status_code == 400
    assert "planilha.csv" in resposta.json()["detail"]


def test_extrato_sem_lancamentos_da_400(cliente, tmp_path):
    resposta = _enviar(cliente, tmp_path / "vazio.csv", b"date,title,amount\n")
    assert resposta.status_code == 400


def test_envio_usa_o_modelo_quando_existe(tmp_path):
    modelo = salvar_modelo(treinar(carregar_rotulados(ROTULADOS_EXEMPLO)), tmp_path / "modelo.joblib")
    cliente = _cliente(tmp_path, modelo=modelo)
    _enviar(cliente, EXEMPLOS / "nubank_cartao_2026-11.csv")
    assert _transacao(cliente, "Loja Exemplo - Parcela 3/10", "2026-11")["categoria"] == "Compras"


def test_sem_modelo_fica_so_com_as_regras(cliente):
    _enviar(cliente, EXEMPLOS / "nubank_cartao_2026-11.csv")
    assert _transacao(cliente, "Loja Exemplo - Parcela 3/10", "2026-11")["categoria"] == "Outros"


# ---------- GET /transacoes ----------

def test_listar_transacoes(com_dados):
    todas = com_dados.get("/transacoes").json()
    assert len(todas) == 44
    novembro = com_dados.get("/transacoes", params={"mes": "2026-11"}).json()
    assert len(novembro) == 21
    assert all(t["data"].startswith("2026-11") for t in novembro)
    netflix = _transacao(com_dados, "Netflix.com", "2026-11")
    assert netflix == {
        "id": netflix["id"], "data": "2026-11-05", "descricao": "Netflix.com", "valor": 55.9,
        "tipo": "saida", "banco": "nubank_cartao", "categoria": "Assinaturas",
        "parcela_atual": None, "parcela_total": None, "corrigida": False,
    }
    loja = _transacao(com_dados, "Loja Exemplo - Parcela 3/10", "2026-11")
    assert (loja["parcela_atual"], loja["parcela_total"]) == (3, 10)


@pytest.mark.parametrize("mes", ["2026-13", "nov", "2026-1"])
def test_mes_invalido_da_422(com_dados, mes):
    for rota in ("/transacoes", "/resumo", "/recorrentes"):
        assert com_dados.get(rota, params={"mes": mes}).status_code == 422, rota


# ---------- GET /resumo ----------

def test_resumo_de_novembro(com_dados):
    resumo = com_dados.get("/resumo", params={"mes": "2026-11"}).json()
    assert resumo["mes"] == "2026-11"
    assert resumo["total"] == pytest.approx(853.00)
    assert resumo["por_categoria"][0] == {"categoria": "Transporte", "valor": 222.4}
    assert [m["mes"] for m in resumo["evolucao"]] == ["2026-09", "2026-10", "2026-11"]
    assert [m["total"] for m in resumo["evolucao"]] == pytest.approx([493.10, 819.32, 853.00])
    assert resumo["evolucao"][2]["por_categoria"]["Transporte"] == pytest.approx(222.40)
    assert [g["descricao"] for g in resumo["top_gastos"]][:2] == [
        "Posto Combustivel Ficticio", "Loja Exemplo - Parcela 3/10"]
    assert resumo["outros"]["quantidade"] == 1
    assert resumo["outros"]["total_saidas"] == 15


def test_resumo_sem_mes_usa_o_mais_recente(com_dados):
    assert com_dados.get("/resumo").json()["mes"] == "2026-11"


def test_resumo_sem_dados_da_404(cliente):
    assert cliente.get("/resumo").status_code == 404
    assert cliente.get("/recorrentes").status_code == 404


def test_resumo_de_mes_sem_gastos(com_dados):
    resumo = com_dados.get("/resumo", params={"mes": "2025-01"}).json()
    assert (resumo["total"], resumo["por_categoria"], resumo["top_gastos"]) == (0, [], [])


# ---------- GET /recorrentes ----------

def test_recorrentes_de_novembro(com_dados):
    rec = com_dados.get("/recorrentes", params={"mes": "2026-11"}).json()
    assert [r["descricao"] for r in rec["assinaturas"]] == ["Netflix.com", "Spotify"]
    assert [r["descricao"] for r in rec["contas_fixas"]] == ["Pix enviado - FULANO DE TAL"]
    assert [r["descricao"] for r in rec["possiveis"]] == ["Boleto - COMPANHIA DE ENERGIA EXEMPLO"]
    assert rec["assinaturas"][0]["proxima_cobranca"] == "2026-12-05"
    assert rec["parcelas"] == [{
        "descricao": "Loja Exemplo - Parcela 3/10", "parcela_atual": 3, "parcela_total": 10,
        "valor_parcela": 120.0, "faltam": 7, "valor_restante": 840.0, "termina": "2027-06",
    }]
    assert rec["alertas"] == []
    assert (rec["total_mensal"], rec["total_anual"]) == (pytest.approx(1277.80), pytest.approx(15333.60))


# ---------- PATCH /transacoes/{id} ----------

def test_corrigir_categoria(com_dados, tmp_path):
    loja = _transacao(com_dados, "Loja Exemplo - Parcela 3/10", "2026-11")
    resposta = com_dados.patch(f"/transacoes/{loja['id']}", json={"categoria": "Compras"})
    assert resposta.status_code == 200
    assert (resposta.json()["categoria"], resposta.json()["corrigida"]) == ("Compras", True)

    resumo = com_dados.get("/resumo", params={"mes": "2026-11"}).json()
    por_categoria = {c["categoria"]: c["valor"] for c in resumo["por_categoria"]}
    assert por_categoria["Compras"] == pytest.approx(120.00)
    assert "Outros" not in por_categoria

    rotulados = carregar_rotulados(tmp_path / "rotulados.csv")
    assert rotulados.to_dict("records") == [
        {"descricao": "Loja Exemplo - Parcela 3/10", "categoria_regra": "Outros", "categoria": "Compras"}]


def test_correcao_sobrevive_a_reenvio_do_extrato(com_dados):
    loja = _transacao(com_dados, "Loja Exemplo - Parcela 3/10", "2026-11")
    com_dados.patch(f"/transacoes/{loja['id']}", json={"categoria": "Compras"})
    _enviar(com_dados, EXEMPLOS / "nubank_cartao_2026-11.csv")
    assert _transacao(com_dados, "Loja Exemplo - Parcela 3/10", "2026-11")["categoria"] == "Compras"


def test_corrigir_com_categoria_invalida_da_422(com_dados):
    loja = _transacao(com_dados, "Loja Exemplo - Parcela 3/10", "2026-11")
    assert com_dados.patch(f"/transacoes/{loja['id']}", json={"categoria": "Comida"}).status_code == 422


def test_corrigir_transacao_inexistente_da_404(com_dados):
    assert com_dados.patch("/transacoes/99999", json={"categoria": "Compras"}).status_code == 404


# ---------- GET /categorias ----------

def test_listar_categorias(cliente):
    categorias = cliente.get("/categorias").json()
    assert len(categorias) == 12
    assert {"Alimentação", "Transferências", "Outros"} <= set(categorias)
    assert categorias[-1] == "Outros"


# ---------- CORS ----------

@pytest.mark.parametrize("origem, status", [
    (FRONT, 201), (None, 201), ("http://testserver", 201), ("http://site-qualquer.com", 403), ("null", 403)])
def test_so_o_proprio_app_altera_dados(cliente, origem, status):
    arquivo = EXEMPLOS / "nubank_cartao_2026-11.csv"
    resposta = cliente.post(
        "/extratos", files={"arquivo": (arquivo.name, arquivo.read_bytes(), "text/csv")},
        headers={"Origin": origem} if origem else {})
    assert resposta.status_code == status
