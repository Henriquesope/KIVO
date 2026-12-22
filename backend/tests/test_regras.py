from pathlib import Path

import pandas as pd
import pytest

from src.dados.leitor import COLUNAS, ler_extrato, ler_varios
from src.dominio.regras import (
    OUTROS,
    REGRAS,
    aplicar_regras,
    classificar,
    extrair_parcela,
    normalizar,
    resumo_outros,
)

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"


@pytest.mark.parametrize("entrada, esperado", [
    ("Ifood *Restaurante Sabor", "ifood restaurante sabor"),
    ("Loja Exemplo - Parcela 3/10", "loja exemplo"),
    ("Débito - AÇOUGUE São João", "debito acougue sao joao"),
    ("Netflix.com", "netflix com"),
    ("  Pagamento   de fatura ", "pagamento de fatura"),
])
def test_normalizar(entrada, esperado):
    assert normalizar(entrada) == esperado


@pytest.mark.parametrize("entrada, esperado", [
    ("Loja Exemplo - Parcela 3/10", (3, 10)),
    ("Loja - parcela 12 / 12", (12, 12)),
    ("Netflix.com", (None, None)),
])
def test_extrair_parcela(entrada, esperado):
    assert extrair_parcela(entrada) == esperado


@pytest.mark.parametrize("descricao, categoria", [
    ("Pagamento recebido", "Transferências"),
    ("Pagamento de fatura", "Transferências"),
    ("Pix enviado - FULANO DE TAL", "Transferências"),
    ("Transferência Pix recebida BELTRANO SOUZA", "Transferências"),
    ("Ifood *Restaurante Sabor", "Alimentação"),
    ("Uber Eats", "Alimentação"),
    ("Uber *Trip", "Transporte"),
    ("Pagamento com QR Pix MERCADINHO EXEMPLO", "Mercado"),
    ("Mercado Livre", "Compras"),
    ("Netflix.com", "Assinaturas"),
    ("Amazon Prime", "Assinaturas"),
    ("Amazon", "Compras"),
    ("Boleto - COMPANHIA DE ENERGIA EXEMPLO", "Contas e Serviços"),
    ("Farmacia Modelo", "Saúde"),
    ("Cinema Exemplo", "Lazer"),
    ("Loja Exemplo - Parcela 3/10", OUTROS),
    ("Compra 1990", OUTROS),
])
def test_classificar(descricao, categoria):
    assert classificar(descricao) == categoria


def test_estorno_cai_na_categoria_da_compra():
    assert classificar('Estorno de "Livraria Imaginaria"') == classificar("Livraria Imaginaria")


def test_todas_as_categorias_sao_as_do_projeto():
    esperadas = {
        "Alimentação", "Mercado", "Transporte", "Moradia", "Contas e Serviços", "Assinaturas",
        "Saúde", "Educação", "Lazer", "Compras", "Transferências",
    }
    assert set(REGRAS) == esperadas


def test_aplicar_regras_preenche_toda_linha_e_parcelas():
    original = ler_extrato(EXEMPLOS / "nubank_cartao_2026-11.csv")
    df = aplicar_regras(original)
    assert (original["categoria"] == "").all(), "não deve alterar o DataFrame de entrada"
    assert list(df.columns) == COLUNAS + ["parcela_atual", "parcela_total"]
    assert (df["categoria"] != "").all()
    parcelado = df[df["descricao"] == "Loja Exemplo - Parcela 3/10"].iloc[0]
    assert (parcelado["parcela_atual"], parcelado["parcela_total"]) == (3, 10)
    assert df["parcela_atual"].isna().sum() == len(df) - 1


def test_aplicar_regras_nos_exemplos():
    df = aplicar_regras(ler_varios(EXEMPLOS))
    assert df["categoria"].notna().all()
    assert (df["categoria"] != "").all()
    transferencias = df[df["descricao"].isin(["Pagamento recebido", "Pagamento de fatura"])]
    assert len(transferencias) == 6
    assert (transferencias["categoria"] == "Transferências").all()


def test_resumo_outros_nos_exemplos():
    df = aplicar_regras(ler_varios(EXEMPLOS))
    resumo = resumo_outros(df)
    # Só as três parcelas da "Loja Exemplo" ficam sem categoria entre as 34 saídas.
    assert resumo["quantidade"] == 3
    assert resumo["total_saidas"] == 34
    assert resumo["percentual"] == pytest.approx(100 * 3 / 34)


def test_resumo_outros_ignora_entradas():
    df = pd.DataFrame({
        "descricao": ["Rendimentos", "Netflix.com"],
        "tipo": ["entrada", "saida"],
        "categoria": [OUTROS, "Assinaturas"],
    })
    assert resumo_outros(df) == {"quantidade": 0, "total_saidas": 1, "percentual": 0.0}


def test_resumo_outros_sem_saidas():
    df = pd.DataFrame({"descricao": [], "tipo": [], "categoria": []})
    assert resumo_outros(df)["percentual"] == 0.0
