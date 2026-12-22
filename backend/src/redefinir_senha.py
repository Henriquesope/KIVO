"""Para quem esqueceu a senha: python -m src.redefinir_senha EMAIL"""
import sys
from getpass import getpass

from src.config import config_do_ambiente
from src.servicos.contas import redefinir_senha


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python -m src.redefinir_senha EMAIL")
    nova = getpass("Senha nova: ")
    if getpass("Repita a senha: ") != nova:
        raise SystemExit("As senhas são diferentes.")
    try:
        redefinir_senha(config_do_ambiente(), sys.argv[1], nova)
    except ValueError as erro:
        raise SystemExit(str(erro))
    print("Senha trocada. As sessões abertas foram encerradas.")


if __name__ == "__main__":
    main()
