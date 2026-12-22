from typing import Annotated

import pandas as pd
from fastapi import Depends, HTTPException, Query, Request

from src.config import Config
from src.esquemas import PADRAO_MES


def _config(request: Request) -> Config:
    return request.app.state.config


ConfigApp = Annotated[Config, Depends(_config)]
MesOuRecente = Annotated[
    str | None, Query(pattern=PADRAO_MES, description="AAAA-MM; padrão: o mais recente")]


def ler_mes(mes: str) -> pd.Period:
    try:
        return pd.Period(mes, freq="M")
    except ValueError:
        raise HTTPException(422, f"Mês inválido: {mes}. Use AAAA-MM, por exemplo 2026-11.")


def escolher_mes(df: pd.DataFrame, mes: str | None) -> pd.Period:
    if mes is not None:
        return ler_mes(mes)
    if df.empty:
        raise HTTPException(404, "Nenhuma transação salva. Envie um extrato em POST /extratos.")
    return df["data"].max().to_period("M")
