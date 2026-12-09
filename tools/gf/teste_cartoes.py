"""Faturas dos cartões (pessoas fictícias): cadastrar cartão, marcar a fatura como paga sem mexer no saldo,
fatura atrasada em vermelho, desmarcar, e o PDF do ano com as faturas pagas fora da soma.
Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import json, re, datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
def muda(pg, js):
    pg.wait_for_timeout(700); pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + js + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
RES = "JSON.stringify((()=>{const r=resumo('2026-12');return [r.ent,r.sai,r.rec,r.pago,r.falta,r.fimPrev]})())"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 9, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    muda(pg, "S.cartoes=[]"); pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('sem cartão: aparece o atalho para cadastrar', pg.locator('#fatAdd').count() == 1)
    antes = pg.evaluate(RES); pdf0 = pg.evaluate("relatorioAno(2027)")
    pg.click('#fatAdd'); pg.wait_for_timeout(200); pg.fill('#cN', 'Cartão Azul'); pg.fill('#cD', '05'); pg.click('#cOk2'); pg.wait_for_timeout(300)
    t('cartão cadastrado aparece no Mês', 'Fatura Cartão Azul' in pg.inner_text('.fats'))
    t('vencida e sem marcar fica em vermelho (atrasada)', pg.locator('.fat.atr').count() == 1 and 'atrasada' in pg.inner_text('.fats'))
    pg.click('[data-fat]'); pg.wait_for_timeout(200); pg.fill('#fV', '1.234,56'); pg.click('#fOk'); pg.wait_for_timeout(900)
    S = json.loads(pg.evaluate("localStorage.getItem('essencial2')")); cid = S['cartoes'][0]['id']
    fp = S.get('fatPg', {}).get('2026-12', {}).get(cid)
    t('fatura guardada com o valor e a data', fp and abs(fp['v'] - 1234.56) < 0.01 and fp['em'] == '2026-12-09', fp)
    t('linha mostra o valor pago e sai do vermelho', 'R$ 1.235' in pg.inner_text('.fats') and pg.locator('.fat.atr').count() == 0)
    t('marcar a fatura não muda o saldo nem as contas do mês', pg.evaluate(RES) == antes, (antes, pg.evaluate(RES)))
    t('caixa da fatura não conta como conta marcada', len(S['marcas'].get('2026-12', {})) == len(json.loads(pg.evaluate("localStorage.getItem('essencial2')"))['marcas'].get('2026-12', {})))
    # PDF: faturas pagas numa parte própria, fora da soma
    muda(pg, "S.fatPg['2027-01']={};S.fatPg['2027-01']['%s']={v:980,em:'2027-01-05'}" % cid); pg.click('.tab[data-t=\"mes\"]'); pg.wait_for_timeout(300)
    h = pg.evaluate("relatorioAno(2027)")
    t('PDF traz a parte das faturas pagas', 'Faturas dos cartões pagas' in h and 'Fatura Cartão Azul' in h)
    tot = lambda html: re.search(r'Total de saídas</td>(.*?)</tr>', html).group(1)
    t('PDF: total de saídas igual com ou sem faturas', tot(h) == tot(pdf0))
    row = re.search(r'Fatura Cartão Azul</td>(.*?)</tr>', h).group(1); cells = re.findall(r'>([^<]*)</td>', row)
    t('PDF: dez/26 com 1.235, jan com 980, total de 2027 com 980', cells[0] == '1.235' and cells[1] == '980' and '980' in cells[13:], cells)
    # desmarcar
    pg.click('[data-fat]'); pg.wait_for_timeout(200); pg.click('#fUn'); pg.wait_for_timeout(900)
    S2 = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    t('desmarcar tira a fatura', not S2.get('fatPg', {}).get('2026-12', {}).get(cid))
    # alterar o dia e tirar o cartão
    pg.click('[data-fated]'); pg.wait_for_timeout(200); pg.fill('#cD', '20'); pg.click('#cOk2'); pg.wait_for_timeout(300)
    t('mudar o vencimento para dia 20: deixa de estar atrasada', pg.locator('.fat.atr').count() == 0 and 'vence dia 20' in pg.inner_text('.fats'))
    pg.evaluate("localStorage.setItem('essencial2_modo','simples')"); pg.reload(); pg.wait_for_timeout(1000)
    t('modo simples também mostra as faturas', pg.locator('.fats').count() == 1)
    t('sem erros na página', not errs, errs)
    b.close()
print(f'cartões: {ok} ok, {falhas} falhas')
