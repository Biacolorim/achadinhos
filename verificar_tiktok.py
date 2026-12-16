"""Diagnóstico do TikTok: mostra qual conta está conectada e o status dos últimos rascunhos."""
import json
import os
import sys
from pathlib import Path

import requests

from publicar_tiktok import salvar_refresh
from src import tiktok

ROOT = Path(__file__).resolve().parent
ck, cs, rt = (os.environ.get(k, "") for k in ("TT_CLIENT_KEY", "TT_CLIENT_SECRET", "TT_REFRESH_TOKEN"))
if not (ck and cs and rt):
    sys.exit("Faltam os segredos do TikTok.")
try:
    token, novo = tiktok.renovar(ck, cs, rt)
except tiktok.TikTokError as e:
    sys.exit(f"[erro] {e}")
if novo != rt:
    salvar_refresh(novo)

r = requests.get(f"{tiktok.API}/user/info/", params={"fields": "open_id,display_name,avatar_url"},
                 headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
user = (r.get("data") or {}).get("user") or {}
print(f"Conta conectada: nome de exibição = '{user.get('display_name')}'  (erro: {r.get('error', {}).get('code')})")

log = ROOT / "data" / "tiktok_enviados.json"
for item in (json.loads(log.read_text()) if log.exists() else [])[:5]:
    try:
        d = requests.post(f"{tiktok.API}/post/publish/status/fetch/", timeout=30,
                          headers={"Authorization": f"Bearer {token}",
                                   "Content-Type": "application/json; charset=UTF-8"},
                          json={"publish_id": item["publish_id"]}).json()
        print(f"- {item['produto'][:40]}: {json.dumps(d.get('data'), ensure_ascii=False)} "
              f"| erro: {d.get('error', {}).get('code')} {d.get('error', {}).get('message', '')}")
    except Exception as e:
        print(f"- {item['produto'][:40]}: falha ao consultar ({e})")
