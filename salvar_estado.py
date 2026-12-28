"""Salva histórico, vitrine e registros no repositório SEM conflito, mesmo quando
outra execução salvou no meio do caminho: junta as listas das duas versões."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.vitrine import mais_novos  # noqa: E402

ARQUIVOS = {  # arquivo: campo que identifica cada item (None = lista simples)
    "data/historico.json": None,
    "data/vitrine.json": "id",
    "data/legendas.json": "arquivo",
    "data/instagram_publicados.json": "arquivo",
    "data/youtube_publicados.json": "arquivo",
    "data/tiktok_enviados.json": "arquivo",
    "data/shop_videos.json": "arquivo",
}
LIMITES = {"data/historico.json": 2000, "data/vitrine.json": 300, "data/legendas.json": 15}


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=check)


def juntar(local, outro, chave):
    """Junta as duas versões deixando os itens NOVOS no topo: primeiro os que só
    esta execução tem, depois os que só a outra execução salvou, e por fim os
    antigos, que as duas já tinham. (Antes, os novos da outra execução iam parar
    no fim da lista e podiam até ser cortados pelo limite.)"""
    def k(item):
        return json.dumps(item, sort_keys=True) if chave is None else item.get(chave)
    chaves_local = {k(i) for i in local}
    chaves_outro = {k(i) for i in outro}
    so_local = [i for i in local if k(i) not in chaves_outro]
    so_outro = [i for i in outro if k(i) not in chaves_local]
    vistos, saida = set(), []
    for item in so_local + so_outro + outro + local:
        if k(item) in vistos:
            continue
        vistos.add(k(item))
        saida.append(item)
    return saida


def ler(caminho):
    p = ROOT / caminho
    try:
        return json.loads(p.read_text()) if p.exists() else []
    except ValueError:
        return []


def main():
    git("config", "user.name", "bot-afiliado")
    git("config", "user.email", "bot@users.noreply.github.com")
    nossos = {c: ler(c) for c in ARQUIVOS}  # o que esta execução gerou
    for tentativa in range(3):
        git("fetch", "-q", "origin", "main")
        git("checkout", "-q", "-f", "-B", "main", "origin/main")  # versão mais nova do repositório
        for caminho, chave in ARQUIVOS.items():
            junto = juntar(nossos[caminho], ler(caminho), chave)
            if caminho == "data/vitrine.json":  # vale a versão mais nova de cada produto, na ordem de postagem
                junto = mais_novos(nossos[caminho] + ler(caminho))
            junto = junto[:LIMITES.get(caminho, 500)]
            if junto:
                (ROOT / caminho).parent.mkdir(exist_ok=True)
                (ROOT / caminho).write_text(json.dumps(junto, ensure_ascii=False, indent=1))
        from src import shop_pagina, vitrine  # refaz as páginas a partir dos dados já juntados
        vitrine.update([])
        vitrine.atualizar_legendas([])
        shop_pagina.gerar()
        for f in ["docs"] + list(ARQUIVOS):
            if (ROOT / f).exists():
                git("add", f)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            print("Nada novo para salvar.")
            return
        git("commit", "-q", "-m", "Vitrine e histórico")
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            print("Vitrine e histórico salvos.")
            return
        print(f"Outra execução salvou antes; juntando de novo (tentativa {tentativa + 2})...")
    sys.exit("Não foi possível salvar depois de 3 tentativas.")


if __name__ == "__main__":
    main()
