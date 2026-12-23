"""Subir a fatura de um cartão que ainda não existe (pedido do André em 13/12/2026): o app lê nome, vencimento, total e parcelas,
acha o cartão cadastrado e só grava depois do antes × depois; desde 18/12 (pedido do André) cartão não reconhecido dá erro e não cria nada. Dados fictícios.
Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt, os, tempfile
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
FAT = """Ola! Esta e a fatura do seu cartao BANCO INTER GOLD
Total a Pagar        Vencimento
R$ 640,00            10/01/2027
Detalhamento da Fatura
Compra Data Descricao      Parcela   R$
  1    02/12 LOJA AZUL       03/10   120,00
       05/12 PADARIA FICTICIA        400,00
  2    20/11 CASA VERDE      02/04   120,00
"""
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:9000,dia:'05',inicio:'2026-12'}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.familia.eu=S.familia.eu||'p1';S.gastosC=[];
S.ini={mes:'2026-12',valor:1000};S.exemplo=false;S.cartoes=[{id:'c1',banco:'Cartão Azul',anuidade:0,fecha:10,venc:21,mesmo:true}]"""
d = tempfile.mkdtemp(); f = os.path.join(d, 'fatura.txt'); open(f, 'w').write(FAT)
def abre(b):
    pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 13, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('button.lrow[data-go="cart"]'); pg.wait_for_timeout(400)
    return pg, errs
def sobe(pg):
    with pg.expect_file_chooser() as fc: pg.click('#cartUp')
    fc.value.set_files(f); pg.wait_for_timeout(800)
J = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('essencial2'))")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg, errs = abre(b)
    t('botão "Subir uma fatura" na tela Cartões', pg.locator('#cartUp').count() == 1)
    r = pg.evaluate("t=>[lerFaturaTexto(t),lerCabFatura(t)]", FAT)
    t('lê total, vencimento e nome', r[0]['total'] == 640 and r[1]['banco'] == 'Inter Gold' and r[1]['venc'] == 10 and r[1]['V'] == '2027-01', r)
    t('lê as 2 parcelas (03/10 e 02/04) e ignora a compra à vista', sorted((x['rest'], x['v']) for x in r[0]['parc']) == [(2, 120), (7, 120)], r[0]['parc'])
    sobe(pg)
    t('cartão que não está no app: dá erro e não cria nada (pedido do André em 18/12)', 'Não consegui ler esta fatura com segurança' in pg.inner_text('.sheet') and 'Nada foi alterado' in pg.inner_text('.sheet') and pg.locator('#caOk').count() == 0)
    pg.click('.sheet [data-x]'); pg.wait_for_timeout(400)
    t('nenhum cartão criado', [c['banco'] for c in J(pg)['cartoes']] == ['Cartão Azul'], [c['banco'] for c in J(pg)['cartoes']])
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));S.cartoes.push({id:'c2',banco:'Inter Gold',anuidade:0,fecha:3,venc:10,mesmo:true});localStorage.setItem('essencial2',JSON.stringify(S))})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('button.lrow[data-go="cart"]'); pg.wait_for_timeout(400); sobe(pg)
    t('cartão cadastrado: reconhece e vai direto para o antes × depois', pg.locator('#saC').count() == 0 and pg.locator('#caOk').count() == 1 and 'Inter Gold' in pg.inner_text('.sheet h2'))
    pg.click('#caOk'); pg.wait_for_timeout(700)
    s = J(pg); cid = 'c2'
    t('fatura de jan/27 fechada em 640', (s.get('fatReal', {}).get('2027-01', {}).get(cid) or {}).get('v') == 640)
    fx = [g for g in s.get('gastosC', []) if g['cid'] == cid]
    t('parcelas que faltam viram as próximas faturas', sorted((g['parc'], g['valor']) for g in fx) == [(2, 240), (7, 840)], fx)
    t('fev/27 = 240 (duas parcelas), mai/27 = 120', round(pg.evaluate(f"gcPar().filter(x=>x.cid==='{cid}'&&x.venc==='2027-02').reduce((a,x)=>a+x.v,0)")) == 240 and round(pg.evaluate(f"gcPar().filter(x=>x.cid==='{cid}'&&x.venc==='2027-05').reduce((a,x)=>a+x.v,0)")) == 120)
    t('vencimento do cartão continua dia 10', [int(c['venc']) for c in s['cartoes'] if c['id'] == cid] == [10])
    r2 = pg.evaluate("t=>lerCabFatura(t).banco", "Fatura do cartao ITAU BLACK\nTotal lancamentos inter. em R$ 10,00\nVencimento 21/01/2027")
    t('"inter." (internacionais) não vira banco Inter', r2.startswith('Itaú'), r2)
    t('sem erros na página', not errs, errs)
    b.close()
print(f"cartão pela fatura: {ok} ok, {falhas} falhas")
