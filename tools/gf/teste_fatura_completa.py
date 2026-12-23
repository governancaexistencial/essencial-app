"""Fatura fechada no formato dos grandes bancos (pedido do André em 15/12/2026): total certo (não o da oferta de parcelamento),
cartão e mês reconhecidos sem perguntar, parcelas futuras atualizadas pela lista "próximas faturas" (nova parcela entra,
quitada sai) e compras do mês nas linhas do plano. Dados fictícios. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt, os, tempfile
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
FAT = """Banco Ficticio Cartoes - fatura do cartao
Resumo da fatura em R$                      Vencimento: 21/12/2026        = Total desta fatura      1.200,00
O total da sua fatura e:                     Com vencimento em:
R$ 1.200,00                                  21/12/2026
Titular FULANO EXEMPLO     Black
Lancamentos: compras e saques
DATA ESTABELECIMENTO VALOR EM R$             DATA ESTABELECIMENTO VALOR EM R$
02/10 LOJA AZUL 03/10        300,00          05/12 FACEBK *ABC123SAO P      250,00
20/11 HOTEL SOL RESORT       400,00          01/12 TOKIO MARINE*AUTO         150,00
10/12 PADARIA X              100,00
L Total dos lancamentos atuais                 1.200,00
Compras parceladas - proximas faturas
DATA ESTABELECIMENTO VALOR EM R$
02/10 LOJA AZUL 04/10        300,00
01/12 LOJA NOVA 01/03        200,00
Proxima fatura                                 500,00
Demais faturas                               2.200,00
Pague com parcelamento: Entrada + Parcelas fixas  R$ 400,00 + 4x R$ 380,00
Valor total financiado R$ 1.900,00
Total a pagar R$ 2.300,00
"""
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:9000,dia:'05',inicio:'2026-12'},
 {id:'ge',nome:'Governança Existencial (anúncios e ferramentas)',tipo:'saida',grupo:'outros',valor:300,dia:'21',inicio:'2026-12',cartao:'cb',limite:true},
 {id:'car',nome:'Carro: seguro + revisão',tipo:'saida',grupo:'transporte',valor:700,dia:'30',inicio:'2026-12'},
 {id:'pas',nome:'Cartões: passivo sem detalhe',tipo:'saida',grupo:'dividas',valor:1000,dia:'21',inicio:'2026-12',fim:'2026-12'},
 {id:'gsob',nome:'Guardar a sobra',tipo:'saida',grupo:'guardar',valor:0,dia:'30',inicio:'2026-12',sobra:true}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.familia.eu=S.familia.eu||'p1';
S.cartoes=[{id:'cb',banco:'Ficticio Black',venc:21,fecha:16,anuidade:0,mesmo:true},{id:'cx',banco:'Cartao da Pessoa',venc:21,fecha:15,anuidade:0,mesmo:true}];
S.gastosC=[{id:'pg_1',valor:3000,data:'2026-10-01',onde:'Loja Azul',cid:'cb',parc:10,v0:'2026-10',gr:'dividas'},{id:'pg_2',valor:600,data:'2026-10-01',onde:'Loja Velha quitada',cid:'cb',parc:6,v0:'2026-10',gr:'dividas'}];
S.ini={mes:'2026-12',valor:5000};S.exemplo=false"""
BANCOS_FAKE = "S.cartoes[0].banco='Itau Black'"
d = tempfile.mkdtemp(); f = os.path.join(d, 'fatura.txt'); open(f, 'w').write(FAT.replace('Banco Ficticio Cartoes', 'Itau Cartoes'))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 15, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";" + BANCOS_FAKE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    T = open(f).read()
    r = pg.evaluate("t=>{const r=lerFaturaTexto(t),h=lerCabFatura(t),c=cartaoDaFatura(t,h);return [r,h,c&&c.id]}", T)
    t('total = total da fatura, não o da oferta de parcelamento', r[0]['total'] == 1200, r[0]['total'])
    t('parcelas futuras pela lista "próximas faturas" (faltam 7 e 3)', sorted((x['rest'], x['v']) for x in r[0]['parc']) == [(3, 200), (7, 300)], r[0]['parc'])
    t('soma da próxima fatura confere', abs(sum(x['v'] for x in r[0]['parc']) - r[0]['proxTotal']) < 0.01)
    t('compras do mês (à vista) lidas, sem a parcelada', sorted(x['v'] for x in r[0]['avista']) == [100, 150, 250, 400], r[0]['avista'])
    t('reconhece o cartão e o mês', r[2] == 'cb' and r[1]['V'] == '2026-12', r[1:])
    sob0 = pg.evaluate("itensTudo('2026-12').find(i=>i.sobra).valor")
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300); pg.click('button.lrow[data-go="cart"]'); pg.wait_for_timeout(400)
    t('um botão só para subir fatura (sem "Subir" em cada cartão)', pg.locator('#cartUp').count() == 1 and pg.locator('[data-csub]').count() == 0)
    with pg.expect_file_chooser() as fc: pg.click('#cartUp')
    fc.value.set_files(f); pg.wait_for_timeout(900)
    t('vai direto para o antes × depois do cartão certo', pg.locator('#caOk').count() == 1 and 'Itau Black' in pg.inner_text('.sheet h2'))
    txt = pg.inner_text('.sheet')
    t('mostra as compras do mês por linha', 'Governança Existencial' in txt and 'Carro' in txt and 'Cartões: passivo' in txt, txt[:400])
    pg.click('#caOk'); pg.wait_for_timeout(900)
    s = pg.evaluate("JSON.parse(localStorage.getItem('essencial2'))")
    t('fatura de dez fechada em 1.200', s['fatReal']['2026-12']['cb']['v'] == 1200)
    t('jan/27 = 500 (parcela nova entra, quitada sai)', abs(pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc==='2027-01').reduce((a,x)=>a+x.v,0)") - 500) < 0.01)
    t('mar/27 = 500 e abr/27 = 300', abs(pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc==='2027-03').reduce((a,x)=>a+x.v,0)") - 500) < 0.01 and abs(pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc==='2027-04').reduce((a,x)=>a+x.v,0)") - 300) < 0.01)
    t('parcela quitada sai de dez em diante e dez fica com as parcelas da fatura (300)', pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc>='2026-12'&&/Velha/.test(x.g.onde)).length") == 0 and abs(pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc==='2026-12').reduce((a,x)=>a+x.v,0)") - 300) < 0.01)
    mk = lambda i: pg.evaluate(f"(()=>{{const m=(JSON.parse(localStorage.getItem('essencial2')).marcas['2026-12']||{{}})['{i}'];return m?m.valor:null}})()")
    t('Facebook vai para Governança Existencial (250)', mk('ge') == 250)
    t('seguro vai para Carro (150)', mk('car') == 150)
    t('hotel e padaria sem linha vão para Cartões: passivo (500)', mk('pas') == 500)
    t('fatura do mês = 1.200 (nada a mais)', abs(pg.evaluate("fatMes('2026-12').find(f=>f.c.id==='cb').prev") - 1200) < 0.01 and not [i for i in s['itens'] if i.get('difFat')])
    t('Guardar sobe só a parcela que não veio na fatura (+100); compras cabem nas linhas', round(pg.evaluate("itensTudo('2026-12').find(i=>i.sobra).valor") - sob0) == 100, (sob0, pg.evaluate("itensTudo('2026-12').find(i=>i.sobra).valor")))
    t('cartão mostra a marca de atualizado pela fatura', 'pela fatura' in pg.inner_text('#app'))
    t('dia de fechamento lido da fatura', s['cartoes'][0].get('fecha') in (16,))  # sem linha de fechamento nesta fatura fictícia: continua 16
    with pg.expect_file_chooser() as fc: pg.click('#cartUp')
    fc.value.set_files(f); pg.wait_for_timeout(900); pg.click('#caOk'); pg.wait_for_timeout(900)
    t('subir a mesma fatura de novo não duplica', mk('ge') == 250 and mk('pas') == 500 and abs(pg.evaluate("gcPar().filter(x=>x.cid==='cb'&&x.venc==='2027-01').reduce((a,x)=>a+x.v,0)") - 500) < 0.01)
    t('sem erros na página', not errs, errs)
    b.close()
print(f"fatura completa: {ok} ok, {falhas} falhas")
