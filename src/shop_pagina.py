"""Página docs/shop.html: os vídeos do TikTok Shop prontos para postar pelo celular."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "shop_videos.json"
PAGE = ROOT / "docs" / "shop.html"


def gerar(limite=30):
    itens = json.loads(DB.read_text())[:limite] if DB.exists() else []
    e, blocos, dia = html.escape, [], None
    for n, it in enumerate(itens):
        if it["data"] != dia:
            dia = it["data"]
            blocos.append(f"<h2>Vídeos de {e(dia)}</h2>")
        if it.get("link"):
            produto = (f'<a class="b" href="{e(it["link"])}">Abrir produto</a>'
                       "<p>Adicione à vitrine e marque este produto no vídeo.</p>")
        else:
            produto = (f'<input id="n{n}" readonly aria-label="Nome do produto" value="{e(" ".join(it["titulo"].split()[:9]))}">'
                       f'<button onclick="c(\'n{n}\',this)">Copiar nome</button>'
                       "<p>Busque no TikTok Shop. Só marque se for <b>o mesmo produto</b> da foto: modelo, cor e "
                       "quantidade. Não achou? Pule este vídeo.</p>")
        blocos.append(f"""<section id="{e(it['arquivo'])}"><h3>{e(it['nome'])}</h3><small>{e(it['motivo'])}</small>
<ol><li><a class="b" href="{e(it['video'])}" download>Baixar vídeo</a></li>
<li>{produto}</li>
<li><textarea id="t{n}" readonly aria-label="Legenda">{e(it['legenda'])}</textarea><button onclick="c('t{n}',this)">Copiar legenda</button></li>
<li>Ligue <b>Conteúdo gerado por IA</b> e a <b>divulgação comercial</b>, e publique.</li></ol>
<label><input type="checkbox"> Já publiquei</label></section>""")
    PAGE.write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>TikTok Shop - Vídeos da Bia</title>
<style>body{{font-family:system-ui,sans-serif;max-width:640px;margin:auto;padding:16px;background:#fff6f2;color:#222}}
h1{{color:#d6101c;font-size:1.4rem}} h2{{font-size:1.1rem;margin:28px 0 8px}} h3{{font-size:1.05rem;margin:0}}
section{{background:#fff;border-radius:14px;padding:14px;margin:12px 0}} section.ok{{opacity:.5}}
small{{color:#666}} ol{{padding-left:22px}} li{{margin:14px 0}} li p{{margin:8px 0 0;font-size:.95rem}}
section li input,textarea{{width:100%;box-sizing:border-box;font:inherit;padding:10px;border-radius:8px;border:1px solid #ccc}}
textarea{{height:130px}} label{{display:block;padding:8px 0;font-weight:600}}
button,.b{{background:#d6101c;color:#fff;border:0;border-radius:10px;padding:12px 16px;font:inherit;font-weight:600;margin-top:6px;text-decoration:none;display:inline-block}}</style></head><body>
<h1>TikTok Shop: vídeos da Bia</h1>
<p>No programa piloto, publique no máximo <b>10 vídeos com produto por dia</b>. Os rascunhos do robô diário também contam se levarem produto.</p>
{''.join(blocos)}
<script>
async function c(id,b){{const t=document.getElementById(id);t.select();try{{await navigator.clipboard.writeText(t.value)}}catch(e){{document.execCommand('copy')}}
const a=b.textContent;b.textContent='Copiado';setTimeout(()=>b.textContent=a,1500)}}
document.querySelectorAll('section').forEach(s=>{{const k='pub:'+s.id,x=s.querySelector('[type=checkbox]');
try{{x.checked=localStorage.getItem(k)==='1'}}catch(e){{}} s.classList.toggle('ok',x.checked);
x.onchange=()=>{{s.classList.toggle('ok',x.checked);try{{localStorage.setItem(k,x.checked?'1':'0')}}catch(e){{}}}}}})
</script></body></html>""")
