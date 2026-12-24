"""Lote diário de vídeos da Bia para o TikTok Shop.

Só entram produtos do próprio TikTok Shop, a partir dos links de compartilhar do app: campo "links"
do workflow e data/fila_shop.txt. Nada de Shopee ou AliExpress aqui.

Não envia rascunho: o TikTok só aceita 5 rascunhos pendentes por 24 h, e o robô diário já usa até 4.
Os vídeos ficam na página docs/shop.html, com botão de baixar, produto e legenda.
"""
import json
import os
import random
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import ImageOps

from src import persona, render, script, shop_pagina, tiktok_links

ROOT = Path(__file__).resolve().parent
FILA = ROOT / "data" / "fila_shop.txt"
DB = ROOT / "data" / "shop_videos.json"
HOJE = datetime.now(timezone(timedelta(hours=-3))).date()

PERGUNTAS = ["Me conta nos comentários: você usaria?", "Comenta aqui: você já conhecia?",
             "Marca aquela pessoa que precisa ver isso.", "E aí, combina com você? Me conta aqui embaixo."]
CTAS = script.CTAS_SHOP + ["Está no carrinho laranja aqui do vídeo. Me segue que amanhã tem mais!",
                           "Quer ver o preço de hoje? Toca no carrinho laranja!"]


LIGACAO = {"de", "da", "do", "das", "dos", "e", "a", "o", "em", "à", "ao"}
FIM_RUIM = LIGACAO | {"porta", "suporte", "kit", "tipo", "x", "guarda", "dia", "super", "alta", "anti", "casa", "secagem"}


def nome_falado(titulo, maximo=5):
    """Nome curto que soa natural na fala: para antes de "para/com", medidas e separadores."""
    t = re.sub(r"[\[(].*?[\])]", " ", titulo)
    t = re.split(r"\s[-–|/+]\s|[,;:|]\s", t)[0] if len(re.split(r"\s[-–|/+]\s|[,;:|]\s", t)[0].split()) >= 2 else t
    saida, fortes = [], 0
    for w in re.sub(r"[^\w%\s\-,/]", " ", t).split():
        b = w.lower()
        if fortes >= 2 and (b in {"para", "p/", "com", "sem", "c/"} or re.match(r"\d+[.,x]\d*", b)):
            break
        if any(b == x.lower() for x in saida) and b not in LIGACAO:
            continue
        if b not in LIGACAO:
            if fortes >= maximo:
                break
            fortes += 1
        saida.append(w)
    while len(saida) > 1 and (saida[-1].lower() in FIM_RUIM or saida[-1].isdigit()):
        saida.pop()
    saida = [w if w.isupper() and len(w) <= 3 else w.lower() for w in saida]
    nome = " ".join(saida)
    return nome[:1].upper() + nome[1:]


def ler(caminho):
    return json.loads(caminho.read_text()) if caminho.exists() else []


def da_fila(usados):
    linhas = re.split(r"[\s,;]+", os.environ.get("LINKS", "")) + FILA.read_text().splitlines()
    vistos = set()
    for linha in linhas:
        link, _, nome = linha.strip().partition("|")
        link = link.strip()
        if not link.startswith("https://") or link in vistos or link in usados:
            continue
        vistos.add(link)
        try:
            p = tiktok_links.produto(link)
        except Exception as e:
            print(f"[link ignorado] {link}: {e}")
            continue
        if nome.strip():
            p["short_name"] = nome.strip()[:60]
        p["motivo"] = "Escolhido por você no TikTok Shop"
        if p["id"] not in usados and p["id"] not in vistos:
            vistos.add(p["id"])
            yield p


def detalhes(p, pasta):
    """Os links trazem uma foto só: cria recortes de perto para as cenas não ficarem iguais."""
    img = render.load_image(p["images"][0])
    w, h = img.size
    saida = []
    for i, caixa in enumerate([(0, 0, w, h), (int(w * .15), int(h * .15), int(w * .85), int(h * .85)),
                               (0, int(h * .1), int(w * .75), int(h * .85)), (int(w * .25), int(h * .1), w, int(h * .85))]):
        arq = pasta / f"{p['id']}_{i}.jpg"
        ImageOps.contain(img.crop(caixa), (1200, 1200)).save(arq, quality=93)
        saida.append(arq)
    return saida


def tem_voz(mp4):
    r = subprocess.run(["ffmpeg", "-i", str(mp4), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"max_volume: (-?[\d.]+|-inf)", r)
    return bool(m) and m.group(1) != "-inf" and float(m.group(1)) > -50


def main():
    qtd = max(1, min(10, int(os.environ.get("QTD") or 10)))
    pasta, tmp = ROOT / "output" / "shop", ROOT / "output" / "_fotos"
    for d in (pasta, tmp):
        d.mkdir(parents=True, exist_ok=True)
    feitos = ler(DB)
    usados = {i["id"] for i in feitos} | {i.get("link") for i in feitos}

    novos = []
    repo = os.environ.get("GITHUB_REPOSITORY", "Biacolorim/achadinhos")
    for p in da_fila(usados):
        if len(novos) >= qtd:
            break
        try:
            p["images"] = detalhes(p, tmp)
            p["persona"], p["persona_nome"] = "bia", "Bia"
            p.setdefault("short_name", nome_falado(p["title"]))
            s = script.build_shop({**p, "title": p["short_name"]})  # gancho pelo nome curto, sem palavras soltas do título
            rnd = random.Random(p["id"])
            s["lines"][-1:] = [rnd.choice(PERGUNTAS), rnd.choice(CTAS)]
            arq = pasta / f"shop-{p['id']}.mp4"
            fotos = persona.get_images(2, 777, ROOT / "cache", persona="bia")
            render.make_video(p, s, fotos, arq, voice=persona.PERSONAS["bia"]["voz"])
            if not tem_voz(arq):
                arq.unlink()
                raise RuntimeError("o vídeo saiu sem voz")
        except Exception as e:
            print(f"[erro] {p['title'][:60]}: {e}")
            continue
        novos.append({"arquivo": arq.name, "id": p["id"], "titulo": p["title"], "nome": s["name"],
                      "legenda": s["caption"], "link": p.get("link", ""), "motivo": p["motivo"],
                      "data": HOJE.strftime("%d/%m"),
                      "video": f"https://github.com/{repo}/releases/download/videos-shop/{arq.name}"})
        print(f"✔ {len(novos)}/{qtd} {s['name']}")
    for f in tmp.iterdir():
        f.unlink()
    DB.write_text(json.dumps((novos + feitos)[:500], ensure_ascii=False, indent=1))
    shop_pagina.gerar()
    print(f"{len(novos)} vídeo(s) pronto(s) para o TikTok Shop.")
    if not novos:
        print("::warning::Fila do TikTok Shop vazia: cole novos links em data/fila_shop.txt.")


if __name__ == "__main__":
    main()
