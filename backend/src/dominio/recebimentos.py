"""O que a pessoa tem a receber pelos trabalhos dela. Previsto não é dinheiro na conta: nada aqui entra no gasto.

`previsto` é um dia ("2027-01-15") ou só um mês ("2027-01"), do jeito que foi combinado.
"""
from datetime import date, timedelta

import pandas as pd

# Quanto antes ou depois do combinado um depósito ainda pode ser o pagamento.
DIAS_ANTES, DIAS_DEPOIS = 15, 45


def periodo(previsto: str) -> tuple[date, date]:
    """Primeiro e último dia do combinado. Dia certo devolve o mesmo dia duas vezes."""
    try:
        if len(previsto) == 10:
            dia = date.fromisoformat(previsto)
            return dia, dia
        if len(previsto) == 7:
            mes = pd.Period(f"{date.fromisoformat(previsto + '-01'):%Y-%m}", freq="M")
            return mes.start_time.date(), mes.end_time.date()
    except ValueError:
        pass
    raise ValueError("Data inválida. Informe um mês (2027-01) ou um dia que exista (2027-01-15).")


def situacao(recebimento: dict, hoje: date) -> str:
    if recebimento["recebido_em"]:
        return "recebido"
    # Combinado só o mês: ele inteiro ainda está no prazo.
    return "atrasado" if hoje > periodo(recebimento["previsto"])[1] else "previsto"


def _soma(itens: list[dict]) -> float:
    return round(sum(i["valor"] for i in itens), 2)


def montar_painel(recebimentos: list[dict], hoje: date) -> dict:
    itens = [{**r, "situacao": situacao(r, hoje)} for r in recebimentos]
    abertos = sorted((i for i in itens if i["situacao"] != "recebido"), key=lambda i: (periodo(i["previsto"])[1], i["id"]))
    recebidos = sorted((i for i in itens if i["situacao"] == "recebido"),
                       key=lambda i: (i["recebido_em"], i["id"]), reverse=True)
    atrasados = [i for i in abertos if i["situacao"] == "atrasado"]
    no_prazo = [i for i in abertos if i["situacao"] == "previsto"]
    meses = sorted({i["previsto"][:7] for i in no_prazo})
    return {
        "total_a_receber": _soma(abertos),
        "total_atrasado": _soma(atrasados),
        "por_mes": [{"mes": m, "total": _soma([i for i in no_prazo if i["previsto"][:7] == m])} for m in meses],
        "abertos": abertos,
        "recebidos": recebidos,
    }


def entra_no_mes(recebimentos: list[dict], mes: str) -> float:
    """O que já entrou nesse mês mais o que ainda está combinado para ele."""
    return _soma([r for r in recebimentos if (r["recebido_em"] or r["previsto"])[:7] == mes])


def sugerir_pagamentos(recebimentos: list[dict], df: pd.DataFrame, recusados: set[tuple[int, int]]) -> list[dict]:
    """Depósitos com o mesmo valor, perto da data combinada. No máximo um por trabalho, e quem decide é a pessoa."""
    usadas = {r["transacao"] for r in recebimentos if r["transacao"] is not None}
    # Entrada no cartão é pagamento de fatura ou estorno, nunca cliente pagando.
    entradas = df[(df["tipo"] == "entrada") & ~df["banco"].str.endswith("_cartao")]
    candidatos = []
    for r in recebimentos:
        if r["recebido_em"]:
            continue
        inicio, fim = periodo(r["previsto"])
        for t in entradas.itertuples():
            dia = t.data.date()
            if (abs(t.valor - r["valor"]) < 0.005 and t.id not in usadas and (r["id"], t.id) not in recusados
                    and inicio - timedelta(days=DIAS_ANTES) <= dia <= fim + timedelta(days=DIAS_DEPOIS)):
                distancia = max((inicio - dia).days, (dia - fim).days, 0)
                candidatos.append((distancia, r["id"], int(t.id), dia, t.descricao, float(t.valor)))
    sugestoes, trabalhos = [], set()
    for _, id_recebimento, id_transacao, dia, descricao, valor in sorted(candidatos):
        if id_recebimento in trabalhos or id_transacao in usadas:
            continue
        trabalhos.add(id_recebimento)
        usadas.add(id_transacao)
        sugestoes.append({"recebimento": id_recebimento, "transacao": id_transacao, "data": dia.isoformat(),
                          "descricao": descricao, "valor": valor})
    return sugestoes
