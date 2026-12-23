"""Gera as falas do vídeo de férias com a voz da Nina (mesma voz e estilo de src/tts.py)."""
import asyncio, json, sys
from pathlib import Path
import edge_tts
sys.path.insert(0, "src")
import tts
D = Path("voz_ferias"); V = "pt-BR-ThalitaMultilingualNeural"; R, P = tts.ESTILO[V]

async def main():
    tempos = {}
    for nome, texto in json.loads((D / "falas.json").read_text()):
        for t in range(4):
            try:
                audio, w = b"", []
                async for c in edge_tts.Communicate(texto, V, rate=R, pitch=P, boundary="WordBoundary").stream():
                    if c["type"] == "audio": audio += c["data"]
                    elif c["type"] == "WordBoundary": w.append([c["text"], c["offset"] / 1e7, c["duration"] / 1e7])
                assert audio
                break
            except Exception as e:
                print(nome, repr(e)); await asyncio.sleep(5)
        else: sys.exit("falhou: " + nome)
        (D / f"{nome}.mp3").write_bytes(audio); tempos[nome] = w; print(nome, len(audio))
    (D / "tempos.json").write_text(json.dumps(tempos, ensure_ascii=False))

asyncio.run(main())
