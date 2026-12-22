import argparse
from io import StringIO
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from src.caminhos import BACKEND, DADOS
from src.dados.leitor import ler_varios
from src.dominio.regras import CATEGORIAS, OUTROS, aplicar_regras, classificar, normalizar, resumo_outros

ROTULADOS_PADRAO = DADOS / "rotulados.csv"
MODELO_PADRAO = BACKEND / "modelos" / "classificador.joblib"
EXTRATOS_PADRAO = DADOS / "raw"
COLUNAS_ROTULADOS = ["descricao", "categoria_regra", "categoria"]
CONFIANCA_MINIMA = 0.5
ROTULADOS_RECOMENDADOS = 150

# ";" e UTF-8 com BOM: o Excel em português abre direto em colunas.
SEPARADOR = ";"


def _ler_texto(caminho: Path) -> str:
    try:
        return caminho.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:  # o Excel salva em ANSI
        return caminho.read_text(encoding="latin-1")


def carregar_rotulados(caminho=ROTULADOS_PADRAO) -> pd.DataFrame:
    tabela = pd.read_csv(StringIO(_ler_texto(Path(caminho))), sep=SEPARADOR, dtype=str).fillna("")
    tabela = tabela.apply(lambda coluna: coluna.str.strip())
    invalidas = sorted(set(tabela["categoria"]) - set(CATEGORIAS) - {""})
    if invalidas:
        raise ValueError(
            f"Categorias desconhecidas em {caminho}: {invalidas}. Use uma destas: {', '.join(CATEGORIAS)}")
    return tabela


def gerar_para_rotular(df: pd.DataFrame, caminho=ROTULADOS_PADRAO) -> tuple[pd.DataFrame, int]:
    """Cria ou completa o arquivo para corrigir à mão. Linhas já existentes não mudam."""
    caminho = Path(caminho)
    saidas = df.loc[df["tipo"] == "saida", ["descricao"]].copy()
    saidas["chave"] = saidas["descricao"].map(normalizar)
    novas = saidas.drop_duplicates("chave")

    antigas = carregar_rotulados(caminho) if caminho.exists() else pd.DataFrame(columns=COLUNAS_ROTULADOS)
    novas = novas[~novas["chave"].isin(set(antigas["descricao"].map(normalizar)))].copy()
    novas["categoria_regra"] = novas["descricao"].map(classificar)
    novas["categoria"] = novas["categoria_regra"]

    tabela = pd.concat([antigas[COLUNAS_ROTULADOS], novas[COLUNAS_ROTULADOS]], ignore_index=True)
    _salvar_rotulados(tabela, caminho)
    return tabela, len(novas)


def registrar_correcao(descricao: str, categoria: str, caminho=ROTULADOS_PADRAO) -> None:
    """Grava a categoria certa de uma descrição; se ela já estiver no arquivo, atualiza."""
    caminho = Path(caminho)
    tabela = carregar_rotulados(caminho) if caminho.exists() else pd.DataFrame(columns=COLUNAS_ROTULADOS)
    mesma = tabela["descricao"].map(normalizar) == normalizar(descricao)
    if mesma.any():
        tabela.loc[mesma, "categoria"] = categoria
    else:
        nova = {"descricao": descricao, "categoria_regra": classificar(descricao), "categoria": categoria}
        tabela = pd.concat([tabela, pd.DataFrame([nova])], ignore_index=True)
    _salvar_rotulados(tabela[COLUNAS_ROTULADOS], caminho)


def _salvar_rotulados(tabela: pd.DataFrame, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(caminho, sep=SEPARADOR, index=False, encoding="utf-8-sig")


def criar_pipeline() -> Pipeline:
    return Pipeline([
        # Pedaços de 2 a 4 letras lidam melhor com "IFOOD*REST" e "Ifood *Restaurante" que palavras inteiras.
        ("tfidf", TfidfVectorizer(preprocessor=normalizar, analyzer="char_wb", ngram_range=(2, 4))),
        ("classificador", LogisticRegression(C=10, max_iter=1000)),
    ])


def _para_treino(rotulados: pd.DataFrame) -> pd.DataFrame:
    return rotulados[rotulados["categoria"] != ""]


def treinar(rotulados: pd.DataFrame) -> Pipeline:
    dados = _para_treino(rotulados)
    return criar_pipeline().fit(dados["descricao"], dados["categoria"])


def _combinar(descricoes: pd.Series, categorias: pd.Series, modelo, confianca_minima: float) -> pd.Series:
    """Regras primeiro; o modelo só decide o que ficou em Outros, e só com confiança suficiente."""
    categorias = categorias.copy()
    outros = categorias == OUTROS
    if outros.any():
        probabilidades = modelo.predict_proba(descricoes[outros])
        previstas = modelo.classes_[probabilidades.argmax(axis=1)]
        confiancas = probabilidades.max(axis=1)
        categorias.loc[outros] = [
            prevista if confianca >= confianca_minima else OUTROS
            for prevista, confianca in zip(previstas, confiancas)
        ]
    return categorias


def classificar_com_modelo(df: pd.DataFrame, modelo, confianca_minima: float = CONFIANCA_MINIMA) -> pd.DataFrame:
    """Recebe o DataFrame já passado por aplicar_regras."""
    df = df.copy()
    df["categoria"] = _combinar(df["descricao"], df["categoria"], modelo, confianca_minima)
    return df


def avaliar(rotulados: pd.DataFrame, proporcao_teste: float = 0.25, semente: int = 42) -> dict:
    dados = _para_treino(rotulados)
    x, y = dados["descricao"], dados["categoria"]
    try:
        x_treino, x_teste, y_treino, y_teste = train_test_split(
            x, y, test_size=proporcao_teste, random_state=semente, stratify=y)
    except ValueError:  # categoria com 1 exemplo só, ou teste menor que o nº de categorias
        x_treino, x_teste, y_treino, y_teste = train_test_split(
            x, y, test_size=proporcao_teste, random_state=semente)

    modelo = criar_pipeline().fit(x_treino, y_treino)
    previsto = pd.Series(modelo.predict(x_teste), index=x_teste.index)
    pelas_regras = x_teste.map(classificar)
    combinado = _combinar(x_teste, pelas_regras, modelo, CONFIANCA_MINIMA)
    return {
        "n_treino": len(x_treino),
        "n_teste": len(x_teste),
        "acuracia_regras": accuracy_score(y_teste, pelas_regras),
        "acuracia_modelo": accuracy_score(y_teste, previsto),
        "acuracia_combinada": accuracy_score(y_teste, combinado),
        "matriz": pd.crosstab(y_teste.rename("real"), previsto.rename("previsto")),
    }


def salvar_modelo(modelo: Pipeline, caminho=MODELO_PADRAO) -> Path:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, caminho)
    return caminho


def carregar_modelo(caminho=MODELO_PADRAO) -> Pipeline:
    return joblib.load(caminho)


def _pct(valor: float) -> str:
    return f"{100 * valor:.1f}%".replace(".", ",")


def _comando_rotular(args) -> None:
    df = ler_varios(args.pasta)
    if df.empty:
        raise SystemExit(f"Nenhum extrato .csv encontrado em {args.pasta}")
    tabela, novas = gerar_para_rotular(df, args.arquivo)
    print(f"{novas} descrições novas; {len(tabela)} no total em {args.arquivo}")
    print("Corrija a coluna 'categoria' (as que vieram como Outros primeiro) e rode: python -m src.ia.modelo treinar")


def _comando_treinar(args) -> None:
    if args.conta:
        from src.config import config_do_ambiente  # aqui dentro: a configuração importa este módulo
        from src.servicos.contas import config_por_email
        config = config_por_email(config_do_ambiente(), args.conta)
        args.arquivo, args.modelo = config.caminho_rotulados, config.caminho_modelo
    rotulados = carregar_rotulados(args.arquivo)
    n = len(_para_treino(rotulados))
    if n < ROTULADOS_RECOMENDADOS:
        print(f"Aviso: só {n} gastos rotulados; o recomendado é {ROTULADOS_RECOMENDADOS} ou mais.")

    resultado = avaliar(rotulados)
    print(f"\nTreino com {resultado['n_treino']} gastos, teste com {resultado['n_teste']}")
    print(f"Acurácia no teste: regras {_pct(resultado['acuracia_regras'])} · "
          f"modelo {_pct(resultado['acuracia_modelo'])} · "
          f"regras + modelo {_pct(resultado['acuracia_combinada'])}")
    print("\nMatriz de confusão (linhas = categoria certa, colunas = o que o modelo disse)\n")
    print(resultado["matriz"].to_string())

    # O modelo salvo aprende com todos os rotulados, não só com a parte de treino.
    caminho = salvar_modelo(treinar(rotulados), args.modelo)
    print(f"\nModelo salvo em {caminho}")

    pasta = Path(args.extratos)
    if pasta.is_dir() and any(pasta.glob("*.csv")):
        df = aplicar_regras(ler_varios(pasta))
        antes = resumo_outros(df)
        depois = resumo_outros(classificar_com_modelo(df, carregar_modelo(caminho)))
        print(f"\nOutros nos extratos de {pasta}: antes {antes['quantidade']} de {antes['total_saidas']} "
              f"saídas ({_pct(antes['percentual'] / 100)}), depois {depois['quantidade']} "
              f"({_pct(depois['percentual'] / 100)})")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Classificador de gastos (etapa 4A).")
    comandos = parser.add_subparsers(dest="comando", required=True)

    rotular = comandos.add_parser("rotular", help="gera o arquivo para corrigir as categorias à mão")
    rotular.add_argument("pasta", help="pasta com os extratos .csv")
    rotular.add_argument("--arquivo", default=ROTULADOS_PADRAO)
    rotular.set_defaults(executar=_comando_rotular)

    treino = comandos.add_parser("treinar", help="treina, mede a acurácia e salva o modelo")
    treino.add_argument("--conta", help="e-mail da conta: usa as correções dela e salva o modelo para ela")
    treino.add_argument("--arquivo", default=ROTULADOS_PADRAO)
    treino.add_argument("--modelo", default=MODELO_PADRAO)
    treino.add_argument("--extratos", default=EXTRATOS_PADRAO, help="pasta para medir o Outros antes/depois")
    treino.set_defaults(executar=_comando_treinar)

    args = parser.parse_args(argv)
    args.executar(args)


if __name__ == "__main__":
    main()
