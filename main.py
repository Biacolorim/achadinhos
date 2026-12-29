"""Automação: produtos mais vendidos do AliExpress e da Shopee -> links de afiliado -> vídeos de propaganda.

Uso:
  python main.py                 # usa a API real (variáveis ALI_* e/ou SHOPEE_*)
  python main.py --demo          # testa com produtos de exemplo, sem API
  python main.py --qtd 5 --categorias 44,1501
"""
import argparse
import csv
import json
import os
import random
from datetime import date
from pathlib import Path

from src import filtros, persona, render, script, tts, vitrine

ROOT = Path(__file__).resolve().parent
HISTORY = ROOT / "data" / "historico.json"
# Variável TIKTOK_SHOP = 1 (no GitHub): o TikTok recebe uma versão do vídeo própria para o TikTok Shop.
TIKTOK_SHOP = os.environ.get("TIKTOK_SHOP", "").strip().lower() in {"1", "sim", "true"}


def load_aliexpress(args):
    from src.aliexpress import AliExpressAffiliate
    api = AliExpressAffiliate(os.environ.get("ALI_APP_KEY", ""), os.environ.get("ALI_APP_SECRET", ""),
                              os.environ.get("ALI_TRACKING_ID", ""))
    products = []
    for page in range(1, 4):
        products += api.hot_products(page_size=50, page_no=page, category_ids=args.categorias)
    # garante link de afiliado para todos
    missing = [p["detail_url"] for p in products if not p["affiliate_link"]]
    for i in range(0, len(missing), 50):
        links = api.generate_links(missing[i:i + 50])
        for p in products:
            p["affiliate_link"] = p["affiliate_link"] or links.get(p["detail_url"], "")
    for p in products:
        p["store"] = "AliExpress"
    return [p for p in products if p["affiliate_link"]]


# Busca de um produto específico (Actions → Run workflow → campo "busca").
BUSCA = os.environ.get("BUSCA", "").strip()
# A busca também pode ser o link do produto: aí vai exatamente nele, sem os filtros automáticos.
BUSCA_LINK = BUSCA.startswith("https://")


def _combina_busca(titulo):
    """O título precisa ter a maioria das palavras da busca (ex.: suporte + tag)."""
    palavras = [w for w in filtros._norm(BUSCA).split() if len(w) > 2 and w not in {"para", "com"}]
    t = f" {filtros._norm(titulo)} "
    achou = sum(1 for w in palavras if f" {w}" in t)
    return achou >= max(1, (len(palavras) + 1) // 2)


PALAVRAS_PADRAO = ("cozinha,organizador,limpeza,banheiro,utilidades domésticas,decoração casa,"
                   "pet,cachorro,gato,acessórios pet")
PALAVRAS_PET = "pet,cachorro,gato,acessórios pet,brinquedo para cachorro,arranhador gato"


def load_shopee(args):
    from src.shopee import MAIOR_COMISSAO, MAIS_VENDIDOS, ShopeeAffiliate
    api = ShopeeAffiliate(os.environ.get("SHOPEE_APP_ID", ""), os.environ.get("SHOPEE_APP_SECRET", ""))
    if BUSCA_LINK:
        achados = [p for p in api.produto_por_link(BUSCA) if p["affiliate_link"]]
        for p in achados:
            print(f"[link] {p['title']} | R$ {p['price']} | desc {p['discount']}% | nota {p['rating']} "
                  f"| {p['sold']} vendas | {p['images']}")
        return achados
    palavras = [k.strip() for k in (os.environ.get("SHOPEE_PALAVRAS") or PALAVRAS_PADRAO).split(",") if k.strip()]
    palavras += [k for k in PALAVRAS_PET.split(",") if k not in palavras]  # sempre tem produto para a Nina
    if PRIORIDADE == "vendas":  # só os mais vendidos (páginas 1 e 2)
        consultas = [dict(sort_type=MAIS_VENDIDOS, page=pg) for pg in (1, 2)]
    else:
        consultas = [dict(sort_type=s, page=1) for s in (MAIS_VENDIDOS, MAIOR_COMISSAO)]
    consultas += [dict(sort_type=MAIS_VENDIDOS, page=1, keyword=kw) for kw in palavras]
    if BUSCA:  # vídeo pedido de um produto específico: só a busca dele
        consultas = [dict(sort_type=MAIS_VENDIDOS, page=pg, keyword=BUSCA) for pg in (1, 2)]
    products, ultimo_erro = [], None
    for c in consultas:  # uma consulta com erro não derruba as outras
        try:
            products += api.produtos(limit=50, **c)
        except Exception as e:
            ultimo_erro = e
            print(f"[shopee] consulta {c} falhou: {e}")
    if not BUSCA:  # Comissão Extra: por último, para esta versão (com a taxa extra) valer se o produto repetir
        extras = []
        for c in consultas:
            if c["sort_type"] != MAIS_VENDIDOS:
                continue
            try:
                extras += api.produtos_extra(**c)
            except Exception as e:  # sem a lista extra, o robô segue com os produtos normais
                print(f"[shopee] {e}")
        print(f"[comissão extra] {len({p['id'] for p in extras})} produto(s) encontrados")
        products += extras
    unicos = {p["id"]: p for p in products if p["affiliate_link"]}
    if not unicos and ultimo_erro:
        raise ultimo_erro
    return list(unicos.values())


FONTES = {"aliexpress": load_aliexpress, "shopee": load_shopee}


def load_products(args):
    if args.demo:
        return json.loads((ROOT / "data" / "exemplo_produtos.json").read_text())
    products = []
    for nome in [f.strip().lower() for f in args.fontes.split(",") if f.strip()]:
        try:
            achados = FONTES[nome](args)
            print(f"[{nome}] {len(achados)} produto(s) encontrados")
            products += achados
        except Exception as e:  # uma loja com problema não derruba a outra
            print(f"[{nome}] ignorada nesta execução: {e}")
    return products


PRIORIDADE = (os.environ.get("PRIORIDADE") or "vendas").strip().lower()  # vendas | equilibrio | comissao


def pontuacao(p):
    """Nota de cada produto. A variável PRIORIDADE (no GitHub) escolhe o critério:
    - vendas (padrão): maior chance de alguém comprar. Muitas vendas, ótima avaliação,
      preço baixo (compra por impulso) e desconto. A comissão não conta.
    - equilibrio: vendas x avaliação x comissão.
    - comissao: dá muito mais peso à comissão."""
    import math
    try:
        aprov = float(p.get("rating") or 90) / 100
    except ValueError:
        aprov = 0.9
    vendas = math.log10(int(p.get("sold") or 0) + 10)
    video = 1.25 if p.get("video") else 1
    com = p.get("commission") or 0
    if PRIORIDADE == "comissao":
        return vendas * aprov * (1 + com / 5) * video
    if PRIORIDADE == "equilibrio":
        return vendas * aprov * (1 + com / 20) * video
    preco = p.get("price") or 60
    impulso = 1.25 if preco <= 40 else 1.1 if preco <= 70 else 0.9 if preco <= 120 else 0.75
    try:
        desc = float(p.get("discount") or 0)
    except ValueError:
        desc = 0
    return vendas ** 1.3 * aprov ** 3 * impulso * (1 + min(desc, 60) / 200) * video


VENDAS_MIN_EXTRA = 100  # comissão extra só passa na frente se o produto já provou que vende


def tem_extra(p):
    """Produto da Shopee com Comissão Extra e com vendas suficientes para ter prioridade."""
    return (p.get("commission_extra") or 0) > 0 and int(p.get("sold") or 0) >= VENDAS_MIN_EXTRA


def _preco_ok(p, pmin, pmax):
    v = p.get("price")
    if v is None:
        return True
    return (not pmin or v >= float(pmin)) and (not pmax or v <= float(pmax))


def recentes_lojas(campo="store", padrao="AliExpress"):
    """Lojas (ou apresentadoras) dos últimos vídeos, o mais recente primeiro, para alternar."""
    db = ROOT / "data" / "vitrine.json"
    return [i.get(campo, padrao) for i in json.loads(db.read_text())] if db.exists() else []


def intercalar(produtos, recentes, campo="store", padrao="AliExpress"):
    """Alterna os grupos (ex.: Shopee, AliExpress, Shopee...), começando pelo que postou há mais tempo."""
    por_loja = {}
    for p in produtos:
        por_loja.setdefault(p.get(campo, padrao), []).append(p)
    if len(por_loja) < 2:
        return produtos
    ordem = sorted(por_loja, key=lambda l: recentes.index(l) if l in recentes else 10**6, reverse=True)
    saida, filas = [], [por_loja[l] for l in ordem]
    while any(filas):
        for f in filas:
            if f:
                saida.append(f.pop(0))
    return saida


def pick(products, qtd, min_rating, pmin="", pmax=""):
    hist = set(json.loads(HISTORY.read_text())) if HISTORY.exists() else set()
    vitrine_db = ROOT / "data" / "vitrine.json"
    postados = json.loads(vitrine_db.read_text()) if vitrine_db.exists() else []
    recentes = [i["name"] for i in postados[:60]]
    ok = []
    for p in products:
        try:
            rating = float(p.get("rating") or 0)
        except ValueError:
            rating = 0
        if BUSCA_LINK:  # produto escolhido à mão pelo link
            if p["images"]:
                ok.append(p)
            continue
        if BUSCA and not _combina_busca(p["title"]):
            continue
        if (p["id"] in hist and not BUSCA) or (rating and rating < min_rating) or len(p["images"]) < 1 \
                or not _preco_ok(p, pmin, pmax):
            continue
        motivo = filtros.bloqueado(p["title"])
        if motivo:
            print(f"[bloqueado: {motivo}] {p['title'][:70]}")
            continue
        motivo = filtros.pouco_atrativo(p["title"])
        if motivo:
            print(f"[pouco atrativo: {motivo}] {p['title'][:70]}")
            continue
        ok.append(p)
    # Comissão Extra primeiro; entre eles (e entre os demais) vale a pontuação de sempre.
    # Se nenhum servir, os produtos normais continuam na fila e o robô não fica sem vídeo.
    ok.sort(key=lambda p: (tem_extra(p), pontuacao(p)), reverse=True)
    ok = intercalar(ok, recentes_lojas())
    forcada = os.environ.get("PERSONA", "").strip().lower()  # apresentadora escolhida à mão
    for p in ok:
        p["persona"] = persona.de_produto(p["title"])
        if forcada in persona.PERSONAS:
            p["persona"], p["persona_forcada"] = forcada, True
        p["persona_nome"] = persona.PERSONAS[p["persona"]]["nome"]
    # alterna as apresentadoras (Bia, Nina, Bia...): cada uma tem sua fila; se o 1º produto
    # de uma fila for repetido, pega o próximo DA MESMA apresentadora (a vez não passa para a outra)
    filas = {}
    for p in ok:
        filas.setdefault(p["persona"], []).append(p)
    recentes_p = recentes_lojas("persona", "bia")
    ordem = sorted(filas, key=lambda k: recentes_p.index(k) if k in recentes_p else 10**6, reverse=True)
    print("[vez] " + " → ".join(persona.PERSONAS[k]["nome"] for k in ordem)
          + " | candidatos: " + ", ".join(f"{persona.PERSONAS[k]['nome']} {len(filas[k])}" for k in ordem))

    def repetido(p, escolhidos):
        return any(filtros.parecido(p["title"], q["title"], mesmo_dia=True) for q in escolhidos) or \
            (not BUSCA and any(filtros.parecido(p["title"], nome) for nome in recentes))

    escolhidos = []
    while len(escolhidos) < qtd and any(filas.values()):
        for k in ordem:
            fila = filas[k]
            # a vez é da loja que essa apresentadora postou há mais tempo; se o produto for repetido,
            # tenta o próximo DA MESMA loja (antes, um repetido do AliExpress passava a vez para a Shopee)
            dela = [q.get("store", "AliExpress") for q in reversed(escolhidos) if q["persona"] == k] + \
                   [i.get("store") or "AliExpress" for i in postados if (i.get("persona") or "bia") == k]
            fila.sort(key=lambda q: -(dela.index(q.get("store", "AliExpress"))
                                      if q.get("store", "AliExpress") in dela else 10**6))
            while fila:
                p = fila.pop(0)
                if repetido(p, escolhidos):
                    print(f"[repetido] {p['title'][:70]}")
                    continue
                escolhidos.append(p)
                break
            if len(escolhidos) >= qtd:
                break
    return escolhidos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--qtd", type=int, default=int(os.environ.get("QTD_VIDEOS", 3)))
    ap.add_argument("--categorias", default=os.environ.get("CATEGORIAS", ""))
    ap.add_argument("--fontes", default=os.environ.get("FONTES") or "aliexpress,shopee")
    ap.add_argument("--preco-min", dest="preco_min", default=os.environ.get("PRECO_MIN", ""))
    ap.add_argument("--preco-max", dest="preco_max", default=os.environ.get("PRECO_MAX", ""))
    ap.add_argument("--avaliacao-min", dest="min_rating", type=float, default=90.0)
    ap.add_argument("--persona-seed", type=int, default=int(os.environ.get("PERSONA_SEED", 777)))
    args = ap.parse_args()

    out_dir = ROOT / "output" / date.today().isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)

    chosen = pick(load_products(args), args.qtd, args.min_rating, args.preco_min, args.preco_max)
    print(f"{len(chosen)} produto(s) selecionado(s)")
    for p in chosen:
        if p.get("store") == "Shopee":
            print(f"[escolhido] {p['title'][:60]} | comissão {p.get('commission') or 0:.1f}% "
                  f"(extra da loja: {p.get('commission_extra') or 0:.1f}%) | {p.get('sold')} vendas")

    rows, vitrine_items, done = [], [], []
    for p in chosen:
        p["num"] = vitrine.numero(p["id"], vitrine_items)
        s = script.build(p)
        quem = p.get("persona", "bia")
        imgs = persona.get_images(2, args.persona_seed, ROOT / "cache",
                                  os.environ.get("POLLINATIONS_TOKEN", ""), persona=quem)
        mp4 = out_dir / f"{p['id']}.mp4"
        try:
            render.make_video(p, s, imgs, mp4, voice=persona.PERSONAS[quem]["voz"])
        except Exception as e:
            print(f"[erro] {p['id']}: {e}")
            continue
        print(f"✔ {mp4.name}  {s['name']}")
        legenda_shop = ""
        if TIKTOK_SHOP:
            try:  # um problema aqui não atrapalha Instagram, YouTube nem o rascunho normal
                ss = script.build_shop(p)
                render.make_video(p, ss, imgs, out_dir / f"shop-{mp4.name}", voice=persona.PERSONAS[quem]["voz"])
                legenda_shop = ss["caption"]
                print(f"✔ shop-{mp4.name}  (versão TikTok Shop)")
            except Exception as e:
                (out_dir / f"shop-{mp4.name}").unlink(missing_ok=True)
                print(f"[aviso] versão TikTok Shop não gerada: {e}")
        rows.append({"arquivo": mp4.name, "produto": s["name"], "preco": s["price"],
                     "link_afiliado": p["affiliate_link"], "legenda": s["caption"], "num": p["num"],
                     "loja": p.get("store", "AliExpress"), "legenda_shop": legenda_shop})
        vitrine_items.append({"id": p["id"], "name": s["name"], "price": p.get("price"),
                              "discount": p.get("discount"), "image": p["images"][0],
                              "link": p["affiliate_link"], "date": date.today().strftime("%d/%m"),
                              "store": p.get("store", "AliExpress"), "persona": quem, "num": p["num"]})
        done.append(p["id"])

    if not rows:
        return
    with open(out_dir / "postagens.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    with open(out_dir / "legendas.txt", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(f"=== {r['arquivo']} ===\n{r['legenda']}\n\nLink: {r['link_afiliado']}\n\n")
    vitrine.update(vitrine_items)
    repo = os.environ.get("GITHUB_REPOSITORY", "Biacolorim/achadinhos")
    vitrine.atualizar_legendas([{"arquivo": r["arquivo"], "produto": r["produto"], "legenda": r["legenda"],
                                "data": date.today().strftime("%d/%m"),
                                "video": f"https://github.com/{repo}/releases/download/videos/{r['arquivo']}",
                                **({"legenda_shop": r["legenda_shop"], "video_shop":
                                    f"https://github.com/{repo}/releases/download/videos/shop-{r['arquivo']}"}
                                   if r["legenda_shop"] else {})}
                               for r in rows])
    if not args.demo:
        hist = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
        HISTORY.write_text(json.dumps((done + hist)[:2000]))
    print(f"Pronto: {out_dir}")


if __name__ == "__main__":
    main()
