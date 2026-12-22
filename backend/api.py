import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.caminhos import BACKEND
from src.config import Config, config_demo
from src.ia.gemini import criar_cliente
from src.rotas import analise, extratos, transacoes

ORIGENS_FRONT = ["http://localhost:5173", "http://127.0.0.1:5173"]


def criar_app(config: Config) -> FastAPI:
    app = FastAPI(
        title="Kivo",
        description="Envie extratos CSV (Nubank cartão, Nubank conta, Mercado Pago, Inter conta) e veja o resumo do mês.",
    )
    app.state.config = config
    app.add_middleware(
        CORSMiddleware, allow_origins=ORIGENS_FRONT, allow_methods=["*"], allow_headers=["*"])
    for modulo in (extratos, transacoes, analise):
        app.include_router(modulo.rotas)
    return app


def config_do_ambiente() -> Config:
    """KIVO_DEMO=1 usa os dados falsos de src/gerar_demo.py no lugar dos seus."""
    if os.environ.get("KIVO_DEMO", "").strip() == "1":
        return config_demo()
    return Config(cliente_gemini=criar_cliente())


load_dotenv(BACKEND / ".env")
app = criar_app(config_do_ambiente())
