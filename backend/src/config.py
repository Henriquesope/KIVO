import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.caminhos import DADOS
from src.ia.gemini import CACHE_PADRAO, criar_cliente
from src.ia.modelo import MODELO_PADRAO, ROTULADOS_PADRAO

BANCO_PADRAO = DADOS / "gastos.db"
PASTA_DEMO = DADOS / "demo"


@dataclass(frozen=True)
class Config:
    caminho_banco: Path = BANCO_PADRAO
    caminho_rotulados: Path = ROTULADOS_PADRAO
    caminho_modelo: Path = MODELO_PADRAO
    cliente_gemini: Any = None  # None deixa o Gemini desligado (é o padrão nos testes)
    caminho_cache_gemini: Path = CACHE_PADRAO


def config_demo(pasta: Path = PASTA_DEMO) -> Config:
    """Tudo numa pasta à parte: nada feito na demo toca nos dados, no treino ou no Gemini de verdade."""
    return Config(
        caminho_banco=pasta / "gastos.db",
        caminho_rotulados=pasta / "rotulados.csv",
        caminho_modelo=pasta / "sem_modelo.joblib",
        caminho_cache_gemini=pasta / "cache_gemini.json",
    )


def config_do_ambiente() -> Config:
    """KIVO_DEMO=1 usa os dados falsos de src/gerar_demo.py no lugar dos seus."""
    if os.environ.get("KIVO_DEMO", "").strip() == "1":
        return config_demo()
    return Config(cliente_gemini=criar_cliente())
