"""Usado uma única vez pelo workflow "Conectar TikTok": troca o código da
autorização pelos tokens e guarda o refresh token no segredo TT_REFRESH_TOKEN."""
import os
import subprocess
import sys
from urllib.parse import unquote

from src import tiktok

REDIRECT = os.environ.get("TT_REDIRECT_URI", "https://biacolorim.github.io/achadinhos/tiktok-callback.html")

codigo = unquote(os.environ.get("CODIGO", "").strip())
ck, cs = os.environ.get("TT_CLIENT_KEY", ""), os.environ.get("TT_CLIENT_SECRET", "")
if not (codigo and ck and cs):
    sys.exit("Faltam o código, TT_CLIENT_KEY ou TT_CLIENT_SECRET.")
try:
    d = tiktok.trocar_codigo(ck, cs, codigo, REDIRECT)
except tiktok.TikTokError as e:
    sys.exit(f"[erro] {e}  (o código vale só alguns minutos: gere outro e rode de novo)")
rt = d.get("refresh_token")
if not rt:
    sys.exit(f"[erro] o TikTok não devolveu refresh token: {d.get('error_description') or d}")
print(f"::add-mask::{rt}")
print(f"::add-mask::{d.get('access_token', '')}")
print(f"Conectado! Permissões: {d.get('scope')}. Refresh token válido por "
      f"{int(d.get('refresh_expires_in', 0)) // 86400} dias.")
r = subprocess.run(["gh", "secret", "set", "TT_REFRESH_TOKEN", "--body", rt,
                    "--repo", os.environ["GITHUB_REPOSITORY"]], capture_output=True, text=True)
if r.returncode != 0:
    sys.exit(f"[erro] não consegui salvar o segredo (confira o GH_PAT): {r.stderr.strip()[:200]}")
print("Segredo TT_REFRESH_TOKEN salvo. O TikTok está conectado.")
