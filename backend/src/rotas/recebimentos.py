from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.esquemas import PainelRecebimentos, RascunhoRecebimento
from src.ia.frase import NaoLeu, ler_frase
from src.rotas.comum import ConfigApp
from src.servicos import recebimentos

# Toda mudança devolve o painel novo: a tela não precisa refazer nenhuma conta.
rotas = APIRouter(prefix="/recebimentos", tags=["recebimentos"])


class Frase(BaseModel):
    frase: str = Field(min_length=3, max_length=300)


class PedidoRecebimento(BaseModel):
    trabalho: str = Field(max_length=120)
    cliente: str = Field("", max_length=80)
    valor: float = Field(ge=0.01, le=1e9)
    previsto: str


class Pagamento(BaseModel):
    transacao: int | None = None


class Recusa(BaseModel):
    transacao: int


@rotas.get("", response_model=PainelRecebimentos)
def ver(config: ConfigApp):
    return recebimentos.painel(config)


@rotas.post("/ler", response_model=RascunhoRecebimento)
def ler(pedido: Frase, config: ConfigApp):
    """Só devolve os campos preenchidos. Quem salva é a pessoa, em POST /recebimentos."""
    if config.cliente_agente is None:
        raise HTTPException(503, "Ler a frase precisa da GEMINI_API_KEY no backend/.env.")
    try:
        return ler_frase(pedido.frase, config.cliente_agente, config.modelo_agente, date.today())
    except NaoLeu as erro:
        raise HTTPException(503, str(erro))


@rotas.post("", response_model=PainelRecebimentos, status_code=201)
def criar(pedido: PedidoRecebimento, config: ConfigApp):
    recebimentos.salvar(config, **pedido.model_dump())
    return recebimentos.painel(config)


@rotas.put("/{id_recebimento}", response_model=PainelRecebimentos)
def editar(id_recebimento: int, pedido: PedidoRecebimento, config: ConfigApp):
    recebimentos.salvar(config, **pedido.model_dump(), id_recebimento=id_recebimento)
    return recebimentos.painel(config)


@rotas.delete("/{id_recebimento}", response_model=PainelRecebimentos)
def apagar(id_recebimento: int, config: ConfigApp):
    recebimentos.apagar(config, id_recebimento)
    return recebimentos.painel(config)


@rotas.post("/{id_recebimento}/receber", response_model=PainelRecebimentos)
def receber(id_recebimento: int, pagamento: Pagamento, config: ConfigApp):
    """Com `transacao`, confirma o depósito sugerido e usa a data dele. Sem ela, vale hoje."""
    recebimentos.receber(config, id_recebimento, pagamento.transacao)
    return recebimentos.painel(config)


@rotas.post("/{id_recebimento}/recusar", response_model=PainelRecebimentos)
def recusar(id_recebimento: int, recusa: Recusa, config: ConfigApp):
    """O depósito sugerido não é deste trabalho: a Kivo não pergunta de novo."""
    recebimentos.recusar(config, id_recebimento, recusa.transacao)
    return recebimentos.painel(config)


@rotas.post("/{id_recebimento}/reabrir", response_model=PainelRecebimentos)
def reabrir(id_recebimento: int, config: ConfigApp):
    recebimentos.reabrir(config, id_recebimento)
    return recebimentos.painel(config)
