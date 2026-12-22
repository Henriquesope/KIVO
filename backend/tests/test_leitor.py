from pathlib import Path

import pandas as pd
import pytest

from src.dados.leitor import COLUNAS, ler_bytes, ler_extrato, ler_varios

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"

# arquivo -> (banco, linhas, saídas, entradas)
ESPERADO = {
    "nubank_cartao_2026-09.csv": ("nubank_cartao", 6, 5, 1),
    "nubank_cartao_2026-10.csv": ("nubank_cartao", 8, 7, 1),
    "nubank_cartao_2026-11.csv": ("nubank_cartao", 10, 8, 2),
    "nubank_conta_2026-09.csv": ("nubank_conta", 4, 3, 1),
    "nubank_conta_2026-10.csv": ("nubank_conta", 5, 4, 1),
    "nubank_conta_2026-11.csv": ("nubank_conta", 6, 4, 2),
    "mercadopago_2026-11.csv": ("mercadopago", 5, 3, 2),
    # Em subpasta para não mudar os totais dos outros testes; ler_varios não entra nela.
    "inter/inter_conta_2026-11.csv": ("inter_conta", 6, 5, 1),
}


def _linha(df: pd.DataFrame, descricao: str) -> pd.Series:
    achadas = df[df["descricao"] == descricao]
    assert len(achadas) == 1, f"esperava 1 linha com {descricao!r}, achei {len(achadas)}"
    return achadas.iloc[0]


@pytest.mark.parametrize("arquivo", ESPERADO)
def test_quantidade_de_linhas_e_banco(arquivo):
    banco, linhas, _, _ = ESPERADO[arquivo]
    df = ler_extrato(EXEMPLOS / arquivo)
    assert len(df) == linhas
    assert (df["banco"] == banco).all()


@pytest.mark.parametrize("arquivo", ESPERADO)
def test_colunas_e_tipos(arquivo):
    df = ler_extrato(EXEMPLOS / arquivo)
    assert list(df.columns) == COLUNAS
    assert pd.api.types.is_datetime64_any_dtype(df["data"])
    assert pd.api.types.is_float_dtype(df["valor"])
    for coluna in ["descricao", "tipo", "banco", "categoria"]:
        assert df[coluna].map(lambda v: isinstance(v, str)).all(), coluna
    assert df.notna().all().all()


@pytest.mark.parametrize("arquivo", ESPERADO)
def test_nenhum_valor_negativo(arquivo):
    df = ler_extrato(EXEMPLOS / arquivo)
    assert (df["valor"] >= 0).all()


@pytest.mark.parametrize("arquivo", ESPERADO)
def test_contagem_de_saidas_e_entradas(arquivo):
    _, _, saidas, entradas = ESPERADO[arquivo]
    df = ler_extrato(EXEMPLOS / arquivo)
    assert set(df["tipo"]) <= {"saida", "entrada"}
    assert (df["tipo"] == "saida").sum() == saidas
    assert (df["tipo"] == "entrada").sum() == entradas


def test_nubank_cartao_compra_e_saida_pagamento_e_estorno_sao_entrada():
    df = ler_extrato(EXEMPLOS / "nubank_cartao_2026-11.csv")
    compra = _linha(df, "Livraria Imaginaria")
    assert (compra["tipo"], compra["valor"]) == ("saida", 89.90)
    estorno = _linha(df, 'Estorno de "Livraria Imaginaria"')
    assert (estorno["tipo"], estorno["valor"]) == ("entrada", 89.90)
    pagamento = _linha(df, "Pagamento recebido")
    assert (pagamento["tipo"], pagamento["valor"]) == ("entrada", 725.00)
    assert _linha(df, "Loja Exemplo - Parcela 3/10")["data"] == pd.Timestamp("2026-11-08")


def test_nubank_conta_sinal_e_descricao_com_rotulo_curto():
    df = ler_extrato(EXEMPLOS / "nubank_conta_2026-10.csv")
    assert _linha(df, "Débito - PADARIA DO BAIRRO")["tipo"] == "saida"
    assert _linha(df, "Boleto - COMPANHIA DE ENERGIA EXEMPLO")["tipo"] == "saida"
    assert _linha(df, "Pagamento de fatura")["valor"] == 850.30
    pix_enviado = _linha(df, "Pix enviado - FULANO DE TAL")
    assert (pix_enviado["tipo"], pix_enviado["valor"]) == ("saida", 1200.00)
    pix_recebido = _linha(df, "Pix recebido - EMPRESA FICTICIA LTDA")
    assert (pix_recebido["tipo"], pix_recebido["data"]) == ("entrada", pd.Timestamp("2026-10-01"))
    assert not df["descricao"].str.contains("•|Agência|Compra no débito").any()


def test_mercadopago_valor_brasileiro_e_sinal():
    df = ler_extrato(EXEMPLOS / "mercadopago_2026-11.csv")
    recebido = _linha(df, "Transferência Pix recebida BELTRANO SOUZA")
    assert (recebido["tipo"], recebido["valor"]) == ("entrada", 2000.00)
    enviado = _linha(df, "Transferência Pix enviada FULANO DE TAL")
    assert (enviado["tipo"], enviado["valor"], enviado["data"]) == (
        "saida", 1200.00, pd.Timestamp("2026-11-18"))
    assert _linha(df, "Pagamento com QR Pix MERCADINHO EXEMPLO")["valor"] == 87.40


def test_detecta_pelo_cabecalho_e_nao_pelo_nome(tmp_path):
    renomeado = tmp_path / "extrato_qualquer.csv"
    renomeado.write_bytes((EXEMPLOS / "mercadopago_2026-11.csv").read_bytes())
    assert (ler_extrato(renomeado)["banco"] == "mercadopago").all()


@pytest.mark.parametrize("arquivo", ESPERADO)
def test_ler_bytes_igual_a_ler_extrato(arquivo):
    caminho = EXEMPLOS / arquivo
    pd.testing.assert_frame_equal(ler_bytes(caminho.read_bytes()), ler_extrato(caminho))


def test_le_arquivo_em_latin1():
    conteudo = "Data,Valor,Identificador,Descrição\n01/11/2026,-10.00,x,Compra no débito - AÇOUGUE\n"
    df = ler_bytes(conteudo.encode("latin-1"))
    assert df["descricao"].tolist() == ["Débito - AÇOUGUE"]


def test_mercadopago_sem_cabecalho_real_da_erro():
    with pytest.raises(ValueError, match="RELEASE_DATE"):
        ler_bytes(b"INITIAL_BALANCE;CREDITS;DEBITS;FINAL_BALANCE\n1,00;0,00;0,00;1,00\n")


def test_inter_conta_descricao_valor_e_sinal():
    df = ler_extrato(EXEMPLOS / "inter" / "inter_conta_2026-11.csv")
    assert df["descricao"].tolist() == [
        "Débito - Padaria Ficticia Santo Andre Bra",
        "Pix enviado - Fulano de Tal",
        "Compra - crédito debitado - Loja Exemplo Online",
        "Deb Pag Seguro Pix - Seguro Pix Exemplo",
        "Pix recebido - Empresa Ficticia Ltda",
        "Débito - Supermercado Exemplo Sao Paulo Bra",
    ]
    recebido = _linha(df, "Pix recebido - Empresa Ficticia Ltda")
    assert (recebido["tipo"], recebido["valor"]) == ("entrada", 1500.00)
    enviado = _linha(df, "Pix enviado - Fulano de Tal")
    assert (enviado["tipo"], enviado["valor"], enviado["data"]) == (
        "saida", 150.00, pd.Timestamp("2026-11-25"))


def test_inter_detectado_pelo_cabecalho_mesmo_em_latin1(tmp_path):
    conteudo = (EXEMPLOS / "inter" / "inter_conta_2026-11.csv").read_text(encoding="utf-8")
    renomeado = tmp_path / "extrato.csv"
    renomeado.write_bytes(conteudo.encode("latin-1"))
    df = ler_extrato(renomeado)
    assert (df["banco"] == "inter_conta").all()
    assert df["descricao"].iloc[0] == "Débito - Padaria Ficticia Santo Andre Bra"


def test_inter_sem_descricao_fica_so_com_o_tipo():
    conteudo = (
        "Data Lançamento;Histórico;Descrição;Valor;Saldo\n"
        "01/11/2026;Tarifa;;-5,00;10,00\n"
    )
    assert ler_bytes(conteudo.encode("utf-8"))["descricao"].tolist() == ["Tarifa"]


def test_formato_desconhecido_da_erro(tmp_path):
    arquivo = tmp_path / "outro.csv"
    arquivo.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="não reconhecido"):
        ler_extrato(arquivo)


def test_ler_varios_junta_todos_os_arquivos():
    df = ler_varios(EXEMPLOS)
    da_pasta = [v for nome, v in ESPERADO.items() if "/" not in nome]
    assert len(df) == sum(linhas for _, linhas, _, _ in da_pasta)
    assert set(df["banco"]) == {"nubank_cartao", "nubank_conta", "mercadopago"}
    assert list(df.columns) == COLUNAS
    assert df["data"].is_monotonic_increasing
    assert (df["valor"] >= 0).all()


def test_ler_varios_pasta_vazia(tmp_path):
    df = ler_varios(tmp_path)
    assert df.empty
    assert list(df.columns) == COLUNAS
