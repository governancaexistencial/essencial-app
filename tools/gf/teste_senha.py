"""Senha logo depois do nome: dados cifrados no celular, código de resgate, Esqueci a senha,
trocar/tirar a senha e migração da senha antiga. Pessoa fictícia."""
import sys,re
from playwright.sync_api import sync_playwright
URL='http://localhost:8766/gf/'
ok=0;falhas=[]
def t(nm,c):
    global ok
    if c: ok+=1
    else: falhas.append(nm); print('FALHOU:',nm)
def raw(pg,k='essencial2'):
    return pg.evaluate(f"()=>localStorage['{k}']") 
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(viewport={'width':390,'height':844});pg=ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    W=lambda ms=300:pg.wait_for_timeout(ms)
    pg.goto(URL);W(800);pg.click('[data-start="conv"]');W();pg.fill('#cvN','Bia');pg.keyboard.press('Enter');W()
    t('2ª pergunta oferece digital ou rosto',pg.locator('#cvPin0').count()==1)
    pg.click('#cvPin0');W()
    t('dá para escolher senha de números',pg.locator('#cvPin').count()==1)
    t('dá para pular (Agora não)',pg.locator('#cvS').inner_text().strip()=='Agora não')
    pg.fill('#cvPin','1234');pg.fill('#cvPin2','4321');pg.click('#cvOk');W()
    t('senhas diferentes: avisa',pg.locator('#cvE').is_visible())
    pg.fill('#cvPin','12a');pg.fill('#cvPin2','12a');pg.click('#cvOk');W()
    t('senha com letra: avisa',pg.locator('#cvE').is_visible())
    pg.fill('#cvPin','135790');pg.fill('#cvPin2','135790');pg.click('#cvOk');W()
    code=pg.locator('.rcbox').inner_text().strip()
    t('mostra código de resgate',re.fullmatch(r'[A-Z0-9]{4}-[A-Z0-9]{4}',code) is not None)
    pg.click('#cvOk');W()
    for _ in range(15):
        if pg.locator('#cvFim').count(): break
        if pg.locator('#cvS').count(): pg.click('#cvS')
        else: pg.click('#cvOk')
        W(250)
    t('chega ao fim das perguntas',pg.locator('#cvFim').count()==1)
    pg.click('#cvFim');W(2500)
    t('dados gravados cifrados',(raw(pg) or '').startswith('ENC1:'))
    t('nome não aparece em texto aberto','Bia' not in (raw(pg) or ''))
    t('app aberto depois das perguntas',pg.locator('.lock').count()==0)
    pg.reload();W(1200)
    t('ao abrir, pede a senha de 6 números',pg.locator('.lock .pins i').count()==6)
    for d in '111111': pg.click(f'[data-pin="{d}"]');W(60)
    W(2500)
    t('senha errada: avisa',pg.locator('.lock .late').count()==1 and pg.locator('.lock').count()==1)
    for d in '135790': pg.click(f'[data-pin="{d}"]');W(60)
    W(3000)
    t('senha certa abre',pg.locator('.lock').count()==0)
    t('dados de volta (nome)','Bia' in pg.evaluate("()=>localStorage.getItem('essencial2')||''"))
    # mudar algo e conferir que grava cifrado
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('essencial2'));return 1}")
    # esqueci a senha
    pg.reload();W(1200);pg.click('#pinRc');W()
    pg.fill('#rcI','ZZZZ-ZZZZ');pg.click('#rcOk');W(3000)
    t('código errado: avisa',pg.locator('#rcE').is_visible())
    pg.fill('#rcI',code.lower());pg.click('#rcOk');W(3500)
    t('código certo pede senha nova',pg.locator('#ns1').count()==1)
    pg.fill('#ns1','2468');pg.fill('#ns2','2468');pg.click('#nsOk');W(2500)
    t('abre depois da senha nova',pg.locator('.lock').count()==0)
    pg.reload();W(1200)
    t('senha nova tem 4 números',pg.locator('.lock .pins i').count()==4)
    for d in '2468': pg.click(f'[data-pin="{d}"]');W(60)
    W(2500)
    t('abre com a senha nova',pg.locator('.lock').count()==0)
    # tirar a senha em Mais
    pg.click('.tab[data-t="mais"]');W(500);pg.locator('[data-go="fam"]').last.click();W(500)
    pg.click('#bPinX');W(300);pg.locator('.sheet .btn.pri, .sheet .btn.del').last.click();W(1500)
    t('sem senha: dados voltam sem cifra',(raw(pg) or '').startswith('{'))
    pg.reload();W(1000)
    t('sem senha: abre direto',pg.locator('.lock').count()==0)
    # senha antiga (só tela) vira cofre
    pg.evaluate("""async()=>{const s=JSON.parse(localStorage.getItem('essencial2'));const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('ess:9876'));s.pin=[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');localStorage.setItem('essencial2',JSON.stringify(s))}""")
    pg.reload();W(1000)
    t('senha antiga pede 4 números',pg.locator('.lock .pins i').count()==4)
    for d in '9876': pg.click(f'[data-pin="{d}"]');W(60)
    W(3000)
    t('senha antiga vira cofre e mostra código',pg.locator('.rcbox').count()==1)
    W(1500)
    t('dados cifrados depois da migração',(raw(pg) or '').startswith('ENC1:'))
    t('sem erros na página',not errs)
    if errs: print(errs)
    b.close()
print(f'senha: {ok} ok, {len(falhas)} falhas')
sys.exit(1 if falhas else 0)
