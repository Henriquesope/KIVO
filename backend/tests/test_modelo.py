from pathlib import Path

import pandas as pd
import pytest

from src.dados.leitor import ler_varios
from src.dominio.regras import OUTROS, aplicar_regras, resumo_outros
from src.ia.modelo import (
    CATEGORIAS,
    avaliar,
    carregar_modelo,
    carregar_rotulados,
    classificar_com_modelo,
    gerar_para_rotular,
    main,
    registrar_correcao,
    salvar_modelo,
    treinar,
)

EXEMPLOS = Path(__file__).resolve().parent.parent / "data" / "exemplos"
ROTULADOS_EXEMPLO = EXEMPLOS / "rotulados" / "rotulados_exemplo.csv"


@pytest.fixture(scope="module")
def rotulados():
    return carregar_rotulados(ROTULADOS_EXEMPLO)


@pytest.fixture(scope="module")
def modelo(rotulados):
    return treinar(rotulados)


@pytest.fixture(scope="module")
def extratos():
    return aplicar_regras(ler_varios(EXEMPLOS))


def test_carregar_rotulados_exemplo(rotulados):
    assert list(rotulados.columns) == ["descricao", "categoria_regra", "categoria"]
    assert len(rotulados) == 62
    assert set(rotulados["categoria"]) <= set(CATEGORIAS)


def test_categoria_desconhecida_da_erro(tmp_path):
    arquivo = tmp_path / "rotulados.csv"
    arquivo.write_text("descricao;categoria_regra;categoria\nPadaria X;Alimentação;Comida\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Comida"):
        carregar_rotulados(arquivo)


def test_le_arquivo_salvo_pelo_excel_em_ansi(tmp_path):
    arquivo = tmp_path / "rotulados.csv"
    arquivo.write_text("descricao;categoria_regra;categoria\nPadaria X;Outros;Alimentação\n", encoding="cp1252")
    assert carregar_rotulados(arquivo)["categoria"].tolist() == ["Alimentação"]


def test_categoria_em_branco_fica_fora_do_treino(tmp_path, rotulados):
    com_branco = pd.concat(
        [rotulados, pd.DataFrame([{"descricao": "Sem rotulo", "categoria_regra": OUTROS, "categoria": ""}])],
        ignore_index=True)
    modelo = treinar(com_branco)
    assert "" not in modelo.classes_


def test_modelo_aprende_os_rotulos(modelo):
    assert modelo.predict(["Loja de Roupas Ficticia"])[0] == "Compras"
    assert modelo.predict(["Sorveteria Gelato Centro"])[0] == "Alimentação"


def test_classificar_com_modelo_so_mexe_em_outros(modelo, extratos):
    resultado = classificar_com_modelo(extratos, modelo)
    eram_outros = extratos["categoria"] == OUTROS
    assert (resultado.loc[~eram_outros, "categoria"] == extratos.loc[~eram_outros, "categoria"]).all()
    lojas = resultado[resultado["descricao"].str.startswith("Loja Exemplo")]
    assert (lojas["categoria"] == "Compras").all()
    assert (extratos["categoria"] == "").sum() == 0, "não deve alterar o DataFrame de entrada"


def test_outros_cai_nos_extratos_de_exemplo(modelo, extratos):
    antes = resumo_outros(extratos)
    depois = resumo_outros(classificar_com_modelo(extratos, modelo))
    assert (antes["quantidade"], depois["quantidade"]) == (3, 0)


def test_confianca_baixa_mantem_outros(modelo, extratos):
    resultado = classificar_com_modelo(extratos, modelo, confianca_minima=1.01)
    assert resultado["categoria"].equals(extratos["categoria"])


def test_avaliar(rotulados):
    resultado = avaliar(rotulados)
    assert (resultado["n_treino"], resultado["n_teste"]) == (46, 16)
    for chave in ("acuracia_regras", "acuracia_modelo", "acuracia_combinada"):
        assert 0 <= resultado[chave] <= 1
    assert resultado["acuracia_combinada"] >= resultado["acuracia_regras"]
    assert resultado["matriz"].to_numpy().sum() == 16


def test_salvar_e_carregar_modelo(tmp_path, modelo):
    caminho = salvar_modelo(modelo, tmp_path / "sub" / "modelo.joblib")
    descricoes = ["Loja de Roupas Ficticia", "Uber *Trip", "Netflix.com"]
    assert list(carregar_modelo(caminho).predict(descricoes)) == list(modelo.predict(descricoes))


def test_gerar_para_rotular(tmp_path, extratos):
    arquivo = tmp_path / "rotulados.csv"
    tabela, novas = gerar_para_rotular(extratos, arquivo)
    assert novas == len(tabela)
    assert "Rendimentos" not in set(tabela["descricao"]), "só saídas"
    assert "Pagamento recebido" not in set(tabela["descricao"])
    lojas = tabela[tabela["descricao"].str.startswith("Loja Exemplo")]
    assert len(lojas) == 1, "parcelas da mesma compra viram uma linha"
    assert (tabela["categoria"] == tabela["categoria_regra"]).all()
    assert arquivo.read_bytes().startswith(b"\xef\xbb\xbf"), "BOM para o Excel"


def test_gerar_para_rotular_mantem_correcoes(tmp_path, extratos):
    arquivo = tmp_path / "rotulados.csv"
    tabela, _ = gerar_para_rotular(extratos, arquivo)
    tabela.loc[tabela["descricao"].str.startswith("Loja Exemplo"), "categoria"] = "Compras"
    tabela.to_csv(arquivo, sep=";", index=False, encoding="utf-8-sig")

    de_novo, novas = gerar_para_rotular(extratos, arquivo)
    assert novas == 0
    assert len(de_novo) == len(tabela)
    loja = de_novo[de_novo["descricao"].str.startswith("Loja Exemplo")].iloc[0]
    assert loja["categoria"] == "Compras"


def test_registrar_correcao_cria_e_atualiza(tmp_path):
    arquivo = tmp_path / "rotulados.csv"
    registrar_correcao("Loja Exemplo - Parcela 3/10", "Compras", arquivo)
    registrar_correcao("Doacao Ficticia", "Outros", arquivo)
    # Mesma compra, outra parcela: atualiza a linha em vez de criar outra.
    registrar_correcao("Loja Exemplo - Parcela 4/10", "Lazer", arquivo)
    tabela = carregar_rotulados(arquivo)
    assert tabela.to_dict("records") == [
        {"descricao": "Loja Exemplo - Parcela 3/10", "categoria_regra": OUTROS, "categoria": "Lazer"},
        {"descricao": "Doacao Ficticia", "categoria_regra": OUTROS, "categoria": "Outros"},
    ]


def test_comando_rotular(tmp_path, capsys):
    arquivo = tmp_path / "rotulados.csv"
    main(["rotular", str(EXEMPLOS), "--arquivo", str(arquivo)])
    assert arquivo.exists()
    assert "descrições novas" in capsys.readouterr().out


def test_comando_treinar(tmp_path, capsys):
    caminho = tmp_path / "modelo.joblib"
    main(["treinar", "--arquivo", str(ROTULADOS_EXEMPLO), "--modelo", str(caminho),
          "--extratos", str(EXEMPLOS)])
    saida = capsys.readouterr().out
    assert "Acurácia no teste" in saida
    assert "Matriz de confusão" in saida
    assert "antes 3 de 34 saídas" in saida
    assert "depois 0" in saida
    assert caminho.exists()
