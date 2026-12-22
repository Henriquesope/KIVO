from dotenv import load_dotenv

from src.caminhos import BACKEND
from src.mcp_gmail.servidor import criar_servidor
from src.servicos.contas import config_do_mcp

load_dotenv(BACKEND / ".env")
criar_servidor(config_do_mcp()).run()  # stdio
