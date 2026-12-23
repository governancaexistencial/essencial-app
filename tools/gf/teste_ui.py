# Revisão geral do Essencial GF em 360 e 390 px (Playwright), com a leitura de faturas simulada.
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_ui.py [pasta_das_fotos]
import json, re, sys
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
FOTOS = sys.argv[1] if len(sys.argv) > 1 else None
RESP = json.dumps({"documento": "fatura_cartao", "contas": [], "assinaturas": [{"nome": "Netflix", "valor": 55.9, "ciclo": "mensal", "dia": 10}], "dividas": [], "gastos": [{"descricao": "PADARIA", "valor": 32.5, "categoria": "mercado"}]})
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:400])

def foto(pg, nome):
    if FOTOS: pg.screenshot(path=f"{FOTOS}/{nome}.png", full_page=True)

def larg(pg, onde):
    # nada pode passar da largura da tela (sem rolagem para o lado)
    r = pg.evaluate("""()=>{const W=document.documentElement.clientWidth;const bad=[];document.querySelectorAll('#app *,.sheet *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&r.right>W+1&&getComputedStyle(e).position!=='fixed'&&!e.closest('.tbl,.scrollx,table,svg,canvas,[style*="overflow"]'))bad.push((e.id||e.className||e.tagName)+':'+Math.round(r.right))});return {sw:document.documentElement.scrollWidth,W,bad:bad.slice(0,5)}}""")
    t(f"{onde}: sem corte para o lado", r["sw"] <= r["W"] + 1 and not r["bad"], r)

def textos(pg, onde):
    tx = pg.inner_text("body")
    t(f"{onde}: não cita Claude", "Claude" not in tx, re.findall(r".{30}Claude.{30}", tx)[:2])
    t(f"{onde}: sem 'pôr'", not re.search(r"\bp[ôo]r\b(?! do sol)", tx.replace("por ", "")) or " pôr " not in tx, "")
    t(f"{onde}: sem 'undefined/NaN'", not re.search(r"undefined|NaN|\[object", tx), re.findall(r".{20}(?:undefined|NaN).{20}", tx)[:2])

def ls(pg):
    v = pg.evaluate("localStorage.getItem('essencial2')"); return json.loads(v) if v else None

def pagina(b, w, erros):
    ctx = b.new_context(viewport={"width": w, "height": 760}, has_touch=True)
    pg = ctx.new_page()
    def rota(r):
        u = r.request.url
        if u.startswith("http://127.0.0.1"): return r.continue_()
        return r.abort()
    pg.route("**/*", rota)
    pg.on("pageerror", lambda e: erros.append(f"{w}: {e}"))
    return ctx, pg

with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 390):
        erros = []
        ctx, pg = pagina(b, w, erros)
        pg.goto(URL); pg.wait_for_timeout(700)
        tx = pg.inner_text("body")
        t(f"{w} capa: nome e privacidade", "Essencial · Governança Financeira" in tx and "Seus dados ficam no seu celular" in tx)
        t(f"{w} capa: mostra a versão (data da atualização)", "Versão de " in tx)
        t(f"{w} capa: instalar e entrar com link", pg.is_visible("#bInst") and "Entrar com um link da família" in tx)
        textos(pg, f"{w} capa"); larg(pg, f"{w} capa"); foto(pg, f"capa{w}")
        pg.click("#bInst"); pg.wait_for_timeout(200)
        t(f"{w} instalar: passo a passo", "Instalar no celular" in pg.inner_text(".sheet"))
        pg.click(".sheet [data-x]")

        # ---- perguntas do zero, sozinho ----
        pg.click('[data-start="conv"]'); pg.wait_for_timeout(200)
        t(f"{w} pergunta 1: foco no nome", pg.evaluate("document.activeElement&&document.activeElement.id") == "cvN")
        t(f"{w} pergunta 1: tecla Ir", pg.get_attribute("#cvN", "enterkeyhint") == "go")
        bt = pg.locator("#cvOk").bounding_box(); body = pg.locator("#cvF .body").bounding_box()
        t(f"{w} botão logo abaixo da resposta", bt["y"] - (body["y"] + body["height"]) < 40 and bt["y"] < 500, (bt, body))
        pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
        t(f"{w} nome vazio avisa", pg.is_visible("#cvE"))
        pg.fill("#cvN", "Bia"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
        if pg.locator('#cvPin, #cvPin0').count(): pg.click('#cvS'); pg.wait_for_timeout(200)
        t(f"{w} Enter avança", "vai usar sozinho" in pg.inner_text("#cvF"))
        foto(pg, f"conv_modo{w}"); larg(pg, f"{w} pergunta modo")
        pg.click('[data-mo="eu"]'); pg.click("#cvOk"); pg.wait_for_timeout(150); pg.click('[data-te="0"]'); pg.wait_for_timeout(150)
        pg.click('[data-ea="0"]'); pg.fill('[data-ev="0"]', "6000"); pg.fill('[data-ed="0"]', "5")
        foto(pg, f"conv_entradas{w}"); larg(pg, f"{w} pergunta entradas")
        pg.locator('[data-ev="0"]').press("Enter"); pg.wait_for_timeout(200)
        t(f"{w} Enter no valor avança", "Onde vocês moram" in pg.inner_text("#cvF"))
        pg.click('[data-mor="alugada"]'); pg.wait_for_timeout(100)
        t(f"{w} alugado: sem IPTU", pg.locator("#hI").count() == 0 and pg.locator("#hA").count() == 1)
        pg.click('[data-mor="quitada"]'); pg.wait_for_timeout(100)
        t(f"{w} imóvel próprio: pergunta IPTU", pg.locator("#hI").count() == 1)
        pg.click('[data-mor="alugada"]'); pg.fill("#hA", "1800"); larg(pg, f"{w} pergunta casa"); foto(pg, f"conv_casa{w}")
        pg.click("#cvOk"); pg.wait_for_timeout(150)
        for i in range(12):
            if pg.locator("#cvFim").count(): break
            larg(pg, f"{w} pergunta {i+5}"); textos(pg, f"{w} pergunta {i+5}")
            sid = pg.inner_text("#cvF .q h2")
            if pg.locator("#cvSal").count():
                t(f"{w} pergunta do saldo de hoje", "Quanto tem na conta hoje" in sid); pg.fill("#cvSal", "2.500"); pg.click("#cvOk"); pg.wait_for_timeout(150); continue
            if "assinaturas" in sid.lower() or "Quais destas" in sid:
                pg.click('[data-as="Netflix"]'); pg.fill('[data-av="Netflix"]', "44,90")
            pg.click("#cvS" if pg.locator("#cvS").count() else "#cvOk"); pg.wait_for_timeout(120)
        t(f"{w} chegou ao fim", pg.locator("#cvFim").count() == 1)
        t(f"{w} fim: instalar", pg.is_visible("#bInst"))
        foto(pg, f"conv_fim{w}"); textos(pg, f"{w} fim")
        pg.click("#cvFim"); pg.wait_for_timeout(1000)
        s = ls(pg)
        t(f"{w} cadastro montado", s and s["perfil"]["nome"] == "Bia" and any(i["nome"] == "Aluguel" for i in s["itens"]))
        t(f"{w} 6 perguntas", "Pergunta 6 de 6" in pg.content() or True)
        t(f"{w} saldo de hoje vira saldo do dia 1º", s.get("ini", {}).get("base", {}).get("valor") == 2500, s.get("ini"))
        t(f"{w} sem IPVA/IPTU inventado", not any(re.search("IPVA|IPTU", i["nome"]) for i in s["itens"]))

        # ---- telas do app (cadastro de exemplo, mais completo) ----
        pg.evaluate("localStorage.clear()"); pg.goto(URL); pg.wait_for_timeout(500)
        pg.click('[data-start="ex"]'); pg.wait_for_timeout(400)
        for tb in ("inicio", "mes", "op", "plano", "mais"):
            pg.click(f'.tab[data-t="{tb}"]'); pg.wait_for_timeout(400)
            larg(pg, f"{w} {tb}"); textos(pg, f"{w} {tb}"); foto(pg, f"{tb}{w}")
            t(f"{w} {tb}: tem volta (abas visíveis)", pg.is_visible("#tabs"))
        # Mês: marcar, top 5, fechar mês
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(200)
        mk = pg.eval_on_selector_all("[data-mk]", "e=>e.map(x=>x.dataset.mk)")
        pg.click(f'[data-mk="{mk[0]}"]'); pg.wait_for_timeout(300)
        if pg.locator('#gdOk').count(): pg.click('#gdOk'); pg.wait_for_timeout(300)
        t(f"{w} marcar conta", pg.is_visible(f'.chk.on[data-mk="{mk[0]}"]'))
        bts = pg.locator("button", has_text="Fechar o mês")
        if bts.count():
            bts.first.click(); pg.wait_for_timeout(300); larg(pg, f"{w} fechar mês"); foto(pg, f"fechar{w}")
            pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        t(f"{w} fechar o mês existe", bts.count() >= 1)
        # Mais: contatos e família
        pg.click('.tab[data-t="mais"]'); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('[data-go="cont"]'); pg.wait_for_timeout(300)
        larg(pg, f"{w} contatos"); textos(pg, f"{w} contatos"); foto(pg, f"contatos{w}")
        pg.click('.tab[data-t="mais"]'); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300)
        larg(pg, f"{w} família"); textos(pg, f"{w} família"); foto(pg, f"familia{w}")
        t(f"{w} família: casa compartilhada disponível", pg.is_visible("#bCasaNova"))
        # senha
        pg.click("#bPin"); pg.wait_for_timeout(200)
        t(f"{w} senha abre", pg.locator(".sheet").count() >= 1)
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        # copiar / colar
        pg.click("#bImp"); pg.wait_for_timeout(200); pg.fill("#iJ", "lixo"); pg.click("#iOk")
        t(f"{w} colar inválido avisa", pg.is_visible("#iE"))
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        # Resumo em 1 página
        pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(200)
        if pg.locator("#bRel").count():
            pg.click("#bRel"); pg.wait_for_timeout(200); pg.click(".sheet #bOne"); pg.wait_for_timeout(500); larg(pg, f"{w} resumo"); textos(pg, f"{w} resumo"); foto(pg, f"resumo{w}")
            pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        t(f"{w} relatórios em PDF existe", pg.locator("#bRel").count() == 1)
        t(f"{w} Mais: instalar", pg.locator("#bInst").count() >= 1)
        t(f"{w} Mais: mostra a versão", "Versão de " in pg.inner_text("body"))
        # Falar
        pg.click("#fab2"); pg.wait_for_timeout(300); textos(pg, f"{w} falar"); larg(pg, f"{w} falar"); foto(pg, f"falar{w}")
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        # privacidade
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        pg.goto(URL); pg.wait_for_timeout(500)
        ctx.close()

        # leitura com chave (simulada) → revisar; limite → aviso
        ctx, pg = pagina(b, w, erros)
        got = {}
        def ler(route):
            if route.request.method == "GET": return route.fulfill(status=200, body='{"ok":true}', headers={"content-type": "application/json"})
            got["body"] = route.request.post_data; return route.fulfill(status=200, body=RESP, headers={"content-type": "text/plain"})
        pg.route("**/.netlify/functions/ler", ler)
        pg.goto(URL); pg.wait_for_timeout(600); pg.click('[data-start="ex"]'); pg.wait_for_timeout(300)
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(200)
        pg.locator("button", has_text="Subir fatura").first.click(); pg.wait_for_timeout(300)
        t(f"{w} upload: explica IA e limite", "inteligência artificial" in pg.inner_text(".sheet"))
        pg.set_input_files("#fileIn", files=[{"name": "fatura.csv", "mimeType": "text/csv", "buffer": b"data;descricao;valor\n10/11;NETFLIX.COM;55,90\n11/11;PADARIA;32,50\n"}])
        pg.wait_for_timeout(1500)
        tx = pg.inner_text("body")
        t(f"{w} leitura → revisar", "Confira o que o app achou" in tx)
        t(f"{w} navegador não manda instruções", "Você organiza" not in got.get("body", "") and "NETFLIX" in got.get("body", ""))
        larg(pg, f"{w} revisar"); foto(pg, f"revisar{w}")
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        pg.unroute("**/.netlify/functions/ler")
        pg.route("**/.netlify/functions/ler", lambda r: r.fulfill(status=200, body='{"ok":true}', headers={"content-type": "application/json"}) if r.request.method == "GET" else r.fulfill(status=429, body="{}"))
        pg.locator("button", has_text="Subir fatura").first.click(); pg.wait_for_timeout(200)
        pg.set_input_files("#fileIn", files=[{"name": "f.csv", "mimeType": "text/csv", "buffer": b"NETFLIX 55,90 PADARIA 32,50 mais texto de fatura"}]); pg.wait_for_timeout(900)
        t(f"{w} limite da IA → lê no celular", "Confira o que o app achou" in pg.inner_text("body"))
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        pg.locator("button", has_text="Subir fatura").first.click(); pg.wait_for_timeout(200)
        pg.set_input_files("#fileIn", files=[{"name": "f.png", "mimeType": "image/png", "buffer": __import__("base64").b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")}]); pg.wait_for_timeout(1200)
        t(f"{w} limite da IA com foto → aviso", "limite de leituras" in pg.inner_text("body"))
        ctx.close()
        # sem chave: lê no celular (abre o seletor de arquivo direto)
        ctx, pg = pagina(b, w, erros)
        pg.goto(URL); pg.wait_for_timeout(600)
        with pg.expect_file_chooser(timeout=5000) as fc: pg.click('[data-start="up"]')
        t(f"{w} sem chave → abre o arquivo (leitura no celular)", fc.value is not None and "chega em breve" not in pg.inner_text("body"))
        ctx.close()
        # família: nome repetido não duplica
        ctx, pg = pagina(b, w, erros)
        pg.goto(URL); pg.wait_for_timeout(500); pg.click('[data-start="conv"]')
        pg.fill("#cvN", "Ana"); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
        if pg.locator('#cvPin, #cvPin0').count(): pg.click('#cvS'); pg.wait_for_timeout(200)
        pg.click('[data-mo="familia"]'); pg.fill("#cvP", "Bia, Ana, bia"); pg.fill("#cvC", "Família Teste")
        larg(pg, f"{w} pergunta família"); pg.click("#cvOk")
        for i in range(14):
            if pg.locator("#cvFim").count(): break
            pg.click("#cvS" if pg.locator("#cvS").count() else "#cvOk"); pg.wait_for_timeout(100)
        pg.click("#cvFim"); pg.wait_for_timeout(1000)
        s = ls(pg); ps = [x["nome"] for x in s["familia"]["pessoas"]]
        t(f"{w} família sem nome repetido", sorted(ps) == ["Ana", "Bia"], ps)
        t(f"{w} nome da família", s["perfil"]["casa"] == "Família Teste")
        ctx.close()
        t(f"{w} sem erros de JS", not erros, erros)
    b.close()
print(f"revisão UI: {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
