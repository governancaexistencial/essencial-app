"""Famílias simples (a maioria): poucas contas, modo simples. Pessoas fictícias.
Confere se o que a tela mostra bate com a conta feita à parte (Falta pagar, Falta receber, Sobra),
marcar/desmarcar, virada do mês (pendente), textos sem NaN/undefined e tamanho de toque para quem tem 60+.
Rodar com: node tools/gf/servidor_teste.mjs 8766. Fotos em /tmp/fs."""
import os, json, re, datetime as dt
from playwright.sync_api import sync_playwright
os.makedirs("/tmp/fs", exist_ok=True)
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
def num(s):
    s = s.replace('R$', '').replace('\xa0', '').replace(' ', '').strip()
    neg = s.startswith('-') or s.startswith('−'); s = s.lstrip('-−')
    v = float(s.replace('.', '').replace(',', '.')); return -v if neg else v

FAM = [
  # nome, modo, outra pessoa, salários [(valor, dia)], moradia, aluguel(valor,dia), fixas {nome:(valor,dia)}, saldo hoje
  dict(id='solo', nome='Joana', modo='eu', sal=[('2.800', '05')], mor='alugada', alu=('900', '10'),
       fix={'Luz': ('120', '12'), 'Água': ('60', '15'), 'Internet e celular': ('110', '20'), 'Mercado': ('700', '25')}, saldo='2.300'),
  dict(id='casal', nome='Rui', modo='familia', outra='Lia', sal=[('3.500', '05'), ('2.900', '20')], mor='financiada', alu=None,
       fix={'Luz': ('180', '10'), 'Água': ('90', '15'), 'Internet e celular': ('150', '18'), 'Mercado': ('1.200', '28'), 'Escola': ('650', '10'), 'Fatura do cartão': ('1.400', '15')}, saldo='1.250'),
  dict(id='senior', nome='Dona Teresa', modo='eu', sal=[('1.950', '25')], mor='quitada', alu=None,
       fix={'Luz': ('95', '10'), 'Água': ('45', '12'), 'Plano de saúde': ('620', '15'), 'Mercado': ('600', '28')}, saldo='300'),
]

def calc(st, mes):
    """Conta à parte, do que ficou guardado: itens do mês, marcados ou não."""
    marc = st.get('marc', {}).get(mes, {}) if isinstance(st.get('marc'), dict) else {}
    return marc

with sync_playwright() as p:
    b = p.chromium.launch()
    for F in FAM:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.clock.install(time=dt.datetime(2026, 12, 9, 8, 0))
        pg.goto("http://127.0.0.1:8766/gf/"); pg.wait_for_timeout(600)
        pg.click('[data-start="conv"]'); pg.wait_for_timeout(200); pg.fill('#cvN', F['nome']); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
        if pg.locator('#cvPin, #cvPin0').count(): pg.click('#cvS'); pg.wait_for_timeout(200)
        pg.click(f'[data-mo="{F["modo"]}"]'); pg.wait_for_timeout(100)
        if F.get('outra'): pg.fill('#cvP', F['outra'])
        pg.click('#cvOk'); pg.wait_for_timeout(250)
        if pg.locator('[data-te="0"]').count(): pg.click('[data-te="0"]'); pg.wait_for_timeout(250)
        for i, (v, d) in enumerate(F['sal']):
            pg.click('[data-ea="0"]'); pg.wait_for_timeout(150)
            pg.fill(f'[data-ev="{i}"]', v); pg.fill(f'[data-ed="{i}"]', d)
        pg.screenshot(path=f'/tmp/fs/{F["id"]}-1-entradas.png'); pg.click('#cvOk'); pg.wait_for_timeout(250)
        pg.click(f'[data-mor="{F["mor"]}"]'); pg.wait_for_timeout(150)
        if F['alu']: pg.fill('#hA', F['alu'][0]); pg.fill('#hAd', F['alu'][1])
        if F['mor'] == 'financiada' and pg.locator('#hF').count(): pg.fill('#hF', '1.600'); pg.fill('#hFd', '10')
        pg.click('#cvOk'); pg.wait_for_timeout(250)
        for nm, (v, d) in F['fix'].items():
            pg.click(f'[data-fx="{nm}"]'); pg.wait_for_timeout(120)
            pg.fill(f'[data-fv="{nm}"]', v); pg.fill(f'[data-fd="{nm}"]', d)
        pg.screenshot(path=f'/tmp/fs/{F["id"]}-2-fixas.png', full_page=True); pg.click('#cvOk'); pg.wait_for_timeout(250)
        for _ in range(5):
            if pg.locator('#cvFim').count(): break
            if pg.locator('#cvSal').count(): pg.fill('#cvSal', F['saldo']); pg.click('#cvOk'); pg.wait_for_timeout(250); continue
            pg.click('#cvS' if pg.locator('#cvS').count() else '#cvOk'); pg.wait_for_timeout(250)
        t(f'{F["id"]}: chegou ao fim das perguntas', pg.locator('#cvFim').count() == 1)
        if pg.locator('[data-modo="simples"],[data-md="simples"],[data-mm="simples"]').count():
            pg.click('[data-modo="simples"],[data-md="simples"],[data-mm="simples"]')
        pg.click('#cvFim'); pg.wait_for_timeout(3300)
        pg.screenshot(path=f'/tmp/fs/{F["id"]}-3-mes.png')
        st = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
        modo = pg.evaluate("localStorage.getItem('essencial2_modo')")
        t(f'{F["id"]}: abre no modo simples', modo == 'simples', modo)
        simp = pg.locator('div.simp').last
        t(f'{F["id"]}: topo Falta pagar/receber/Sobra', simp.count() >= 1 and len(simp.locator(':scope > div').all())==3)
        txt = pg.inner_text('body')
        t(f'{F["id"]}: sem NaN/undefined/null na tela', not re.search(r'NaN|undefined|\bnull\b|Infinity', txt), re.findall(r'.{20}(?:NaN|undefined|null).{20}', txt)[:2])
        # conta à parte, pelos dados do app (gfTeste) e pelo que digitamos
        G = pg.evaluate("window.gfTeste&&gfTeste.mes?gfTeste.mes('2026-12'):null")
        vals = [num(x) for x in simp.locator(':scope > div > b').all_inner_texts()] if simp.count() else [0, 0, 0]
        fpag, frec, sobra = vals[:3]
        # o que digitamos, separando o que já passou (antes de 09/12) do que falta
        dia_hoje = 9
        ent = [(num(v), int(d)) for v, d in F['sal']]
        sai = [(num(v), int(d)) for v, d in F['fix'].values()] + ([(num(F['alu'][0]), int(F['alu'][1]))] if F['alu'] else [])
        if F['mor'] == 'financiada':
            sai_fin = [i for i in st['itens'] if re.search(r'financ|parcela|presta', i.get('nome', ''), re.I)]
            sai += [(i['valor'], int(i.get('dia') or 1)) for i in sai_fin]
        falta_rec = sum(v for v, d in ent if d >= dia_hoje); falta_pag = sum(v for v, d in sai if d >= dia_hoje)
        LIMR = re.compile(r'mercad|feira|restaur|combust|gasolin|lazer|farm|transporte', re.I)  # limites de gasto: o que sobra fica no caixa
        falta_contas = sum(num(v) for n, (v, d) in F['fix'].items() if int(d) >= dia_hoje and not LIMR.search(n)) + (num(F['alu'][0]) if F['alu'] and int(F['alu'][1]) >= dia_hoje else 0) + (sum(i['valor'] for i in sai_fin if int(i.get('dia') or 1) >= dia_hoje) if F['mor'] == 'financiada' else 0)
        saldo = num(F['saldo'])
        t(f'{F["id"]}: Falta receber bate com a conta à parte', abs(frec - falta_rec) < 0.01, (frec, falta_rec))
        t(f'{F["id"]}: Falta pagar bate com a conta à parte', abs(fpag - falta_pag) < 0.01, (fpag, falta_pag, [(i['nome'], i['valor'], i.get('dia')) for i in st['itens']]))
        t(f'{F["id"]}: Sobra = saldo de hoje + falta receber − falta pagar', abs(sobra - (saldo + falta_rec - falta_pag)) < 0.01, (sobra, saldo, falta_rec, falta_pag))
        # marcar uma conta: Falta pagar cai pelo valor, a sobra não muda
        it = pg.locator('.item', has_text='Luz').first
        it.scroll_into_view_if_needed(); it.locator('.chk').click(); pg.wait_for_timeout(300)
        if pg.locator('#pOk').count(): pg.click('#pOk'); pg.wait_for_timeout(300)
        v2 = [num(x) for x in pg.locator('div.simp').last.locator(':scope > div > b').all_inner_texts()]
        luz = num(F['fix']['Luz'][0])
        t(f'{F["id"]}: marcar Luz baixa Falta pagar', abs(v2[0] - (fpag - luz)) < 0.01, (v2[0], fpag, luz))
        t(f'{F["id"]}: marcar não muda a sobra prevista', abs(v2[2] - sobra) < 0.01, (v2[2], sobra))
        it.locator('.chk').click(); pg.wait_for_timeout(300)
        if pg.locator('#pUn').count(): pg.click('#pUn'); pg.wait_for_timeout(300)
        if pg.locator('#cOk').count(): pg.click('#cOk'); pg.wait_for_timeout(300)
        v3 = [num(x) for x in pg.locator('div.simp').last.locator(':scope > div > b').all_inner_texts()]
        t(f'{F["id"]}: desmarcar volta ao valor de antes', abs(v3[0] - fpag) < 0.01, (v3[0], fpag))
        # marcar e fechar o app logo em seguida (menos de meio segundo): a marcação não pode se perder
        it.locator('.chk').click(); pg.wait_for_timeout(150)
        if pg.locator('#pOk').count(): pg.click('#pOk')
        pg.evaluate("dispatchEvent(new Event('pagehide'))")
        stq = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
        nm_ = lambda X: len((X.get('marcas') or {}).get('2026-12') or {})
        t(f'{F["id"]}: marcou e fechou na hora: ficou salvo', nm_(stq) == nm_(st) + 1, (nm_(st), nm_(stq)))
        it.locator('.chk').click(); pg.wait_for_timeout(300)
        if pg.locator('#pUn').count(): pg.click('#pUn'); pg.wait_for_timeout(300)
        if pg.locator('#cOk').count(): pg.click('#cOk'); pg.wait_for_timeout(900)
        # o que tem dia antes de hoje já vem como feito (não pede para marcar de novo)
        t(f'{F["id"]}: nada atrasado no 1º dia', 'atrasad' not in pg.inner_text('.wrap').lower(), pg.locator('div.simp').last.inner_text())
        # toque fácil para quem tem 60+: caixas e botões com 40px ou mais, letra 15px ou mais
        if F['id'] == 'senior':
            box = pg.locator('.item .chk').first.bounding_box()
            t('60+: caixa de marcar com 40px ou mais', box and box['width'] >= 40 and box['height'] >= 40, box)
            fs = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.item .t')).fontSize)")
            t('60+: letra das contas com 15px ou mais', fs >= 15, fs)
            add = pg.locator('text=Nova conta').first
            bb = add.bounding_box() if add.count() else None
            t('60+: botão Nova conta grande', bb and bb['height'] >= 44, bb)
        # janeiro: o que não foi pago em dezembro aparece como pendente e entra só uma vez
        pg.clock.set_fixed_time(dt.datetime(2027, 1, 3, 9, 0)); pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1500)
        if pg.locator('.tab[data-t="mes"]').count(): pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        pg.screenshot(path=f'/tmp/fs/{F["id"]}-4-janeiro.png', full_page=True)
        jt = pg.inner_text('.wrap')
        mm = re.search(r'A pagar de meses anteriores · (R\$ [\d\.,]+)', jt)
        t(f'{F["id"]}: pendente de janeiro = contas sem pagar em dezembro, sem os limites de gasto (uma vez só)', mm and abs(num(mm.group(1)) - falta_contas) < 0.01, (mm and mm.group(1), falta_contas))
        t(f'{F["id"]}: janeiro mostra pendentes de dezembro', 'meses anteriores' in jt and 'era de dez/26' in jt, jt[:300])
        t(f'{F["id"]}: sem erros na página', not errs, errs)
        ctx.close()
    b.close()
print(f'famílias simples: {ok} ok, {falhas} falhas')
