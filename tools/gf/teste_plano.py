# Link pessoal do plano (#plano=...): abre, carrega, atualiza mantendo marcações e bate com a planilha.
# Os dados reais NUNCA ficam no repositório: passe o arquivo com o trecho depois de "#plano=" e o JSON com o
# "Patrimônio até 2050" da planilha ({"2026": total, ...}).
# (2026 = só dezembro: o app projeta a partir do mês seguinte, então confere 2027–2041.)
# Uso: python3 tools/gf/teste_plano.py /caminho/plano_hash.txt /caminho/planilha_tot.json
import sys, json, re
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
H = open(sys.argv[1]).read().strip(); REF = json.load(open(sys.argv[2]))
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, e)
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    for w in (390, 360):
        ctx = b.new_context(viewport={"width": w, "height": 780}); pg = ctx.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(600)
        t(f"{w} usuário novo não vê o plano", "plano oficial" not in pg.inner_text("body").lower() and not pg.is_visible(".sheet"))
        pg.goto(URL + "#plano=" + H); pg.wait_for_selector("#plOk", timeout=8000)
        t(f"{w} oferta de carregar", "Carregar o plano da sua família?" in pg.inner_text(".sheet"))
        t(f"{w} # limpo da barra", "#" not in pg.url)
        pg.click("#plOk"); pg.wait_for_timeout(800)
        fonte = pg.evaluate("gfTeste.fonte()")
        t(f"{w} plano carregado", re.search(r"rev\. \d+", fonte or "") and pg.evaluate("gfTeste.itens()") > 100, fonte)
        an = pg.evaluate("gfTeste.anual(16)")
        dif = []
        for a in an:
            if a["ano"] in REF and int(a["ano"]) <= 2041:
                r = REF[a["ano"]]; d = (a["tot"] - r) / r * 100; dif.append((a["ano"], a["tot"], r, round(d, 3)))
        pior = max(abs(x[3]) for x in dif) if dif else 99
        t(f"{w} projeção bate com a planilha (±0,5% até 2041)", len(dif) >= 15 and pior <= 0.5, dif)
        if w == 390: print("conferência ano a ano (app, planilha, dif %):", *dif, sep="\n  "); print("maior diferença: %.3f%%" % pior)
        # marcar e atualizar do plano: a marcação continua
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        mk = pg.eval_on_selector_all("[data-mk]", "e=>e.map(x=>x.dataset.mk)")[0]
        pg.click(f'[data-mk="{mk}"]'); pg.wait_for_timeout(700)
        pg.goto(URL + "#plano=" + H); pg.wait_for_selector("#plOk", timeout=8000)
        t(f"{w} oferta de atualizar quando já tem cadastro", "Atualizar do plano?" in pg.inner_text(".sheet"))
        pg.click("#plOk"); pg.wait_for_timeout(800)
        s = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
        t(f"{w} atualizar mantém marcação", any(mk in v for v in s["marcas"].values()))
        pg.goto(URL + "#plano=abc_quebrado"); pg.wait_for_timeout(1000)
        t(f"{w} link quebrado avisa", "Não consegui abrir o plano" in pg.inner_text("body"))
        # iPhone com o app instalado: colar o link dentro do app
        pg.evaluate("localStorage.clear()"); pg.goto(URL); pg.wait_for_timeout(500)
        pg.click('[data-start="casa"]'); pg.fill("#cwLk", "https://essencial.governancaexistencial.com.br/gf/#plano=" + H); pg.click("#cwLok")
        pg.wait_for_selector("#plOk", timeout=8000)
        t(f"{w} colar o link do plano dentro do app", "Carregar o plano" in pg.inner_text(".sheet") and "#" not in pg.url)
        ctx.close()
    t("sem erros de JS", not erros, erros)
    b.close()
print(f"plano: {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
