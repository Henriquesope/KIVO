from src.agente.conferencia import valores_em_reais


def cita(texto: str, esperado: float) -> bool:
    return any(abs(v - abs(esperado)) <= t for v, t in valores_em_reais(texto))
