"""Digital ou rosto (passkey com PRF) e cópia cifrada na nuvem: abrir sem senha, dados cifrados,
recuperar num 'celular novo' (app apagado, mesma passkey) e tirar a proteção. Autenticador virtual do Chrome.
Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  e  python3 tools/gf/teste_digital.py"""
import sys
from playwright.sync_api import sync_playwright
URL='http://localhost:8766/gf/'
ok=0;falhas=[]
def t(nm,c):
    global ok
    if c: ok+=1
    else: falhas.append(nm); print('FALHOU:',nm)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844});pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    cdp=ctx.new_cdp_session(pg);cdp.send('WebAuthn.enable')
    cdp.send('WebAuthn.addVirtualAuthenticator',{'options':{'protocol':'ctap2','ctap2Version':'ctap2_1','transport':'internal','hasResidentKey':True,'hasUserVerification':True,'isUserVerified':True,'automaticPresenceSimulation':True,'hasPrf':True}})
    W=lambda ms=300:pg.wait_for_timeout(ms)
    raw=lambda k='essencial2':pg.evaluate(f"()=>localStorage['{k}']")
    pg.goto(URL);W(800)
    t('capa oferece recuperar com digital',pg.locator('[data-start="rec"]').count()==1)
    pg.click('[data-start="conv"]');W();pg.fill('#cvN','Bia');pg.keyboard.press('Enter');W()
    t('2ª pergunta: digital ou rosto',pg.locator('#cvOk').inner_text().strip()=='Usar digital ou rosto')
    pg.click('#cvOk');W(2000)
    t('digital criada: segue para a próxima pergunta',pg.locator('#cvPin0').count()==0 and pg.locator('.q h2').count()==1 and 'família' in pg.locator('.q h2').inner_text())
    for _ in range(15):
        if pg.locator('#cvFim').count(): break
        if pg.locator('#cvS').count(): pg.click('#cvS')
        else: pg.click('#cvOk')
        W(250)
    pg.click('#cvFim');W(7000)
    t('dados cifrados no celular',(raw() or '').startswith('ENC1:'))
    t('cofre com a digital e sem senha de números',pg.evaluate("()=>{const c=JSON.parse(localStorage['essencial2_cofre']);return !!c.k&&!c.p}"))
    t('cópia cifrada enviada',bool(raw('essencial2_nuvem')))
    pg.reload();W(1200)
    t('ao abrir, pede a digital',pg.locator('#pkAbrir').count()==1 and pg.locator('[data-pin]').count()==0)
    pg.click('#pkAbrir');W(2500)
    t('digital abre o app',pg.locator('.lock').count()==0 and 'Bia' in (pg.evaluate("()=>localStorage.getItem('essencial2')") or ''))
    # muda algo e espera a cópia
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('essencial2'));return 1}")
    pg.click('.tab[data-t="mais"]');W(400);pg.locator('[data-go="fam"]').last.click();W(400)
    t('Mais mostra cópia na nuvem',pg.locator('#bNuvem').count()==1)
    pg.click('#bNuvem');W(1500)
    # celular novo: apaga tudo do app, mesma passkey (vem com a conta Google/Apple)
    pg.evaluate("()=>{Object.keys(localStorage).forEach(k=>{if(k.startsWith('essencial2'))localStorage.removeItem(k)})}")
    pg.evaluate("()=>{for(const k of Object.keys(localStorage))if(k.startsWith('essencial2'))Storage.prototype.removeItem.call(localStorage,k)}")
    # mesmo contexto (mesma passkey): recuperar
    pg.goto(URL);W(1000)
    t('celular "novo" volta à capa',pg.locator('[data-start="rec"]').count()==1)
    pg.click('[data-start="rec"]');W(3500)
    t('recuperou as contas pela digital','Bia' in (pg.evaluate("()=>localStorage.getItem('essencial2')") or '') and pg.locator('.lock').count()==0)
    t('recuperado continua cifrado',(raw() or '').startswith('ENC1:'))
    pg.reload();W(1200)
    t('depois de recuperar, abre com a digital',pg.locator('#pkAbrir').count()==1)
    pg.click('#pkAbrir');W(2500)
    # tirar a proteção
    pg.click('.tab[data-t="mais"]');W(400);pg.locator('[data-go="fam"]').last.click();W(400)
    pg.click('#bPinX');W(300);pg.locator('.sheet .btn.pri, .sheet .btn.del').last.click();W(1500)
    t('sem proteção: dados sem cifra e cópia apagada',(raw() or '').startswith('{') and not raw('essencial2_nuvem'))
    pg.goto(URL);W(800)
    if pg.locator('[data-start="rec"]').count():
        pg.evaluate("()=>{for(const k of Object.keys(localStorage))if(k.startsWith('essencial2'))localStorage.removeItem(k)}")
    t('sem erros na página',not errs)
    if errs: print(errs)
    b.close()
print(f'digital: {ok} ok, {len(falhas)} falhas')
sys.exit(1 if falhas else 0)
