"""Contas e sessões, em um banco à parte. Os gastos de cada conta ficam no banco dela, não aqui."""
import sqlite3
from contextlib import closing
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS contas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    nome          TEXT NOT NULL,
    senha         TEXT NOT NULL,
    criada_em     TEXT NOT NULL,
    dados_antigos INTEGER NOT NULL DEFAULT 0,
    perfil_visto  INTEGER NOT NULL DEFAULT 0,
    renda         TEXT,
    renda_mensal  REAL,
    limite_mensal REAL,
    objetivo      TEXT
);
CREATE TABLE IF NOT EXISTS sessoes (
    token     TEXT PRIMARY KEY,
    conta     INTEGER NOT NULL,
    expira_em REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tentativas (
    email  TEXT NOT NULL,
    quando REAL NOT NULL
);
"""


class EmailJaUsado(ValueError):
    pass


class BancoContas:
    def __init__(self, pasta: Path):
        self.caminho = Path(pasta) / "contas.db"

    def _abrir(self):
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        conexao = sqlite3.connect(self.caminho)
        conexao.row_factory = sqlite3.Row
        conexao.executescript(ESQUEMA)
        return closing(conexao)

    def _um(self, sql: str, *parametros) -> dict | None:
        with self._abrir() as c:
            linha = c.execute(sql, parametros).fetchone()
        return dict(linha) if linha else None

    def _mudar(self, *comandos: tuple) -> None:
        with self._abrir() as c, c:
            for sql, *parametros in comandos:
                c.execute(sql, parametros)

    # ---------- contas ----------

    def ja_teve_conta(self) -> bool:
        """Continua verdadeiro depois de apagar a conta: os dados antigos só são entregues uma vez."""
        return self._um("SELECT 1 FROM sqlite_sequence WHERE name = 'contas'") is not None

    def criar(self, email: str, nome: str, senha: str, agora: str, preparar) -> int:
        """`preparar(id, primeira)` devolve se levou dados antigos. Se ela falhar, a conta não é criada."""
        with self._abrir() as c, c:
            c.execute("BEGIN IMMEDIATE")
            try:
                id_conta = c.execute(
                    "INSERT INTO contas (email, nome, senha, criada_em) VALUES (?, ?, ?, ?)",
                    (email, nome, senha, agora)).lastrowid
            except sqlite3.IntegrityError as erro:
                raise EmailJaUsado("Já existe uma conta com esse e-mail.") from erro
            # AUTOINCREMENT nunca repete um id, nem depois de apagar.
            if preparar(id_conta, id_conta == 1):
                c.execute("UPDATE contas SET dados_antigos = 1 WHERE id = ?", (id_conta,))
        return id_conta

    def por_id(self, id_conta: int) -> dict | None:
        return self._um("SELECT * FROM contas WHERE id = ?", id_conta)

    def por_email(self, email: str) -> dict | None:
        return self._um("SELECT * FROM contas WHERE email = ?", email)

    def salvar_perfil(self, id_conta: int, renda, renda_mensal, limite_mensal, objetivo) -> None:
        self._mudar(("UPDATE contas SET renda = ?, renda_mensal = ?, limite_mensal = ?, objetivo = ?, "
                     "perfil_visto = 1 WHERE id = ?", renda, renda_mensal, limite_mensal, objetivo, id_conta))

    def trocar_senha(self, id_conta: int, senha: str) -> None:
        """Sai de todos os lugares: quem tinha a senha antiga perde o acesso."""
        self._mudar(("UPDATE contas SET senha = ? WHERE id = ?", senha, id_conta),
                    ("DELETE FROM sessoes WHERE conta = ?", id_conta))

    def apagar(self, id_conta: int) -> None:
        self._mudar(("DELETE FROM sessoes WHERE conta = ?", id_conta),
                    ("DELETE FROM tentativas WHERE email = (SELECT email FROM contas WHERE id = ?)", id_conta),
                    ("DELETE FROM contas WHERE id = ?", id_conta))

    # ---------- sessões ----------

    def abrir_sessao(self, token: str, id_conta: int, expira_em: float, agora: float) -> None:
        self._mudar(("DELETE FROM sessoes WHERE expira_em < ?", agora),
                    ("INSERT INTO sessoes VALUES (?, ?, ?)", token, id_conta, expira_em))

    def conta_da_sessao(self, token: str, agora: float) -> dict | None:
        return self._um("SELECT contas.* FROM sessoes JOIN contas ON contas.id = sessoes.conta "
                        "WHERE token = ? AND expira_em > ?", token, agora)

    def fechar_sessao(self, token: str) -> None:
        self._mudar(("DELETE FROM sessoes WHERE token = ?", token))

    # ---------- tentativas de senha ----------

    def registrar_tentativa(self, email: str, agora: float, desde: float, maximo: int) -> bool:
        """Conta e registra de uma vez, para pedidos simultâneos não furarem o limite. False: passou dele."""
        with self._abrir() as c, c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM tentativas WHERE quando < ?", (desde,))
            feitas = c.execute("SELECT count(*) FROM tentativas WHERE email = ?", (email,)).fetchone()[0]
            if feitas >= maximo:
                return False
            c.execute("INSERT INTO tentativas VALUES (?, ?)", (email, agora))
        return True

    def limpar_tentativas(self, email: str) -> None:
        self._mudar(("DELETE FROM tentativas WHERE email = ?", email))
