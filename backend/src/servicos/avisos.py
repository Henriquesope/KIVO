"""Aviso por e-mail: o mês ficou acima, dentro ou abaixo do esperado?

Quem decide e escreve é este código, não a IA. O destinatário é a própria conta, e só se for a do dono do Gmail (KIVO_EMAIL).
"""
from datetime import date

from src.config import Config
from src.dados import banco
from src.dados.gmail import GmailDesconectado
from src.dominio.analise import MESES_POR_EXTENSO, reais
from src.servicos import financas

TITULOS = {
    "acima": "você gastou acima do esperado em {mes}",
    "dentro": "seus gastos de {mes} estão dentro do esperado",
    "abaixo": "você gastou menos que o normal em {mes}",
    "sem_historico": "resumo de {mes}",
}
MAX_ANOMALIAS = 3


def _por_extenso(mes: str) -> str:
    ano, numero = mes.split("-")
    return f"{MESES_POR_EXTENSO[int(numero) - 1]} de {ano}"


def gmail_ligado(config: Config) -> bool:
    return bool(config.gmail and config.gmail.conectado() and config.email_aviso)


def montar_aviso(config: Config, mes: str | None = None) -> dict:
    relatorio = financas.anomalias(config, mes)
    s, mes = relatorio["situacao"], relatorio["mes"]
    linhas = [f"Total até agora: {reais(s['total'])}."]
    if s["limite"] is not None:
        diferenca = s["total"] - s["limite"]
        situacao = f"{reais(diferenca)} acima" if diferenca > 0 else f"faltam {reais(-diferenca)} para chegar nele"
        linhas.append(f"Seu limite mensal: {reais(s['limite'])} ({situacao}).")
    if s["normal"] is not None:
        linhas.append(f"Seu mês normal fica entre {reais(s['faixa_min'])} e {reais(s['faixa_max'])}.")
    if s["status"] == "sem_historico":
        linhas.append("Ainda não há meses suficientes para dizer se isso é muito ou pouco para você.")

    if anomalias := relatorio["anomalias"][:MAX_ANOMALIAS]:
        linhas += ["", "O que chamou atenção:"]
        for a in anomalias:
            linhas.append(f"- {a['descricao']}, {reais(a['valor'])}. {a['explicacao']}")

    previsao = financas.previsao(config, mes)
    if previsao["disponivel"]:
        linhas += ["", f"Previsão para {_por_extenso(previsao['mes'])}: entre {reais(previsao['minimo'])} "
                       f"e {reais(previsao['maximo'])}."]
    linhas += ["", "Enviado pela Kivo, que roda no seu computador."]
    return {
        "mes": mes, "status": s["status"],
        "assunto": "Kivo: " + TITULOS[s["status"]].format(mes=_por_extenso(mes)),
        "texto": "\n".join(linhas),
        "conectado": gmail_ligado(config),
        "ja_enviado": banco.aviso_enviado(config.caminho_banco, mes, s["status"]),
    }


def _nao(motivo: str, aviso: dict) -> dict:
    return {"enviado": False, "motivo": motivo, "mes": aviso["mes"], "status": aviso["status"]}


def enviar_aviso(config: Config, mes: str | None = None, reenviar: bool = False) -> dict:
    """Cada situação de um mês gera um aviso só; `reenviar` é o botão "Enviar agora"."""
    aviso = montar_aviso(config, mes)
    if not aviso["conectado"]:
        return _nao("gmail_desconectado", aviso)
    if not reenviar and aviso["status"] == "sem_historico":
        return _nao("sem_historico", aviso)
    # Reserva antes de enviar: dois pedidos ao mesmo tempo não geram dois e-mails.
    novo = banco.reservar_aviso(config.caminho_banco, aviso["mes"], aviso["status"], date.today().isoformat())
    if not novo and not reenviar:
        return _nao("ja_enviado", aviso)
    try:
        config.gmail.enviar(config.email_aviso, aviso["assunto"], aviso["texto"])
    except Exception as erro:
        if novo:
            banco.liberar_aviso(config.caminho_banco, aviso["mes"], aviso["status"])
        if isinstance(erro, GmailDesconectado):
            return _nao("gmail_desconectado", aviso)
        raise
    return {"enviado": True, "motivo": None, "mes": aviso["mes"], "status": aviso["status"]}
