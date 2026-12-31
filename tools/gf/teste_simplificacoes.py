"""31/12: simplificações das personas (pessoa fictícia): outra conta nas perguntas, Plano com o dinheiro na conta, salário marcado sozinho (desmarcar fica valendo) e "Já paguei e recebi tudo" nos pendentes. Rodar com node tools/gf/servidor_teste.mjs 8766."""
import datetime as dt,json,re
from playwright.sync_api import sync_playwright
ok=0;fal=[]
def t(n,c,x=''):
    global ok
    if c: ok+=1
    else: fal.append((n,x))
def num(s):
    s=s.replace('R$','').replace('\xa0','').replace(' ','').replace('+','').strip();neg=s[:1] in '-−';s=s.lstrip('-−');v=float(s.replace('.','').replace(',','.'));return -v if neg else v
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':360,'height':760});errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.clock.install(time=dt.datetime(2026,12,20,20,0))
    pg.goto("http://127.0.0.1:8766/gf/");pg.wait_for_timeout(500)
    pg.click('[data-start="conv"]');pg.fill('#cvN','Paula');pg.keyboard.press('Enter');pg.wait_for_timeout(200)
    if pg.locator('#cvPin, #cvPin0').count(): pg.click('#cvS');pg.wait_for_timeout(200)
    pg.click('[data-mo="eu"]');pg.click('#cvOk');pg.wait_for_timeout(200)
    if pg.locator('[data-te="0"]').count(): pg.click('[data-te="0"]');pg.wait_for_timeout(200)
    pg.click('[data-ea="0"]');pg.fill('[data-ev="0"]','5.400');pg.fill('[data-ed="0"]','01');pg.click('#cvOk');pg.wait_for_timeout(200)
    pg.click('[data-mor="alugada"]');pg.fill('#hA','2.200');pg.fill('#hAd','05');pg.click('#cvOk');pg.wait_for_timeout(200)
    pg.click('[data-fx="Luz"]');pg.fill('[data-fv="Luz"]','150');pg.fill('[data-fd="Luz"]','10')
    pg.fill('#fxoN','academia');pg.click('[data-fxo]');pg.wait_for_timeout(300)
    t('outra conta vira chip e cartão',pg.locator('[data-fv="Academia"]').count()==1)
    t('luz continua preenchida',pg.locator('[data-fv="Luz"]').input_value()=='150',pg.locator('[data-fv="Luz"]').input_value())
    pg.fill('[data-fv="Academia"]','130');pg.fill('[data-fd="Academia"]','05');pg.click('#cvOk');pg.wait_for_timeout(200)
    for _ in range(6):
        if pg.locator('#cvFim').count(): break
        if pg.locator('#cvSal').count(): pg.fill('#cvSal','4.000');pg.click('#cvOk');pg.wait_for_timeout(200);continue
        pg.click('#cvS' if pg.locator('#cvS').count() else '#cvOk');pg.wait_for_timeout(200)
    pg.click('[data-modo="completo"]');pg.click('#cvFim');pg.wait_for_timeout(3300)
    st=json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    ac=[i for i in st['itens'] if i['nome']=='Academia']
    t('academia cadastrada',len(ac)==1,[i['nome'] for i in st['itens']])
    # Plano com saldo da conta
    pg.click('.tab[data-t="plano"]');pg.wait_for_timeout(400);pg.click('[data-hzm="a"]');pg.wait_for_timeout(300)
    v=[num(pg.locator('.hz4 .card').nth(i).locator('.big').inner_text()) for i in range(4)]
    t('Atual não é mais zero',v[0]>0,v)
    tb={l.split('\t')[0]:l.split('\t') for l in pg.inner_text('.hzt').split('\n')}
    t('tabela com Dinheiro na conta',any(k.startswith('Dinheiro na conta') for k in tb),list(tb))
    sob=num(tb['Sobra a investir'][-1]);t('atual c/rend + sobra = total',abs(v[2]+sob-v[3])<1.5,(v,sob))
    t('aviso sem investimento','Sem investimento cadastrado' in pg.inner_text('#app'))
    pg.screenshot(path='/tmp/novo-plano.png',full_page=True)
    # janeiro: salário (dia 01) marcado sozinho no dia 02
    pg.clock.set_fixed_time(dt.datetime(2027,1,2,9,0));pg.evaluate("sessionStorage.clear()");pg.reload();pg.wait_for_timeout(1500)
    pg.click('.tab[data-t="mes"]');pg.wait_for_timeout(300)
    it=pg.locator('.item',has_text='Salário').first.inner_text()
    t('salário marcado sozinho',('Recebido' in it) and 'automático' in it,it)
    st=json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    # desmarcar fica valendo
    pg.locator('.item',has_text='Salário').first.locator('.chk').click();pg.wait_for_timeout(300)
    if pg.locator('#cOk').count(): pg.click('#cOk');pg.wait_for_timeout(300)
    pg.reload();pg.wait_for_timeout(1200);pg.click('.tab[data-t="mes"]');pg.wait_for_timeout(300)
    it=pg.locator('.item',has_text='Salário').first.inner_text()
    t('desmarcado não volta sozinho','Recebido' not in it,it)
    # março: pula fevereiro; botão marcar tudo
    pg.clock.set_fixed_time(dt.datetime(2027,3,3,9,0));pg.evaluate("sessionStorage.clear()");pg.reload();pg.wait_for_timeout(1500)
    pg.click('.tab[data-t="mes"]');pg.wait_for_timeout(300)
    w=pg.inner_text('.wrap')
    t('botão já paguei tudo de fevereiro',pg.locator('[data-pall="2027-02"]').count()==1,w[:500])
    st=json.loads(pg.evaluate("localStorage.getItem('essencial2')"));sid=[i['id'] for i in st['itens'] if i['nome']=='Salário'][0]
    t('salário de fevereiro marcado sozinho',(st['marcas'].get('2027-02',{}).get(sid) or {}).get('auto')==True,st['marcas'].get('2027-02'))
    if pg.locator('[data-pall="2027-02"]').count():
        pg.click('[data-pall="2027-02"]');pg.wait_for_timeout(300);pg.click('#cOk');pg.wait_for_timeout(800)
        w=pg.inner_text('.wrap')
        t('pendentes de fevereiro somem','meses anteriores' not in w or 'era de fev' not in w,w[:500])
    pg.screenshot(path='/tmp/novo-marco.png',full_page=True)
    t('sem erros',not errs,errs)
    b.close()
print(f'simplificações: {ok} ok, {len(fal)} falhas');[print('FALHOU:',f) for f in fal]
