"""Envio pelo Gmail da própria pessoa. Para autorizar: python -m src.dados.gmail

A permissão pedida é só gmail.send: a Kivo não consegue ler nem apagar e-mails.
"""
import base64
import logging
from email.message import EmailMessage
from pathlib import Path

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.caminhos import DADOS

ESCOPOS = ["https://www.googleapis.com/auth/gmail.send"]
CREDENCIAIS_PADRAO = DADOS / "credenciais_gmail.json"
TOKEN_PADRAO = DADOS / "token_gmail.json"

log = logging.getLogger(__name__)


class GmailDesconectado(Exception):
    pass


class Gmail:
    def __init__(self, caminho_token: Path = TOKEN_PADRAO):
        self._caminho_token = Path(caminho_token)

    def conectado(self) -> bool:
        return self._caminho_token.exists()

    def _credenciais(self) -> Credentials:
        if not self.conectado():
            raise GmailDesconectado("Gmail não conectado. Rode: python -m src.dados.gmail")
        credenciais = Credentials.from_authorized_user_file(self._caminho_token, ESCOPOS)
        if not credenciais.valid:
            try:
                credenciais.refresh(Request())
            except GoogleAuthError as erro:
                raise GmailDesconectado("A autorização do Gmail venceu. Rode: python -m src.dados.gmail") from erro
            self._caminho_token.write_text(credenciais.to_json(), encoding="utf-8")
        return credenciais

    def enviar(self, para: str, assunto: str, texto: str) -> None:
        mensagem = EmailMessage()
        mensagem["To"], mensagem["Subject"] = para, assunto
        mensagem.set_content(texto)
        corpo = {"raw": base64.urlsafe_b64encode(mensagem.as_bytes()).decode()}
        servico = build("gmail", "v1", credentials=self._credenciais(), cache_discovery=False)
        servico.users().messages().send(userId="me", body=corpo).execute()


def autorizar(caminho_credenciais: Path = CREDENCIAIS_PADRAO, caminho_token: Path = TOKEN_PADRAO) -> None:
    if not Path(caminho_credenciais).exists():
        raise SystemExit(
            f"Falta {caminho_credenciais}.\nBaixe o JSON do cliente OAuth do tipo 'App para computador' no "
            "Google Cloud e salve com esse nome. O passo a passo está no README.")
    credenciais = InstalledAppFlow.from_client_secrets_file(caminho_credenciais, ESCOPOS).run_local_server(port=0)
    Path(caminho_token).write_text(credenciais.to_json(), encoding="utf-8")
    print("Gmail conectado. A Kivo só pode enviar mensagens.")


if __name__ == "__main__":
    autorizar()
