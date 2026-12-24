"""Página "link na bio" (GitHub Pages) com os produtos dos vídeos e seus links de afiliado."""
import html
import json
from datetime import datetime
from pathlib import Path

from .filtros import bloqueado
from .script import brl

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "vitrine.json"
PAGE = ROOT / "docs" / "index.html"


def update(new_items: list[dict], title="Achadinhos da Bia e Nina", keep=60):
    items = json.loads(DB.read_text()) if DB.exists() else []
    seen = {i["id"] for i in new_items}
    items = new_items + [i for i in items if i["id"] not in seen]
    items = [i for i in items if not bloqueado(i["name"])][:keep]  # remove antigos que hoje seriam bloqueados
    DB.write_text(json.dumps(items, ensure_ascii=False, indent=1))

    cards = []
    for n, it in enumerate(items, 1):
        price = brl(it.get("price"))
        disc = f'<span class="off">-{html.escape(str(it["discount"]))}%</span>' if it.get("discount") not in (None, "", "0") else ""
        cards.append(f"""
<a class="card" href="{html.escape(it['link'])}" target="_blank" rel="sponsored noopener">
  <span class="n">#{n}</span>
  <img src="{html.escape(it['image'])}" alt="" loading="lazy">
  <div><h2>{html.escape(it['name'])}</h2><p>{price} {disc}</p><small>{html.escape(it.get('store', 'AliExpress'))} · vídeo de {html.escape(it['date'])}</small></div>
</a>""")
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>
body{{margin:0;font-family:system-ui,sans-serif;background:#fff6f2;color:#222}}
header{{background:#ff461e;color:#fff;padding:22px 16px;text-align:center}}
header h1{{margin:0;font-size:1.4rem}} header p{{margin:.4rem 0 0;font-size:.85rem;opacity:.9}}
input{{width:calc(100% - 32px);margin:14px 16px 4px;padding:12px;border-radius:12px;border:1px solid #ddd;font-size:1rem}}
main{{padding:8px 12px 40px;display:grid;gap:10px;max-width:640px;margin:auto}}
.card{{display:flex;gap:12px;align-items:center;background:#fff;border-radius:14px;padding:10px;
text-decoration:none;color:inherit;box-shadow:0 1px 4px #0001;position:relative}}
.card img{{width:84px;height:84px;object-fit:cover;border-radius:10px}}
.card h2{{font-size:.95rem;margin:0 0 4px}} .card p{{margin:0;font-weight:700;color:#ff461e}}
.n{{position:absolute;left:6px;top:6px;background:#222;color:#fff;font-size:.7rem;padding:2px 6px;border-radius:8px}}
.off{{background:#1eaa50;color:#fff;font-size:.75rem;padding:2px 6px;border-radius:6px;margin-left:4px}}
small{{color:#888}} footer{{text-align:center;font-size:.75rem;color:#888;padding:0 16px 30px}}
</style></head><body>
<header><h1>{html.escape(title)}</h1><p>Toque no produto do vídeo para abrir na loja (Shopee ou AliExpress)</p></header>
<input id="q" placeholder="Buscar produto do vídeo..." oninput="f(this.value)">
<main id="list">{''.join(cards)}</main>
<footer>Links de afiliado: posso receber comissão pelas compras, sem custo extra para você.
Preços podem mudar. As apresentadoras dos vídeos (Bia e Nina) são personagens criadas por IA. Atualizado em {datetime.now():%d/%m/%Y}.</footer>
<script>function f(q){{q=q.toLowerCase();document.querySelectorAll('.card').forEach(c=>c.style.display=c.textContent.toLowerCase().includes(q)?'':'none')}}</script>
</body></html>""")
    return PAGE


LEG_DB = ROOT / "data" / "legendas.json"
LEG_PAGE = ROOT / "docs" / "legendas.html"
LINK_VITRINE = "biacolorim.github.io/achadinhos"


def legenda_tiktok(legenda: str) -> str:
    """Esta página só serve para o TikTok: troca "Link na bio / comentários" pelo endereço da vitrine."""
    if LINK_VITRINE in legenda:
        return legenda
    linha = f"🔗 Link dos achadinhos: {LINK_VITRINE}"
    antiga = "🔗 Link na bio / comentários"
    return legenda.replace(antiga, linha) if antiga in legenda else f"{linha}\n\n{legenda}"


def atualizar_legendas(novas: list[dict], keep=15):
    """Página com as legendas mais recentes e botão de copiar (para postar o
    rascunho do TikTok pelo celular)."""
    itens = json.loads(LEG_DB.read_text()) if LEG_DB.exists() else []
    vistos = {i["arquivo"] for i in novas}
    itens = (novas + [i for i in itens if i["arquivo"] not in vistos])[:keep]
    LEG_DB.write_text(json.dumps(itens, ensure_ascii=False, indent=1))
    blocos = []
    for n, it in enumerate(itens):
        video = it.get("video", "")
        baixar = (f'<a class="b" href="{html.escape(video)}" download>⬇ Baixar vídeo</a>' if video else "")
        if it.get("legenda_shop"):
            blocos.append(f"""
<section><h2>{html.escape(it['produto'])}</h2><small>{html.escape(it['data'])} · versão TikTok Shop</small>
<ol><li>Copie o nome e busque no TikTok Shop:<br><input id="n{n}" readonly value="{html.escape(it['produto'])}">
<button onclick="c('n{n}')">Copiar nome</button></li>
<li>Confira se é <b>exatamente o mesmo produto</b> do vídeo (modelo, cor e quantidade).</li>
<li>Abra o rascunho, marque o produto e cole a legenda:<textarea id="s{n}" readonly>{html.escape(it['legenda_shop'])}</textarea>
<button onclick="c('s{n}')">Copiar legenda Shop</button></li>
<li>Ligue <b>Conteúdo gerado por IA</b> e a divulgação comercial. Publique.</li></ol>
<details><summary>Não achei o mesmo produto no Shop</summary>
<p>Apague o rascunho e poste o vídeo normal, <b>sem marcar produto</b>:</p>
<textarea id="t{n}" readonly>{html.escape(legenda_tiktok(it['legenda']))}</textarea>
<button onclick="c('t{n}')">Copiar legenda normal</button> {baixar}</details></section>""")
            continue
        blocos.append(f"""
<section><h2>{html.escape(it['produto'])}</h2><small>{html.escape(it['data'])}</small>
<textarea id="t{n}" readonly>{html.escape(legenda_tiktok(it['legenda']))}</textarea>
<button onclick="c('t{n}')">Copiar legenda</button> {baixar}</section>""")
    LEG_PAGE.write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Legendas - Achadinhos da Bia e Nina</title>
<style>body{{font-family:system-ui,sans-serif;max-width:640px;margin:auto;padding:16px;background:#fff6f2}}
h1{{color:#ff461e;font-size:1.3rem}} section{{background:#fff;border-radius:14px;padding:12px;margin:12px 0;box-shadow:0 1px 4px #0001}}
h2{{font-size:1rem;margin:0}} ol{{padding-left:20px}} li{{margin:10px 0}} summary{{padding:8px 0;color:#555}}
input{{width:100%;box-sizing:border-box;font-size:1rem;padding:8px;margin-top:6px;border-radius:8px;border:1px solid #ddd}} textarea{{width:100%;height:150px;box-sizing:border-box;margin-top:8px;border-radius:8px;border:1px solid #ddd;padding:8px}}
button,.b{{background:#ff461e;color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:1rem;margin-top:6px;text-decoration:none;display:inline-block}} .b{{background:#222}}</style></head><body>
<h1>Legendas recentes (mais novo primeiro)</h1><p><small>No iPhone: toque em Baixar vídeo → compartilhar → Salvar vídeo. Depois poste pelo + do TikTok e cole a legenda.</small></p>{''.join(blocos)}
<script>function c(n){{const t=document.getElementById(n);t.select();try{{navigator.clipboard.writeText(t.value)}}catch(e){{document.execCommand('copy')}}}}</script>
</body></html>""")
