from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from src.dados import banco
from src.dominio.regras import CATEGORIAS
from src.esquemas import PADRAO_MES, Correcao, Transacao, registros
from src.ia.modelo import registrar_correcao
from src.rotas.comum import ConfigApp
from src.servicos.financas import ler_mes

rotas = APIRouter(tags=["transações"])


@rotas.get("/categorias", response_model=list[str])
def listar_categorias():
    return CATEGORIAS


@rotas.get("/transacoes", response_model=list[Transacao])
def listar_transacoes(
    config: ConfigApp,
    mes: Annotated[str | None, Query(pattern=PADRAO_MES, description="AAAA-MM; sem ele, todas")] = None,
):
    return registros(banco.carregar_transacoes(config.caminho_banco, ler_mes(mes) if mes else None))


@rotas.patch("/transacoes/{id_transacao}", response_model=Transacao)
def corrigir_categoria(id_transacao: int, correcao: Correcao, config: ConfigApp):
    """Corrige a categoria e grava a descrição em rotulados.csv para o próximo treino."""
    linha = banco.corrigir_categoria(config.caminho_banco, id_transacao, correcao.categoria)
    if linha is None:
        raise HTTPException(404, f"Transação {id_transacao} não encontrada.")
    registrar_correcao(linha["descricao"], correcao.categoria, config.caminho_rotulados)
    return Transacao(**linha)
