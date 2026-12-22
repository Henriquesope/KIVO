from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from src.caminhos import BACKEND
from src.config import Config, config_do_ambiente
from src.esquemas import Estado
from src.rotas import analise, avisos, conta, conversa, extratos, recebimentos, transacoes
from src.rotas.comum import HOSTS, mesma_origem
from src.servicos.contas import MuitasTentativas, NaoEntrou, tem_dados_antigos
from src.servicos.financas import SemDados
from src.servicos.recebimentos import NaoEncontrado


def criar_app(config: Config) -> FastAPI:
    app = FastAPI(
        title="Kivo",
        description="Envie extratos CSV (Nubank cartão, Nubank conta, Mercado Pago, Inter conta) e veja o resumo do mês.",
        dependencies=[Depends(mesma_origem)],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HOSTS, www_redirect=False)
    app.state.config = config
    for modulo in (conta, extratos, transacoes, analise, conversa, avisos, recebimentos):
        app.include_router(modulo.rotas)

    @app.get("/estado", response_model=Estado, tags=["app"])
    def estado():
        """O que está ligado nesta instalação. É a única rota de informação que não pede login."""
        antigos = config.pasta_contas is not None and tem_dados_antigos(config)
        return Estado(demo=config.demo, chat=config.cliente_agente is not None, dados_antigos=antigos)

    @app.exception_handler(NaoEncontrado)
    def nao_encontrado(_: Request, erro: NaoEncontrado):
        return JSONResponse({"detail": str(erro)}, 404)

    @app.exception_handler(NaoEntrou)
    def nao_entrou(_: Request, erro: NaoEntrou):
        return JSONResponse({"detail": str(erro)}, 401)

    @app.exception_handler(MuitasTentativas)
    def muitas_tentativas(_: Request, erro: MuitasTentativas):
        return JSONResponse({"detail": str(erro)}, 429)

    @app.exception_handler(SemDados)
    def sem_dados(_: Request, erro: SemDados):
        return JSONResponse({"detail": str(erro)}, 404)

    @app.exception_handler(ValueError)
    def pedido_invalido(_: Request, erro: ValueError):
        return JSONResponse({"detail": str(erro)}, 422)

    return app


load_dotenv(BACKEND / ".env")
app = criar_app(config_do_ambiente())
