from pathlib import Path

import pandas as pd

from src.dominio.regras import aplicar_regras
from src.ia.gemini import classificar_com_gemini
from src.ia.modelo import carregar_modelo, classificar_com_modelo


def classificar_extrato(df: pd.DataFrame, caminho_modelo, cliente_gemini, caminho_cache_gemini) -> pd.DataFrame:
    """Regras → modelo scikit-learn → Gemini; cada um só mexe no que o anterior deixou em Outros."""
    df = aplicar_regras(df)
    if Path(caminho_modelo).exists():
        df = classificar_com_modelo(df, carregar_modelo(caminho_modelo))
    return classificar_com_gemini(df, cliente_gemini, caminho_cache_gemini)
