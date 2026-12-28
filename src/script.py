"""Roteiro de narração + legenda do post.

Regras de transparência embutidas:
  - A apresentadora NÃO diz que comprou/usou o produto (evita depoimento falso).
  - Legenda sempre traz #publi / link de afiliado e o aviso de IA.
"""
import random
import re

import os

NOME = os.environ.get("PERSONAGEM", "Bia")

# Ganchos dos 2 primeiros segundos: (palavras do título, [(fala, texto na tela)])
# Regra: nada de "eu uso/comprei" — a Bia apresenta, não dá depoimento.
GANCHOS = [
    ("comprimido comprimidos pilula pilulas porta-comprimido porta-comprimidos",
     [("Quem toma comprimido todo dia precisa ver isso.", "PRATICIDADE\nNO DIA A DIA"),
      ("Olha que ideia prática para levar na bolsa.", "CABE NA\nBOLSA")]),
    # aparadores e barbeadores (cuidado pessoal)
    ("aparador,trimmer,barbeador,depilador,maquina de barbear,cortador de pelos,shaver",
     [("Cuidado pessoal prático e sem complicação.", "CUIDADO\nPESSOAL"),
      ("Esse aparador está entre os mais vendidos!", "APARADOR\nTOP VENDAS")]),
    # saúde bucal vem antes de "limpeza": "escova" de dente não é escova de limpar a casa
    ("dental,dente,dentes,bucal,oral b,oral-b,escova de dente,escova de dentes,escova eletrica oral,"
     "irrigador oral,irrigador bucal,fio dental,creme dental,gengiva,clareamento dental",
     [("Cuidar da saúde dental ficou muito mais fácil.", "SORRISO\nMAIS SAUDÁVEL")]),
    # carro vem antes de "organizador/suporte": "suporte para tag veicular" é coisa de carro
    ("carro automotivo veicular moto para-brisa parabrisa pedagio volante",
     [("Seu carro merece esse upgrade.", "UPGRADE\nNO CARRO"),
      ("Quem tem carro precisa ver isso.", "QUEM TEM CARRO\nPRECISA VER")]),
    ("fone,headset,caixa de som,earbuds,fones de ouvido",
     [("Som bom por esse preço?", "SOM BOM\nE BARATO?")]),
    ("lencol lencois fronha travesseiro edredom cobertor cobre-leito",
     [("Sua cama merece esse carinho.", "SUA CAMA\nMERECE")]),
    ("short shorts bermuda calca legging camiseta blusa regata vestido saia moletom",
     [("Olha esse achado para o seu guarda-roupa!", "ACHADO DE\nMODA"),
      ("Esse aqui combina com o dia a dia.", "PARA O\nDIA A DIA")]),
    ("cozinha panela frigideira cafe espresso airfryer utensilio tempero cortador ralador garrafa copo pote "
     "marmita forma assadeira chaleira coador liquidificador",
     [("Sua cozinha precisa disso!", "SUA COZINHA\nPRECISA DISSO"),
      ("Olha que ideia boa para a cozinha.", "IDEIA BOA\nPARA A COZINHA")]),
    ("organizador gaveta prateleira caixa suporte cabide vacuo saco rack nicho divisoria armario",
     [("Chega de bagunça! Olha isso.", "CHEGA DE\nBAGUNÇA"),
      ("Sua casa organizada com isso aqui.", "CASA\nORGANIZADA")]),
    ("limpeza sanitaria mop rodo aspirador pano esponja desentupidor",
     [("Limpar a casa ficou muito mais fácil.", "LIMPEZA SEM\nESFORÇO")]),
    ("led luz lampada luminaria abajur projetor neon fita",
     [("Esse detalhe muda o clima de qualquer cômodo.", "MUDA O CLIMA\nDA CASA")]),
    # sofá vem antes de "celular": "capa de sofá" não é capa de celular
    ("sofa sofas poltrona",
     [("Seu sofá de cara nova!", "SOFÁ DE\nCARA NOVA")]),
    ("celular carregador capa cabo usb power bank tablet smartwatch relogio",
     [("Quem tem celular precisa ver isso.", "VOCÊ PRECISA\nVER ISSO")]),
    ("pet cachorro gato coleira comedouro bebedouro arranhador",
     [("Tem pet em casa? Olha isso!", "TEM PET?\nOLHA ISSO")]),
    ("banheiro chuveiro toalha box saboneteira",
     [("Seu banheiro vai ficar outro.", "BANHEIRO\nRENOVADO")]),
]
GANCHOS_GERAIS = [
    ("Você não vai acreditar no preço disso!", "OLHA O PREÇO\nDISSO"),
    ("Um dos mais vendidos do {loja} agora!", "TOP VENDAS\n{LOJA}"),
    ("Para tudo e olha esse achadinho!", "PARA TUDO!"),
]
HOOKS = [g[0] for g in GANCHOS_GERAIS]  # compatibilidade


def _loja(opcao, loja):
    fala, tela = opcao
    art = "da" if loja == "Shopee" else "do"
    fala = fala.replace("do {loja}", f"{art} {loja}")
    return fala.replace("{loja}", loja), tela.replace("{LOJA}", loja.upper())


def gancho(titulo, preco, rnd, loja="AliExpress"):
    return _loja(_gancho(titulo, preco, rnd), loja)


def _gancho(titulo, preco, rnd):
    from .filtros import _norm
    t = f" {_norm(titulo)} "
    for palavras, opcoes in GANCHOS:
        termos = palavras.split(",") if "," in palavras else palavras.split()
        if any(f" {w.strip()} " in t for w in termos):
            return rnd.choice(opcoes)
    if preco is not None and preco < 30:
        return rnd.choice([("Isso custa menos que um lanche!", "MENOS QUE\nUM LANCHE")] + GANCHOS_GERAIS)
    return rnd.choice(GANCHOS_GERAIS)
CTAS = [
    f"O link está na bio. Me segue para ver um achadinho novo todo dia!",
    f"Quer o link? Está na bio. E me segue que amanhã tem mais achadinho!",
    f"Link na bio! Salva esse vídeo e me segue para não perder os próximos.",
]

STOP = {"para", "com", "de", "do", "da", "e", "o", "a", "em", "novo", "nova", "2024", "2025", "2026",
        "hot", "sale", "new", "free", "shipping", "frete", "grátis", "original"}


def short_name(title: str, max_words=6) -> str:
    t = re.sub(r"[\[\(\{].*?[\]\)\}]", " ", title)
    t = re.sub(r"[^\wÀ-ÿ\s\-]", " ", t)
    tokens = [w for w in t.split() if w.strip("-")]  # sem hífen solto ("Caixinha -")
    # números soltos saem, mas "5 andares", "3 peças" ficam (dizem o que vem no produto)
    contaveis = ("andar", "peca", "peça", "unidade", "pote", "camada", "nivel", "nível", "gaveta", "porta",
                 "lugar", "divisoria", "divisória", "compartimento", "tamanho", "cor", "par", "litro")
    words = [w for i, w in enumerate(tokens) if not w.isdigit() or
             (i + 1 < len(tokens) and tokens[i + 1].lower().startswith(contaveis))]
    out = []
    for w in words:
        if sum(1 for x in out if not x.isdigit()) >= max_words:
            break
        if out and w.lower() in STOP and len(out) >= 3:
            continue
        out.append(w)
    while out and (out[-1].isdigit() or out[-1].lower() in STOP | {"sem", "por", "e", "ou", "tipo"}):
        out.pop()
    name = " ".join(out).strip()
    return name[:1].upper() + name[1:] if name else "Esse produto"


def brl(v) -> str:
    if v is None:
        return ""
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$\u00a0{s}"


# Falas próprias da Nina (pets)
NINA_GANCHOS = [
    ("Tutor de pet, para tudo e olha isso!", "TUTOR DE PET,\nOLHA ISSO"),
    ("Seu pet vai te agradecer por esse achadinho!", "SEU PET VAI\nAMAR"),
    ("Tem cachorro ou gato em casa? Então você precisa ver isso!", "TEM PET\nEM CASA?"),
    ("Achei mais um mimo para os bichinhos!", "MIMO PARA\nO SEU PET"),
]
NINA_APRESENTA = [
    "Oi, aqui é a Nina, a doida por pets! Olha só: {name}.",
    "Oi, aqui é a Nina, e hoje o achadinho é para o seu melhor amigo: {name}.",
    "Oi, eu sou a Nina, e aqui só tem achadinho para pet! Olha esse: {name}.",
]
NINA_BENEFICIO = [
    "É daquelas coisas que deixam a rotina com o pet bem mais fácil.",
    "Pensa na carinha do seu bichinho ganhando isso!",
    "Ótimo para quem quer cuidar do pet gastando pouco.",
]
NINA_CTAS = [
    "O link está na bio. Me segue para ver achadinhos para pets todo dia!",
    "Quer o link? Está na bio. E me segue que amanhã tem mais mimo para o seu pet!",
    "Link na bio! Marca aqui aquele amigo que é apaixonado pelo pet dele.",
]


# Roteiros ajustados à mão para um produto específico (id do vídeo)
AJUSTES = {
    "sp-23899654951": {
        "nome": "Creme Booster Celimax com Retinal",
        "gancho": ("Quem ama skincare coreano precisa ver isso!", "SKINCARE\nCOREANO"),
        "uso": "É um creme com retinal, para usar à noite. De dia, use protetor solar!",
        "selos": ["Uso à noite", "Protetor solar de dia"],
        "aviso": "Uso noturno; use protetor solar durante o dia. Pele sensível: teste antes em uma área pequena. "
                 "Grávidas, tentantes e lactantes: fale com seu médico antes de usar retinoides.",
    },
    # TikTok Shop, 24/12/2026 (falas só com o que está no título do anúncio)
    "tt-1737563254555445215": {
        "nome": "Chaleira elétrica de inox",
        "gancho": ("Água quente para o café sem ligar o fogão!", "CAFÉ SEM\nLIGAR O FOGÃO"),
        "uso": "Ela desliga sozinha. Confira se a sua é 110 ou 220.",
        "selos": ["Desliga sozinha", "110V ou 220V"]},
    "tt-1737215960788927997": {
        "nome": "Touca calmante para cães",
        "gancho": ("Seu cachorro sofre com os fogos? Olha isso!", "CACHORRO COM\nMEDO DE FOGOS?"),
        "uso": "Ela abafa o barulho dos fogos. Acostume o cão antes da festa.",
        "selos": ["Para fogos e trovão", "Coloque aos poucos"],
        "aviso": "O resultado varia de cão para cão. Se o medo for intenso, fale com o veterinário."},
    "tt-1736730001935074746": {  # para cães; aberta parece uma flor e salta virando bola
        "nome": "Bola que vira disco para cães",
        "gancho": ("Seu cachorro tem energia de sobra?", "CACHORRO COM\nENERGIA DE SOBRA?"),
        "uso": "Aberta, parece uma flor. Depois ela salta e vira bola!",
        "selos": ["Disco que vira bola", "Com luz de LED"],
        "aviso": "Brinque sempre com supervisão e não deixe o cão roer. Confira o tamanho no anúncio."},
    "tt-1731394081422935568": {
        "nome": "Bebedouro e comedouro para cães e gatos",
        "gancho": ("Tem pet em casa? Olha isso!", "TEM PET?\nOLHA ISSO"),
        "uso": "Água e comida no mesmo lugar, para cães e gatos.",
        "selos": ["Água e comida", "Cães e gatos"]},
    "tt-1737745656757978709": {
        "nome": "Máquina de barbear 3 em 1",
        "gancho": ("Barba e pelos em dia com um aparelho só!", "3 EM 1 PARA\nA BARBA"),
        "uso": "Ela barbeia, apara e corta os pelos. É recarregável e bivolt.",
        "selos": ["Recarregável", "Bivolt"]},
    "tt-1733952678206277114": {
        "nome": "Jogo de toalhas com 4 peças",
        "gancho": ("Toalha de hotel no seu banheiro!", "TOALHA\nDE HOTEL"),
        "uso": "Duas de banho e duas de rosto, felpudas, só de algodão.",
        "selos": ["2 de banho + 2 de rosto", "100% algodão"]},
    "tt-1737752390616123028": {
        "nome": "Kit com 2 protetores solares com cor",
        "gancho": ("Protetor e cor no mesmo passo!", "PROTETOR\nCOM COR"),
        "uso": "É da Principia, com dois de 30 ml. Escolha o seu tom.",
        "selos": ["2 de 30 ml", "Escolha o seu tom"]},
}


# ---------- versão TikTok Shop ----------
# O vídeo que leva produto marcado do TikTok Shop não pode citar outra loja nem mandar comprar
# fora do TikTok. Também não fala preço, vendas nem nota: esses números são da Shopee/AliExpress.
# Formato curto para segurar até o fim: gancho > nome > uso > uma única chamada final.
GANCHOS_SHOP = [("Você sabia que isso existia?", "VOCÊ SABIA QUE\nISSO EXISTIA?"),
                ("Quem aí estava precisando disso?", "QUEM PRECISAVA\nDISSO?")]
MEIO_SHOP = ["Olha os detalhes de pertinho.", "Dá uma olhada em cada detalhe."]
FINAIS_SHOP = [
    "Você usaria? Me conta aqui! O preço está no carrinho laranja.",
    "Salva para não esquecer! O produto está no carrinho laranja.",
    "Manda para quem precisa ver isso! Está no carrinho laranja.",
]
# Hashtags do nicho (no máximo 2), pela palavra que aparece no nome ou no título do produto
TAGS_SHOP = [
    ("cao caes cachorro gato gatos pet coleira bebedouro comedouro", ["#pets", "#tutordepet"]),
    ("solar solares maquiagem creme serum skincare", ["#skincare", "#cuidadoscomapele"]),
    ("barbear barbeador aparador barba", ["#barba", "#cuidadomasculino"]),
    ("toalha toalhas banheiro chuveiro", ["#banheiro", "#casaorganizada"]),
    ("gancho ganchos organizador gaveta prateleira cabide cesto", ["#organizacao", "#casaorganizada"]),
    ("cozinha panela chaleira pote potes garrafa airfryer tempero", ["#cozinha", "#utilidadesdomesticas"]),
    ("short shorts bermuda legging camiseta blusa vestido", ["#moda", "#lookdodia"]),
]
PROIBIDO_SHOP = re.compile(r"\{loja\}|shopee|aliexpress|preço|vendid|vendas|lanche|barato|bio", re.I)


def build_shop(product: dict) -> dict:
    ajuste = AJUSTES.get(product["id"], {})
    rnd = random.Random(f"shop-{product['id']}")
    nome = product.get("persona_nome") or NOME
    name = ajuste.get("nome") or product.get("short_name") or short_name(product["title"])
    name = re.sub(r"\b(shopee|aliexpress)\b", "", name, flags=re.I)
    name = " ".join(name.split()) or "Esse produto"
    nina = product.get("persona") == "nina" and not product.get("persona_forcada")
    if nina:
        g, meio = rnd.choice(NINA_GANCHOS), rnd.choice(NINA_BENEFICIO[:2])
    else:
        g = ajuste.get("gancho") or _gancho(product["title"], None, rnd)
        meio = rnd.choice(MEIO_SHOP)
    if PROIBIDO_SHOP.search(" ".join(g)) or g in GANCHOS_GERAIS:
        g = rnd.choice(GANCHOS_SHOP)
    # sem "oi, aqui é a Bia" e sem frase de enchimento quando já existe uma explicação de uso
    lines = [g[0], f"Olha só: {name}!", ajuste.get("uso") or meio, rnd.choice(FINAIS_SHOP)]
    from .filtros import _norm
    palavras = set(_norm(f"{name} {product['title']}").split())
    nicho = next((t for w, t in TAGS_SHOP if palavras & set(w.split())), ["#pets", "#tutordepet"] if nina else ["#achadinhos"])
    tags = ["#achadinhosdabiaenina", *nicho, "#tiktokshop", "#publi"]
    caption = (f"{'🐾' if nina else '🔥'} {name}\n" + (ajuste["uso"] + "\n" if ajuste.get("uso") else "")
               + "🛒 Toque no carrinho laranja para ver o preço de hoje\n\nVocê usaria? Me conta aqui 👇\n\n"
               + (ajuste["aviso"] + "\n\n" if ajuste.get("aviso") else "")
               + f"Posso receber comissão pelas compras. {nome} é uma personagem criada por IA.\n\n" + " ".join(tags))
    return {"name": name, "lines": lines, "hook_screen": g[1], "caption": caption, "price": "", "orig": "",
            "disc": None, "sold": 0, "rating": None, "store": "TikTok Shop", "persona_nome": nome,
            "uso": ajuste.get("uso"), "selos": ajuste.get("selos"), "cta_tela": "TOQUE NO\nCARRINHO LARANJA"}


# Final do vídeo com o número do produto na vitrine (máximo de 78 letras: é o que cabe na legenda da tela)
CTAS_NUM = [
    "Compre já! O link está no perfil: é o produto número {num}.",
    "Quer um? Compre já pelo link no perfil, produto número {num}.",
    "Gostou? Compre já: link no perfil, produto número {num}. E me segue!",
]


def build(product: dict, seed=None) -> dict:
    ajuste = AJUSTES.get(product["id"], {})
    rnd = random.Random(seed or product["id"])
    nome = product.get("persona_nome") or NOME
    name = ajuste.get("nome") or product.get("short_name") or short_name(product["title"])
    price = brl(product.get("price"))
    orig = brl(product.get("original_price"))
    disc = product.get("discount")
    sold = int(product.get("sold") or 0)
    rating = product.get("rating")

    loja = product.get("store", "AliExpress")
    # Nina escolhida à mão para um produto que não é de pet: falas gerais, sem tema pet
    nina = product.get("persona") == "nina" and not product.get("persona_forcada")
    if nina:
        fala_gancho, tela_gancho = rnd.choice(NINA_GANCHOS)
        lines = [fala_gancho, rnd.choice(NINA_APRESENTA).format(name=name)]
    else:
        fala_gancho, tela_gancho = gancho(product["title"], product.get("price"), rnd, loja)
        if ajuste.get("gancho"):
            fala_gancho, tela_gancho = ajuste["gancho"]
        lines = [fala_gancho, f"Oi, aqui é a {nome}! Olha só: {name}."]
    if ajuste.get("uso"):
        lines.append(ajuste["uso"])
    if price and orig and disc and disc not in ("0", ""):
        lines.append(f"De {orig} por apenas {price}. São {disc} por cento de desconto.")
    elif price:
        lines.append(f"Está saindo por {price}.")
    social = []
    if sold >= 100:
        social.append(f"{sold:,}".replace(",", ".") + " pedidos")
    if rating:
        social.append(f"{rating} por cento de avaliações positivas")
    if social:
        lines.append("Já são " + " e ".join(social) + ".")
    if nina:
        lines.append(rnd.choice(NINA_BENEFICIO))
    num = product.get("num")
    lines.append(rnd.choice(CTAS_NUM).format(num=num) if num else rnd.choice(NINA_CTAS if nina else CTAS))

    tag_loja = loja.lower()
    tags = ["#achadinhosdabiaenina", "#achadinhos", f"#{tag_loja}", f"#achados{tag_loja}", "#comprasonline", "#promoção", "#publi"]
    if nina:
        tags[4:4] = ["#pets", "#achadinhospet"]
    caption = (
        (f"🐾 Achadinho pet da {nome}: {name}\n" if nina else f"{name} 🔥\n")
        + (f"💸 {price}" + (f" (de {orig}, -{disc}%)" if disc and disc != "0" else "") + "\n" if price else "")
        + f"🛒 Loja: {loja}\n"
        + (f"🛒 Compre já: link no perfil, produto nº {num}\n\n" if num else "🔗 Link na bio / comentários\n\n")
        + (ajuste["aviso"] + "\n\n" if ajuste.get("aviso") else "") +
        "Preço e disponibilidade podem mudar no site. Link de afiliado: posso receber comissão.\n"
        f"{nome} é uma personagem criada por IA.\n\n" + " ".join(tags)
    )
    return {"name": name, "lines": lines, "hook_screen": tela_gancho, "caption": caption, "price": price, "orig": orig,
            "disc": disc, "sold": sold, "rating": rating, "store": loja, "persona_nome": nome,
            "uso": ajuste.get("uso"), "selos": ajuste.get("selos"), "num": num,
            "cta_tela": f"COMPRE JÁ\nLINK NO PERFIL\nPRODUTO Nº {num}" if num else None}
