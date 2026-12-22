from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from src.dominio.perfil import Objetivo, Perfil, Renda
from src.esquemas import Conta
from src.rotas.comum import COOKIE, ConfigGeral, ContaLogada
from src.servicos import contas
from src.servicos.avisos import gmail_ligado

rotas = APIRouter(tags=["conta"])


class Cadastro(BaseModel):
    nome: str
    email: str
    senha: str


class Entrada(BaseModel):
    email: str
    senha: str


class PedidoPerfil(BaseModel):
    renda: Renda | None = None
    renda_mensal: float | None = Field(None, gt=0, le=1e9)
    limite_mensal: float | None = Field(None, gt=0, le=1e9)
    objetivo: Objetivo | None = None


class TrocaSenha(BaseModel):
    atual: str
    nova: str


class Senha(BaseModel):
    senha: str


def _so_com_login(config) -> None:
    if config.pasta_contas is None:
        raise HTTPException(403, "A demonstração usa uma conta fictícia, que não pode ser alterada.")


def _publica(config, conta: dict) -> Conta:
    campos = {campo: conta[campo] for campo in Conta.model_fields if campo != "gmail"}
    return Conta(**campos, gmail=gmail_ligado(contas.config_da_conta(config, conta)))


def _guardar(resposta: Response, token: str) -> None:
    # Sem `secure`: o app roda em http://localhost. Publicado na internet, precisa de HTTPS e secure=True.
    resposta.set_cookie(
        COOKIE, token, max_age=contas.DIAS_DE_SESSAO * 86400, httponly=True, samesite="strict", path="/")


@rotas.post("/conta", response_model=Conta, status_code=201)
def criar(pedido: Cadastro, resposta: Response, config: ConfigGeral):
    """Cria a conta e já entra. A primeira recebe uma cópia dos extratos de antes das contas."""
    _so_com_login(config)
    conta, token = contas.criar_conta(config, pedido.nome, pedido.email, pedido.senha)
    _guardar(resposta, token)
    return _publica(config, conta)


@rotas.post("/sessao", response_model=Conta)
def entrar(pedido: Entrada, resposta: Response, config: ConfigGeral):
    _so_com_login(config)
    conta, token = contas.entrar(config, pedido.email, pedido.senha)
    _guardar(resposta, token)
    return _publica(config, conta)


@rotas.delete("/sessao", status_code=204)
def sair(request: Request, resposta: Response, config: ConfigGeral):
    if config.pasta_contas is not None:
        contas.sair(config, request.cookies.get(COOKIE))
    resposta.delete_cookie(COOKIE, path="/")


@rotas.get("/conta", response_model=Conta)
def ver(config: ConfigGeral, request: Request):
    if config.pasta_contas is None:
        return Conta(nome="Pessoa de exemplo", email="demo@exemplo.com", dados_antigos=False, perfil_visto=True, gmail=False,
                     **asdict(config.perfil))
    return _publica(config, contas.conta_logada(config, request.cookies.get(COOKIE)))


@rotas.put("/conta/perfil", response_model=Conta)
def salvar_perfil(pedido: PedidoPerfil, config: ConfigGeral, conta: ContaLogada):
    return _publica(config, contas.salvar_perfil(config, conta, Perfil(**pedido.model_dump())))


@rotas.post("/conta/senha", status_code=204)
def trocar_senha(pedido: TrocaSenha, resposta: Response, config: ConfigGeral, conta: ContaLogada):
    try:
        _guardar(resposta, contas.trocar_senha(config, conta, pedido.atual, pedido.nova))
    except contas.NaoEntrou:
        raise HTTPException(400, "A senha atual não confere.")


@rotas.post("/conta/apagar", status_code=204)
def apagar(pedido: Senha, resposta: Response, config: ConfigGeral, conta: ContaLogada):
    """Apaga a conta e todos os arquivos dela. Não tem volta."""
    try:
        contas.apagar_conta(config, conta, pedido.senha)
    except contas.NaoEntrou:
        raise HTTPException(400, "A senha não confere.")
    except OSError:
        raise HTTPException(500, "Não consegui apagar todos os arquivos. Feche outros programas que usem a Kivo e tente de novo.")
    resposta.delete_cookie(COOKIE, path="/")
