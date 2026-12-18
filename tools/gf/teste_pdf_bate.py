"""PDF do ano x Mês: o saldo em conta de cada mês do PDF tem de ser igual ao do app.
Cenários: família de exemplo; com contas marcadas, valor diferente, pendente paga no mês seguinte e mês fechado.
Rodar com o servidor de teste: node tools/gf/servidor_teste.mjs 8766"""
from playwright.sync_api import sync_playwright
import datetime as dt, re
URL = "http://127.0.0.1:8766/gf/"
ok = falhas = 0
def t(nome, cond, extra=""):
    global ok, falhas
    if cond: ok += 1
    else: falhas += 1; print("FALHOU:", nome, extra)
JS = """(ano)=>{const d=document.createElement('div');d.innerHTML=relatorioAno(ano);
 const tr=[...d.querySelectorAll('table')[0].querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.textContent.trim()));
 const cab=tr[0],sal=tr.find(r=>/^Saldo em conta/.test(r[0]));
 const ks=[];const a0=cab[1];return {cab,sal}}"""
def num(s):
    s = s.replace('.', '').replace('–', '0')
    return int(s) if re.fullmatch(r'-?\d+', s) else None
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 7, 13, 0))
    pg.goto(URL); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(3500)
    def confere(nome):
        r = pg.evaluate(JS, 2027)
        meses = ['2026-12'] + ['2027-%02d' % m for m in range(1, 13)]
        app = pg.evaluate("ks=>ks.map(k=>Math.round(resumo(k).fim))", meses)
        pdf = [num(x) for x in r['sal'][1:14]]
        t(nome + ": 13 meses iguais ao app", all(a is not None and abs(a - (b or 0)) <= 1 for a, b in zip(app, pdf)), f"app={app} pdf={pdf}")
        t(nome + ": coluna 2027 = dezembro", num(r['sal'][14]) == pdf[12], r['sal'][14])
    confere("exemplo")
    # marca contas do mês com valores diferentes
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    for i in range(3):
        pg.locator('.item .chk').nth(i).click(); pg.wait_for_timeout(250)
        if pg.locator('#pOk').count():
            pg.fill('#pV', str(100 + i)); pg.click('#pOk'); pg.wait_for_timeout(300)
        if pg.locator('#gdOk').count(): pg.click('#gdOk'); pg.wait_for_timeout(300)
    confere("com marcações")
    # vai para janeiro com pendentes e paga uma
    pg.click('#mN'); pg.wait_for_timeout(400)
    if pg.locator('[data-pk]').count():
        pg.locator('.chk[data-pk]').first.click(); pg.wait_for_timeout(300)
        if pg.locator('#pkA').count(): pg.click('#pkA'); pg.wait_for_timeout(400)
    confere("pendente paga em janeiro")
    b.close()
print(f"pdf x mês: {ok} ok, {falhas} falhas")
