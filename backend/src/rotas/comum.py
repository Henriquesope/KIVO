from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Query, Request

from src.config import Config
from src.esquemas import PADRAO_MES
from src.servicos import contas

COOKIE = "kivo_sessao"
# Um site pode apontar o próprio domínio para 127.0.0.1 (DNS rebinding) e virar "mesma origem" da API.
# Recusar qualquer outro nome em Host fecha esse caminho; mesma_origem depende disso.
HOSTS = ["localhost", "127.0.0.1"]
ORIGENS_FRONT = {"http://localhost:5173", "http://127.0.0.1:5173"}


def mesma_origem(request: Request) -> None:
    """Outro site aberto no navegador não pode mandar pedidos que alteram algo com a sessão da pessoa."""
    origem = request.headers.get("origin")
    if request.method in ("GET", "HEAD", "OPTIONS") or origem is None or origem in ORIGENS_FRONT:
        return
    if urlsplit(origem).netloc != request.headers.get("host"):
        raise HTTPException(403, "Pedido vindo de outro site.")


def _config_geral(request: Request) -> Config:
    return request.app.state.config


def _conta_logada(request: Request) -> dict:
    config = _config_geral(request)
    if config.pasta_contas is None:
        raise HTTPException(403, "A demonstração usa uma conta fictícia, que não pode ser alterada.")
    return contas.conta_logada(config, request.cookies.get(COOKIE))


def _config(request: Request) -> Config:
    """A Config da conta logada. É a única que as rotas de dados recebem, então nenhuma alcança outra conta."""
    config = _config_geral(request)
    return config if config.pasta_contas is None else contas.config_da_conta(config, _conta_logada(request))


ConfigGeral = Annotated[Config, Depends(_config_geral)]  # só para as rotas de conta
ContaLogada = Annotated[dict, Depends(_conta_logada)]
ConfigApp = Annotated[Config, Depends(_config)]
MesOuRecente = Annotated[
    str | None, Query(pattern=PADRAO_MES, description="AAAA-MM; padrão: o mais recente")]
