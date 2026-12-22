"""Publica UM vídeo avulso como Reel, só na conta esperada."""
import os, sys
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import instagram as ig
tok = os.environ["IG_TOKEN"]
uid = ig.configurar(tok, os.environ.get("IG_USER_ID", ""))
def get(p, **k): return ig._check(requests.get(f"{ig.API}/{p}", params={**k, "access_token": tok}, timeout=30))
conta = get(uid, fields="username")["username"]
if conta != "achadinhosdabiaenina":
    sys.exit(f"conta inesperada: @{conta}; nada publicado")
legenda = Path("avulso/legenda.txt").read_text().strip()
recentes = get(f"{uid}/media", fields="caption", limit=10).get("data", [])
if any((m.get("caption") or "").startswith(legenda[:30]) for m in recentes):
    sys.exit("já publicado; nada feito")
mid = ig.publicar_reel(uid, tok, os.environ["VIDEO_URL"], legenda)
print("PUBLICADO", mid)
print("LINK", get(mid, fields="permalink").get("permalink"))
