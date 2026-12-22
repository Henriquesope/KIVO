from fastapi import APIRouter, File, HTTPException, UploadFile

from src.dados import banco
from src.dados.leitor import ler_bytes
from src.esquemas import ResultadoEnvio
from src.ia.classificador import classificar_extrato
from src.rotas.comum import ConfigApp

rotas = APIRouter(tags=["extratos"])


@rotas.post("/extratos", response_model=ResultadoEnvio, status_code=201)
def enviar_extrato(config: ConfigApp, arquivo: UploadFile = File(..., description="CSV exportado do banco")):
    """Lê o CSV, detecta o banco, classifica e salva. Lançamentos já salvos são ignorados."""
    try:
        df = ler_bytes(arquivo.file.read())
    except (ValueError, KeyError) as erro:
        raise HTTPException(400, f"Não consegui ler {arquivo.filename}: {erro}")
    if df.empty:
        raise HTTPException(400, f"{arquivo.filename} não tem nenhum lançamento.")
    classificado = classificar_extrato(
        df, config.caminho_modelo, config.cliente_gemini, config.caminho_cache_gemini)
    novas, repetidas = banco.salvar_transacoes(config.caminho_banco, classificado)
    return ResultadoEnvio(
        arquivo=arquivo.filename, banco=df["banco"].iloc[0], linhas=len(df), novas=novas, repetidas=repetidas)
