import re
import unicodedata

import pandas as pd

OUTROS = "Outros"

# Palavras podem ter acento e maiúsculas: são normalizadas antes de comparar.
REGRAS = {
    "Transferências": [
        "pagamento de fatura", "pagamento recebido", "pix enviado", "pix recebido",
        "transferência pix", "transferência", "ted",
    ],
    "Alimentação": [
        "ifood", "uber eats", "rappi", "restaurante", "padaria", "lanchonete", "pizzaria",
        "hamburgueria", "cafeteria", "mcdonalds", "burger king",
    ],
    "Mercado": [
        "supermercado", "mercado", "mercadinho", "carrefour", "assaí", "atacadão",
        "pão de açúcar", "hortifruti", "açougue",
    ],
    "Transporte": [
        "uber", "99", "99app", "cabify", "posto", "combustível", "metrô", "ônibus",
        "estacionamento", "ipiranga", "shell",
    ],
    "Moradia": ["aluguel", "condomínio", "iptu"],
    "Contas e Serviços": [
        "enel", "sabesp", "vivo", "claro", "tim", "internet", "telecom", "energia",
        "água", "esgoto", "luz", "gás",
    ],
    "Assinaturas": [
        "netflix", "spotify", "chatgpt", "openai", "disney", "hbo", "globoplay", "deezer",
        "amazon prime", "prime video", "youtube premium",
    ],
    "Saúde": [
        "farmácia", "drogaria", "drogasil", "droga raia", "academia", "smart fit",
        "clínica", "hospital", "laboratório", "dentista",
    ],
    "Educação": ["fiap", "alura", "udemy", "coursera", "livraria", "curso", "escola", "faculdade"],
    "Lazer": ["cinema", "steam", "show", "ingresso", "sympla", "teatro", "playstation", "xbox"],
    "Compras": [
        "mercado livre", "shopee", "amazon", "magalu", "magazine luiza", "aliexpress",
        "shein", "americanas", "kabum",
    ],
}

CATEGORIAS = [*REGRAS, OUTROS]

PADRAO_PARCELA = re.compile(r"parcela\s*(\d+)\s*/\s*(\d+)", re.IGNORECASE)


def extrair_parcela(descricao: str) -> tuple[int | None, int | None]:
    achado = PADRAO_PARCELA.search(descricao)
    if not achado:
        return None, None
    return int(achado.group(1)), int(achado.group(2))


def normalizar(descricao: str) -> str:
    texto = PADRAO_PARCELA.sub(" ", descricao)
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9]+", " ", texto.lower())
    return texto.strip()


def _compilar_regras() -> list[tuple[re.Pattern, str]]:
    # Transferências vêm antes de tudo para "pagamento de fatura" nunca virar gasto.
    # No resto, a palavra mais longa ganha: "mercado livre" antes de "mercado", "uber eats" antes de "uber".
    transferencias = [(p, "Transferências") for p in REGRAS["Transferências"]]
    resto = [(p, cat) for cat, palavras in REGRAS.items() if cat != "Transferências" for p in palavras]
    resto.sort(key=lambda par: len(normalizar(par[0])), reverse=True)
    return [
        (re.compile(rf"\b{re.escape(normalizar(palavra))}\b"), categoria)
        for palavra, categoria in transferencias + resto
    ]


_REGRAS_COMPILADAS = _compilar_regras()


def classificar(descricao: str) -> str:
    texto = normalizar(descricao)
    for padrao, categoria in _REGRAS_COMPILADAS:
        if padrao.search(texto):
            return categoria
    return OUTROS


def aplicar_regras(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["categoria"] = df["descricao"].map(classificar)
    parcelas = df["descricao"].map(extrair_parcela)
    df["parcela_atual"] = pd.array([p[0] for p in parcelas], dtype="Int64")
    df["parcela_total"] = pd.array([p[1] for p in parcelas], dtype="Int64")
    return df


def resumo_outros(df: pd.DataFrame) -> dict:
    saidas = df[df["tipo"] == "saida"]
    quantidade = int((saidas["categoria"] == OUTROS).sum())
    total = len(saidas)
    percentual = 100 * quantidade / total if total else 0.0
    return {"quantidade": quantidade, "total_saidas": total, "percentual": percentual}
