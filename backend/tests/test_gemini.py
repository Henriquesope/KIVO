import json
import re
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import criar_app
from src.config import Config
from src.dados.leitor import COLUNAS, ler_varios
from src.dominio.regras import OUTROS, aplicar_regras, normalizar
from src.ia.gemini import (
    MODELO_PADRAO,
    carregar_cache,
    classificar_com_gemini,
    criar_cliente,
)
from src.ia.modelo import CATEGORIAS

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"


class GeminiFalso:
    """Imita client.models.generate_content, sem rede. Responde pela descrição normalizada."""

    def __init__(self, categorias: dict[str, str] | None = None, erro: Exception | None = None):
        self.categorias = categorias or {}
        self.erro = erro
        self.chamadas: list[dict] = []
        self.models = self

    def generate_content(self, *, model, contents, config):
        descricoes = re.findall(r"^(\d+)\. (.*)$", contents.split("Descrições:")[1], re.MULTILINE)
        textos = [texto for _, texto in descricoes]
        self.chamadas.append({"modelo": model, "descricoes": textos, "config": config})
        if self.erro:
            raise self.erro
        itens = [
            {"id": int(i), "categoria": self.categorias.get(normalizar(texto), OUTROS)}
            for i, texto in descricoes
        ]
        return SimpleNamespace(text=json.dumps(itens))


@pytest.fixture
def extratos():
    return aplicar_regras(ler_varios(EXEMPLOS))


@pytest.fixture
def cache(tmp_path):
    return tmp_path / "cache_gemini.json"


def _df(descricoes: list[str]) -> pd.DataFrame:
    base = pd.DataFrame({"descricao": descricoes})
    base["data"] = pd.Timestamp("2026-11-01")
    base["valor"] = 10.0
    base["tipo"] = "saida"
    base["banco"] = "nubank_cartao"
    base["categoria"] = ""
    return aplicar_regras(base[COLUNAS])


def test_so_manda_o_que_ficou_em_outros(extratos, cache):
    gemini = GeminiFalso({"loja exemplo": "Compras"})
    resultado = classificar_com_gemini(extratos, gemini, cache)

    assert len(gemini.chamadas) == 1
    # As 3 parcelas da Loja Exemplo viram uma pergunta só; Pix e transferências nunca vão.
    assert gemini.chamadas[0]["descricoes"] == ["Loja Exemplo - Parcela 1/10", "Rendimentos"]
    lojas = resultado[resultado["descricao"].str.startswith("Loja Exemplo")]
    assert (lojas["categoria"] == "Compras").all()
    assert resultado.loc[resultado["descricao"] == "Rendimentos", "categoria"].item() == OUTROS
    nao_eram_outros = extratos["categoria"] != OUTROS
    assert resultado.loc[nao_eram_outros, "categoria"].equals(extratos.loc[nao_eram_outros, "categoria"])


def test_nao_altera_o_dataframe_de_entrada(extratos, cache):
    antes = extratos.copy()
    classificar_com_gemini(extratos, GeminiFalso({"loja exemplo": "Compras"}), cache)
    pd.testing.assert_frame_equal(extratos, antes)


def test_cache_evita_perguntar_de_novo(extratos, cache):
    classificar_com_gemini(extratos, GeminiFalso({"loja exemplo": "Compras"}), cache)
    assert carregar_cache(cache) == {"loja exemplo": "Compras", "rendimentos": OUTROS}

    segundo = GeminiFalso()
    resultado = classificar_com_gemini(extratos, segundo, cache)
    assert segundo.chamadas == []
    assert (resultado[resultado["descricao"].str.startswith("Loja Exemplo")]["categoria"] == "Compras").all()


def test_manda_em_lotes(cache):
    df = _df([f"Estabelecimento Desconhecido {letra}" for letra in "ABCDEFG"])
    gemini = GeminiFalso()
    classificar_com_gemini(df, gemini, cache, tamanho_lote=3)
    assert [len(c["descricoes"]) for c in gemini.chamadas] == [3, 3, 1]


def test_categoria_invalida_fica_em_outros_e_nao_vai_pro_cache(cache):
    df = _df(["Estabelecimento Estranho"])
    resultado = classificar_com_gemini(df, GeminiFalso({"estabelecimento estranho": "Comida"}), cache)
    assert resultado["categoria"].tolist() == [OUTROS]
    assert carregar_cache(cache) == {}


def test_erro_da_api_nao_quebra(extratos, cache):
    resultado = classificar_com_gemini(extratos, GeminiFalso(erro=RuntimeError("cota estourada")), cache)
    assert resultado["categoria"].equals(extratos["categoria"])
    assert carregar_cache(cache) == {}


def test_sem_cliente_nao_faz_nada(extratos, cache):
    resultado = classificar_com_gemini(extratos, None, cache)
    assert resultado["categoria"].equals(extratos["categoria"])
    assert not cache.exists()


def test_sem_outros_nao_chama(cache):
    gemini = GeminiFalso()
    classificar_com_gemini(_df(["Netflix.com", "Uber *Trip"]), gemini, cache)
    assert gemini.chamadas == []


def test_pede_json_com_as_categorias_do_projeto(cache, monkeypatch):
    monkeypatch.delenv("GEMINI_MODELO", raising=False)
    gemini = GeminiFalso()
    classificar_com_gemini(_df(["Estabelecimento Estranho"]), gemini, cache)
    chamada = gemini.chamadas[0]
    assert chamada["modelo"] == MODELO_PADRAO
    assert chamada["config"].response_mime_type == "application/json"
    assert chamada["config"].response_json_schema["items"]["properties"]["categoria"]["enum"] == CATEGORIAS


def test_modelo_vem_da_variavel_de_ambiente(cache, monkeypatch):
    monkeypatch.setenv("GEMINI_MODELO", "gemini-teste")
    gemini = GeminiFalso()
    classificar_com_gemini(_df(["Estabelecimento Estranho"]), gemini, cache)
    assert gemini.chamadas[0]["modelo"] == "gemini-teste"


def test_criar_cliente_depende_da_chave(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert criar_cliente() is None
    monkeypatch.setenv("GEMINI_API_KEY", "   ")
    assert criar_cliente() is None
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    assert criar_cliente() is not None


def test_upload_usa_o_gemini(tmp_path, cache):
    app = criar_app(Config(
        caminho_banco=tmp_path / "gastos.db",
        caminho_rotulados=tmp_path / "rotulados.csv",
        caminho_modelo=tmp_path / "sem_modelo.joblib",
        cliente_gemini=GeminiFalso({"loja exemplo": "Compras"}),
        caminho_cache_gemini=cache,
    ))
    cliente = TestClient(app)
    caminho = EXEMPLOS / "nubank_cartao_2026-11.csv"
    cliente.post("/extratos", files={"arquivo": (caminho.name, caminho.read_bytes(), "text/csv")})
    transacoes = cliente.get("/transacoes", params={"mes": "2026-11"}).json()
    loja = next(t for t in transacoes if t["descricao"].startswith("Loja Exemplo"))
    assert loja["categoria"] == "Compras"
