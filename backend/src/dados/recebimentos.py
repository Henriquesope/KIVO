"""Trabalhos a receber, guardados no banco da própria conta."""
import sqlite3
from contextlib import closing, contextmanager

from src.dados.banco import conectar

ESQUEMA = """
CREATE TABLE IF NOT EXISTS recebimentos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    trabalho    TEXT NOT NULL,
    cliente     TEXT NOT NULL,
    valor       REAL NOT NULL,
    previsto    TEXT NOT NULL,
    recebido_em TEXT,
    transacao   INTEGER UNIQUE
);
CREATE TABLE IF NOT EXISTS pagamentos_recusados (
    recebimento INTEGER NOT NULL,
    transacao   INTEGER NOT NULL,
    PRIMARY KEY (recebimento, transacao)
);
"""


@contextmanager
def _abrir(caminho):
    with closing(conectar(caminho)) as conexao:
        conexao.executescript(ESQUEMA)
        with conexao:
            yield conexao


def _mudar(caminho, sql: str, *parametros) -> bool:
    with _abrir(caminho) as c:
        return c.execute(sql, parametros).rowcount > 0


def listar(caminho) -> list[dict]:
    with _abrir(caminho) as c:
        return [dict(linha) for linha in c.execute("SELECT * FROM recebimentos ORDER BY id")]


def recusados(caminho) -> set[tuple[int, int]]:
    with _abrir(caminho) as c:
        return {tuple(linha) for linha in c.execute("SELECT recebimento, transacao FROM pagamentos_recusados")}


def criar(caminho, trabalho: str, cliente: str, valor: float, previsto: str) -> int:
    with _abrir(caminho) as c:
        return c.execute("INSERT INTO recebimentos (trabalho, cliente, valor, previsto) VALUES (?, ?, ?, ?)",
                         (trabalho, cliente, valor, previsto)).lastrowid


def editar(caminho, id_recebimento: int, trabalho: str, cliente: str, valor: float, previsto: str) -> bool:
    return _mudar(caminho, "UPDATE recebimentos SET trabalho = ?, cliente = ?, valor = ?, previsto = ? WHERE id = ?",
                  trabalho, cliente, valor, previsto, id_recebimento)


def marcar_recebido(caminho, id_recebimento: int, dia: str, transacao: int | None) -> bool:
    try:
        return _mudar(caminho, "UPDATE recebimentos SET recebido_em = ?, transacao = ? "
                      "WHERE id = ? AND recebido_em IS NULL", dia, transacao, id_recebimento)
    except sqlite3.IntegrityError:  # o mesmo depósito não paga dois trabalhos
        return False


def reabrir(caminho, id_recebimento: int) -> bool:
    return _mudar(caminho, "UPDATE recebimentos SET recebido_em = NULL, transacao = NULL WHERE id = ?", id_recebimento)


def recusar(caminho, id_recebimento: int, transacao: int) -> None:
    _mudar(caminho, "INSERT OR IGNORE INTO pagamentos_recusados VALUES (?, ?)", id_recebimento, transacao)


def apagar(caminho, id_recebimento: int) -> bool:
    with _abrir(caminho) as c:
        c.execute("DELETE FROM pagamentos_recusados WHERE recebimento = ?", (id_recebimento,))
        return c.execute("DELETE FROM recebimentos WHERE id = ?", (id_recebimento,)).rowcount > 0
