"""Grava index.html em MP4, quadro a quadro: python docs/apresentacao/gravar.py

Precisa do Chrome e do ffmpeg instalados. Use o Python de backend/.venv (já tem websockets).
Só alguns instantes, em PNG: python docs/apresentacao/gravar.py --quadros PASTA 0 6.5 12
"""
import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import websockets

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / "kivo-apresentacao.mp4"
CHROME = shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FPS, DURACAO, ABAS = 30, 28.5, 4


async def _aba(porta: int, tarefas: list[tuple[float, Path]]) -> None:
    pedido = urllib.request.Request(f"http://127.0.0.1:{porta}/json/new?about:blank", method="PUT")
    aba = json.load(urllib.request.urlopen(pedido))
    async with websockets.connect(aba["webSocketDebuggerUrl"], max_size=None) as ws:
        numero = 0

        async def manda(metodo: str, **parametros) -> dict:
            nonlocal numero
            numero += 1
            await ws.send(json.dumps({"id": numero, "method": metodo, "params": parametros}))
            while True:
                resposta = json.loads(await ws.recv())
                if resposta.get("id") == numero:
                    if "error" in resposta or "exceptionDetails" in resposta["result"]:
                        raise RuntimeError(resposta)
                    return resposta["result"]

        await manda("Emulation.setDeviceMetricsOverride", width=1080, height=1350, deviceScaleFactor=1, mobile=False)
        await manda("Page.navigate", url=(AQUI / "index.html").as_uri() + "?gravar")
        await asyncio.sleep(1)
        for instante, destino in tarefas:
            await manda("Runtime.evaluate", expression=f"desenhar({instante})")
            foto = await manda("Page.captureScreenshot", format="png", optimizeForSpeed=True)
            destino.write_bytes(base64.b64decode(foto["data"]))


async def fotografar(tarefas: list[tuple[float, Path]]) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
        chrome = subprocess.Popen(
            [CHROME, "--headless=new", "--remote-debugging-port=0", "--hide-scrollbars",
             f"--user-data-dir={perfil}", "about:blank"], stderr=subprocess.DEVNULL)
        try:
            arquivo = Path(perfil) / "DevToolsActivePort"
            for _ in range(100):
                if arquivo.exists() and arquivo.read_text().strip():
                    break
                await asyncio.sleep(0.1)
            porta = int(arquivo.read_text().split()[0])
            await asyncio.gather(*(_aba(porta, tarefas[i::ABAS]) for i in range(ABAS) if tarefas[i::ABAS]))
        finally:
            chrome.terminate()
            chrome.wait()


def gravar() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
        quadros = [(n / FPS, Path(pasta) / f"{n:05}.png") for n in range(int(DURACAO * FPS))]
        asyncio.run(asyncio.wait_for(fotografar(quadros), 300))
        print(f"{len(quadros)} quadros prontos, montando o vídeo", flush=True)
        # yuv420p e faststart: é o que o LinkedIn e os celulares aceitam sem reconverter.
        subprocess.run(
            ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{pasta}/%05d.png",
             "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "16",
             "-preset", "medium", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-movflags", "+faststart", str(SAIDA)],
            check=True, stdin=subprocess.DEVNULL, timeout=300)
    print(SAIDA)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--quadros"]:
        destino = Path(sys.argv[2])
        destino.mkdir(parents=True, exist_ok=True)
        asyncio.run(fotografar([(float(t), destino / f"{float(t):05.2f}.png") for t in sys.argv[3:]]))
    else:
        gravar()
