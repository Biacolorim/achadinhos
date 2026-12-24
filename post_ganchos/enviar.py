"""Envia UMA vez o vídeo dos ganchos como rascunho do TikTok."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from src import tiktok
from publicar_tiktok import salvar_refresh
D = Path("post_ganchos"); LOG = D / "resultado.json"; E = os.environ.get
if LOG.exists(): sys.exit("já enviado")
res = {}
try:
    rt = E("TT_REFRESH_TOKEN")
    t, novo = tiktok.renovar(E("TT_CLIENT_KEY"), E("TT_CLIENT_SECRET"), rt)
    if novo != rt: salvar_refresh(novo)
    pid = tiktok.enviar_rascunho(t, D / "bia-ganchos.mp4"); res = {"enviado": True}
    for _ in range(18):
        time.sleep(10); res["status"] = tiktok.status(t, pid)
        if res["status"] in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"): break
except Exception as e:
    res["erro"] = str(e)[:300] if isinstance(e, tiktok.TikTokError) else type(e).__name__
print(res); LOG.write_text(json.dumps(res, ensure_ascii=False))
