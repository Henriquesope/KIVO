"""Criar conta, entrar e sair. Cada conta tem a própria pasta, com banco, correções e modelo.

A separação vem do arquivo, não de um filtro: a API recebe a Config da conta logada, e os serviços
e as ferramentas do chat só conhecem o banco que está nela.
"""
import hashlib
import hmac
import os
import re
import secrets
import shutil
import sqlite3
import time
from contextlib import closing
from dataclasses import astuple, replace
from datetime import datetime
from pathlib import Path

from src.config import Config, config_do_ambiente
from src.dados.contas import BancoContas
from src.dominio.perfil import Perfil

DIAS_DE_SESSAO = 30
MAX_TENTATIVAS, JANELA_TENTATIVAS = 5, 15 * 60
SENHA_MINIMA, SENHA_MAXIMA = 10, 200
# scrypt com um dos pares de custo recomendados pela OWASP (cerca de 0,3 s por tentativa).
CUSTO_N, CUSTO_R, CUSTO_P = 2**15, 8, 3
PADRAO_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class NaoEntrou(Exception):
    """Sem sessão válida, ou e-mail e senha não conferem."""


class MuitasTentativas(Exception):
    pass


# ---------- senha ----------

def _scrypt(senha: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(senha.encode(), salt=sal, n=n, r=r, p=p, maxmem=256 * n * r)


def gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    return f"scrypt${CUSTO_N}${CUSTO_R}${CUSTO_P}${sal.hex()}${_scrypt(senha, sal, CUSTO_N, CUSTO_R, CUSTO_P).hex()}"


def senha_confere(senha: str, guardado: str) -> bool:
    _, n, r, p, sal, esperado = guardado.split("$")
    return hmac.compare_digest(_scrypt(senha, bytes.fromhex(sal), int(n), int(r), int(p)), bytes.fromhex(esperado))


def _validar_senha(senha: str) -> str:
    if len(senha) < SENHA_MINIMA:
        raise ValueError(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")
    if len(senha) > SENHA_MAXIMA:
        raise ValueError(f"A senha pode ter até {SENHA_MAXIMA} caracteres.")
    return senha


def _email(texto: str) -> str:
    return texto.strip().lower()


# ---------- dados de cada conta ----------

def _pasta(config: Config, id_conta: int) -> Path:
    return Path(config.pasta_contas) / str(id_conta)


def config_da_conta(config: Config, conta: dict) -> Config:
    pasta = _pasta(config, conta["id"])
    perfil = Perfil(conta["renda"], conta["renda_mensal"], conta["limite_mensal"], conta["objetivo"])
    # O Gmail é o do dono deste computador. Só a conta com o e-mail dele recebe avisos: senão qualquer
    # pessoa se cadastraria com o e-mail de outra e a Kivo escreveria para ela.
    dono = conta["email"] == _email(config.email_aviso)
    return replace(
        config, caminho_banco=pasta / "gastos.db", caminho_rotulados=pasta / "rotulados.csv",
        caminho_modelo=pasta / "classificador.joblib", caminho_cache_gemini=pasta / "cache_gemini.json",
        email_aviso=conta["email"] if dono else "", limite_mensal=perfil.limite_mensal, perfil=perfil,
        pasta_contas=None)


def tem_dados_antigos(config: Config) -> bool:
    """Extratos de antes de existirem contas, esperando a primeira conta."""
    return Path(config.caminho_banco).exists() and not BancoContas(config.pasta_contas).ja_teve_conta()


def _copiar_dados_antigos(config: Config, pasta: Path) -> bool:
    """Copia, nunca move: o banco original fica onde estava."""
    if not Path(config.caminho_banco).exists():
        return False
    with closing(sqlite3.connect(config.caminho_banco)) as origem, \
            closing(sqlite3.connect(pasta / "gastos.db")) as destino:
        origem.backup(destino)
    for origem, nome in ((config.caminho_rotulados, "rotulados.csv"), (config.caminho_modelo, "classificador.joblib"),
                         (config.caminho_cache_gemini, "cache_gemini.json")):
        if Path(origem).exists():
            shutil.copy2(origem, pasta / nome)
    return True


# ---------- entrar e sair ----------

def _abrir_sessao(banco: BancoContas, id_conta: int) -> str:
    """No banco fica só o hash: quem ler o arquivo não consegue usar as sessões abertas."""
    token, agora = secrets.token_urlsafe(32), time.time()
    banco.abrir_sessao(_hash_token(token), id_conta, agora + DIAS_DE_SESSAO * 86400, agora)
    return token


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def criar_conta(config: Config, nome: str, email: str, senha: str) -> tuple[dict, str]:
    nome, email = " ".join(nome.split()), _email(email)
    if not 1 <= len(nome) <= 80:
        raise ValueError("Escreva seu nome, com até 80 letras.")
    if len(email) > 200 or not PADRAO_EMAIL.fullmatch(email):
        raise ValueError("Esse e-mail não parece válido. Confira se falta alguma parte.")
    _validar_senha(senha)
    banco = BancoContas(config.pasta_contas)

    def preparar(id_conta: int, primeira: bool) -> bool:
        pasta = _pasta(config, id_conta)
        pasta.mkdir(parents=True, exist_ok=True)
        return primeira and _copiar_dados_antigos(config, pasta)

    id_conta = banco.criar(email, nome, gerar_hash(senha), datetime.now().isoformat(timespec="seconds"), preparar)
    return banco.por_id(id_conta), _abrir_sessao(banco, id_conta)


def _conferir(banco: BancoContas, email: str, senha: str) -> dict:
    agora = time.time()
    if not banco.registrar_tentativa(email, agora, agora - JANELA_TENTATIVAS, MAX_TENTATIVAS):
        raise MuitasTentativas("Muitas tentativas com senha errada. Espere 15 minutos e tente de novo.")
    conta = banco.por_email(email)
    # Sem conta, calcula o hash do mesmo jeito: a demora não conta quais e-mails existem.
    certa = senha_confere(senha[:SENHA_MAXIMA + 1], conta["senha"] if conta else _HASH_VAZIO)
    if not conta or not certa:
        raise NaoEntrou("E-mail ou senha não conferem.")
    banco.limpar_tentativas(email)
    return conta


_HASH_VAZIO = gerar_hash(secrets.token_hex(16))


def entrar(config: Config, email: str, senha: str) -> tuple[dict, str]:
    banco = BancoContas(config.pasta_contas)
    conta = _conferir(banco, _email(email), senha)
    return conta, _abrir_sessao(banco, conta["id"])


def sair(config: Config, token: str | None) -> None:
    if token:
        BancoContas(config.pasta_contas).fechar_sessao(_hash_token(token))


def conta_logada(config: Config, token: str | None) -> dict:
    conta = BancoContas(config.pasta_contas).conta_da_sessao(_hash_token(token), time.time()) if token else None
    if conta is None:
        raise NaoEntrou("Entre na sua conta para continuar.")
    return conta


def salvar_perfil(config: Config, conta: dict, perfil: Perfil) -> dict:
    banco = BancoContas(config.pasta_contas)
    banco.salvar_perfil(conta["id"], *astuple(perfil))
    return banco.por_id(conta["id"])


def trocar_senha(config: Config, conta: dict, atual: str, nova: str) -> str:
    """Fecha todas as sessões e devolve uma nova para quem trocou."""
    banco = BancoContas(config.pasta_contas)
    _validar_senha(nova)
    _conferir(banco, conta["email"], atual)
    banco.trocar_senha(conta["id"], gerar_hash(nova))
    return _abrir_sessao(banco, conta["id"])


def redefinir_senha(config: Config, email: str, nova: str) -> None:
    """Para quem esqueceu a senha e tem acesso ao computador."""
    banco = BancoContas(config.pasta_contas)
    conta = banco.por_email(_email(email))
    if conta is None:
        raise ValueError("Não existe conta com esse e-mail.")
    banco.trocar_senha(conta["id"], gerar_hash(_validar_senha(nova)))
    banco.limpar_tentativas(conta["email"])


def apagar_conta(config: Config, conta: dict, senha: str) -> None:
    banco = BancoContas(config.pasta_contas)
    _conferir(banco, conta["email"], senha)
    pasta = _pasta(config, conta["id"])
    if pasta.exists():  # os arquivos primeiro: se falhar, a conta continua e dá para tentar de novo
        shutil.rmtree(pasta)
    banco.apagar(conta["id"])


def config_do_mcp() -> Config:
    """KIVO_CONTA diz de quem são os dados: sem ele, a Kivo não escolhe por você."""
    config = config_do_ambiente()
    if config.pasta_contas is None:
        return config
    email = os.environ.get("KIVO_CONTA", "").strip()
    if not email:
        raise SystemExit("Defina KIVO_CONTA com o e-mail da conta que este servidor deve ler.")
    return config_por_email(config, email)


def config_por_email(config: Config, email: str) -> Config:
    """Para o que roda fora do navegador (Claude Desktop, treino), que já tem acesso aos arquivos."""
    conta = BancoContas(config.pasta_contas).por_email(_email(email))
    if conta is None:
        raise SystemExit("Não existe conta com esse e-mail na Kivo.")
    return config_da_conta(config, conta)
