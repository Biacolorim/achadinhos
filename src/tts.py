"""Narração gratuita com vozes neurais da Microsoft (edge-tts)."""
import asyncio
import subprocess
from pathlib import Path

VOICES = ["pt-BR-FranciscaNeural", "pt-BR-ThalitaMultilingualNeural"]

# Jeito de falar de cada voz (velocidade, tom), para a Bia e a Nina soarem diferentes.
# Bia: voz Francisca natural (sem mexer no tom, que deixa artificial). Nina: voz Thalita, mais aguda e animada.
ESTILO = {
    "pt-BR-FranciscaNeural": ("+3%", "+0Hz"),
    "pt-BR-ThalitaMultilingualNeural": ("+12%", "+12Hz"),
}
# Se a voz da Thalita falhar, a Nina usa a Francisca bem mais aguda (nunca igual à Bia).
RESERVA = {"pt-BR-ThalitaMultilingualNeural": ("pt-BR-FranciscaNeural", "+12%", "+28Hz")}


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def _silence(path: Path, seconds: float):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=24000:cl=mono", "-t", f"{seconds:.2f}", "-q:a", "9", str(path)], check=True)


def _falar(text, path, voice, rate, pitch) -> float:
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path)))
    return duration(path)


def speak(text: str, path: Path, voice=VOICES[0], rate=None) -> float:
    r, pitch = ESTILO.get(voice, ("+8%", "+0Hz"))
    tentativas = [(voice, rate or r, pitch)]
    if voice in RESERVA:
        tentativas.append(RESERVA[voice])
    for v, rt, pt in tentativas:
        try:
            d = _falar(text, path, v, rt, pt)
            if d > 0:
                return d
        except Exception as e:  # sem rede / voz indisponível
            print(f"[tts] {v} falhou ({e.__class__.__name__})")
    print("[tts] usando silêncio")
    secs = max(1.8, len(text.split()) / 2.6)
    _silence(path, secs)
    return secs
