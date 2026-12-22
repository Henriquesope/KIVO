from dataclasses import dataclass
from typing import Literal, get_args

from src.dominio.analise import reais

Renda = Literal["salario", "conta_propria", "os_dois", "estudante"]
Objetivo = Literal["gastar_menos", "guardar", "organizar"]

_RENDA = dict(zip(get_args(Renda), (
    "recebe salário", "trabalha por conta própria", "recebe salário e também trabalha por conta própria",
    "é estudante")))
_OBJETIVO = dict(zip(get_args(Objetivo), ("gastar menos", "guardar dinheiro", "organizar as contas")))


@dataclass(frozen=True)
class Perfil:
    """O que a pessoa contou no cadastro. Tudo é opcional: vazio quer dizer que ela preferiu não dizer."""

    renda: Renda | None = None
    renda_mensal: float | None = None
    limite_mensal: float | None = None
    objetivo: Objetivo | None = None

    def descrever(self) -> str:
        """Para o chat. Só opções fixas e números entram: não há texto livre, nome nem e-mail."""
        partes = []
        if self.renda:
            partes.append(f"a pessoa {_RENDA[self.renda]}")
        if self.renda_mensal:
            partes.append(f"costumam entrar {reais(self.renda_mensal)} por mês")
        if self.limite_mensal:
            partes.append(f"o limite de gasto dela é {reais(self.limite_mensal)} por mês")
        if self.objetivo:
            partes.append(f"o objetivo dela é {_OBJETIVO[self.objetivo]}")
        return "; ".join(partes)
