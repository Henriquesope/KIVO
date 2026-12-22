import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.esquemas import Aviso, ResultadoAviso
from src.rotas.comum import ConfigApp, MesOuRecente
from src.servicos import avisos

rotas = APIRouter(tags=["avisos"])
log = logging.getLogger(__name__)


class PedidoAviso(BaseModel):
    mes: str | None = None
    reenviar: bool = False


@rotas.get("/avisos", response_model=Aviso)
def ver_aviso(config: ConfigApp, mes: MesOuRecente = None):
    """Mostra o e-mail exatamente como ele seria enviado."""
    return avisos.montar_aviso(config, mes)


@rotas.post("/avisos", response_model=ResultadoAviso)
def enviar_aviso(pedido: PedidoAviso, config: ConfigApp):
    """Chamado pelo app depois de importar extratos. Só repete um aviso com `reenviar`."""
    try:
        return avisos.enviar_aviso(config, pedido.mes, pedido.reenviar)
    except (ValueError, avisos.financas.SemDados):
        raise
    except Exception:
        log.exception("Falha ao enviar pelo Gmail")
        raise HTTPException(502, "O Gmail não aceitou o envio. Tente de novo em instantes.")
