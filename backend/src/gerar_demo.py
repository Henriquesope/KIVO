"""Gera uma pessoa fictícia com 18 meses de gastos: python -m src.gerar_demo

Escreve extratos CSV no formato do Nubank e os importa pelo mesmo caminho do app, num banco
separado do real. As anomalias plantadas ficam em gabarito.json, para medir a análise.
"""
import argparse
import json
import random
import uuid
from calendar import monthrange
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from src.config import PASTA_DEMO, config_demo
from src.dados import banco, recebimentos
from src.dados.leitor import ler_varios
from src.dominio.regras import aplicar_regras

SEMENTE = 42
MESES = 18
ULTIMO_MES = "2026-11"

SALARIO = 6200.00
DIA_FATURA = 10
DEPOSITO_PADARIA = 1500.00
# trabalho, cliente, valor, meses depois do último, dia (None: só o mês), já recebido
TRABALHOS = [
    ("Site", "Padaria Imaginaria Ltda", DEPOSITO_PADARIA, 0, None, False),  # o depósito está no extrato
    ("Logo", "Clinica Ficticia", 800.00, -1, 20, True),
    ("Manutenção do site", "Oficina Inventada", 350.00, 1, 10, False),
    ("Loja virtual", "Livraria Imaginaria", 2800.00, 2, None, False),
]
MESES_DE_CALOR = {12, 1, 2, 3}

# descrição, compras por mês, valor médio, desvio
COMPRAS_VARIAVEIS = [
    ("Ifood *Restaurante Modelo", 7, 48, 12),
    ("Padaria Imaginaria", 6, 18, 5),
    ("Supermercado Exemplo", 4, 185, 35),
    ("Uber *Trip", 8, 21, 6),
    ("Posto Combustivel Ficticio", 2, 160, 20),
    ("Farmacia Exemplo", 1, 62, 18),
    ("Cinema Exemplo", 1, 48, 8),
    ("Bazar Imaginario", 1, 55, 15),
]
MAIS_CAROS_EM_DEZEMBRO = {"Supermercado Exemplo": 1.35, "Bazar Imaginario": 2.0}


@dataclass
class Lancamento:
    data: date
    descricao: str
    valor: float  # sempre positivo, gasto; o sinal de cada extrato entra na escrita


@dataclass
class Anomalia:
    tipo: str
    mes: str
    descricao: str
    valor: float
    explicacao: str


def _dia(mes: pd.Period, dia: int) -> date:
    return date(mes.year, mes.month, min(dia, monthrange(mes.year, mes.month)[1]))


def _compras_do_mes(sorteio: random.Random, mes: pd.Period) -> list[Lancamento]:
    compras = []
    for descricao, quantidade, media, desvio in COMPRAS_VARIAVEIS:
        if mes.month == 12:
            media *= MAIS_CAROS_EM_DEZEMBRO.get(descricao, 1)
        for _ in range(max(1, quantidade + sorteio.choice([-1, 0, 0, 1]))):
            valor = max(media * 0.4, sorteio.gauss(media, desvio))
            compras.append(Lancamento(_dia(mes, sorteio.randint(1, 28)), descricao, round(valor, 2)))
    if mes.month == 12:
        compras.append(Lancamento(_dia(mes, 18), "Shopee *Presentes", round(sorteio.uniform(380, 460), 2)))
    if mes.month == 1:
        compras.append(Lancamento(_dia(mes, 20), "Livraria Imaginaria", round(sorteio.uniform(260, 320), 2)))
    return compras


def _cartao(sorteio: random.Random, meses: list[pd.Period]) -> tuple[dict[pd.Period, list[Lancamento]], list[Anomalia]]:
    mes_reajuste, mes_nova, mes_delivery, mes_duplicada, mes_avulsa = (meses[-i] for i in (6, 4, 3, 2, 1))
    inicio_parcelas = meses[-5]
    cartao = {}
    for mes in meses:
        itens = _compras_do_mes(sorteio, mes)
        itens.append(Lancamento(_dia(mes, 5), "Netflix.com", 44.90))
        itens.append(Lancamento(_dia(mes, 27), "Spotify", 23.90 if mes >= mes_reajuste else 21.90))
        itens.append(Lancamento(_dia(mes, 3), "Academia Exemplo", 109.90))
        if mes >= mes_nova:
            itens.append(Lancamento(_dia(mes, 14), "ChatGPT Plus Exemplo", 104.90))
        parcela = (mes - inicio_parcelas).n + 1
        if 1 <= parcela <= 10:
            itens.append(Lancamento(_dia(mes, 8), f"Magalu Exemplo - Parcela {parcela}/10", 189.90))
        cartao[mes] = itens

    pedidos = [Lancamento(_dia(mes_delivery, sorteio.randint(1, 28)), "Ifood *Restaurante Modelo",
                          round(sorteio.uniform(55, 80), 2)) for _ in range(11)]
    cartao[mes_delivery] += pedidos
    duplicada = Lancamento(_dia(mes_duplicada, 16), "Posto Combustivel Ficticio", 172.35)
    cartao[mes_duplicada] += [duplicada, duplicada]
    avulsa = Lancamento(_dia(mes_avulsa, 21), "Kabum Exemplo", 2349.00)
    cartao[mes_avulsa].append(avulsa)

    anomalias = [
        Anomalia("reajuste", str(mes_reajuste), "Spotify", 2.00, "Assinatura subiu de R$ 21,90 para R$ 23,90."),
        Anomalia("nova_assinatura", str(mes_nova), "ChatGPT Plus Exemplo", 104.90, "Primeira cobrança."),
        Anomalia("categoria_acima", str(mes_delivery), "Alimentação", round(sum(p.valor for p in pedidos), 2),
                 "11 pedidos de delivery além do normal do mês."),
        Anomalia("duplicada", str(mes_duplicada), duplicada.descricao, duplicada.valor,
                 "Mesma compra, valor e dia cobrados duas vezes."),
        Anomalia("gasto_avulso", str(mes_avulsa), avulsa.descricao, avulsa.valor,
                 "Compra única muito acima do valor típico."),
    ]
    return cartao, anomalias


def _boletos(sorteio: random.Random, mes: pd.Period) -> list[Lancamento]:
    energia = sorteio.gauss(215 if mes.month in MESES_DE_CALOR else 140, 9)
    return [
        Lancamento(_dia(mes, 5), "ALUGUEL IMOBILIARIA FICTICIA", 1650.00),
        Lancamento(_dia(mes, 12), "INTERNET EXEMPLO TELECOM", 99.90),
        Lancamento(_dia(mes, 15), "COMPANHIA DE ENERGIA EXEMPLO", round(energia, 2)),
    ]


def _escrever_cartao(caminho: Path, itens: list[Lancamento], fatura_paga: float, dia_pagamento: date) -> None:
    linhas = [(i.data, i.descricao, i.valor) for i in itens]
    if fatura_paga:
        linhas.append((dia_pagamento, "Pagamento recebido", -fatura_paga))
    linhas.sort(key=lambda linha: linha[0])
    tabela = pd.DataFrame(linhas, columns=["date", "title", "amount"])
    tabela.to_csv(caminho, index=False, encoding="utf-8", float_format="%.2f")


def _escrever_conta(caminho: Path, sorteio: random.Random, mes: pd.Period, fatura_paga: float,
                    deposito: float = 0.0) -> None:
    linhas = [(_dia(mes, 1), SALARIO, "Transferência recebida pelo Pix - EMPRESA FICTICIA LTDA - "
               "00.000.000/0001-00 - BANCO EXEMPLO (0001) Agência: 1 Conta: 12345-6")]
    linhas += [(b.data, -b.valor, f"Pagamento de boleto efetuado - {b.descricao}") for b in _boletos(sorteio, mes)]
    if fatura_paga:
        linhas.append((_dia(mes, DIA_FATURA), -fatura_paga, "Pagamento de fatura"))
    if deposito:
        linhas.append((_dia(mes, 25), deposito, "Transferência recebida pelo Pix - PADARIA IMAGINARIA LTDA - "
                       "00.000.000/0001-00 - BANCO EXEMPLO (0001) Agência: 1 Conta: 12345-6"))
    linhas.sort(key=lambda linha: linha[0])
    tabela = pd.DataFrame(
        [(f"{data:%d/%m/%Y}", valor, str(uuid.UUID(int=sorteio.getrandbits(128))), descricao)
         for data, valor, descricao in linhas],
        columns=["Data", "Valor", "Identificador", "Descrição"])
    tabela.to_csv(caminho, index=False, encoding="utf-8", float_format="%.2f")


def gerar_extratos(pasta: Path, ultimo_mes: str = ULTIMO_MES, semente: int = SEMENTE) -> list[Anomalia]:
    """Mesma semente, mesmos arquivos. A fatura de um mês é paga no mês seguinte."""
    pasta.mkdir(parents=True, exist_ok=True)
    sorteio = random.Random(semente)
    meses = list(pd.period_range(end=pd.Period(ultimo_mes, freq="M"), periods=MESES, freq="M"))
    cartao, anomalias = _cartao(sorteio, meses)
    fatura = 0.0
    for mes in meses:
        _escrever_cartao(pasta / f"nubank_cartao_{mes}.csv", cartao[mes], fatura, _dia(mes, DIA_FATURA))
        _escrever_conta(pasta / f"nubank_conta_{mes}.csv", sorteio, mes, fatura,
                        DEPOSITO_PADARIA if mes == meses[-1] else 0.0)
        fatura = round(sum(i.valor for i in cartao[mes]), 2)
    return anomalias


def _gerar_trabalhos(caminho_banco: Path, ultimo_mes: str) -> None:
    for trabalho, cliente, valor, depois, dia, recebido in TRABALHOS:
        mes = pd.Period(ultimo_mes, freq="M") + depois
        previsto = _dia(mes, dia).isoformat() if dia else str(mes)
        id_recebimento = recebimentos.criar(caminho_banco, trabalho, cliente, valor, previsto)
        if recebido:
            recebimentos.marcar_recebido(caminho_banco, id_recebimento, previsto, None)


def gerar_demo(pasta: Path = PASTA_DEMO, ultimo_mes: str = ULTIMO_MES, semente: int = SEMENTE) -> int:
    """Recria a demo do zero e devolve quantos lançamentos ela tem."""
    config = config_demo(pasta)
    extratos = pasta / "extratos"
    for antigo in (config.caminho_banco, config.caminho_rotulados, *extratos.glob("nubank_*.csv")):
        antigo.unlink(missing_ok=True)

    anomalias = gerar_extratos(extratos, ultimo_mes, semente)
    (pasta / "gabarito.json").write_text(
        json.dumps([asdict(a) for a in anomalias], ensure_ascii=False, indent=2), encoding="utf-8")
    novas, _ = banco.salvar_transacoes(config.caminho_banco, aplicar_regras(ler_varios(extratos)))
    _gerar_trabalhos(config.caminho_banco, ultimo_mes)
    return novas


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Gera os dados falsos da demo.")
    parser.add_argument("--ultimo-mes", default=ULTIMO_MES, help="AAAA-MM")
    parser.add_argument("--semente", type=int, default=SEMENTE)
    args = parser.parse_args(argv)
    total = gerar_demo(ultimo_mes=args.ultimo_mes, semente=args.semente)
    print(f"{total} lançamentos falsos em {PASTA_DEMO}")


if __name__ == "__main__":
    main()
