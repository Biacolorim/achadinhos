import os, sys
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src import instagram as ig
tok = os.environ["IG_TOKEN"]; uid = ig.configurar(tok, os.environ.get("IG_USER_ID", ""))
c = ig._check(requests.get(f"{ig.API}/{uid}", params={"fields": "username", "access_token": tok}, timeout=30))["username"]
if c != "achadinhosdabiaenina": sys.exit(f"conta inesperada: @{c}")
print("STORY OK", ig.publicar_story(uid, tok, os.environ["VIDEO_URL"]))
