# Automação de Afiliado AliExpress: vídeos diários dos mais vendidos

Todo dia, no GitHub Actions (grátis), a automação:

1. Consulta a **API oficial de Afiliados** e pega os produtos **mais vendidos** (`hotproduct.query`, ordenados por volume, em BRL e enviados ao Brasil).
2. Gera o **link de afiliado rastreado** de cada produto (`link.generate`) com o seu Tracking ID.
3. Cria um **vídeo vertical 1080x1920** (TikTok, Reels e Shorts) com uma apresentadora loira gerada por IA, fotos do produto, preço, desconto, número de vendidos, narração neural em pt-BR e legendas.
4. Gera `legendas.txt` e `postagens.csv` com a legenda pronta, as hashtags e o link.
5. Atualiza uma página de **"link na bio"** (GitHub Pages) com todos os produtos dos vídeos.

Ferramentas gratuitas usadas: Pollinations.ai/Flux (imagem da apresentadora), edge-tts (vozes Francisca/Thalita), FFmpeg + Pillow (edição) e GitHub Actions (execução).

---

## 1. Obter as credenciais do AliExpress (uma vez)

1. Entre em **portals.aliexpress.com** com sua conta de afiliado. Em *Ad Center → Tracking ID*, crie um ID (ex.: `tiktok`) e copie. Esse é o **ALI_TRACKING_ID**.
2. Acesse **openservice.aliexpress.com** (Open Platform), faça login com a mesma conta e cadastre-se como desenvolvedor *Affiliate*.
3. Em *App Console → Create App*, escolha o tipo **Affiliates API** e preencha nome e descrição (ex.: "gerador de conteúdo de afiliado"). A aprovação costuma levar de 1 a 3 dias.
4. Quando o app for aprovado, copie o **App Key** e o **App Secret**.

## 2. Subir no GitHub

1. Crie um repositório **privado** no GitHub e envie todo o conteúdo desta pasta.
2. Vá em *Settings → Secrets and variables → Actions → New repository secret* e crie:
   - `ALI_APP_KEY`
   - `ALI_APP_SECRET`
   - `ALI_TRACKING_ID`
   - `POLLINATIONS_TOKEN` (opcional: token grátis em auth.pollinations.ai, deixa a geração mais estável)
3. Na aba *Variables* (opcional), crie:
   - `QTD_VIDEOS`: vídeos por dia (padrão 3)
   - `CATEGORIAS`: IDs de categoria separados por vírgula (ex.: `44,1501,15`), para focar no seu nicho
   - `PRECO_MIN` / `PRECO_MAX`: faixa de preço em reais (produtos de R$ 20 a R$ 150 costumam converter melhor)
   - `PERSONA_SEED`: número que define o rosto da apresentadora. Troque para gerar outra pessoa
4. Em *Actions*, ative os workflows e clique em **Run workflow** para o primeiro teste.

O primeiro teste vai rodar sem horário fixo. Depois disso, a automação roda todo dia às **07:17** (horário de Brasília). Para mudar o horário, edite o `cron` em `.github/workflows/videos-diarios.yml`.

## 3. Página "link na bio"

Vá em *Settings → Pages → Source: Deploy from branch → main / docs*. O endereço vai ser `https://SEU_USUARIO.github.io/NOME_DO_REPO/`. Coloque esse link na bio do TikTok, do Instagram e do YouTube. Ele lista os produtos mais recentes (com busca) e cada um abre o seu link de afiliado.

> Observação: o GitHub Pages em repositório privado exige plano pago. No plano grátis, deixe o repositório público (os segredos continuam protegidos) ou publique só a pasta `docs/` em outro repositório público.

## 4. Rotina diária (cerca de 5 min)

1. Abra *Actions → última execução → Artifacts* e baixe `videos-N.zip`.
2. Cada vídeo vem com a legenda pronta em `legendas.txt`.
3. Poste no TikTok, Reels e Shorts. **Ative o rótulo de conteúdo gerado por IA** de cada app (o TikTok tem "AI-generated content", o Instagram tem "Rótulo de IA" e o YouTube tem "Conteúdo alterado ou sintético").
4. Cole o link de afiliado no primeiro comentário e deixe o link da vitrine na bio.

## 5. Apresentadora com rosto fixo (recomendado)

Ter sempre a mesma "influenciadora" cria reconhecimento. A melhor forma de garantir isso:

- Rode uma vez, abra as imagens em `cache/` (ou gere imagens no Leonardo.ai, Ideogram ou Bing Image Creator com o mesmo prompt do arquivo `src/persona.py`).
- Escolha de 4 a 8 fotos boas da mesma moça e coloque na pasta **`persona/`**.
- Quando a pasta `persona/` tem imagens, a automação usa só elas e não gera novas.

## 6. Testar no seu PC (opcional)

```bash
pip install -r requirements.txt     # precisa do FFmpeg instalado
python main.py --demo               # usa os produtos de exemplo, sem API
python main.py --qtd 5 --categorias 44 --preco-max 150
```

## Boas práticas que protegem sua conta

- **Transparência:** o vídeo já mostra "Apresentadora gerada por IA" e "#publi", e a legenda informa o link de afiliado. Isso atende ao Guia de Publicidade por Influenciadores do CONAR e às regras do TikTok, Meta e YouTube. Contas que escondem que usam IA ou que fazem publicidade sem identificação podem perder alcance ou ser removidas.
- **Sem depoimento falso:** o roteiro apresenta o produto (preço, desconto, quantidade vendida) e a apresentadora não diz que comprou ou usou. Mantenha assim se você editar os textos em `src/script.py`.
- **Ritmo:** de 1 a 3 posts por dia em cada rede, de forma constante, funciona melhor do que despejar 20 vídeos iguais (as plataformas penalizam conteúdo repetitivo).
- **Variação:** edite os ganchos (`HOOKS`) e os chamados para ação (`CTAS`) em `src/script.py` de tempos em tempos. Para colocar música de fundo, adicione `assets/music.mp3` (use faixas livres de direitos, como as da Biblioteca de Áudio do YouTube).

## Estrutura

```
main.py                    orquestra tudo
src/aliexpress.py          API de afiliados (assinatura HMAC-SHA256)
src/persona.py             apresentadora IA (pasta persona/ ou Pollinations)
src/script.py              roteiro de narração + legenda com hashtags
src/tts.py                 narração pt-BR (edge-tts)
src/render.py              montagem do vídeo (Pillow + FFmpeg)
src/vitrine.py             página link na bio (docs/index.html)
.github/workflows/         agendamento diário
data/historico.json        produtos já postados (evita repetição)
```
