"""Publica UMA vez o vídeo de férias da Nina: Reels + Story, Shorts e rascunho no TikTok.
Cada etapa é registrada em resultado.json; o que já saiu (ou ficou em dúvida) não é repetido."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from src import instagram, tiktok, youtube
from publicar_tiktok import salvar_refresh

D = Path("post_ferias"); VID = D / "nina-ferias-barretos.mp4"; LOG = D / "resultado.json"
LEG = (D / "legenda.txt").read_text(encoding="utf-8").strip()
TITULO = "IA doida por pets na terra do peão 🤠 #Shorts"
SHA = os.environ["GITHUB_SHA"]; REPO = os.environ["GITHUB_REPOSITORY"]
URLS = [f"https://cdn.jsdelivr.net/gh/{REPO}@{SHA}/post_ferias/{VID.name}",
        f"https://raw.githubusercontent.com/{REPO}/{SHA}/post_ferias/{VID.name}"]
E = os.environ.get
res = json.loads(LOG.read_text()) if LOG.exists() else {}


def etapa(nome, fn):
    if res.get(nome, {}).get("ok"):
        print(nome, "já feito"); return
    try:
        res[nome] = {"ok": True, **fn()}
    except Exception as e:
        res[nome] = {"ok": False, "erro": f"{type(e).__name__}: {str(e)[:300]}" if isinstance(
            e, (instagram.InstagramError, tiktok.TikTokError, youtube.YouTubeError)) else type(e).__name__}
    print(nome, res[nome], flush=True)
    LOG.write_text(json.dumps(res, ensure_ascii=False, indent=1))


def ig(fn):
    def f():
        uid = instagram.configurar(E("IG_TOKEN"), E("IG_USER_ID", ""))
        for i, u in enumerate(URLS):
            try:
                mid = fn(uid, E("IG_TOKEN"), u); break
            except instagram.InstagramError as e:
                # só tenta outro endereço quando o vídeo nem chegou a ser processado
                if i or not any(x in str(e) for x in ("processamento falhou", "code 9004")): raise
                print("[aviso]", e)
        out = {"id": mid}
        try:
            import requests
            out["link"] = requests.get(f"{instagram.API}/{mid}", timeout=30, params={
                "fields": "permalink", "access_token": E("IG_TOKEN")}).json().get("permalink")
        except Exception: pass
        return out
    return f


def yt():
    t = youtube.access_token(E("YT_CLIENT_ID"), E("YT_CLIENT_SECRET"), E("YT_REFRESH_TOKEN"))
    vid, priv = youtube.enviar_short(t, VID, TITULO, LEG, ["barretos", "viagem", "peão de boiadeiro", "sertanejo",
                                     "influenciadora virtual", "achadinhos da bia e nina", "shorts"])
    return {"link": f"https://youtube.com/shorts/{vid}", "privacidade": priv}


def tt():
    rt = E("TT_REFRESH_TOKEN")
    t, novo = tiktok.renovar(E("TT_CLIENT_KEY"), E("TT_CLIENT_SECRET"), rt)
    if novo != rt: salvar_refresh(novo)
    pid = tiktok.enviar_rascunho(t, VID); st = None
    for _ in range(12):
        time.sleep(10); st = tiktok.status(t, pid)
        if st in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"): break
    if st == "FAILED": raise tiktok.TikTokError("status FAILED")
    return {"status": st}


etapa("instagram_reel", ig(lambda u, k, url: instagram.publicar_reel(u, k, url, LEG)))
etapa("instagram_story", ig(instagram.publicar_story))
etapa("youtube", yt)
etapa("tiktok", tt)
