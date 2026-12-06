import asyncio, json, http.server, threading, functools
from playwright.async_api import async_playwright
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory='.')
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8765),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
RESP=json.dumps({"documento":"fatura_cartao","contas":[],"assinaturas":[{"nome":"Netflix","valor":55.9,"ciclo":"mensal","dia":10}],"dividas":[],"gastos":[{"descricao":"PADARIA","valor":32.5,"categoria":"mercado"}]})
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    for w in (360,390):
      pg=await b.new_page(viewport={'width':w,'height':780});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      got={}
      async def ler(route):
        got['body']=route.request.post_data;await route.fulfill(status=200,body=RESP,headers={'content-type':'text/plain'})
      await pg.route('**/.netlify/functions/ler',ler)
      await pg.goto('http://127.0.0.1:8765/gf/');await pg.wait_for_timeout(1500)
      t=await pg.inner_text('body')
      print(w,'nome' ,'Essencial · Governança Financeira' in t,'casa', 'Entrar na casa' in t,'nota','Seus dados ficam no seu celular' in t)
      await pg.screenshot(path=f'capa{w}.png')
      await pg.click('[data-start="ex"]');await pg.wait_for_timeout(800)
      await pg.screenshot(path=f'inicio{w}.png')
      # upload CSV
      await pg.evaluate("abrirUpload()");await pg.wait_for_timeout(300)
      t=await pg.inner_text('.sheet');print(' upload:', 'inteligência artificial' in t)
      await pg.set_input_files('#fileIn',files=[{'name':'fatura.csv','mimeType':'text/csv','buffer':b'data;descricao;valor\n10/11;NETFLIX.COM;55,90\n11/11;PADARIA;32,50\n'}])
      await pg.wait_for_timeout(1500)
      t=await pg.inner_text('body');print(' revisar:', 'Confira o que o app achou' in t, 'enviado texto:', 'NETFLIX' in json.loads(got.get('body','{}')).get('texto',''), 'sem prompt no envio:', 'Você organiza' not in got.get('body',''))
      await pg.screenshot(path=f'revisar{w}.png')
      await pg.keyboard.press('Escape')
      await pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove());abrirPriv()");await pg.wait_for_timeout(300)
      t=await pg.inner_text('.sheet');print(' priv:', 'só neste celular' in t, 'Anthropic' in t)
      await pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
      # Mais > Família sem casa compartilhada
      await pg.evaluate("tab='fam';render()");await pg.wait_for_timeout(300)
      t=await pg.inner_text('body');print(' fam sem casa:', 'Compartilhar esta casa' not in t)
      # limite
      await pg.unroute('**/.netlify/functions/ler');await pg.route('**/.netlify/functions/ler',lambda r:r.fulfill(status=429,body='{}'))
      await pg.evaluate("abrirUpload()");await pg.wait_for_timeout(200)
      await pg.set_input_files('#fileIn',files=[{'name':'f.csv','mimeType':'text/csv','buffer':b'NETFLIX 55,90 PADARIA 32,50 mais texto'}]);await pg.wait_for_timeout(800)
      print(' 429:', 'limite de leituras' in await pg.inner_text('body'))
      print(' erros JS:', errs)
    await b.close()
asyncio.run(main())
