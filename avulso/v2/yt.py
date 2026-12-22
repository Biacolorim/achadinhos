import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import youtube as y
t = y.access_token(os.environ["YT_CLIENT_ID"], os.environ["YT_CLIENT_SECRET"], os.environ["YT_REFRESH_TOKEN"])
desc = """🔗 Link do produto: https://s.shopee.com.br/3g6Ddap0lP

Conta ou não conta para a sogra? 🤭🛋️
Capa de sofá elástica da Shopee, para 2 e 3 lugares
💸 De R$ 90,41 por R$ 66,90 (26% OFF)
Preço em 22/12, pode mudar.
#publi #achadinhosdabiaenina #shopee #capadesofa"""
v, p = y.enviar_short(t, Path(__file__).with_name("sogra-capa-sofa-preco.mp4"),
    "Conta ou não conta para a sogra? 🛋️ Capa de sofá elástica #Shorts", desc,
    ["achadinhos", "shopee", "achadinhos shopee", "capa de sofá", "achadinhos da bia e nina", "shorts"])
print("YOUTUBE OK", p, f"https://youtube.com/shorts/{v}")
