from typing import Annotated

from fastapi import Depends, Query, Request

from src.config import Config
from src.esquemas import PADRAO_MES


def _config(request: Request) -> Config:
    return request.app.state.config


ConfigApp = Annotated[Config, Depends(_config)]
MesOuRecente = Annotated[
    str | None, Query(pattern=PADRAO_MES, description="AAAA-MM; padrão: o mais recente")]
