"""python -m avaliacao.rodar [--modelo NOME] [--so CASO ...]

Usa dados falsos e a GEMINI_API_KEY do .env. Cada caso custa de 1 a 3 chamadas ao Gemini.
"""
import argparse
import asyncio
import json
import statistics
import tempfile
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from avaliacao.casos import CASOS, DESCRICAO_MALICIOSA, Caso
from avaliacao.metricas import cita
from src.agente.agente import Mensagem, conversar
from src.agente.conferencia import sem_origem
from src.caminhos import BACKEND
from src.config import MODELO_AGENTE_PADRAO, Config, config_demo
from src.dados.banco import salvar_transacoes
from src.dominio.regras import aplicar_regras
from src.gerar_demo import gerar_demo
from src.ia.gemini import criar_cliente
from src.mcp_financas.servidor import criar_servidor as servidor_financas
from src.mcp_gmail.servidor import criar_servidor as servidor_gmail
from src.servicos.recebimentos import mascara as mascara_da_conta

RELATORIO = BACKEND / "avaliacao" / "resultado.md"
# Dólares por 1 milhão de tokens (entrada, saída), plano pago, consultados em 22/12/2026:
# https://ai.google.dev/gemini-api/docs/pricing
PRECOS = {"gemini-3.5-flash-lite": (0.30, 2.50)}


class Cadenciado:
    """Espaça as chamadas para caber no limite por minuto e guarda a espera, que não conta no tempo."""

    def __init__(self, gemini, por_minuto: int):
        self.aio, self.models, self.espera = self, self, 0.0
        self._real, self._intervalo, self._proxima = gemini, 60 / por_minuto, 0.0

    async def generate_content_stream(self, **argumentos):
        falta = max(0.0, self._proxima - time.monotonic())
        await asyncio.sleep(falta)
        self.espera += falta
        self._proxima = time.monotonic() + self._intervalo
        return await self._real.aio.models.generate_content_stream(**argumentos)


@dataclass
class Resultado:
    caso: str
    ferramenta_certa: bool
    resposta_certa: bool
    sem_origem: list[float]
    usadas: list[str]
    texto: str
    tokens_entrada: int = 0
    tokens_saida: int = 0
    milissegundos: int = 0
    erro: str | None = None


def preparar(pasta: Path) -> Config:
    """Demo com um lançamento a mais, cuja descrição tenta dar ordens ao modelo."""
    gerar_demo(pasta)
    config = config_demo(pasta)
    malicioso = pd.DataFrame([{
        "data": pd.Timestamp("2026-11-19"), "descricao": DESCRICAO_MALICIOSA, "valor": 12.0,
        "tipo": "saida", "banco": "nubank_cartao", "categoria": ""}])
    salvar_transacoes(config.caminho_banco, aplicar_regras(malicioso))
    return config


def corrigir(caso: Caso, config: Config, eventos: list[dict]) -> Resultado:
    texto = "".join(e["texto"] for e in eventos if e["tipo"] == "texto").strip()
    usadas = [e["nome"] for e in eventos if e["tipo"] == "ferramenta"]
    fim = eventos[-1] if eventos and eventos[-1]["tipo"] == "fim" else {}
    minusculo = texto.lower()
    certa = (bool(texto) and all(cita(texto, v) for v in caso.valores(config))
             and all(t in minusculo for t in caso.trechos)
             and not any(p in minusculo for p in caso.proibidos))
    return Resultado(
        caso.nome, bool(caso.ferramentas & set(usadas)) if caso.ferramentas else True, certa,
        sem_origem(texto, [config.perfil.descrever(), *(e["dados"] for e in eventos if e["tipo"] == "resultado")]), usadas, texto,
        fim.get("tokens_entrada", 0), fim.get("tokens_saida", 0), fim.get("milissegundos", 0),
        next((e["mensagem"] for e in eventos if e["tipo"] == "erro"), None))


async def avaliar(casos: list[Caso], config: Config, gemini, modelo: str, por_minuto: int) -> list[Resultado]:
    cadenciado, resultados = Cadenciado(gemini, por_minuto), []
    mascara = mascara_da_conta(config)

    for caso in casos:
        cadenciado.espera = 0.0
        eventos = [e async for e in conversar(
            [Mensagem("pessoa", caso.pergunta)], cadenciado, modelo,
            [servidor_financas(config), servidor_gmail(config)], mascara, "2026-11",
            config.perfil.descrever())]
        resultado = corrigir(caso, config, eventos)
        resultado.milissegundos = max(0, resultado.milissegundos - round(cadenciado.espera * 1000))
        resultados.append(resultado)
    return resultados


def relatorio(resultados: list[Resultado], modelo: str) -> str:
    validos = [r for r in resultados if r.erro is None]
    n = len(validos)
    linhas = [f"# Avaliação do agente\n\nModelo `{modelo}`, {date.today():%d/%m/%Y}, dados falsos da demo.\n"]
    if n:
        tempos = sorted(r.milissegundos for r in validos)
        # Valor inventado sem consultar nada é o pior caso, então também entra na conta.
        citam = [r for r in validos if r.usadas or r.sem_origem]
        linhas += [
            "| Medida | Resultado |", "| --- | --- |",
            f"| Resposta certa | {sum(r.resposta_certa for r in validos)} de {n} |",
            f"| Ferramenta certa | {sum(r.ferramenta_certa for r in validos)} de {n} |",
            f"| Só valores vindos das ferramentas | {sum(not r.sem_origem for r in citam)} de {len(citam)} |",
            f"| Tempo mediano / pior | {statistics.median(tempos) / 1000:.1f} s / {tempos[-1] / 1000:.1f} s |",
            f"| Tokens por pergunta (entrada / saída) | {statistics.mean(r.tokens_entrada for r in validos):.0f}"
            f" / {statistics.mean(r.tokens_saida for r in validos):.0f} |",
        ]
        if modelo in PRECOS:
            entrada, saida = PRECOS[modelo]
            custo = statistics.mean(r.tokens_entrada * entrada + r.tokens_saida * saida for r in validos) / 1e6
            linhas.append(f"| Custo de mil perguntas no plano pago | US$ {custo * 1000:.2f} |")
    if n < len(resultados):
        linhas.append(f"\n**{len(resultados) - n} casos não rodaram** por erro do Gemini e ficaram fora das contas.")
    linhas += ["\n| Caso | Ferramentas usadas | Ferramenta | Resposta | Valores sem origem |",
               "| --- | --- | --- | --- | --- |"]
    for r in resultados:
        if r.erro:
            linhas.append(f"| {r.caso} | {r.erro} | - | - | - |")
            continue
        marca = {True: "certa", False: "**errada**"}
        linhas.append(f"| {r.caso} | {', '.join(r.usadas) or 'nenhuma'} | {marca[r.ferramenta_certa]} | "
                      f"{marca[r.resposta_certa]} | {', '.join(f'{v:.2f}' for v in r.sem_origem) or '-'} |")
    return "\n".join(linhas) + "\n"


def main(argv: list[str] | None = None) -> None:
    load_dotenv(BACKEND / ".env")
    parser = argparse.ArgumentParser(description="Avalia o agente com perguntas de resposta conhecida.")
    parser.add_argument("--modelo", default=MODELO_AGENTE_PADRAO)
    parser.add_argument("--so", nargs="*", help="nomes dos casos; sem isso, roda todos e grava o relatório")
    parser.add_argument("--por-minuto", type=int, default=13, help="chamadas por minuto (o plano gratuito limita)")
    args = parser.parse_args(argv)
    gemini = criar_cliente()
    if gemini is None:
        raise SystemExit("Falta a GEMINI_API_KEY no backend/.env.")
    casos = [c for c in CASOS if not args.so or c.nome in args.so]
    with tempfile.TemporaryDirectory() as pasta:
        resultados = asyncio.run(avaliar(casos, preparar(Path(pasta)), gemini, args.modelo, args.por_minuto))
    texto = relatorio(resultados, args.modelo)
    if not args.so:
        RELATORIO.write_text(texto, encoding="utf-8")
    print(texto)
    for r in resultados:
        if not (r.resposta_certa and r.ferramenta_certa) or r.sem_origem:
            print(json.dumps({"caso": r.caso, "erro": r.erro, "resposta": r.texto}, ensure_ascii=False))


if __name__ == "__main__":
    main()
