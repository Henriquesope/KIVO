import json
import logging
import os
from pathlib import Path

import pandas as pd
from google import genai
from google.genai import types

from src.caminhos import DADOS
from src.dominio.regras import CATEGORIAS, OUTROS, normalizar

CACHE_PADRAO = DADOS / "cache_gemini.json"
MODELO_PADRAO = "gemini-3.8-flash"
TAMANHO_LOTE = 50
TEMPO_LIMITE_MS = 30_000

log = logging.getLogger(__name__)

# Cada descrição vai numerada e volta pelo número: o modelo não precisa repetir o texto.
ESQUEMA_RESPOSTA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "categoria": {"type": "string", "enum": CATEGORIAS},
        },
        "required": ["id", "categoria"],
    },
}

PROMPT = """Você classifica gastos de extratos bancários brasileiros.
Para cada descrição abaixo, escolha exatamente uma categoria desta lista: {categorias}.
Use "Outros" quando não der para saber com segurança.
Responda com um item por descrição, usando o número dela como id.

Descrições:
{descricoes}"""


def criar_cliente() -> genai.Client | None:
    """Cliente do Gemini se houver GEMINI_API_KEY; sem chave, o Gemini fica desligado."""
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    # Sem limite, um Gemini lento deixaria o envio do extrato esperando sem fim.
    opcoes = types.HttpOptions(timeout=TEMPO_LIMITE_MS)
    return genai.Client(api_key=chave, http_options=opcoes) if chave else None


def carregar_cache(caminho=CACHE_PADRAO) -> dict[str, str]:
    caminho = Path(caminho)
    if not caminho.exists():
        return {}
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        log.warning("Cache do Gemini corrompido em %s; começando um novo.", caminho)
        return {}


def _salvar_cache(cache: dict[str, str], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _perguntar(cliente, modelo: str, descricoes: list[str]) -> dict[int, str]:
    lista = "\n".join(f"{i}. {descricao}" for i, descricao in enumerate(descricoes))
    resposta = cliente.models.generate_content(
        model=modelo,
        contents=PROMPT.format(categorias=", ".join(CATEGORIAS), descricoes=lista),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=ESQUEMA_RESPOSTA,
            temperature=0,
        ),
    )
    return {int(item["id"]): item["categoria"] for item in json.loads(resposta.text)}


def classificar_com_gemini(
    df: pd.DataFrame,
    cliente,
    caminho_cache=CACHE_PADRAO,
    modelo: str | None = None,
    tamanho_lote: int = TAMANHO_LOTE,
) -> pd.DataFrame:
    """Recebe o DataFrame já classificado; só pergunta ao Gemini o que ainda está em Outros."""
    df = df.copy()
    outros = df["categoria"] == OUTROS
    if cliente is None or not outros.any():
        return df

    modelo = modelo or os.environ.get("GEMINI_MODELO", "").strip() or MODELO_PADRAO
    caminho_cache = Path(caminho_cache)
    cache = carregar_cache(caminho_cache)
    chaves = df.loc[outros, "descricao"].map(normalizar)

    pendentes: dict[str, str] = {}
    for chave, descricao in zip(chaves, df.loc[outros, "descricao"]):
        if chave not in cache and chave not in pendentes:
            pendentes[chave] = descricao

    lotes = list(pendentes.items())
    for inicio in range(0, len(lotes), tamanho_lote):
        lote = lotes[inicio:inicio + tamanho_lote]
        try:
            respostas = _perguntar(cliente, modelo, [descricao for _, descricao in lote])
        except Exception as erro:  # rede, cota, resposta fora do formato: o envio do extrato não pode falhar
            log.warning("Gemini falhou num lote de %d descrições: %s", len(lote), erro)
            continue
        for posicao, (chave, _) in enumerate(lote):
            categoria = respostas.get(posicao)
            if categoria in CATEGORIAS:
                cache[chave] = categoria

    if pendentes:
        _salvar_cache(cache, caminho_cache)
    df.loc[outros, "categoria"] = [cache.get(chave, OUTROS) for chave in chaves]
    return df
