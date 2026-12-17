"""Roteiro de narração + legenda do post.

Regras de transparência embutidas:
  - A apresentadora NÃO diz que comprou/usou o produto (evita depoimento falso).
  - Legenda sempre traz #publi / link de afiliado e o aviso de IA.
"""
import random
import re

import os

NOME = os.environ.get("PERSONAGEM", "Bia")

HOOKS = [
    f"Oi, aqui é a {NOME}! Olha esse achado do AliExpress que está entre os mais vendidos!",
    f"Oi, gente, é a {NOME}! Esse produto está bombando no AliExpress, olha só!",
    "Achadinho do dia: um dos campeões de venda do AliExpress!",
    "Para tudo! Esse aqui está entre os mais vendidos da semana.",
]
CTAS = [
    f"O link está na bio. Me segue para ver um achadinho novo todo dia!",
    f"Quer o link? Está na bio. E me segue que amanhã tem mais achadinho!",
    f"Link na bio! Salva esse vídeo e me segue para não perder os próximos.",
]

STOP = {"para", "com", "de", "do", "da", "e", "o", "a", "em", "novo", "nova", "2024", "2025", "2026",
        "hot", "sale", "new", "free", "shipping", "frete", "grátis", "original"}


def short_name(title: str, max_words=6) -> str:
    t = re.sub(r"[\[\(\{].*?[\]\)\}]", " ", title)
    t = re.sub(r"[^\wÀ-ÿ\s\-]", " ", t)
    words = [w for w in t.split() if not w.isdigit()]
    out = []
    for w in words:
        if len(out) >= max_words:
            break
        if out and w.lower() in STOP and len(out) >= 3:
            continue
        out.append(w)
    while out and out[-1].lower() in STOP | {"sem", "por", "e", "ou", "tipo"}:
        out.pop()
    name = " ".join(out).strip()
    return name[:1].upper() + name[1:] if name else "Esse produto"


def brl(v) -> str:
    if v is None:
        return ""
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$\u00a0{s}"


def build(product: dict, seed=None) -> dict:
    rnd = random.Random(seed or product["id"])
    name = product.get("short_name") or short_name(product["title"])
    price = brl(product.get("price"))
    orig = brl(product.get("original_price"))
    disc = product.get("discount")
    sold = int(product.get("sold") or 0)
    rating = product.get("rating")

    lines = [rnd.choice(HOOKS), f"{name}."]
    if price and orig and disc and disc not in ("0", ""):
        lines.append(f"De {orig} por apenas {price}. São {disc} por cento de desconto.")
    elif price:
        lines.append(f"Está saindo por {price}.")
    social = []
    if sold >= 100:
        social.append(f"mais de {sold:,}".replace(",", ".") + " pedidos")
    if rating:
        social.append(f"{rating} por cento de avaliações positivas")
    if social:
        lines.append("Já são " + " e ".join(social) + ".")
    lines.append(rnd.choice(CTAS))

    tags = [f"#achadinhosda{NOME.lower()}", "#achadinhos", "#aliexpress", "#achadosaliexpress", "#comprasonline", "#promoção", "#publi"]
    caption = (
        f"{name} 🔥\n"
        + (f"💸 {price}" + (f" (de {orig}, -{disc}%)" if disc and disc != "0" else "") + "\n" if price else "")
        + "🔗 Link na bio / comentários\n\n"
        "Preço e disponibilidade podem mudar no site. Link de afiliado: posso receber comissão.\n"
        f"{NOME} é uma personagem criada por IA.\n\n" + " ".join(tags)
    )
    return {"name": name, "lines": lines, "caption": caption, "price": price, "orig": orig,
            "disc": disc, "sold": sold, "rating": rating}
