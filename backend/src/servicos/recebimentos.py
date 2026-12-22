from datetime import date

from src.config import Config
from src.dados import recebimentos as dados
from src.dados.banco import carregar_transacoes
from src.dominio import recebimentos as dominio
from src.dominio.previsao import prever_proximo_mes
from src.dominio.privacidade import Mascara
from src.dominio.regras import CATEGORIAS, normalizar

_NAO_SAO_NOMES = {normalizar(c) for c in CATEGORIAS}


class NaoEncontrado(Exception):
    pass


def mascara(config: Config) -> Mascara:
    """Pessoas dos Pix e clientes. Um cliente chamado "Mercado" fica de fora, para não esconder a categoria."""
    clientes = {r["cliente"] for r in dados.listar(config.caminho_banco)}
    return Mascara(carregar_transacoes(config.caminho_banco)["descricao"],
                   {c for c in clientes if len(c) > 2 and normalizar(c) not in _NAO_SAO_NOMES})


def _proximo_mes(df, recebimentos: list[dict], hoje: date) -> dict | None:
    """Só trabalhos registrados contra a previsão de gastos. Com extrato velho não há o que comparar."""
    if df.empty:
        return None
    previsao = prever_proximo_mes(df, df["data"].max().to_period("M"))
    if not previsao.disponivel or previsao.mes < f"{hoje:%Y-%m}":
        return None
    entra = dominio.entra_no_mes(recebimentos, previsao.mes)
    return {"mes": previsao.mes, "entra": entra, "gasto_previsto": previsao.total,
            "diferenca": round(entra - previsao.total, 2)}


def painel(config: Config, hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    recebimentos = dados.listar(config.caminho_banco)
    df = carregar_transacoes(config.caminho_banco)
    return {
        **dominio.montar_painel(recebimentos, hoje),
        "proximo_mes": _proximo_mes(df, recebimentos, hoje),
        "sugestoes": dominio.sugerir_pagamentos(recebimentos, df, dados.recusados(config.caminho_banco)),
    }


def _limpar(trabalho: str, cliente: str, valor: float, previsto: str) -> tuple:
    trabalho, cliente = " ".join(trabalho.split()), " ".join(cliente.split())
    if not trabalho:
        raise ValueError("Escreva qual foi o trabalho.")
    dominio.periodo(previsto)
    return trabalho, cliente, round(valor, 2), previsto


def salvar(config: Config, trabalho: str, cliente: str, valor: float, previsto: str,
           id_recebimento: int | None = None) -> None:
    campos = _limpar(trabalho, cliente, valor, previsto)
    if id_recebimento is None:
        dados.criar(config.caminho_banco, *campos)
    elif not dados.editar(config.caminho_banco, id_recebimento, *campos):
        raise NaoEncontrado("Esse trabalho não existe mais.")


def _sugestao(config: Config, id_recebimento: int, transacao: int) -> dict:
    """Só vale o que a Kivo sugeriu: um id qualquer mandado de fora não vira pagamento."""
    for s in painel(config)["sugestoes"]:
        if (s["recebimento"], s["transacao"]) == (id_recebimento, transacao):
            return s
    raise ValueError("Esse depósito não está mais disponível para este trabalho.")


def receber(config: Config, id_recebimento: int, transacao: int | None = None, hoje: date | None = None) -> None:
    dia = _sugestao(config, id_recebimento, transacao)["data"] if transacao is not None else (
        hoje or date.today()).isoformat()
    if not dados.marcar_recebido(config.caminho_banco, id_recebimento, dia, transacao):
        raise NaoEncontrado("Esse trabalho já foi recebido ou não existe mais.")


def recusar(config: Config, id_recebimento: int, transacao: int) -> None:
    _sugestao(config, id_recebimento, transacao)
    dados.recusar(config.caminho_banco, id_recebimento, transacao)


def reabrir(config: Config, id_recebimento: int) -> None:
    if not dados.reabrir(config.caminho_banco, id_recebimento):
        raise NaoEncontrado("Esse trabalho não existe mais.")


def apagar(config: Config, id_recebimento: int) -> None:
    if not dados.apagar(config.caminho_banco, id_recebimento):
        raise NaoEncontrado("Esse trabalho não existe mais.")
