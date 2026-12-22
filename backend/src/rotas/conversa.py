import json
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.agente.agente import Mensagem, conversar
from src.dados.banco import carregar_transacoes
from src.dominio.privacidade import Mascara
from src.mcp_financas.servidor import criar_servidor as servidor_financas
from src.mcp_gmail.servidor import criar_servidor as servidor_gmail
from src.rotas.comum import ConfigApp
from src.servicos.financas import SemDados

rotas = APIRouter(tags=["conversa"])


class MensagemEnviada(BaseModel):
    papel: Literal["pessoa", "kivo"]
    texto: str = Field(min_length=1, max_length=4000)


class Conversa(BaseModel):
    mensagens: Annotated[list[MensagemEnviada], Field(min_length=1, max_length=30)]


@rotas.post("/conversa", response_class=StreamingResponse)
def responder(conversa: Conversa, config: ConfigApp):
    """Eventos SSE (`data: {...}`): ferramenta, resultado, texto e, no fim, fim ou erro."""
    if config.cliente_agente is None:
        raise HTTPException(503, "O chat precisa da GEMINI_API_KEY no backend/.env.")
    if conversa.mensagens[-1].papel != "pessoa":
        raise HTTPException(422, "A última mensagem precisa ser da pessoa.")
    df = carregar_transacoes(config.caminho_banco)
    if df.empty:
        raise SemDados("Importe um extrato antes de conversar.")

    async def eventos():
        async for evento in conversar(
            [Mensagem(m.papel, m.texto) for m in conversa.mensagens],
            config.cliente_agente, config.modelo_agente, [servidor_financas(config), servidor_gmail(config)],
            Mascara(df["descricao"]), str(df["data"].max().to_period("M")),
            config.perfil.descrever(),
        ):
            evento.pop("dados", None)  # o app só precisa saber que a consulta terminou
            yield f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"

    return StreamingResponse(eventos(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
