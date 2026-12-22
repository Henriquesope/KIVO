from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.esquemas import (
    Categoria,
    PrevisaoMes,
    Recorrentes,
    RelatorioAnomalias,
    ResultadoSimulacao,
    Resumo,
    Variacao,
)
from src.rotas.comum import ConfigApp, MesOuRecente
from src.servicos import financas

rotas = APIRouter(tags=["análise"])


class Simulacao(BaseModel):
    mes: str | None = None
    cortes: dict[Categoria, float] = Field(default_factory=dict, description="{categoria: fração de 0 a 1}")
    cancelar: list[str] = Field(default_factory=list, description="nomes de cobranças recorrentes")


@rotas.get("/resumo", response_model=Resumo)
def resumo(config: ConfigApp, mes: MesOuRecente = None):
    return financas.resumo(config, mes)


@rotas.get("/recorrentes", response_model=Recorrentes)
def recorrentes(config: ConfigApp, mes: MesOuRecente = None):
    return financas.recorrentes(config, mes)


@rotas.get("/anomalias", response_model=RelatorioAnomalias)
def anomalias(config: ConfigApp, mes: MesOuRecente = None):
    """O que fugiu do padrão no mês, comparado só com os meses anteriores."""
    return financas.anomalias(config, mes)


@rotas.get("/previsao", response_model=PrevisaoMes)
def previsao(config: ConfigApp, mes: MesOuRecente = None):
    """Previsão do mês seguinte ao informado."""
    return financas.previsao(config, mes)


@rotas.get("/variacao", response_model=Variacao)
def variacao(config: ConfigApp, mes: MesOuRecente = None, comparar_com: MesOuRecente = None):
    """Por que o mês custou mais ou menos que outro (padrão: o anterior)."""
    return financas.variacao(config, mes, comparar_com)


@rotas.post("/simulacao", response_model=ResultadoSimulacao)
def simulacao(pedido: Simulacao, config: ConfigApp):
    return financas.simulacao(config, pedido.mes, pedido.cortes, pedido.cancelar)
