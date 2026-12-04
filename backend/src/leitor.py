from io import StringIO
from pathlib import Path

import pandas as pd

COLUNAS = ["data", "descricao", "valor", "tipo", "banco", "categoria"]

CABECALHO_NUBANK_CARTAO = "date,title,amount"
CABECALHO_NUBANK_CONTA = "data,valor,identificador,descrição"
CABECALHO_MERCADOPAGO = "RELEASE_DATE;"
CABECALHO_INTER_CONTA = "data lançamento;histórico;descrição;valor;saldo"
# O Inter abre o arquivo com título, conta, período e saldo antes do cabeçalho real.
LINHAS_ANTES_DO_CABECALHO_INTER = 10

ROTULOS_INTER = {
    "compra no débito": "Débito",
    "pix enviado": "Pix enviado",
    "pix recebido": "Pix recebido",
}

PREFIXOS_CONTA = {
    "Transferência enviada pelo Pix": "Pix enviado",
    "Transferência recebida pelo Pix": "Pix recebido",
    "Compra no débito": "Débito",
    "Pagamento de boleto efetuado": "Boleto",
}
# No Pix, depois do nome vêm CPF/CNPJ e dados bancários, que são descartados.
ROTULOS_COM_DOCUMENTO = {"Pix enviado", "Pix recebido"}


def _decodificar(conteudo: bytes) -> str:
    try:
        return conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return conteudo.decode("latin-1")


def _detectar_banco(linhas: list[str]) -> str:
    primeira = next((l.strip() for l in linhas if l.strip()), "")
    if primeira.lower() == CABECALHO_NUBANK_CARTAO:
        return "nubank_cartao"
    if primeira.lower() == CABECALHO_NUBANK_CONTA:
        return "nubank_conta"
    if primeira.startswith("INITIAL_BALANCE") or primeira.startswith(CABECALHO_MERCADOPAGO):
        return "mercadopago"
    if _linha_do_cabecalho_inter(linhas) is not None:
        return "inter_conta"
    raise ValueError(f"Formato de extrato não reconhecido. Cabeçalho: {primeira!r}")


def _montar(data, descricao, valor_com_sinal, saida_quando_negativo: bool, banco: str) -> pd.DataFrame:
    negativo = valor_com_sinal < 0
    eh_saida = negativo if saida_quando_negativo else ~negativo
    return pd.DataFrame({
        "data": data,
        "descricao": descricao.astype(str).str.strip(),
        "valor": valor_com_sinal.abs().astype(float),
        "tipo": eh_saida.map({True: "saida", False: "entrada"}),
        "banco": banco,
        "categoria": "",
    })[COLUNAS]


def _limpar_descricao_conta(descricao: str) -> str:
    partes = [p.strip() for p in descricao.split(" - ")]
    rotulo = PREFIXOS_CONTA.get(partes[0])
    if rotulo is None or len(partes) == 1:
        return descricao.strip()
    nome = partes[1] if rotulo in ROTULOS_COM_DOCUMENTO else " - ".join(partes[1:])
    return f"{rotulo} - {nome}"


def _ler_nubank_cartao(texto: str) -> pd.DataFrame:
    df = pd.read_csv(StringIO(texto))
    return _montar(
        data=pd.to_datetime(df["date"], format="%Y-%m-%d"),
        descricao=df["title"],
        valor_com_sinal=df["amount"].astype(float),
        saida_quando_negativo=False,
        banco="nubank_cartao",
    )


def _ler_nubank_conta(texto: str) -> pd.DataFrame:
    df = pd.read_csv(StringIO(texto))
    df.columns = [c.strip().lower() for c in df.columns]
    return _montar(
        data=pd.to_datetime(df["data"], format="%d/%m/%Y"),
        descricao=df["descrição"].map(_limpar_descricao_conta),
        valor_com_sinal=df["valor"].astype(float),
        saida_quando_negativo=True,
        banco="nubank_conta",
    )


def _valor_brasileiro(serie: pd.Series) -> pd.Series:
    texto = serie.astype(str).str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return texto.astype(float)


def _ler_mercadopago(texto: str) -> pd.DataFrame:
    linhas = texto.splitlines()
    inicio = next((i for i, l in enumerate(linhas) if l.startswith(CABECALHO_MERCADOPAGO)), None)
    if inicio is None:
        raise ValueError("Extrato do Mercado Pago sem a linha de cabeçalho RELEASE_DATE")
    df = pd.read_csv(StringIO("\n".join(linhas[inicio:])), sep=";", dtype=str)
    df = df.dropna(subset=["RELEASE_DATE"])
    return _montar(
        data=pd.to_datetime(df["RELEASE_DATE"].str.strip(), format="%d-%m-%Y"),
        descricao=df["TRANSACTION_TYPE"],
        valor_com_sinal=_valor_brasileiro(df["TRANSACTION_NET_AMOUNT"]),
        saida_quando_negativo=True,
        banco="mercadopago",
    )


def _linha_do_cabecalho_inter(linhas: list[str]) -> int | None:
    for i, linha in enumerate(linhas[:LINHAS_ANTES_DO_CABECALHO_INTER]):
        if linha.strip().lower() == CABECALHO_INTER_CONTA:
            return i
    return None


def _sem_espacos_extras(texto) -> str:
    return " ".join(str(texto).split()) if pd.notna(texto) else ""


def _descricao_inter(historico, descricao) -> str:
    tipo = _sem_espacos_extras(historico)
    nome = _sem_espacos_extras(descricao)
    rotulo = ROTULOS_INTER.get(tipo.lower(), tipo)
    return f"{rotulo} - {nome}" if nome else rotulo


def _ler_inter_conta(texto: str) -> pd.DataFrame:
    linhas = texto.splitlines()
    inicio = _linha_do_cabecalho_inter(linhas)
    df = pd.read_csv(StringIO("\n".join(linhas[inicio:])), sep=";", dtype=str)
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.dropna(subset=["data lançamento"])
    descricao = pd.Series(
        [_descricao_inter(h, d) for h, d in zip(df["histórico"], df["descrição"])], index=df.index)
    return _montar(
        data=pd.to_datetime(df["data lançamento"].str.strip(), format="%d/%m/%Y"),
        descricao=descricao,
        valor_com_sinal=_valor_brasileiro(df["valor"]),
        saida_quando_negativo=True,
        banco="inter_conta",
    )


def ler_extrato(caminho: str | Path) -> pd.DataFrame:
    return ler_bytes(Path(caminho).read_bytes())


def ler_bytes(conteudo: bytes) -> pd.DataFrame:
    texto = _decodificar(conteudo)
    banco = _detectar_banco(texto.splitlines())
    if banco == "nubank_cartao":
        df = _ler_nubank_cartao(texto)
    elif banco == "nubank_conta":
        df = _ler_nubank_conta(texto)
    elif banco == "inter_conta":
        df = _ler_inter_conta(texto)
    else:
        df = _ler_mercadopago(texto)
    return df.reset_index(drop=True)


def ler_varios(pasta: str | Path) -> pd.DataFrame:
    arquivos = sorted(Path(pasta).glob("*.csv"))
    if not arquivos:
        return pd.DataFrame(columns=COLUNAS)
    df = pd.concat([ler_extrato(a) for a in arquivos], ignore_index=True)
    return df.sort_values("data", kind="stable").reset_index(drop=True)
