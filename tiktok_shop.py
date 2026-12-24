"""Lote diário de vídeos da Bia para o TikTok Shop.

De onde vêm os produtos, nesta ordem:
  1. Links do TikTok Shop: campo "links" do workflow e data/fila_shop.txt (produto exato).
  2. Busca automática: os mais vendidos na Shopee em categorias que giram em vídeo curto. É só um
     termômetro do que vende: antes de marcar, é preciso achar o MESMO produto no TikTok Shop.

Não envia rascunho: o TikTok só aceita 5 rascunhos pendentes por 24 h, e o robô diário já usa até 4.
Os vídeos ficam na página docs/shop.html, com botão de baixar, produto e legenda.
"""
import json
import math
import os
import random
import re
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import ImageOps

from src import filtros, persona, render, script, shop_pagina, tiktok_links

ROOT = Path(__file__).resolve().parent
FILA = ROOT / "data" / "fila_shop.txt"
DB = ROOT / "data" / "shop_videos.json"
HOJE = datetime.now(timezone(timedelta(hours=-3))).date()

PALAVRAS = """organizador de gaveta|organizador de geladeira|organizador guarda roupa|caixa organizadora
jogo de lençol|capa de travesseiro|manta sofá|tapete banheiro|cortina de led|luminária sem fio|garrafa térmica
copo térmico|pote hermético|mixer elétrico|triturador de alho|escorredor de louça|jogo de talheres
forma de silicone|porta tempero|dispenser detergente|mop limpeza|escova de limpeza elétrica|suporte celular
fone bluetooth|mini ventilador|carregador turbo|necessaire|bolsa feminina|umidificador|balança de cozinha
cabide|varal|sapateira|porta joias|espelho com led|elástico de exercício"""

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


def nota(p):
    impulso = 1.25 if p["price"] <= 40 else 1.1 if p["price"] <= 70 else 0.9
    return math.log10(p["sold"] + 10) ** 1.3 * (float(p["rating"] or 90) / 100) ** 3 * impulso


def buscar(api, kw):
    """Consulta com vendas e nota. A Shopee às vezes devolve erro passageiro: espera e tenta de novo
    (a consulta simplificada do robô diário não traz vendas nem nota, então aqui ela não serve)."""
    from src.shopee import CAMPOS_COMPLETOS, MAIS_VENDIDOS
    for n, limite in enumerate((30, 20, 10, 10)):
        try:
            return api._consulta(CAMPOS_COMPLETOS, MAIS_VENDIDOS, 1, limite, kw, "")
        except Exception as e:
            erro = e
            time.sleep(4 + 5 * n)
    raise erro


def automaticos(usados, nomes):
    """Um produto por categoria, com categorias sorteadas a cada dia, para o perfil não ficar repetitivo."""
    from src.shopee import ShopeeAffiliate
    api = ShopeeAffiliate(os.environ.get("SHOPEE_APP_ID", ""), os.environ.get("SHOPEE_APP_SECRET", ""))
    palavras = [w.strip() for w in re.split(r"[|\n]", os.environ.get("SHOP_PALAVRAS") or PALAVRAS) if w.strip()]
    random.Random(f"{HOJE}-{os.environ.get('GITHUB_RUN_ID', '')}").shuffle(palavras)
    pmin, pmax = (float(os.environ.get(k) or v) for k, v in (("SHOP_PRECO_MIN", 10), ("SHOP_PRECO_MAX", 90)))
    for kw in palavras:
        try:
            achados = buscar(api, kw)
        except Exception as e:
            print(f"[shopee] {kw}: {str(e)[:120]}")
            continue
        time.sleep(1.5)
        chave = filtros._raiz(filtros._norm(kw).split()[0])
        bons = [p for p in achados if p["images"] and p["id"] not in usados and p["price"] and pmin <= p["price"] <= pmax
                and p["sold"] >= 500 and float(p["rating"] or 0) >= 92
                and chave in {filtros._raiz(w) for w in filtros._norm(p["title"]).split()[:3]}
                and not filtros.bloqueado(p["title"]) and not filtros.pouco_atrativo(p["title"])
                and persona.de_produto(p["title"]) == "bia"
                and not any(filtros.parecido(p["title"], n) for n in nomes)]
        if not bons:
            print(f"[auto] {kw}: nenhum dos {len(achados)} passou nos filtros")
        else:
            p = max(bons, key=nota)
            p["motivo"] = f"{p['sold']:,} vendas na Shopee · nota {float(p['rating']) / 20:.1f}".replace(",", ".")
            nomes.append(p["title"])
            print(f"[auto] {kw}: {p['title'][:70]} | {p['motivo']}")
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
    usados = {i["id"] for i in feitos} | {i.get("link") for i in feitos} | set(ler(ROOT / "data" / "historico.json"))
    nomes = [i["titulo"] for i in feitos] + [i["name"] for i in ler(ROOT / "data" / "vitrine.json")]

    def candidatos():
        yield from da_fila(usados)
        if os.environ.get("AUTOMATICO", "true") != "false":
            yield from automaticos(usados, nomes)

    novos = []
    repo = os.environ.get("GITHUB_REPOSITORY", "Biacolorim/achadinhos")
    for p in candidatos():
        if len(novos) >= qtd:
            break
        try:
            p["images"] = detalhes(p, tmp)
            p["persona"], p["persona_nome"] = "bia", "Bia"
            p.setdefault("short_name", nome_falado(p["title"]))
            s = script.build_shop(p)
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
        raise SystemExit("Nenhum vídeo gerado: veja os avisos acima.")


if __name__ == "__main__":
    main()
