"""Vídeos institucionais das apresentadoras (sem produto):
  apresentacao.mp4  -> "Oi, eu sou a Bia..." / "E eu sou a Nina..."
  link_na_bio.mp4   -> pede para tocar no link da bio
Uso: python gerar_apresentacao.py --saida videos_apresentacao
"""
import argparse
import subprocess
from pathlib import Path

from src import render, tts
from src.persona import PERSONAS

ROOT = Path(__file__).resolve().parent

# (quem, foto, título na tela, fala)
VIDEOS = {
    "apresentacao": [
        ("bia", "gancho_lari_01.jpg", "OI, EU SOU A BIA!",
         "Oi, eu sou a Bia! Todo dia eu garimpo os achadinhos mais vendidos."),
        ("bia", "lari_02.jpg", "SHOPEE E\nALIEXPRESS",
         "Tudo da Shopee e do AliExpress, com preço bom de verdade."),
        ("bia", "lari_05.jpg", "CASA, COZINHA\nE DIA A DIA",
         "Coisas úteis para a sua casa, a sua cozinha e o seu dia a dia."),
        ("nina", "gancho_nina_01.jpg", "E EU SOU A NINA!",
         "E eu sou a Nina! Eu cuido dos achadinhos para pets."),
        ("nina", "nina_nina_02.jpg", "MIMOS PARA\nO SEU PET",
         "Brinquedos, caminhas e mimos para o seu bichinho."),
        ("nina", "nina_nina_03.jpg", "BEM AVALIADOS",
         "Tudo com boas avaliações de quem já comprou."),
        ("bia", "cta_lari_16.jpg", "ACHADINHOS DA\nBIA E NINA",
         "Somos personagens de IA, mas os achadinhos são reais!"),
        ("nina", "cta_nina_01.jpg", "SEGUE A GENTE!",
         "Segue a gente para não perder nenhum!"),
    ],
    "link_na_bio": [
        ("bia", "gancho_cta_lari_04.jpg", "GOSTOU DE ALGUM\nACHADINHO?",
         "Gostou de algum achadinho? Todos os links estão na nossa bio!"),
        ("nina", "cta_nina_02.jpg", "TOQUE NO\nLINK DA BIO",
         "É só tocar no link da bio e escolher o produto do vídeo."),
        ("bia", "cta_lari_17.jpg", "DIRETO\nPARA A LOJA",
         "Você vai direto para a loja, sem precisar procurar."),
        ("nina", "cta_nina_03.jpg", "LINK NA BIO\nSIGA A GENTE",
         "E segue a gente, que todo dia tem achadinho novo!"),
    ],
}


def foto(quem, nome):
    pasta = ROOT / PERSONAS[quem]["pasta"]
    p = pasta / nome
    if not p.exists():  # se a foto mudar de nome, usa a primeira da pasta
        p = sorted(x for x in pasta.iterdir() if x.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})[0]
    return render.load_image(p)


def montar(nome, cenas, saida: Path) -> Path:
    work = saida / f"_work_{nome}"
    work.mkdir(parents=True, exist_ok=True)
    partes = []
    for i, (quem, arq, titulo, fala) in enumerate(cenas):
        cfg = PERSONAS[quem]
        audio = work / f"a{i}.mp3"
        dur = tts.speak(fala, audio, voice=cfg["voz"])
        ov = render.overlay(fala, headline=titulo, nome=cfg["nome"])
        parte = work / f"s{i}.mp4"
        render.render_scene(render.background_cover(foto(quem, arq)), ov, audio, dur, parte, zoom_in=(i % 2 == 0))
        partes.append(parte)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in partes))
    out = saida / f"{nome}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    print(f"✔ {out} ({tts.duration(out):.1f}s)")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default="videos_apresentacao")
    a = ap.parse_args()
    s = Path(a.saida)
    s.mkdir(exist_ok=True)
    for nome, cenas in VIDEOS.items():
        montar(nome, cenas, s)
