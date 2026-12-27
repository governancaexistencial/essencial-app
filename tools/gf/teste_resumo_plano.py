"""Plano, resumo em 4 caixas (pedido do André em 27/12/2026): Atual, Atual com rendimento, Planejado investir (com rendimento)
e Total. Família fictícia com conta feita à parte. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:3000,dia:'05',inicio:'2026-12'},{id:'alu',nome:'Aluguel',tipo:'saida',grupo:'moradia',valor:2000,dia:'10',inicio:'2026-12'}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.gastosC=[];S.cartoes=[];S.eventos=[];S.familia.eu=S.familia.eu||'p1';
S.bens=[{id:'inv1',nome:'Reserva',tipo:'investimento',valor:100000,destino:true,taxas:[{de:'',am:1}]}];
S.ini={mes:'2026-12',valor:0};S.exemplo=false"""
num = lambda s: float(s.replace('R$', '').replace('+', '').replace('.', '').replace(',', '.').strip())
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 15, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(300); pg.click('[data-pv="ano"]'); pg.wait_for_timeout(400)
    cx = pg.locator('.hz4 .card'); t('4 caixas', cx.count() == 4)
    v = [num(cx.nth(i).locator('.big').inner_text()) for i in range(4)]
    at, pl, acr, tot = v
    ac = 100000 * 1.01 ** 12; fv = 1000 * ((1.01 ** 12 - 1) / 0.01)
    t('atual = hoje', abs(at - 100000) < 1, v)
    t('atual com rendimento = 100 mil a 1% por 12 meses', abs(acr - ac) < 1, (acr, ac))
    t('planejado com rendimento = sobra de 1 mil por mês rendendo', abs(pl - fv) < 1, (pl, fv))
    t('total = atual com rendimento + planejado', abs(tot - (acr + pl)) < 0.5, v)
    t('datas do período', 'dez/27' in pg.inner_text('.hz4') and 'dez/26' in pg.inner_text('.hz4'))
    t('caixa do atual em cinza, as outras em branco', 'ja' in (cx.nth(0).get_attribute('class') or '') and all('ja' not in (cx.nth(i).get_attribute('class') or '') for i in (1, 2, 3)))
    hs = [cx.nth(i).bounding_box()['height'] for i in range(4)]
    t('caixas do mesmo tamanho', max(hs) - min(hs) < 1, hs)
    row = [l for l in pg.inner_text('.hzt').split('\n') if l.startswith('Patrimônio')][0].split('\t')
    t('total igual ao da tabela', abs(tot - num(row[-1])) < 1, row)
    pg.click('[data-pv="5"]'); pg.wait_for_timeout(400)
    v5 = [num(pg.locator('.hz4 .card').nth(i).locator('.big').inner_text()) for i in range(4)]
    t('5 anos: atual com rendimento', abs(v5[2] - 100000 * 1.01 ** 60) < 2, v5)
    t('5 anos: planejado', abs(v5[1] - 1000 * ((1.01 ** 60 - 1) / 0.01)) < 2, v5)
    t('sem erros na página', not errs, errs)
    b.close()
print(f"resumo do plano: {ok} ok, {falhas} falhas")
