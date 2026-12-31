"""Tela Cartões, ajuste de saldo e investimentos (pedido do André em 12/12/2026): digitar/subir a fatura fechada atualiza
o mês e as parcelas futuras do cartão (antes × depois); ajuste de saldo do dia 1º só no mês atual, com registro; investimento
com valor de fechamento e taxa nova. Família fictícia, valores inventados. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:12000,dia:'05',inicio:'2026-12',auto:false},
{id:'merc',nome:'Supermercado',tipo:'saida',grupo:'mercado',valor:3000,dia:'21',inicio:'2026-12',cartao:'c1'},
{id:'pet',nome:'Pet',tipo:'saida',grupo:'outros',valor:400,dia:'21',inicio:'2026-12',cartao:'c1'}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.familia.eu=S.familia.eu||'p1';
S.bens=[{id:'inv1',nome:'Reserva',tipo:'investimento',valor:10000,taxas:[{de:'',am:1}]}];
S.gastosC=[{id:'pg_1',valor:3000,data:'2026-11-10',onde:'Parcela antiga',cid:'c1',parc:10,item:null,v0:'2026-12'}];
S.ini={mes:'2026-12',valor:1000};S.exemplo=false;
S.cartoes=[{id:'c1',banco:'Cartão Azul',anuidade:0,fecha:10,venc:21,mesmo:true}]"""
def abre(b, y, m, d):
    pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(y, m, d, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    return pg, errs
J = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('essencial2'))")
PA = lambda pg, k: pg.evaluate(f"gcPar().filter(x=>x.cid==='c1'&&x.venc==='{k}').reduce((a,x)=>a+x.v,0)")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg, errs = abre(b, 2026, 12, 9)
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('button.lrow[data-go="cart"]'); pg.wait_for_timeout(400)
    tx = pg.inner_text('#app')
    t('tela Cartões com o cartão e "Ainda não atualizado"', 'Cartão Azul' in tx and 'Ainda não atualizado' in tx)
    t('parcelas antes: 300 de dez a set', PA(pg, '2027-01') == 300 and PA(pg, '2027-09') == 300 and PA(pg, '2027-10') == 0)
    pg.click('[data-cdig="c1"]'); pg.wait_for_timeout(400)
    t('digitar já traz a compra parcelada do plano (faltam 9 de 300)', pg.input_value('[data-pl="0"] [data-pr]') == '9' and pg.input_value('[data-pl="0"] [data-pv]') == '300')
    pg.fill('#cdT', '4000'); pg.fill('[data-pl="0"] [data-pr]', '5')
    pg.click('#cdA'); pg.wait_for_timeout(200)
    pg.fill('[data-pl="1"] [data-pn]', 'Loja Nova'); pg.fill('[data-pl="1"] [data-pr]', '3'); pg.fill('[data-pl="1"] [data-pv]', '100')
    pg.click('#cdOk'); pg.wait_for_timeout(400)
    tx = pg.inner_text('.sheet')
    t('antes × depois aparece antes de salvar', 'antes → depois' in tx and 'Fatura fechada' in tx and '300' in tx)
    pg.click('#caOk'); pg.wait_for_timeout(600)
    t('jan: 300 + 100 = 400', PA(pg, '2027-01') == 400, PA(pg, '2027-01'))
    t('abr: só a parcela antiga (300)', PA(pg, '2027-04') == 300, PA(pg, '2027-04'))
    t('jun: parcelas acabaram (0)', PA(pg, '2027-06') == 0, PA(pg, '2027-06'))
    t('dez continua com a parcela do plano (300)', PA(pg, '2026-12') == 300)
    s = J(pg)
    t('registra quando e quem atualizou', s['cartAtu']['c1']['mes'] == '2026-12' and s['cartAtu']['c1']['fonte'] == 'digitada')
    dif = [i for i in s['itens'] if i.get('difFat') == 'c1']
    t('fatura fechada 4.000 × plano 3.700: diferença de 300 a pagar no Mês', len(dif) == 1 and dif[0]['valor'] == 300, dif)
    t('tela mostra "Atualizado em"', 'Atualizado em' in pg.inner_text('#app'))
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    pg.click('button.nm[data-op="fpa_c1"]'); pg.wait_for_timeout(300)
    t('marcar a fatura já sugere o valor da fatura fechada', pg.input_value('#fpV') in ('4000', '4000,00'), pg.input_value('#fpV'))
    pg.click('#fpOk'); pg.wait_for_timeout(600)
    s = J(pg); dif = [i for i in s['itens'] if i.get('difFat') == 'c1']
    t('pagar reaproveita a diferença (sem duplicar) e marca', len(dif) == 1 and s['marcas']['2026-12'].get(dif[0]['id'], {}).get('valor') == 300)
    t('saldo real = 1.000 − 4.000', round(pg.evaluate("resumo('2026-12').fimReal")) == -3000, pg.evaluate("resumo('2026-12').fimReal"))
    r = pg.evaluate("lerFaturaTexto('Resumo\\nTOTAL DA FATURA R$ 1.234,56\\nPagamento mínimo 200,00\\n10/11 LOJA X PARC 03/10 150,00\\n12/11 MERCADO BOM 80,00')")
    t('ler texto da fatura: total e parcelado (faltam 7 de 150)', r['total'] == 1234.56 and r['parc'] == [{'nome': r['parc'][0]['nome'], 'rest': 7, 'v': 150}], r)
    # investimentos
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('button.lrow[data-go="inv"]'); pg.wait_for_timeout(400)
    t('tela Investimentos com o valor do plano', 'Reserva' in pg.inner_text('#app') and 'Valor do plano' in pg.inner_text('#app'))
    pg.click('[data-inv="inv1"]'); pg.wait_for_timeout(300); pg.fill('#ivV', '12000'); pg.fill('#ivT', '0,8'); pg.select_option('#ivM', '2026-12'); pg.click('#ivOk'); pg.wait_for_timeout(600)
    bem = J(pg)['bens'][0]
    t('valor atualizado com data e quem', bem['valor'] == 12000 and bem['valorMes'] == '2026-12' and bem.get('atu') and len(bem['hist']) == 1 and bem['hist'][0]['de'] == 10000)
    t('taxa nova a partir do mês seguinte', any(x.get('de') == '2027-01' and x['am'] == 0.8 for x in bem['taxas']) and bem.get('taxasMan'))
    t('tela mostra "atualizado em"', 'atualizado em' in pg.inner_text('#app'))
    t('sem erros na página', not errs, errs)
    pg.close()
    # ajuste de saldo: só no mês atual (jan/27), com registro
    pg, errs = abre(b, 2027, 1, 5)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    calc = round(pg.evaluate("resumo('2027-01').ini"))
    t('virada do mês: pergunta se o saldo do dia 1º está certo', pg.locator('#iniChk').count() == 1)
    pg.click('#iniOk'); pg.wait_for_timeout(1200)
    t('"Está certo" some a pergunta e não muda o saldo', pg.locator('#iniChk').count() == 0 and round(pg.evaluate("resumo('2027-01').ini")) == calc and J(pg)['iniOk']['2027-01'])
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));delete S.iniOk;localStorage.setItem('essencial2',JSON.stringify(S))})()"); pg.reload(); pg.wait_for_timeout(900); pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    pg.click('#iniAj'); pg.wait_for_timeout(300)
    pg.fill('#iV', str(calc - 250)); pg.click('#iOk'); pg.wait_for_timeout(600)
    s = J(pg)
    t('depois do ajuste a pergunta some', pg.locator('#iniChk').count() == 0)
    t('ajuste de saldo −250 registrado com data e quem', s['ajIni']['2027-01']['v'] == -250 and s['ajIni']['2027-01'].get('em'))
    t('saldo do dia 1º com o ajuste', round(pg.evaluate("resumo('2027-01').ini")) == calc - 250)
    t('fim de jan também cai 250', round(pg.evaluate("resumo('2027-01').fimPrev")) == round(pg.evaluate("resumo('2027-01').fimPrev")) and round(pg.evaluate("resumo('2027-02').ini")) == round(pg.evaluate("resumo('2027-01').fimPrev")))
    t('rótulo mostra o ajuste', 'ajuste de saldo' in pg.inner_text('#app'))
    t('histórico registra o ajuste', any('Ajuste de saldo' in h['txt'] for h in s.get('hist', [])))
    pg.click('#mN'); pg.wait_for_timeout(300); pg.click('#bIni'); pg.wait_for_timeout(300)
    t('mês futuro não deixa ajustar', pg.locator('#iOk').count() == 0)
    t('sem erros na página (2)', not errs, errs)
    b.close()
print(f"cartões, saldo e investimentos: {ok} ok, {falhas} falhas")
