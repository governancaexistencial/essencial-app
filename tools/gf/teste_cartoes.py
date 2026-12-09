"""Gastos no cartão (família fictícia, valores inventados): o gasto sai do mês da compra e entra na fatura do mês
em que vence (fechamento), conta uma vez só; linha paga no cartão vai inteira para a fatura seguinte; parcelado
distribui nas faturas; marcar a fatura com outro valor muda o saldo. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import json, datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:1000,dia:'5',inicio:'2026-12'},
{id:'merc',nome:'Mercado',tipo:'saida',grupo:'mercado',valor:500,dia:'15',inicio:'2026-12',cartao:'c1'},
{id:'rest',nome:'Restaurante',tipo:'saida',grupo:'mercado',valor:600,dia:'20',inicio:'2026-12'}];
S.assinaturas=[];S.dividas=[];S.bens=[];S.marcas={};S.fechados={};S.gastosC=[];S.ini={mes:'2026-12',valor:0};S.exemplo=false;
S.cartoes=[{id:'c1',banco:'Cartão Azul',anuidade:0,fecha:5,venc:15}]"""
def muda(pg, js):
    pg.wait_for_timeout(800); pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + js + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
fim = lambda pg, k: round(pg.evaluate(f"resumo('{k}').fimPrev"), 2)
fat = lambda pg, k: round(pg.evaluate(f"(itensTudo('{k}').find(i=>i.src==='fat')||{{valor:0}}).valor"), 2)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 9, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    muda(pg, BASE)
    # 1) exemplo do André: entrada 1.000, mercado 500 pago no cartão
    t('dez: mercado no cartão não sai de dezembro (1.000 − 600 do restaurante = 400)', fim(pg, '2026-12') == 400, fim(pg, '2026-12'))
    t('dez: sem fatura em dezembro', fat(pg, '2026-12') == 0)
    t('jan: fatura de 500 (mercado de dez)', fat(pg, '2027-01') == 500, fat(pg, '2027-01'))
    # conferência direta: dez = 1000 − 600 (restaurante débito) = 400; jan = 400 + 1000 − 600 − 500 = 300
    t('conferência: dez 400, jan 300, fev 200', (fim(pg, '2026-12'), fim(pg, '2027-01'), fim(pg, '2027-02')) == (400, 300, 200), (fim(pg, '2026-12'), fim(pg, '2027-01'), fim(pg, '2027-02')))
    # 2) lançar pela tela: supermercado 750 em 09/12 (sugere Mercado)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('Mês mostra o bloco dos cartões', 'Cartões de crédito' in pg.inner_text('#app'))
    lc=pg.locator('.item:has([data-gci])').first
    t('linha paga no cartão aparece com o cartão e a fatura de jan', 'fatura de' in lc.inner_text() and lc.locator('[data-mk]').count()==1)
    pg.evaluate("document.getElementById('cartDet')&&(document.getElementById('cartDet').open=true)"); pg.wait_for_timeout(100)
    pg.click('#gcNovo'); pg.wait_for_timeout(250); pg.fill('#gV', '750'); pg.fill('#gO', 'Supermercado'); pg.wait_for_timeout(150)
    t('sugere a linha Mercado pelo nome', pg.input_value('#gL') == 'merc', pg.input_value('#gL'))
    t('mostra a fatura de 15/01/2027', '15/01/2027' in pg.inner_text('#gI'), pg.inner_text('#gI'))
    pg.click('#gOk'); pg.wait_for_timeout(900)
    S = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    t('gasto guardado', len(S['gastosC']) == 1 and S['gastosC'][0]['item'] == 'merc' and S['gastosC'][0]['valor'] == 750)
    t('jan: fatura vira 750 (gastou mais que os 500 previstos)', fat(pg, '2027-01') == 750, fat(pg, '2027-01'))
    t('dez continua 400 (não conta duas vezes)', fim(pg, '2026-12') == 400)
    t('linha mostra que passou R$ 250', 'passou R$ 250' in pg.inner_text('#app'))
    # 3) restaurante no cartão (linha de débito), compra antes do fechamento e parcelado fora do plano
    muda(pg, "S.gastosC.push({id:'g2',valor:200,data:'2026-12-09',onde:'Restaurante',cid:'c1',parc:1,item:'rest'});S.gastosC.push({id:'g3',valor:100,data:'2026-12-03',onde:'Farmácia',cid:'c1',parc:1,item:null});S.gastosC.push({id:'g4',valor:1400,data:'2026-12-09',onde:'Viagem',cid:'c1',parc:10,item:null})")
    t('dez: restaurante abate 200 (sobra 400 no débito)', abs(pg.evaluate("itensTudo('2026-12').find(i=>i.id==='rest').valor") - 400) < .01)
    t('compra em 03/12 (antes do fechamento dia 05) cai na fatura de dez', fat(pg, '2026-12') == 100, fat(pg, '2026-12'))
    t('jan: fatura 750 + 200 + 140 = 1.090', fat(pg, '2027-01') == 1090, fat(pg, '2027-01'))
    t('fev: mercado de jan previsto 500 + parcela 140', fat(pg, '2027-02') == 640, fat(pg, '2027-02'))
    t('out: última parcela; nov sem parcela', abs(fat(pg, '2027-10') - 640) < .01 and abs(fat(pg, '2027-11') - 500) < .01, (fat(pg, '2027-10'), fat(pg, '2027-11')))
    t('saldo dez: 1.000 − 400 restaurante − 100 fatura = 500', fim(pg, '2026-12') == 500, fim(pg, '2026-12'))
    t('saldo jan: 500 + 1.000 − 600 − 1.090 = −190', fim(pg, '2027-01') == -190, fim(pg, '2027-01'))
    h = pg.evaluate("relatorioAno(2027)")
    t('PDF: página "Para onde vai o gasto dos cartões" com grupos do maior para o menor', 'Para onde vai o gasto dos cartões' in h and h.index('Fora do plano') < h.index('Total dos cartões'))
    t('PDF: total dos cartões = soma das faturas de 2027', 'R$ ' + f"{round(sum(fat(pg, '2027-%02d' % m) for m in range(1,13))):,}".replace(',', '.') in h)
    # 4) pagar a fatura de jan com valor diferente (anuidade 30 não lançada)
    muda(pg, "S.marcas['2027-01']={fat_c1:{valor:1120,data:'2027-01-15',em:1}}")
    t('marcar 1.120 na fatura: o saldo de jan usa o valor pago', fim(pg, '2027-01') == -220, fim(pg, '2027-01'))
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    pg.click('#mN'); pg.wait_for_timeout(300)
    pg.click('[data-op="fat_c1"]'); pg.wait_for_timeout(300)
    t('fatura mostra o que está nela', 'O que está nesta fatura' in pg.inner_text('.sheet') and 'Viagem 1/10' in pg.inner_text('.sheet'), pg.inner_text('.sheet')[:300])
    pg.keyboard.press('Escape'); pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove())")
    # 4b) mercado 2.000 no débito: 1.000 no cartão e 1.000 à vista (linha continua com caixa para marcar o resto)
    muda(pg, BASE + ";S.itens[1].cartao=undefined;S.itens[1].valor=2000;S.gastosC=[{id:'g9',valor:1000,data:'2026-12-09',onde:'Supermercado',cid:'c1',parc:1,item:'merc'}]")
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    t('linha com parte no cartão continua com a caixa de marcar', pg.locator('[data-mk="merc"]').count() == 1)
    t('mostra 1.000 no cartão e falta 1.000 à vista', 'falta R$ 1.000 à vista' in pg.inner_text('#app'))
    t('dez conta só o resto (1.000) e jan tem a fatura de 1.000', abs(pg.evaluate("itensTudo('2026-12').find(i=>i.id==='merc').valor") - 1000) < .01 and fat(pg, '2027-01') == 1000)
    pg.click('[data-mk="merc"]'); pg.wait_for_timeout(900)
    S9 = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    t('marcar o resto grava 1.000', abs(S9['marcas']['2026-12']['merc'].get('valor', 1000) - 1000) < .01, S9['marcas']['2026-12'].get('merc'))
    # 4c) limite de gasto: fechar dezembro com R$ 1.000 do mercado sem gastar -> fica no caixa, não vira pendente
    muda(pg, BASE + ";S.itens[1].cartao=undefined;S.itens[1].valor=2000;S.itens.push({id:'luz',nome:'Luz',tipo:'saida',grupo:'casa',valor:150,dia:'10',inicio:'2026-12'},{id:'laz',nome:'Lazer',tipo:'saida',grupo:'assinaturas',valor:300,dia:'',inicio:'2026-12'});S.gastosC=[{id:'g9',valor:1000,data:'2026-12-09',onde:'Supermercado',cid:'c1',parc:1,item:'merc'}]")
    t('mercado e lazer reconhecidos como limite; luz não', pg.evaluate("[ehLimite(itensTudo('2026-12').find(i=>i.id==='merc')),ehLimite(itensTudo('2026-12').find(i=>i.id==='laz')),ehLimite(itensTudo('2026-12').find(i=>i.id==='luz'))]") == [True, True, False])
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    t('limite mostra "o que sobrar fica no caixa"', 'o que sobrar fica no caixa' in pg.inner_text('#app'))
    pg.click('#bFecha'); pg.wait_for_timeout(300)
    t('fechar pergunta só do limite sem gasto (Lazer), não do Mercado', pg.locator('[data-lmv="laz"]').count() == 1 and pg.locator('[data-lmv="merc"]').count() == 0)
    pg.fill('[data-lmv="laz"]', '120'); pg.click('#fOk'); pg.wait_for_timeout(900)
    P = pg.evaluate("pendentes('2027-01').filter(p=>p.tipo==='saida').map(p=>p.id)")
    t('jan: só a Luz vira pendente (mercado e lazer não)', P == ['luz'], P)
    S8 = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
    t('lazer gasto 120 marcado ao fechar', S8['marcas']['2026-12'].get('laz', {}).get('valor') == 120)
    t('saldo real de dez: 0 + 0 − 120 (salário não marcado) = −120', abs(pg.evaluate("resumo('2026-12').fimReal") + 120) < .01, pg.evaluate("resumo('2026-12').fimReal"))
    # 4d) cartão "mesmo mês" (plano já no mês da fatura) e parcelas antigas com primeira fatura fixa (v0)
    muda(pg, BASE + ";S.cartoes[0].mesmo=true;S.gastosC=[{id:'pg_1',valor:300,data:'2026-12-01',onde:'Parcelas antigas · loja',cid:'c1',parc:3,item:null,v0:'2026-12',gr:'outros'}]")
    t('mesmo mês: mercado de dez vai para a fatura de dez (saldo igual ao de débito)', fat(pg, '2026-12') == 600 and fim(pg, '2026-12') == round(1000 - 600 - 600, 2), (fat(pg, '2026-12'), fim(pg, '2026-12')))
    t('parcelas antigas: 100 por fatura de dez a fev e nada em mar', fat(pg, '2027-02') == 600 and fat(pg, '2027-03') == 500, (fat(pg, '2027-02'), fat(pg, '2027-03')))
    # 5) cartão sem fechamento: vai para o mês seguinte
    muda(pg, BASE + ";S.cartoes[0].fecha=undefined")
    t('sem fechamento: fatura no mês seguinte', fat(pg, '2027-01') == 500)
    # 6) tirar "pago no cartão": volta para o mês
    muda(pg, BASE + ";S.itens[1].cartao=undefined")
    t('mercado no débito: dez = 1.000 − 500 − 600 = −100 e sem fatura', fim(pg, '2026-12') == -100 and fat(pg, '2027-01') == 0, fim(pg, '2026-12'))
    pg.evaluate("localStorage.setItem('essencial2_modo','simples')"); pg.reload(); pg.wait_for_timeout(1000)
    t('modo simples abre o Mês sem erro', pg.locator('#app').count() == 1)
    t('sem erros na página', not errs, errs)
    b.close()
print(f'cartões: {ok} ok, {falhas} falhas')
