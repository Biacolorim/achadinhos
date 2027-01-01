"""Gera as falas do vídeo da saida de macaquinho com a voz da Bia (mesma voz e estilo de src/tts.py)."""
import asyncio, json, sys
from pathlib import Path
import edge_tts
sys.path.insert(0, "src")
import tts
D = Path("voz_macaquinho"); V = "pt-BR-FranciscaNeural"; R, P = tts.ESTILO[V]

async def main():
    tempos = {}
    for nome, texto, *est in json.loads((D / "falas.json").read_text()):
        for t in range(15):
            try:
                audio, w = b"", []
                async for c in edge_tts.Communicate(texto, est[0] if est else V, rate=est[1] if est else R, pitch=est[2] if est else P, boundary="WordBoundary").stream():
                    if c["type"] == "audio": audio += c["data"]
                    elif c["type"] == "WordBoundary": w.append([c["text"], c["offset"] / 1e7, c["duration"] / 1e7])
                assert audio
                break
            except Exception as e:
                print(nome, repr(e)); await asyncio.sleep(6)
        else: sys.exit("falhou: " + nome)
        (D / f"{nome}.mp3").write_bytes(audio); tempos[nome] = w; print(nome, len(audio))
    (D / "tempos.json").write_text(json.dumps(tempos, ensure_ascii=False))

asyncio.run(main())
