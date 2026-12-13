"""Faturas dos cartões no Mês (pedido do André em 12/12/2026): a fatura prevista = linhas do plano pagas no cartão
+ parcelas antigas do cartão; marcar a fatura marca essas linhas juntas, sem contar duas vezes; diferença a mais vira
conta à parte, a menos sai da linha de limite. Família fictícia, valores inventados. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:12000,dia:'05',inicio:'2026-12'},
{id:'alu',nome:'Aluguel',tipo:'saida',grupo:'moradia',valor:3500,dia:'10',inicio:'2026-12'},
{id:'merc',nome:'Supermercado',tipo:'saida',grupo:'mercado',valor:3000,dia:'21',inicio:'2026-12',cartao:'c1'},
{id:'pet',nome:'Pet',tipo:'saida',grupo:'outros',valor:400,dia:'21',inicio:'2026-12',cartao:'c1'},
{id:'ass',nome:'Assinaturas',tipo:'saida',grupo:'lazer',valor:200,dia:'30',inicio:'2026-12',cartao:'c2'},
{id:'gsob',nome:'Guardar a sobra',tipo:'saida',grupo:'guardar',valor:0,dia:'30',inicio:'2026-12',sobra:true}];
S.assinaturas=[];S.dividas=[];S.bens=[];S.marcas={};S.fechados={};
S.gastosC=[{id:'pg_1',valor:3000,data:'2026-11-10',onde:'Parcela antiga',cid:'c1',parc:10,item:null,v0:'2026-12'},
{id:'pg_2',valor:500,data:'2026-11-10',onde:'Parcela antiga 2',cid:'c2',parc:5,item:null,v0:'2026-12'}];
S.ini={mes:'2026-12',valor:0};S.exemplo=false;
S.cartoes=[{id:'c1',banco:'Cartão Azul',anuidade:0,fecha:10,venc:21,mesmo:true},{id:'c2',banco:'Cartão Verde',anuidade:0,fecha:3,venc:8,mesmo:true}]"""
def abre(p, dia):
    pg = p.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, dia, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    return pg, errs
def pagar(pg, cid, v=None):
    pg.click(f'button.nm[data-fatc="{cid}"]'); pg.wait_for_timeout(300)
    if v is not None: pg.fill('#fpV', v)
    pg.click('#fpOk'); pg.wait_for_timeout(700)
def desfaz(pg, cid):
    pg.click(f'button.nm[data-fatc="{cid}"]'); pg.wait_for_timeout(300); pg.click('#fdX'); pg.wait_for_timeout(700)
R = lambda pg, c: round(pg.evaluate(f"resumo('2026-12').{c}"))
M = lambda pg, i: pg.evaluate(f"(()=>{{const m=(JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12']||{{}})['{i}'];return m?m.valor:null}})()")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg, errs = abre(b, 9)
    tx = pg.inner_text('#app')
    t('bloco "Faturas dos cartões" com os 2 cartões', 'Faturas dos cartões' in tx and 'Fatura Cartão Azul' in tx and 'Fatura Cartão Verde' in tx)
    t('fatura sem provisão: só as parcelas (300)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 300)
    t('Cartão Verde: só as parcelas (100)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c2').prev") == 100)
    pg.evaluate("lancarGasto('merc',{v:250,d:'2026-12-05',cc:'c1'},'2026-12')"); pg.wait_for_timeout(300)
    t('gasto de 250 no mercado pelo cartão entra na fatura (550)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 550)
    pg.evaluate("lancarGasto('merc',{v:100,d:'2026-12-06',cc:''},'2026-12')"); pg.wait_for_timeout(300)
    t('gasto de 100 no mercado por Pix não entra na fatura (continua 550)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 550)
    pg.evaluate("tirarGasto('merc',1,'2026-12')"); pg.wait_for_timeout(300)
    sai0 = R(pg, 'sai'); sob0 = pg.evaluate("itensTudo('2026-12').find(i=>i.id==='gsob').valor")
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    pg.click('button.nm[data-fatc="c1"]'); pg.wait_for_timeout(300)
    t('fatura mostra que o resto do mercado fica na linha', 'fica na linha' in pg.inner_text('.sheet')); pg.click('.sheet [data-x]'); pg.wait_for_timeout(200)
    pagar(pg, 'c1')
    t('Guardar a sobra não muda ao pagar a fatura', pg.evaluate("itensTudo('2026-12').find(i=>i.id==='gsob').valor") == sob0, sob0)
    t('marcar a fatura não marca provisão: mercado aberto (250 de 3.000) e pet sem marcar', M(pg, 'merc') == 250 and M(pg, 'pet') is None and pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12'].merc.aberto") is True)
    t('parcelas antigas do cartão marcadas em parte (300 de 400)', M(pg, 'fat_pa') == 300 and pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12'].fat_pa.aberto") is True)
    t('saldo real = − 550 (uma vez só)', R(pg, 'fimReal') == -550, R(pg, 'fimReal'))
    t('saídas do mês não mudam (nada em dobro)', R(pg, 'sai') == sai0, (R(pg, 'sai'), sai0))
    t('fatura aparece paga', pg.locator('button.chk.on[data-fatc="c1"]').count() == 1)
    pagar(pg, 'c2')
    t('com as 2 faturas, parcelas antigas fechadas (400)', M(pg, 'fat_pa') == 400 and not pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12'].fat_pa.aberto"))
    t('saldo real = − 650', R(pg, 'fimReal') == -650, R(pg, 'fimReal'))
    desfaz(pg, 'c1')
    t('desmarcar a fatura tira as contas e mantém o gasto lançado no mercado', M(pg, 'merc') == 250 and M(pg, 'pet') is None and M(pg, 'fat_pa') == 100)
    t('saldo real volta a − 350 (mercado 250 + parcelas 100)', R(pg, 'fimReal') == -350, R(pg, 'fimReal'))
    pagar(pg, 'c1', '3950')
    dif = pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).itens.filter(i=>i.difFat==='c1').map(i=>i.valor)")
    t('veio 3.400 a mais: 2.750 no mercado e 400 no pet (até o valor de cada linha) e 250 conta à parte', M(pg, 'merc') == 3000 and M(pg, 'pet') == 400 and dif == [250], (M(pg, 'merc'), M(pg, 'pet'), dif))
    t('saldo real = − 4.050', R(pg, 'fimReal') == -4050, R(pg, 'fimReal'))
    sob1 = pg.evaluate("itensTudo('2026-12').find(i=>i.id==='gsob').valor")
    t('Guardar só cai o que passou do limite (250)', round(sob0 - sob1) == 250, (sob0, sob1))
    desfaz(pg, 'c1')
    t('desmarcar tira a diferença e o gasto colocado pela fatura', pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).itens.filter(i=>i.difFat).length") == 0 and M(pg, 'merc') == 250)
    pagar(pg, 'c1', '500')
    t('veio 50 a menos: linhas não mudam (mercado 250, pet sem marcar)', M(pg, 'pet') is None and M(pg, 'merc') == 250)
    t('saldo real = − 650', R(pg, 'fimReal') == -650, R(pg, 'fimReal'))
    t('sem erros na página', not errs, errs)
    pg.close()
    pg, errs = abre(b, 22)
    t('depois do vencimento: fatura atrasada', pg.locator('button.chk.atr[data-fatc="c1"]').count() == 1 and pg.locator('button.chk.atr[data-fatc="c2"]').count() == 1)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));S.marcas['2026-12']={pet:{valor:450,data:'2026-12-02'}};localStorage.setItem('essencial2',JSON.stringify(S))})()")
    pg.reload(); pg.wait_for_timeout(1000); pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('linha marcada sem cartão não entra na fatura (só 300 de parcelas)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 300)
    pagar(pg, 'c1')
    t('linha marcada antes não muda e o mercado fica sem marcar', M(pg, 'pet') == 450 and M(pg, 'merc') is None)
    t('sem erros na página (2)', not errs, errs)
    b.close()
print(f"faturas: {ok} ok, {falhas} falhas")
