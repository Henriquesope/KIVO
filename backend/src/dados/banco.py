import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.dados.leitor import COLUNAS

COLUNAS_BANCO = [*COLUNAS, "parcela_atual", "parcela_total"]
CHAVE_LINHA = ["banco", "data", "descricao", "valor", "tipo"]

# "ocorrencia" separa lançamentos idênticos do mesmo arquivo (duas corridas iguais no mesmo dia)
# e faz o mesmo extrato enviado de novo cair no UNIQUE em vez de duplicar.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS transacoes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    data          TEXT    NOT NULL,
    descricao     TEXT    NOT NULL,
    valor         REAL    NOT NULL,
    tipo          TEXT    NOT NULL,
    banco         TEXT    NOT NULL,
    categoria     TEXT    NOT NULL,
    parcela_atual INTEGER,
    parcela_total INTEGER,
    ocorrencia    INTEGER NOT NULL,
    corrigida     INTEGER NOT NULL DEFAULT 0,
    UNIQUE (banco, data, descricao, valor, tipo, ocorrencia)
)
"""
ESQUEMA_AVISOS = """
CREATE TABLE IF NOT EXISTS avisos_enviados (
    mes        TEXT NOT NULL,
    status     TEXT NOT NULL,
    enviado_em TEXT NOT NULL,
    PRIMARY KEY (mes, status)
)
"""


def conectar(caminho) -> sqlite3.Connection:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute(ESQUEMA)
    conexao.execute(ESQUEMA_AVISOS)
    return conexao


def _inteiro_ou_nulo(valor):
    return None if pd.isna(valor) else int(valor)


def salvar_transacoes(caminho, df: pd.DataFrame) -> tuple[int, int]:
    """Devolve (novas, repetidas)."""
    linhas = df[COLUNAS_BANCO].copy()
    linhas["data"] = linhas["data"].dt.strftime("%Y-%m-%d")
    linhas["ocorrencia"] = linhas.groupby(CHAVE_LINHA).cumcount()
    registros = [
        (r.data, r.descricao, float(r.valor), r.tipo, r.banco, r.categoria,
         _inteiro_ou_nulo(r.parcela_atual), _inteiro_ou_nulo(r.parcela_total), int(r.ocorrencia))
        for r in linhas.itertuples(index=False)
    ]
    with closing(conectar(caminho)) as conexao, conexao:
        antes = conexao.total_changes
        conexao.executemany(
            """INSERT OR IGNORE INTO transacoes
               (data, descricao, valor, tipo, banco, categoria, parcela_atual, parcela_total, ocorrencia)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            registros,
        )
        novas = conexao.total_changes - antes
    return novas, len(registros) - novas


def carregar_transacoes(caminho, mes=None) -> pd.DataFrame:
    sql, parametros = "SELECT * FROM transacoes", ()
    if mes is not None:
        sql += " WHERE substr(data, 1, 7) = ?"
        parametros = (str(pd.Period(mes, freq="M")),)
    sql += " ORDER BY data, id"
    with closing(conectar(caminho)) as conexao:
        df = pd.read_sql_query(sql, conexao, params=parametros)
    df["data"] = pd.to_datetime(df["data"])
    for coluna in ("parcela_atual", "parcela_total"):
        df[coluna] = df[coluna].astype("Int64")
    df["corrigida"] = df["corrigida"].astype(bool)
    return df.drop(columns="ocorrencia")


def corrigir_categoria(caminho, id_transacao: int, categoria: str) -> dict | None:
    with closing(conectar(caminho)) as conexao, conexao:
        cursor = conexao.execute(
            "UPDATE transacoes SET categoria = ?, corrigida = 1 WHERE id = ?", (categoria, id_transacao))
        if cursor.rowcount == 0:
            return None
        linha = conexao.execute("SELECT * FROM transacoes WHERE id = ?", (id_transacao,)).fetchone()
    return dict(linha)


def aviso_enviado(caminho, mes: str, status: str) -> bool:
    with closing(conectar(caminho)) as conexao:
        return conexao.execute(
            "SELECT 1 FROM avisos_enviados WHERE mes = ? AND status = ?", (mes, status)).fetchone() is not None


def reservar_aviso(caminho, mes: str, status: str, dia: str) -> bool:
    """False se esse aviso já existia."""
    with closing(conectar(caminho)) as conexao, conexao:
        return conexao.execute(
            "INSERT OR IGNORE INTO avisos_enviados VALUES (?, ?, ?)", (mes, status, dia)).rowcount == 1


def liberar_aviso(caminho, mes: str, status: str) -> None:
    with closing(conectar(caminho)) as conexao, conexao:
        conexao.execute("DELETE FROM avisos_enviados WHERE mes = ? AND status = ?", (mes, status))
