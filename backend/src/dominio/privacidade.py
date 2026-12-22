"""Troca o nome de quem está do outro lado de um Pix, e o dos clientes, por um apelido antes de o texto ir para uma IA."""
import hashlib
import re

from src.dominio.regras import normalizar

PADRAO_PIX = re.compile(r"^(Pix (?:enviado|recebido)) - (.+)$")


def _apelido(nome: str) -> str:
    return "Pessoa-" + hashlib.sha256(normalizar(nome).encode()).hexdigest()[:6]


class Mascara:
    def __init__(self, descricoes=(), clientes=()):
        nomes = {m.group(2).strip() for d in descricoes if (m := PADRAO_PIX.match(d))} | set(clientes)
        self._por_apelido = {_apelido(n): n for n in nomes}
        # Do maior para o menor: "Ana Maria" antes de "Ana".
        ordem = sorted(nomes, key=len, reverse=True)
        self._padrao = re.compile("|".join(rf"\b{re.escape(n)}\b" for n in ordem), re.IGNORECASE) if ordem else None

    def ocultar(self, valor):
        """Aceita texto, dict ou lista, em qualquer profundidade."""
        if isinstance(valor, str):
            return self._padrao.sub(lambda m: _apelido(m.group(0)), valor) if self._padrao else valor
        if isinstance(valor, dict):
            return {chave: self.ocultar(v) for chave, v in valor.items()}
        if isinstance(valor, list):
            return [self.ocultar(v) for v in valor]
        return valor

    def revelar(self, texto: str) -> str:
        return re.sub(r"Pessoa-[0-9a-f]{6}", lambda m: self._por_apelido.get(m.group(0), m.group(0)), texto)
