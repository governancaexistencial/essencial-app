"""Mês sem cartão (SEM_CARTAO=true, pedido do André em 09/12/2026): cada linha do plano é só uma linha, sem fatura,
sem "+ Gasto no cartão"; parcelas antigas do plano (pg_*) viram uma linha; mês futuro com 2 cards.
Família fictícia, valores inventados. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:12000,dia:'05',inicio:'2026-12',auto:false},
{id:'alu',nome:'Aluguel',tipo:'saida',grupo:'moradia',valor:3500,dia:'10',inicio:'2026-12'},
{id:'merc',nome:'Supermercado',tipo:'saida',grupo:'mercado',valor:3000,dia:'21',inicio:'2026-12',cartao:'c1'},
{id:'pet',nome:'Pet',tipo:'saida',grupo:'outros',valor:400,dia:'21',inicio:'2026-12',cartao:'c1'},
{id:'nota',nome:'Nota',tipo:'entrada',grupo:'pj',conta:'pj',valor:10000,dia:'30',inicio:'2026-12'}];
S.assinaturas=[];S.dividas=[];S.bens=[];S.marcas={};S.fechados={};
S.gastosC=[{id:'pg_1',valor:3000,data:'2026-11-10',onde:'Parcela antiga',cid:'c1',parc:10,item:null,v0:'2026-12'}];
S.ini={mes:'2026-12',valor:0};S.pjIni={mes:'2026-12',valor:5000};S.exemplo=false;
S.cartoes=[{id:'c1',banco:'Cartão Azul',anuidade:0,fecha:10,venc:21,mesmo:true}]"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 9, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    v = lambda k, i: pg.evaluate(f"(itensTudo('{k}').find(x=>x.id==='{i}')||{{valor:null}}).valor")
    t('Supermercado fica com o valor do plano no próprio mês', v('2026-12', 'merc') == 3000)
    t('Pet fica com o valor do plano', v('2026-12', 'pet') == 400)
    t('sem a linha única "Parcelas antigas dos cartões"', v('2026-12', 'fat_pa') is None)
    t('parcelas na linha do cartão (300/mês)', sum(pg.evaluate("itensTudo('2026-12').filter(i=>i.src==='fat').map(i=>i.valor)")) == 300 and sum(pg.evaluate("itensTudo('2027-09').filter(i=>i.src==='fat').map(i=>i.valor)")) == 300)
    t('parcelas acabam depois da 10ª', not pg.evaluate("itensTudo('2027-10').filter(i=>i.src==='fat'&&i.valor>0).length"))
    sald = [round(pg.evaluate(f"resumo('{k}').fimPrev")) for k in ['2026-12', '2027-01', '2027-10']]
    t('saldos = entradas − linhas − parcelas (dez 4.800, jan 9.600, out 53.100)', sald == [4800, 9600, 53100], sald)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    tx = pg.inner_text('#app')
    t('sem bloco de cartões nem "+ Gasto no cartão"', pg.locator('#gcNovo').count() == 0 and pg.locator('#fatAdd').count() == 0 and pg.locator('#cartDet').count() == 0)
    t('mês atual com 3 cards', pg.locator('.s3 > div').count() == 3)
    pg.click('[data-mk="merc"]'); pg.wait_for_timeout(700)
    t('marcar Supermercado conta no saldo real', round(pg.evaluate("resumo('2026-12').fimReal")) == -3000)
    for _ in range(5): pg.click('#mN'); pg.wait_for_timeout(200)
    t('mês futuro com 2 cards e sem "Já aconteceu"', pg.locator('.s3.s2 > div').count() == 2 and 'Já aconteceu' not in pg.inner_text('#app'))
    pg.click('[data-vpj="1"]'); pg.wait_for_timeout(400)
    tx = pg.inner_text('#app')
    t('empresa em mês futuro: 2 cards, saldo inicial previsto', pg.locator('.s3.s2 > div').count() == 2 and 'Saldo inicial previsto' in tx and 'Já aconteceu' not in tx)
    pg.click('#bNova'); pg.wait_for_timeout(400)
    t('Nova conta: "Como paga" com "Na fatura do cartão" (12/12) e valor com "Digite"', pg.locator('#cCC option', has_text='Na fatura do Cartão Azul').count() == 1 and pg.get_attribute('#cV', 'placeholder') == 'Digite')
    t('sem erros na página', not errs, errs)
    b.close()
print(f"sem cartão: {ok} ok, {falhas} falhas")
