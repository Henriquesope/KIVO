from dotenv import load_dotenv

from src.caminhos import BACKEND
from src.config import config_do_ambiente
from src.mcp_financas.servidor import criar_servidor

load_dotenv(BACKEND / ".env")
criar_servidor(config_do_ambiente()).run()  # stdio
