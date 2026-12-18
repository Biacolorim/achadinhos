"""Gera fotos candidatas de uma apresentadora (ex.: Nina) na pasta dela (persona_nina/).

Depois é só apagar no GitHub as fotos em que o rosto ficou diferente: o robô usa
as que sobrarem em todos os vídeos dela. Fotos com "gancho" no nome abrem o vídeo
e com "cta" fecham.

Uso: python gerar_personagem.py --persona nina --qtd 10
"""
import argparse
import os
from pathlib import Path

from src import persona

NOMES = ["cta", "gancho", "gancho", "gancho_cta"]  # combina com a ordem de persona.POSES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--persona", default="nina")
    ap.add_argument("--qtd", type=int, default=10)
    args = ap.parse_args()
    cfg = persona.PERSONAS[args.persona]
    pasta = persona.ROOT_DIR / cfg["pasta"]
    pasta.mkdir(exist_ok=True)
    inicio = len(list(pasta.glob("*.jpg")))
    feitas = 0
    for i in range(inicio, inicio + args.qtd):
        destino = pasta / f"{NOMES[i % len(NOMES)]}_{args.persona}_{i + 1:02d}.jpg"
        if persona.generate(cfg["seed"], destino, i, os.environ.get("POLLINATIONS_TOKEN", ""), args.persona):
            feitas += 1
            print(f"✔ {destino.name}")
    print(f"{feitas} foto(s) novas em {pasta.name}/")


if __name__ == "__main__":
    main()
