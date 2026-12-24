"""Produto do TikTok Shop a partir do link de compartilhar do app (https://vt.tiktok.com/...).

A página do produto não abre fora do Brasil, mas o endereço para onde o link curto aponta já traz
o número, o nome e a foto do produto (parâmetro og_info). É só isso que lemos.
"""
import json
import re
from urllib.parse import parse_qs, urljoin, urlparse

import requests


class LinkError(Exception):
    pass


def _host_ok(url, *dominios):
    u = urlparse(url)
    h = u.hostname or ""
    return u.scheme == "https" and any(h == d or h.endswith("." + d) for d in dominios)


def ler_endereco(url: str) -> dict | None:
    """Lê o produto do endereço completo. None se ele ainda não tiver os dados."""
    m = re.search(r"/product/(\d{10,})", urlparse(url).path)
    og = parse_qs(urlparse(url).query).get("og_info")
    if not (m and og):
        return None
    try:
        info = json.loads(og[0])
    except ValueError:
        return None
    titulo, imagem = (info.get("title") or "").strip(), info.get("image") or ""
    if not titulo or not _host_ok(imagem, "ibyteimg.com", "tiktokcdn.com", "tiktokcdn-us.com"):
        return None
    return {"id": f"tt-{m.group(1)}", "title": titulo, "images": [imagem], "store": "TikTok Shop"}


def produto(link: str) -> dict:
    url = link
    for _ in range(5):
        if not _host_ok(url, "tiktok.com"):
            break
        p = ler_endereco(url)
        if p:
            return {**p, "link": link}
        r = requests.get(url, allow_redirects=False, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        if not r.headers.get("Location"):
            break
        url = urljoin(url, r.headers["Location"])
    raise LinkError("o link não trouxe o nome e a foto do produto")
