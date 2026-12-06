# Leitura de fatura, conta de telefone e extrato no próprio celular (leitor do Essencial), sem IA.
# O sandbox não acessa o CDN do pdf.js: o teste serve uma cópia local do pdf.js (a mesma que vai dentro do Essencial).
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &
#   python3 tools/gf/teste_leitura_local.py PASTA_COM_pdf.mjs_E_pdfw.mjs PASTA_DOS_PDFS
import sys, json, base64
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
LIB, DOCS = sys.argv[1], sys.argv[2]
SHIM = "(async()=>{const m=await import('http://127.0.0.1:8766/__pdf.mjs');m.GlobalWorkerOptions.workerSrc='http://127.0.0.1:8766/__pdfw.mjs';window.pdfjsLib=m})();"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:400])

def pagina(b, w, erros, ia=False):
    ctx = b.new_context(viewport={"width": w, "height": 800}); pg = ctx.new_page()
    def rota(r):
        u = r.request.url
        if "pdf.min.js" in u: return r.fulfill(status=200, body=SHIM, headers={"content-type": "text/javascript"})
        if "pdf.worker.min.js" in u: return r.fulfill(status=200, body="", headers={"content-type": "text/javascript"})
        if u.endswith("/__pdf.mjs"): return r.fulfill(status=200, path=LIB + "/pdf.mjs", headers={"content-type": "text/javascript"})
        if u.endswith("/__pdfw.mjs"): return r.fulfill(status=200, path=LIB + "/pdfw.mjs", headers={"content-type": "text/javascript"})
        if ia and "/.netlify/functions/ler" in u:
            if r.request.method == "GET": return r.fulfill(status=200, body='{"ok":true}', headers={"content-type": "application/json"})
            return r.fulfill(status=503, body='{"erro":"indisponivel"}')
        if u.startswith("http://127.0.0.1"): return r.continue_()
        return r.abort()
    pg.route("**/*", rota)
    pg.on("pageerror", lambda e: erros.append(f"{w}: {e}"))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.click('[data-start="ex"]'); pg.wait_for_timeout(400)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    return ctx, pg

def sobe(pg, nome, mime="application/pdf", buf=None):
    pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
    pg.locator("button", has_text="Subir fatura").first.click(); pg.wait_for_timeout(250)
    txt = pg.inner_text(".sheet")
    pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
    f = {"name": nome, "mimeType": mime, "buffer": buf if buf is not None else open(f"{DOCS}/{nome}", "rb").read()}
    pg.set_input_files("#fileIn", files=[f])
    return txt

def ls(pg): return json.loads(pg.evaluate("localStorage.getItem('essencial2')"))

with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    for w in (360, 390):
        ctx, pg = pagina(b, w, erros)
        txt = sobe(pg, "fatura.pdf"); pg.wait_for_selector("#rOk", timeout=15000)
        t(f"{w} sem IA: explica que lê no celular", "lidos aqui no celular" in txt, txt)
        body = pg.inner_text(".sheet")
        for nome in ("Spotify", "Academia", "9,99", "MAGAZINE LUIZA"):
            t(f"{w} fatura: achou {nome}", nome in body, body[:600])
        t(f"{w} fatura: anuidade", "nuidade" in body)
        pg.click("#rOk"); pg.wait_for_timeout(800)
        s = ls(pg)
        t(f"{w} fatura: Spotify entrou nas assinaturas", any(a["nome"] == "Spotify" for a in s["assinaturas"]), [a["nome"] for a in s["assinaturas"]])
        fx=(s.get("faturas") or [{}])[-1].get("cats",{})
        t(f"{w} fatura: para onde vai o dinheiro (mercado, transporte, saúde)", fx.get("mercado",0)>300 and fx.get("transporte",0)>20 and fx.get("saude",0)>80, fx)
        t(f"{w} fatura: parcela da Magazine entrou nas dívidas", any("MAGAZINE" in d["nome"] for d in s["dividas"]), [d["nome"] for d in s["dividas"]])

        sobe(pg, "vivo.pdf"); pg.wait_for_selector("#rOk", timeout=15000)
        body = pg.inner_text(".sheet")
        t(f"{w} conta Vivo: operadora e valor", "Vivo" in body and "270" in body, body[:500])
        pg.click("#rOk"); pg.wait_for_timeout(600)

        sobe(pg, "extrato.pdf"); pg.wait_for_selector("#rOk", timeout=15000)
        body = pg.inner_text(".sheet")
        for nome in ("SABESP", "Financiamento imobiliário", "Salário", "Spotify"):
            t(f"{w} extrato: achou {nome}", nome in body, body[:700])
        t(f"{w} extrato: tarifa do banco", "49,90" in body or "tarifa" in body.lower(), body[:700])
        pg.click("#rOk"); pg.wait_for_timeout(600)
        s = ls(pg)
        t(f"{w} extrato: SABESP entrou nas contas da casa", any(i["nome"] == "SABESP" and i["grupo"] == "casa" for i in s["itens"]), [i["nome"] for i in s["itens"]][-8:])

        # PDF com senha
        sobe(pg, "fatura_senha.pdf"); pg.wait_for_selector("#pwI", timeout=10000)
        pg.fill("#pwI", "000"); pg.click("#pwO"); pg.wait_for_selector("#pwI", timeout=10000)
        t(f"{w} senha errada avisa", "Senha incorreta" in pg.inner_text("body"))
        pg.fill("#pwI", "12345"); pg.keyboard.press("Enter"); pg.wait_for_selector("#rOk", timeout=15000)
        t(f"{w} PDF com senha: leu Disney+", "Disney+" in pg.inner_text(".sheet"))
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")

        # foto sem IA
        sobe(pg, "print.png", "image/png", PNG); pg.wait_for_timeout(1200)
        t(f"{w} foto sem IA: orienta baixar o PDF", "Foto e print ainda não" in pg.inner_text("body"), pg.inner_text("body")[-300:])
        ctx.close()

        # IA ligada mas fora do ar: PDF continua sendo lido no celular
        ctx, pg = pagina(b, w, erros, ia=True)
        txt = sobe(pg, "fatura.pdf"); pg.wait_for_selector("#rOk", timeout=15000)
        t(f"{w} IA fora do ar: lê no celular mesmo assim", "Spotify" in pg.inner_text(".sheet"))
        t(f"{w} com IA: aceita foto", "foto" in txt.lower())
        ctx.close()
    t("sem erros de JS", not erros, erros)
    b.close()
print(f"leitura local: {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
