"""Confere os valores em reais que o modelo escreveu contra o que as ferramentas devolveram."""
import re
from typing import Any

PADRAO_REAIS = re.compile(r"R\$\s*(-?\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|-?\d+(?:,\d{1,2})?)")


def valores_em_reais(texto: str) -> list[tuple[float, float]]:
    """(valor, tolerância). "R$ 5.366" sem centavos vale como arredondamento."""
    return [(abs(float(v.replace(".", "").replace(",", "."))), 0.011 if "," in v else 1.0)
            for v in PADRAO_REAIS.findall(texto.replace("**", ""))]


def _numeros(dado: Any) -> set[float]:
    if isinstance(dado, bool):
        return set()
    if isinstance(dado, (int, float)):
        return {abs(float(dado))}
    if isinstance(dado, str):
        return {v for v, _ in valores_em_reais(dado)}
    if isinstance(dado, dict):
        dado = list(dado.values())
    if isinstance(dado, list):
        return set().union(*map(_numeros, dado)) if dado else set()
    return set()


def sem_origem(texto: str, resultados: list[Any]) -> list[float]:
    """Valores da resposta que nenhuma ferramenta devolveu: inventados ou calculados pelo modelo."""
    vistos = _numeros(resultados)
    return [v for v, t in valores_em_reais(texto) if not any(abs(v - n) <= t for n in vistos)]
