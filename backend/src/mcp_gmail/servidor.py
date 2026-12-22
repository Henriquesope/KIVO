from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from src.config import Config
from src.dados.banco import carregar_transacoes
from src.dominio.privacidade import Mascara
from src.servicos import avisos
from src.servicos.financas import SemDados

Mes = Annotated[str | None, Field(description="Mês AAAA-MM. Vazio usa o mais recente.")]


def criar_servidor(config: Config) -> MCPServer:
    """Texto e destinatário não são parâmetros: quem chama escolhe só o mês, nunca para quem ou o quê."""
    servidor = MCPServer("kivo-gmail")

    @servidor.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def previsualizar_aviso(mes: Mes = None) -> dict[str, Any]:
        """Mostra o e-mail de aviso do mês sem enviar, e se o Gmail está conectado."""
        try:
            aviso = avisos.montar_aviso(config, mes)
        except (ValueError, SemDados) as erro:
            raise ToolError(str(erro)) from erro
        return Mascara(carregar_transacoes(config.caminho_banco)["descricao"]).ocultar(aviso)

    @servidor.tool(annotations=ToolAnnotations(
        read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True))
    def enviar_aviso(mes: Mes = None) -> dict[str, Any]:
        """Envia o aviso do mês para o e-mail da própria pessoa. Não repete um aviso já enviado."""
        try:
            return avisos.enviar_aviso(config, mes)
        except (ValueError, SemDados) as erro:
            raise ToolError(str(erro)) from erro

    return servidor
