import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.caminhos import DADOS
from src.dados.gmail import Gmail
from src.dominio.perfil import Perfil
from src.ia.gemini import CACHE_PADRAO, criar_cliente
from src.ia.modelo import MODELO_PADRAO, ROTULADOS_PADRAO

BANCO_PADRAO = DADOS / "gastos.db"
PASTA_DEMO = DADOS / "demo"
PASTA_CONTAS = DADOS / "contas"
PERFIL_DEMO = Perfil(renda="salario", renda_mensal=6200.0, objetivo="guardar")
# O chat faz várias chamadas por pergunta, então pesa mais a rapidez do que o tamanho do modelo.
MODELO_AGENTE_PADRAO = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Config:
    caminho_banco: Path = BANCO_PADRAO
    caminho_rotulados: Path = ROTULADOS_PADRAO
    caminho_modelo: Path = MODELO_PADRAO
    cliente_gemini: Any = None  # None deixa o Gemini desligado (é o padrão nos testes)
    caminho_cache_gemini: Path = CACHE_PADRAO
    cliente_agente: Any = None  # Gemini do chat; None desliga o chat
    modelo_agente: str = MODELO_AGENTE_PADRAO
    gmail: Any = None
    email_aviso: str = ""
    limite_mensal: float | None = None
    perfil: Perfil = Perfil()
    # Onde ficam as contas. None: uma pessoa só e sem login (demo, testes e a Config de uma conta já aberta).
    pasta_contas: Path | None = None
    demo: bool = False


def config_demo(pasta: Path = PASTA_DEMO, **extras) -> Config:
    """Tudo numa pasta à parte: nada feito na demo toca nos seus dados ou no treino."""
    return Config(
        caminho_banco=pasta / "gastos.db",
        caminho_rotulados=pasta / "rotulados.csv",
        caminho_modelo=pasta / "sem_modelo.joblib",
        caminho_cache_gemini=pasta / "cache_gemini.json",
        demo=True,
        perfil=PERFIL_DEMO,
        **extras,
    )


def config_do_ambiente() -> Config:
    """KIVO_DEMO=1 usa os dados falsos de src/gerar_demo.py no lugar dos seus, sem login. O chat funciona nos dois."""
    gemini = criar_cliente()
    agente = {
        "cliente_agente": gemini,
        "modelo_agente": os.environ.get("GEMINI_MODELO_AGENTE", "").strip() or MODELO_AGENTE_PADRAO,
    }
    if os.environ.get("KIVO_DEMO", "").strip() == "1":
        return config_demo(**agente)
    return Config(
        cliente_gemini=gemini, gmail=Gmail(), email_aviso=os.environ.get("KIVO_EMAIL", "").strip(),
        pasta_contas=PASTA_CONTAS, **agente)
