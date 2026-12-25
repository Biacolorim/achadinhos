import json,os,sys
sys.path.insert(0,'.')
import requests
from src.shopee import ShopeeAffiliate
p=ShopeeAffiliate(os.environ['SHOPEE_APP_ID'],os.environ['SHOPEE_APP_SECRET']).produto_por_link('https://shopee.com.br/product/1938932330/57323290984')
json.dump([{k:x[k] for k in('title','images','price','sold','rating')} for x in p],open('consulta/produto.json','w'),ensure_ascii=False,indent=1)
if p and p[0]['images']: open('consulta/foto.jpg','wb').write(requests.get(p[0]['images'][0],timeout=30).content)
