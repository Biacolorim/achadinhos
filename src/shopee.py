"""Cliente mínimo da API oficial de Afiliados da Shopee Brasil (Open API, GraphQL).

Consulta usada:
  - productOfferV2 -> produtos com comissão, vendas e link de afiliado (offerLink)

Assinatura: SHA256(AppId + Timestamp + Payload + Secret), enviada no cabeçalho Authorization.
"""
import hashlib
import json
import time

import requests

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"

# sortType da productOfferV2: 1 relevância, 2 mais vendidos, 3 maior preço, 4 menor preço, 5 maior comissão
MAIS_VENDIDOS, MAIOR_COMISSAO = 2, 5

CAMPOS_COMPLETOS = ("itemId productName commissionRate commission price priceMin priceMax sales "
                    "imageUrl shopName productLink offerLink ratingStar priceDiscountRate")
CAMPOS_MINIMOS = "itemId productName commissionRate price sales imageUrl productLink offerLink"


class ShopeeError(RuntimeError):
    pass


class ShopeeAffiliate:
    def __init__(self, app_id: str, secret: str):
        if not (app_id and secret):
            raise ShopeeError("Defina SHOPEE_APP_ID e SHOPEE_APP_SECRET.")
        self.app_id, self.secret = str(app_id).strip(), secret.strip()
        self._campos = CAMPOS_COMPLETOS

    def _call(self, query: str, variables: dict | None = None) -> dict:
        payload = json.dumps({"query": query, "variables": variables or {}}, separators=(",", ":"))
        ts = str(int(time.time()))
        assinatura = hashlib.sha256(f"{self.app_id}{ts}{payload}{self.secret}".encode()).hexdigest()
        r = requests.post(ENDPOINT, data=payload.encode(), timeout=30, headers={
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={self.app_id}, Timestamp={ts}, Signature={assinatura}",
        })
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            raise ShopeeError(data["errors"])
        return data.get("data") or {}

    def produtos(self, sort_type=MAIS_VENDIDOS, page=1, limit=50, keyword="", categoria=""):
        args = [f"sortType:{int(sort_type)}", f"page:{int(page)}", f"limit:{int(limit)}"]
        if keyword:
            args.append(f"keyword:{json.dumps(keyword, ensure_ascii=False)}")
        if categoria:
            args.append(f"productCatId:{int(categoria)}")
        while True:
            q = f"{{productOfferV2({','.join(args)}){{nodes{{{self._campos}}}pageInfo{{page limit hasNextPage}}}}}}"
            try:
                nodes = (self._call(q).get("productOfferV2") or {}).get("nodes") or []
                return [normalize(n) for n in nodes]
            except ShopeeError as e:
                # Se algum campo não existir na API, tenta de novo só com os essenciais
                if self._campos != CAMPOS_MINIMOS and "field" in str(e).lower():
                    print(f"[shopee] campos extras indisponíveis ({e}); usando campos mínimos")
                    self._campos = CAMPOS_MINIMOS
                    continue
                raise


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def normalize(n: dict) -> dict:
    preco = _num(n.get("price")) or _num(n.get("priceMin"))
    desc = _num(n.get("priceDiscountRate")) or 0
    if desc and desc < 1:          # às vezes vem como fração (0.25)
        desc *= 100
    original = round(preco / (1 - desc / 100), 2) if preco and 0 < desc < 95 else None
    com = _num(n.get("commissionRate")) or 0
    if com and com < 1:            # vem como fração (0.08 = 8%)
        com *= 100
    estrelas = _num(n.get("ratingStar"))
    return {
        "id": f"sp-{n.get('itemId')}",
        "store": "Shopee",
        "title": (n.get("productName") or "").strip(),
        "images": [u for u in [n.get("imageUrl")] if u],
        "price": preco,
        "original_price": original,
        "discount": str(int(round(desc))) if desc >= 5 and original else "",
        "rating": str(int(round(estrelas * 20))) if estrelas else "",
        "sold": int(_num(n.get("sales")) or 0),
        "category": "",
        "detail_url": n.get("productLink") or "",
        "affiliate_link": n.get("offerLink") or "",
        "video": "",
        "commission": com,
    }
