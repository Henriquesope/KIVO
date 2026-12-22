import os
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
# KIVO_DADOS troca a pasta inteira, para testar o app sem encostar nos dados de verdade.
DADOS = Path(os.environ.get("KIVO_DADOS") or BACKEND / "data")
