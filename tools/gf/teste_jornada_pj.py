"""Jornada completa com empresa (PJ) e sem empresa (CLT, empresa colocada depois em Mais). Valores com ponto de milhar.
Rodar com: node tools/gf/servidor_teste.mjs 8766. Fotos em /tmp/jn."""
import os
os.makedirs("/tmp/jn",exist_ok=True)
ok=falhas=0
def t(n,c,x=""):
    global ok,falhas
    if c: ok+=1
    else: falhas+=1; print("FALHOU:",n,x)
from playwright.sync_api import sync_playwright
import datetime as dt, json
S=[]
def shot(pg,n):
    p=f'/tmp/jn/j{len(S):02d}.png';pg.screenshot(path=p);S.append((p,n))
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2).new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.clock.install(time=dt.datetime(2026,12,7,21,0))
    pg.goto("http://127.0.0.1:8766/gf/");pg.wait_for_timeout(700);shot(pg,'1. Capa')
    pg.click('[data-start="conv"]');pg.wait_for_timeout(200);pg.fill("#cvN","Bia");shot(pg,'2. Nome');pg.keyboard.press("Enter");pg.wait_for_timeout(200)
    if pg.locator('#cvPin, #cvPin0').count(): pg.click('#cvS'); pg.wait_for_timeout(200)
    pg.click('[data-mo="familia"]');pg.wait_for_timeout(100);pg.fill('#cvP','Leo');shot(pg,'3. Sozinho ou família');pg.click("#cvOk");pg.wait_for_timeout(200)
    shot(pg,'4. Tem empresa?');pg.click('[data-te="1"]');pg.wait_for_timeout(250)
    pg.fill('#eNm','Silva Consultoria');pg.fill('#eNv','20.000');pg.fill('#eNd','30');pg.fill('#eIv','6');pg.fill('#eId','20');pg.fill('#eCv','500');pg.fill('#eCd','7');pg.fill('#ePv','1.500');pg.fill('#eDd','20');pg.fill('[data-esp="0"]','60');pg.fill('[data-esp="1"]','40')
    shot(pg,'5. Empresa');pg.click("#cvOk");pg.wait_for_timeout(250)
    pg.click('#cvV');pg.wait_for_timeout(250);t('voltar mantém a empresa',pg.input_value('#eNv') in ('20.000','20000'),pg.input_value('#eNv'));pg.click("#cvOk");pg.wait_for_timeout(250)
    pg.click('[data-ea="0"]');pg.fill('[data-ev="0"]',"4.000");pg.fill('[data-ed="0"]',"5");shot(pg,'6. Além da empresa, o que entra');pg.click("#cvOk");pg.wait_for_timeout(250)
    pg.click('[data-mor="alugada"]');pg.wait_for_timeout(100);pg.fill("#hA","2.500");shot(pg,'7. Moradia');pg.click("#cvOk");pg.wait_for_timeout(250)
    shot(pg,'8. Contas fixas')
    for _ in range(4):
        if pg.locator('#cvFim').count():break
        if pg.locator('#cvSal').count(): pg.fill('#cvSal','3.000');shot(pg,'9. Saldo de hoje');pg.click('#cvOk');pg.wait_for_timeout(250);continue
        pg.click("#cvS" if pg.locator("#cvS").count() else "#cvOk");pg.wait_for_timeout(250)
    pg.click('[data-modo="completo"]');pg.wait_for_timeout(200);t('escolher Completo no fim das perguntas funciona','on' in (pg.get_attribute('[data-modo="completo"]','class') or ''))
    shot(pg,'10. Pronto (modo)');pg.click('#cvFim');pg.wait_for_timeout(3300)
    t('modo completo guardado',pg.evaluate("localStorage.getItem('essencial2_modo')")=='completo')
    shot(pg,'10. Mês · Família')
    st=json.loads(pg.evaluate("localStorage.getItem('essencial2')"));val=lambda n:[i['valor'] for i in st['itens'] if i['nome']==n]
    t('salário 4.000 vira 4000',val('Salário')==[4000],val('Salário'));t('aluguel 2.500 vira 2500',val('Aluguel')==[2500]);t('nota 20.000',val('Nota entra na conta da empresa')==[20000])
    t('seletor Família | Empresa',pg.locator('[data-vpj]').count()==2);t('família sem contas da PJ','Contador' not in pg.inner_text('.wrap'))
    pg.click('[data-vpj="1"]');pg.wait_for_timeout(400);shot(pg,'11. Mês · Empresa')
    pg.mouse.wheel(0,1400);pg.wait_for_timeout(300);shot(pg,'12. Empresa · conta do mês')
    pg.click('[data-vpj="0"]');pg.wait_for_timeout(400)
    # janeiro: marca a retirada na PJ e vê a entrada na família
    pg.click('#mN');pg.wait_for_timeout(400);pg.click('[data-vpj="1"]');pg.wait_for_timeout(300)
    it=pg.locator('.item',has_text='Lucro para Bia').locator('.chk');it.click();pg.wait_for_timeout(300)
    if pg.locator('#pOk').count(): pg.click('#pOk');pg.wait_for_timeout(300)
    shot(pg,'13. Jan · Empresa: marcou lucro da Bia')
    pg.click('[data-vpj="0"]');pg.wait_for_timeout(400);pg.locator('.item',has_text='Bia · lucro').scroll_into_view_if_needed();shot(pg,'14. Jan · Família: lucro marcado sozinho');t('lucro marcado na família',pg.locator('.item',has_text='Bia · lucro').locator('.chk.on').count()==1)
    pg.click('.tab[data-t="mais"]');pg.wait_for_timeout(300);shot(pg,'15. Mais (modo simples)')
    # outra pessoa: só física (CLT) e depois coloca a empresa em Mais
    pg2=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2).new_page();pg2.on('pageerror',lambda e:errs.append(str(e)))
    pg2.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort());pg2.clock.install(time=dt.datetime(2026,12,7,21,0))
    pg2.goto("http://127.0.0.1:8766/gf/");pg2.wait_for_timeout(600);pg2.click('[data-start="conv"]');pg2.wait_for_timeout(200);pg2.fill("#cvN","Rita");pg2.keyboard.press("Enter");pg2.wait_for_timeout(200)
    if pg2.locator('#cvPin, #cvPin0').count(): pg2.click('#cvS'); pg2.wait_for_timeout(200)
    pg2.click('[data-mo="eu"]');pg2.click("#cvOk");pg2.wait_for_timeout(200);pg2.click('[data-te="0"]');pg2.wait_for_timeout(250);t('CLT vai direto para O que entra','O que entra de dinheiro' in pg2.inner_text('.q'));pg2.click('[data-ea="0"]');pg2.fill('[data-ev="0"]',"3.200");pg2.fill('[data-ed="0"]',"10");pg2.click("#cvOk");pg2.wait_for_timeout(250)
    shot(pg2,'16. CLT: sem empresa, vai direto para Moradia')
    for _ in range(5):
        if pg2.locator('#cvFim').count():break
        if pg2.locator('#cvSal').count(): pg2.fill('#cvSal','1.000');pg2.click('#cvOk');pg2.wait_for_timeout(250);continue
        pg2.click("#cvS" if pg2.locator("#cvS").count() else "#cvOk");pg2.wait_for_timeout(250)
    pg2.click('#cvFim');pg2.wait_for_timeout(3300);shot(pg2,'17. CLT: Mês sem seletor de empresa');t('CLT sem seletor',pg2.locator('[data-vpj]').count()==0)
    pg2.click('.tab[data-t="mais"]');pg2.wait_for_timeout(300);(pg2.locator('#bEmp').count() or pg2.click('[data-go="fam"]')); pg2.wait_for_timeout(300); pg2.click('#bEmp');pg2.wait_for_timeout(300)
    pg2.fill('#eNm','Rita MEI');pg2.fill('#eNv','5.000');pg2.fill('#eNd','15');pg2.select_option('#eIt','fixo');pg2.fill('#eIv','76');pg2.fill('#ePv','0');shot(pg2,'18. Depois: Mais › Empresa (MEI)')
    pg2.click('#eOk');pg2.wait_for_timeout(500);pg2.click('.tab[data-t="mes"]');pg2.wait_for_timeout(400);shot(pg2,'19. Mês ganha Família | Empresa');t('empresa depois ganha seletor',pg2.locator('[data-vpj]').count()==2)
    t('sem erros na página',not errs,errs)
    json.dump(S,open('/tmp/jn/jorn.json','w'))
print(f'jornada com empresa: {ok} ok, {falhas} falhas')
