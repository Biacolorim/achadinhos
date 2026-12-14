"""Imagens da apresentadora virtual (gerada por IA).

Ordem de preferência:
  1. Fotos já existentes na pasta persona/ (recomendado: gere uma vez, revise e
     mantenha sempre a mesma "influenciadora" para criar identidade de marca).
  2. Geração gratuita via Pollinations.ai (modelo Flux), com seed fixa para
     manter o mesmo rosto entre vídeos.
"""
import random
import urllib.parse
from pathlib import Path

import requests

PERSONA_DIR = Path(__file__).resolve().parent.parent / "persona"

BASE_LOOK = (
    "photorealistic portrait of a beautiful adult woman in her late twenties, "
    "long wavy blonde hair, warm friendly smile, natural makeup, green eyes, "
    "{outfit}, {pose}, {scene}, soft natural light, shot on 50mm lens, "
    "vertical 9:16 composition, high detail skin, instagram influencer style"
)
OUTFITS = ["casual white blouse", "beige knit sweater", "light denim jacket", "elegant black top"]
POSES = ["looking at the camera and pointing to the side",
         "holding a small package and smiling at the camera",
         "waving at the camera excitedly",
         "looking surprised and happy, hand on cheek"]
SCENES = ["cozy modern living room", "bright minimalist bedroom", "urban street cafe", "clean white studio"]


def generate(seed: int, out: Path, variant: int, api_key: str = "") -> Path | None:
    rnd = random.Random(seed + variant)
    prompt = BASE_LOOK.format(outfit=rnd.choice(OUTFITS), pose=POSES[variant % len(POSES)],
                              scene=rnd.choice(SCENES))
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) +
           f"?width=1080&height=1920&seed={seed}&model=flux&nologo=true&private=true")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        r = requests.get(url, headers=headers, timeout=180)
        r.raise_for_status()
        if not r.headers.get("content-type", "").startswith("image"):
            return None
        out.write_bytes(r.content)
        return out
    except requests.RequestException as e:
        print(f"[persona] geração falhou: {e}")
        return None


def get_images(n: int, seed: int, cache_dir: Path, api_key: str = "") -> list[Path]:
    local = sorted(p for p in PERSONA_DIR.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if local:
        # Fotos com "gancho" no nome abrem o vídeo; com "cta" no nome fecham.
        rnd = random.Random()
        hook = [p for p in local if "gancho" in p.stem.lower()] or local
        cta = [p for p in local if "cta" in p.stem.lower()] or local
        first = rnd.choice(hook)
        last = rnd.choice([p for p in cta if p != first] or cta)
        middle = [rnd.choice(local) for _ in range(max(0, n - 2))]
        return ([first] + middle + [last])[:n] if n > 1 else [first]
    cache_dir.mkdir(parents=True, exist_ok=True)
    imgs = []
    for i in range(n):
        target = cache_dir / f"persona_{seed}_{i}.jpg"
        if target.exists() or generate(seed, target, i, api_key):
            imgs.append(target)
    return imgs
