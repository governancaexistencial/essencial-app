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
    t('fatura prevista = linhas + parcelas antigas (3.000 + 400 + 300 = 3.700)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 3700)
    t('Cartão Verde: 200 + 100 = 300', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c2').prev") == 300)
    sai0 = R(pg, 'sai'); sob0 = pg.evaluate("itensTudo('2026-12').find(i=>i.id==='gsob').valor")
    pagar(pg, 'c1')
    t('Guardar a sobra não muda ao pagar a fatura em parte', pg.evaluate("itensTudo('2026-12').find(i=>i.id==='gsob').valor") == sob0, sob0)
    t('marcar a fatura marca as linhas do cartão', M(pg, 'merc') == 3000 and M(pg, 'pet') == 400)
    t('parcelas antigas do cartão marcadas em parte (300 de 400)', M(pg, 'fat_pa') == 300 and pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12'].fat_pa.aberto") is True)
    t('saldo real = − 3.700 (uma vez só)', R(pg, 'fimReal') == -3700, R(pg, 'fimReal'))
    t('saídas do mês não mudam (nada em dobro)', R(pg, 'sai') == sai0, (R(pg, 'sai'), sai0))
    t('fatura aparece paga', pg.locator('button.chk.on[data-fatc="c1"]').count() == 1)
    pagar(pg, 'c2')
    t('com as 2 faturas, parcelas antigas fechadas (400)', M(pg, 'fat_pa') == 400 and not pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12'].fat_pa.aberto"))
    t('saldo real = − 4.000', R(pg, 'fimReal') == -4000, R(pg, 'fimReal'))
    desfaz(pg, 'c1')
    t('desmarcar a fatura tira as linhas', M(pg, 'merc') is None and M(pg, 'pet') is None and M(pg, 'fat_pa') == 100)
    t('saldo real volta a − 300', R(pg, 'fimReal') == -300, R(pg, 'fimReal'))
    pagar(pg, 'c1', '3900')
    dif = pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).itens.filter(i=>i.difFat==='c1').map(i=>i.valor)")
    t('veio 200 a mais: conta à parte de 200', dif == [200], dif)
    t('saldo real = − 4.200', R(pg, 'fimReal') == -4200, R(pg, 'fimReal'))
    desfaz(pg, 'c1')
    t('desmarcar tira a conta da diferença', pg.evaluate("JSON.parse(localStorage.getItem('essencial2')).itens.filter(i=>i.difFat).length") == 0)
    pagar(pg, 'c1', '3500')
    t('veio 200 a menos: sai da linha de limite (Supermercado 2.800)', M(pg, 'merc') == 2800 and M(pg, 'pet') == 400)
    t('saldo real = − 3.800', R(pg, 'fimReal') == -3800, R(pg, 'fimReal'))
    t('sem erros na página', not errs, errs)
    pg.close()
    pg, errs = abre(b, 22)
    t('depois do vencimento: fatura atrasada', pg.locator('button.chk.atr[data-fatc="c1"]').count() == 1 and pg.locator('button.chk.atr[data-fatc="c2"]').count() == 1)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));S.marcas['2026-12']={pet:{valor:450,data:'2026-12-02'}};localStorage.setItem('essencial2',JSON.stringify(S))})()")
    pg.reload(); pg.wait_for_timeout(1000); pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('linha marcada antes entra com o valor marcado (3.000 + 450 + 300)', pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='c1').prev") == 3750)
    pagar(pg, 'c1')
    t('linha marcada antes não muda', M(pg, 'pet') == 450 and M(pg, 'merc') == 3000)
    t('sem erros na página (2)', not errs, errs)
    b.close()
print(f"faturas: {ok} ok, {falhas} falhas")
