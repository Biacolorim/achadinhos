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

ROOT_DIR = Path(__file__).resolve().parent.parent
PERSONA_DIR = ROOT_DIR / "persona"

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

NINA_LOOK = (
    "photorealistic portrait of a beautiful adult Brazilian woman around 30 years old, "
    "shoulder-length curly dark brown hair, light brown skin, brown eyes, warm friendly smile, "
    "natural makeup, small gold earrings, {outfit}, {pose}, {scene}, soft natural light, "
    "shot on 50mm lens, vertical 9:16 composition, high detail skin, instagram influencer style"
)

# Apresentadoras. "palavras": produtos com esses termos no título ficam com ela.
PERSONAS = {
    "bia": dict(nome="Bia", pasta="persona", voz="pt-BR-FranciscaNeural", look=BASE_LOOK,
                seed=777, outfits=OUTFITS, cenas=SCENES, palavras=""),
    "nina": dict(nome="Nina", pasta="persona_nina", voz="pt-BR-ThalitaMultilingualNeural", look=NINA_LOOK,
                 seed=2027,
                 outfits=["casual olive green t-shirt", "denim overall dress", "cream linen shirt",
                          "striped casual top"],
                 cenas=["cozy living room with a dog bed in the background", "bright modern kitchen",
                        "sunny garden", "clean white studio"],
                 palavras="pet,pets,cachorro,cachorros,cao,caes,cadela,filhote de cachorro,gato,gatos,"
                          "gatinho,felino,canino,coleira,peitoral para cachorro,peitoral para gato,comedouro,"
                          "bebedouro para pet,bebedouro para gato,bebedouro para cachorro,arranhador,caminha pet,"
                          "cama pet,petisco,racao,areia sanitaria,areia para gato,tapete higienico,aquario,"
                          "passaro,hamster,roedor,brinquedo para cachorro,brinquedo para gato,cão"),
}


def de_produto(titulo: str) -> str:
    """Escolhe a apresentadora pelo título do produto (pets -> Nina; resto -> Bia)."""
    from .filtros import _norm
    t = f" {_norm(titulo)} "
    # "pet" também aparece em fragrâncias e garrafas (ex.: "Lavabo Pet Ambar", "garrafa pet")
    if any(f" {w} " in t for w in ("difusor", "aromatizador", "lavabo", "home spray", "vela", "perfume",
                                    "garrafa pet", "garrafas pet", "pet ambar", "essencia")):
        return "bia"
    for chave, cfg in PERSONAS.items():
        termos = [_norm(w).strip() for w in cfg["palavras"].split(",") if w.strip()]
        if termos and any(f" {w} " in t for w in termos):
            return chave
    return "bia"


def generate(seed: int, out: Path, variant: int, api_key: str = "", persona: str = "bia") -> Path | None:
    cfg = PERSONAS.get(persona, PERSONAS["bia"])
    rnd = random.Random(seed + variant)
    prompt = cfg["look"].format(outfit=rnd.choice(cfg["outfits"]), pose=POSES[variant % len(POSES)],
                                scene=rnd.choice(cfg["cenas"]))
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


def get_images(n: int, seed: int, cache_dir: Path, api_key: str = "", persona: str = "bia") -> list[Path]:
    cfg = PERSONAS.get(persona, PERSONAS["bia"])
    if persona != "bia":
        seed = cfg["seed"]
    pasta = ROOT_DIR / cfg["pasta"]
    local = sorted(p for p in pasta.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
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
        target = cache_dir / f"{persona}_{seed}_{i}.jpg" if persona != "bia" else cache_dir / f"persona_{seed}_{i}.jpg"
        if target.exists() or generate(seed, target, i, api_key, persona):
            imgs.append(target)
    return imgs
