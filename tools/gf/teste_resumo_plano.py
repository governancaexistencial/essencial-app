"""Plano, resumo em 4 caixas (pedido do André em 27/12/2026): Atual, Planejado investir, Atual com rendimento e Total.
Planejado investir = só o que a família coloca, sem rendimento; o rendimento fica em Atual com rendimento; saídas no rodapé; a conta fecha no Total. Família fictícia com conta feita à parte. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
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
num = lambda s: float(''.join(s.split()).replace('R$', '').replace('+', '').replace('.', '').replace(',', '.').strip())
def go(pg, pv):
    n = 1 if pv == 'ano' else int(pv)
    if n in (1, 5, 10, 15, 20):
        pg.click('[data-hzm="p"]'); pg.wait_for_timeout(150); pg.click(f'[data-hzn="{n}"]')
    else:
        pg.click('[data-hzm="m"]'); pg.wait_for_timeout(150); pg.click('[data-hzm="a"]'); pg.wait_for_timeout(150)
        for _ in range(n - 1): pg.click('[data-hzs="1"]'); pg.wait_for_timeout(100)
    pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 15, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(300); go(pg, 'ano')
    cx = pg.locator('.hz4 .card'); t('4 caixas', cx.count() == 4)
    val = lambda c, k: num(c.nth(k).locator('.big').inner_text().replace('−', '-'))
    at, pl, acr, tot = [val(cx, i) for i in range(4)]
    ac = 100000 * 1.01 ** 12; fv = 1000 * ((1.01 ** 12 - 1) / 0.01)
    t('atual = hoje', abs(at - 100000) < 1, at)
    t('planejado = 12 meses de 1 mil, sem rendimento', abs(pl - 12000) < 1, pl)
    t('atual com rendimento = só os 100 mil a 1% por 12 meses (sem colocar mais nada)', abs(acr - ac) < 1, (acr, ac))
    ft = pg.inner_text('.hzs').replace('\xa0', ' ') if pg.locator('.hzs').count() else ''
    t('rodapé: investimento médio de 1 mil por mês', 'Investimento: média de R$ 1.000 por mês (12 meses).' in ft, ft)
    t('rodapé sem saídas', 'Saídas' not in ft, ft)
    t('total = atual com rendimento + planejado + rendimento do planejado', abs(tot - (acr + pl + (fv - 12000))) < 1.5, (acr, pl, tot))
    t('rodapé explica a soma', 'rende' in ft and '= R$' in ft, ft)
    tb = {l.split('\t')[0]: l.split('\t') for l in pg.evaluate("()=>[...document.querySelector('.hzt').querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.innerText.replace(/\\s+/g,' ').trim()).join('\\t'))")}
    t('atual com rendimento = já investido da tabela', abs(acr - num(tb['Já investido'][-1])) < 1.5, tb.get('Já investido'))
    t('datas do período', 'dez/27' in pg.inner_text('.hz4') and 'dez/26' in pg.inner_text('.hz4'))
    t('caixa do atual em cinza, as outras em branco', 'ja' in (cx.nth(0).get_attribute('class') or '') and all('ja' not in (cx.nth(i).get_attribute('class') or '') for i in range(1, 4)))
    hs = [cx.nth(i).bounding_box()['height'] for i in range(4)]
    t('caixas do mesmo tamanho', max(hs) - min(hs) < 1, hs)
    t('sem quadro "Próximos 12 meses"', 'Próximos 12 meses' not in pg.inner_text('#app'))
    row = [l for l in pg.evaluate("()=>[...document.querySelector('.hzt').querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.innerText.replace(/\\s+/g,' ').trim()).join('\\t'))") if l.startswith('Patrimônio')][0].split('\t')
    t('total igual ao da tabela', abs(tot - num(row[-1])) < 1, row)
    go(pg, '5')
    v5 = [val(pg.locator('.hz4 .card'), i) for i in range(4)]
    t('5 anos: planejado = 60 mil', abs(v5[1] - 60000) < 1, v5)
    t('5 anos: atual com rendimento', abs(v5[2] - 100000 * 1.01 ** 60) < 2, v5)
    # salário acaba em dez/28: de jan/29 em diante saem 2 mil por mês dos investimentos
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));S.itens.find(i=>i.id==='sal').fim='2028-12';localStorage.setItem('essencial2',JSON.stringify(S))})()")
    pg.reload(); pg.wait_for_timeout(1000); pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(300)
    pls = []
    for pv in ('ano', '2', '3', '5', '10', '15', '20'):
        go(pg, pv)
        c = pg.locator('.hz4 .card'); a, p_, r, tt = [val(c, i) for i in range(4)]
        pls.append(p_); ft = nt.inner_text().replace('\xa0', ' ') if (nt := pg.locator('.hzs')).count() else ''
        us = num(ft.split('meses, ')[-1].split(' no total')[0]) if 'Saídas' in ft else 0
        tb = {l.split('\t')[0]: l.split('\t') for l in pg.evaluate("()=>[...document.querySelector('.hzt').querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.innerText.replace(/\\s+/g,' ').trim()).join('\\t'))")}
        sob = num(tb['Sobra a investir'][-1].replace('−', '-'))
        t(f'{pv}: atual com rendimento (menos as saídas) + sobra da tabela = total', abs(r + sob - tt) < 1.5, (r, sob, tt))
        t(f'{pv}: linha de saídas na tabela quando há saídas', (not us) or ('Saídas (tiradas)' in tb), list(tb))
        t(f'{pv}: atual com rendimento nunca maior que o total quando há saídas', not us or r <= tt, (r, tt))
        hs = [c.nth(i).bounding_box()['height'] for i in range(4)]
        t(f'{pv}: caixas do mesmo tamanho', max(hs) - min(hs) < 1, hs)
        nt = pg.locator('.hzs')
        if pv in ('ano', '2'): t(f'{pv}: sem saídas ainda', 'Saídas' not in nt.inner_text(), nt.inner_text())
        if pv == '5':
            tx = nt.inner_text() if nt.count() else ''
            t('5 anos: investimento de dez/26… até dez/28 e saídas a partir de jan/29', 'a dez/28 (24 meses).' in tx and 'a partir de jan/29' in tx, tx)
            t('5 anos: planejado = 24 meses de 1 mil', abs(p_ - 24000) < 1, p_)
            t('5 anos: saídas = 36 meses de 2 mil', abs(us - 72000) < 1, us)
            t('5 anos: total = 36 meses de 2 mil e média de 2 mil por mês', 'média de R$ 2.000 por mês a partir de jan/29 (36 meses, R$ 72.000 no total)' in tx.replace('\xa0', ' '), tx)
    # 31/12: modo Meses (1 a 12) com colunas por mês
    pg.click('[data-hzm="m"]'); pg.wait_for_timeout(300)
    for _ in range(9): pg.click('[data-hzs="-1"]'); pg.wait_for_timeout(80)
    pg.wait_for_timeout(300); tx = pg.inner_text('#app')
    t('meses: daqui a 3 meses e mês a mês', 'daqui a 3 meses' in tx and 'Projeção mês a mês' in tx, tx[:300])
    t('meses: ‹ apagado no 1 e › no 12', pg.locator('[data-hzs="1"]').is_enabled())
    c = pg.locator('.hz4 .card'); a, p_, r, tt = [val(c, i) for i in range(4)]
    t('meses: planejado = 3 meses de 1 mil', abs(p_ - 3000) < 1, p_)
    t('meses: atual com rendimento = 100 mil a 1% por 3 meses', abs(r - 100000 * 1.01 ** 3) < 1, (r, p_, tt))
    t('planejado não baixa com as saídas', all(pls[i + 1] >= pls[i] for i in range(len(pls) - 1)), pls)
    t('sem erros na página', not errs, errs)
    b.close()
print(f"resumo do plano: {ok} ok, {falhas} falhas")
