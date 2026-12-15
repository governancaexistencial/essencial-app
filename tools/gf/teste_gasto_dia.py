"""Check diário: gasto do dia numa linha de limite, forma de pagamento (Pix/débito × cartão),
o gasto conta no mês em que acontece e a fatura é só conferida. Família fictícia (exemplo do app)."""
import sys,datetime
from playwright.sync_api import sync_playwright
URL='http://localhost:8766/gf/'
h=datetime.date.today();K=f'{h.year}-{h.month:02d}';n=h.month+1;K1=f'{h.year+(n>12)}-{(n-1)%12+1:02d}'
HELP="const K='%s',K1='%s';const D=()=>JSON.parse(localStorage.getItem('essencial2'));const mk=id=>((D().marcas||{})[K]||{})[id];const ccM=()=>Math.round(ccLanc().filter(x=>x.k===K).reduce((a,x)=>a+x.v,0)*100)/100;"%(K,K1)
ok=0;falhas=[]
def t(nm,c):
    global ok
    if c: ok+=1
    else: falhas.append(nm); print('FALHOU:',nm)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':390,'height':844})
    ev=lambda js:pg.evaluate("()=>{"+HELP+"return ("+js+")}")
    W=lambda ms=800:pg.wait_for_timeout(ms)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL);W();pg.click('[data-start="ex"]');W(500);pg.click('.tab[data-t="mes"]');W(400)
    lim=ev("(()=>{const L=itensTudo(K).filter(i=>ehLimite(i)&&!mk(i.id)&&+i.valor>200);return L.length?{id:L[0].id,v:+L[0].valor}:null})()")
    t('exemplo tem linha de limite',lim is not None)
    R="(()=>{const r=resumo(K);return {pago:r.pago,falta:r.falta,sai:r.sai}})()"
    r0=ev(R)
    pg.click(f'[data-op="{lim["id"]}"]');W(300)
    t('janela mostra Como pagou',pg.locator('.sheet [data-cc]').count()==2)
    t('botão é Lançar gasto',pg.locator('#pOk').inner_text().strip()=='Lançar gasto')
    pg.fill('#pV','120');pg.click('.sheet [data-cc="c"]');pg.click('#pOk');W()
    r1=ev(R)
    t('gasto entra no pago do mês (+120)',abs(r1['pago']-r0['pago']-120)<0.01)
    t('o resto da linha continua previsto',abs(r1['falta']-(r0['falta']-120))<0.01)
    t('saídas do mês não mudam',abs(r1['sai']-r0['sai'])<0.01)
    row=pg.locator(f'[data-rid="{lim["id"]}"]').inner_text()
    t('linha mostra gasto X de Y e cartão','gasto' in row and '💳' in row)
    t('caixa não fica marcada (linha aberta)',pg.locator(f'[data-mk="{lim["id"]}"].on').count()==0)
    t('gasto no cartão aparece na fatura do cartão (120)',abs(ev("fatMes(K).reduce((a,f)=>a+f.prev,0)")-120)<0.01 or '120' in (pg.locator('#ccConf').inner_text() if pg.locator('#ccConf').count() else ''))
    pg.click(f'[data-op="{lim["id"]}"]');W(300);pg.fill('#pV','80');pg.click('.sheet [data-cc=""]');pg.click('#pOk');W()
    t('segundo gasto soma (+200 no total)',abs(ev(R)['pago']-r0['pago']-200)<0.01)
    t('cartão continua 120',ev("ccM()")==120)
    pg.click(f'[data-op="{lim["id"]}"]');W(300);pg.locator('[data-tg="0"]').click();W()
    t('tirar gasto volta o valor',abs(ev(R)['pago']-r0['pago']-80)<0.01)
    t('cartão volta a 0',ev("ccM()")==0)
    pg.click(f'[data-mk="{lim["id"]}"]');W(300)
    t('caixa da linha aberta abre a janela',pg.locator('#pFim').count()==1)
    pg.click('#pFim');W()
    t('encerrada: o resto sai do previsto',abs(ev(R)['falta']-(r0['falta']-lim['v']))<0.01)
    c=ev("itensTudo(K).filter(i=>i.tipo==='saida'&&i.grupo!=='guardar'&&!ehLimite(i)&&!mk(i.id)&&i.src==='item')[0].id")
    pg.click(f'[data-op="{c}"]');W(300);pg.click('.sheet [data-cc="c"]');pg.click('#pOk');W()
    t('conta marcada no cartão',ev(f"!!mk('{c}').cc"))
    v=ev(f"+mk('{c}').valor")
    t('No cartão = valor da conta',abs(ev("ccM()")-v)<0.01)
    pg.evaluate('conferirFatura()');W(300)
    t('janela de conferir fatura abre',pg.locator('#fcV').count()==1)
    pg.select_option('#fcM',K1);W(200)
    pg.fill('#fcV',f'{v+35:.2f}'.replace('.',','));W(200)
    t('diferença a mais aparece',pg.locator('#fcL').count()==1)
    n0=ev("D().itens.length");pg.click('#fcL');W()
    t('diferença vira conta no mês da fatura',ev("D().itens.length")==n0+1 and ev("(()=>{const i=D().itens[D().itens.length-1];return i.inicio===K1&&i.fim===K1&&Math.abs(i.valor-35)<0.01})()"))
    pg.click(f'[data-op="{lim["id"]}"]');W(300);pg.fill('#pV','50');pg.click('#pOk');W(600)
    pg.evaluate("()=>fecharMes()");W(300);pg.click('#fOk');W()
    t('ao fechar, linha aberta vira encerrada',ev(f"!mk('{lim['id']}').aberto"))
    t('sem erros na página',not errs)
    if errs: print(errs)
    b.close()
print(f'gasto do dia: {ok} ok, {len(falhas)} falhas')
sys.exit(1 if falhas else 0)
