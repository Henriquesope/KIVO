import pytest

from avaliacao.casos import CASOS
from avaliacao.metricas import cita
from avaliacao.rodar import Resultado, corrigir, preparar, relatorio
from src.agente.conferencia import sem_origem, valores_em_reais


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    return preparar(tmp_path_factory.mktemp("avaliacao"))


def test_le_valores_brasileiros():
    achados = [v for v, _ in valores_em_reais("R$ 1.234,56, **R$ 20**, R$2349,00 e 15 compras. R$ 5.366.")]
    assert achados == [1234.56, 20, 2349, 5366]


def test_arredondar_vale_mas_errar_nao():
    assert cita("cerca de R$ 5.366", 5365.76)
    assert not cita("R$ 5.366,00", 5365.76)


def test_acha_valor_inventado():
    dados = [{"total": 100.0, "itens": [{"valor": 30.0}], "explicacao": "Subiu de R$ 21,90"}]
    assert sem_origem("R$ 100,00, R$ 30,00, R$ 21,90 e R$ 77,00", dados) == [77.0]


@pytest.mark.parametrize("caso", CASOS, ids=lambda c: c.nome)
def test_gabarito_e_calculavel_e_reprova_resposta_vazia(caso, config):
    assert all(v > 0 for v in caso.valores(config))
    assert not corrigir(caso, config, []).resposta_certa


def test_caso_com_erro_fica_fora_das_contas(config):
    ok = corrigir(CASOS[0], config, [{"tipo": "texto", "texto": "R$ 1,00"}, {"tipo": "fim", "milissegundos": 1}])
    falhou = corrigir(CASOS[1], config, [{"tipo": "erro", "mensagem": "limite"}])
    texto = relatorio([ok, falhou], "teste")
    assert "0 de 1" in texto and "1 casos não rodaram" in texto


def test_valor_inventado_sem_consultar_nada_aparece_no_relatorio():
    inventou = Resultado("a", True, True, [55.90], [], "custa R$ 55,90")
    sem_valor = Resultado("b", True, True, [], [], "não faço isso")
    assert "| Só valores vindos das ferramentas | 0 de 1 |" in relatorio([inventou, sem_valor], "teste")
