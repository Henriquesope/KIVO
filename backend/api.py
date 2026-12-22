from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.caminhos import BACKEND
from src.config import Config, config_do_ambiente
from src.rotas import analise, conversa, extratos, transacoes
from src.servicos.financas import SemDados

ORIGENS_FRONT = ["http://localhost:5173", "http://127.0.0.1:5173"]


def criar_app(config: Config) -> FastAPI:
    app = FastAPI(
        title="Kivo",
        description="Envie extratos CSV (Nubank cartão, Nubank conta, Mercado Pago, Inter conta) e veja o resumo do mês.",
    )
    app.state.config = config
    app.add_middleware(
        CORSMiddleware, allow_origins=ORIGENS_FRONT, allow_methods=["*"], allow_headers=["*"])
    for modulo in (extratos, transacoes, analise, conversa):
        app.include_router(modulo.rotas)

    @app.exception_handler(SemDados)
    def sem_dados(_: Request, erro: SemDados):
        return JSONResponse({"detail": str(erro)}, 404)

    @app.exception_handler(ValueError)
    def pedido_invalido(_: Request, erro: ValueError):
        return JSONResponse({"detail": str(erro)}, 422)

    return app


load_dotenv(BACKEND / ".env")
app = criar_app(config_do_ambiente())
