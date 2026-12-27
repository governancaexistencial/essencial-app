"""Investimentos na virada do mês (pedido do André em 13/12/2026): o Mês lembra de atualizar os investimentos com o fechamento
do mês que passou; o valor pode ser digitado ou lido do extrato no celular. Dados fictícios. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt, os, tempfile
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
EXT = """Banco Ficticio S.A. - Extrato de investimentos
Posicao em 30/11/2026
CDB Exemplo                      Valor aplicado     10.000,00
Saldo bruto                                          12.345,67
IR estimado                                             120,00
Saldo liquido                                        12.225,67
"""
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:9000,dia:'05',inicio:'2026-11'}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.familia.eu=S.familia.eu||'p1';S.gastosC=[];S.cartoes=[];
S.bens=[{id:'inv1',nome:'Reserva',tipo:'investimento',valor:10000,taxas:[{de:'',am:1}]},{id:'inv2',nome:'Previdência',tipo:'previdencia',valor:5000,taxas:[{de:'',am:0.8}]}];
S.ini={mes:'2026-11',valor:1000};S.exemplo=false"""
d = tempfile.mkdtemp(); f = os.path.join(d, 'extrato.txt'); open(f, 'w').write(EXT)
J = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('essencial2'))")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 5, 9, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('virada do mês: lembra de atualizar os investimentos de novembro', pg.locator('#invChk').count() == 1 and 'novembro' in pg.inner_text('#invChk'))
    r = pg.evaluate("t=>lerExtratoInv(t)", EXT)
    t('extrato: saldo bruto primeiro e data da posição', r['v'][0]['v'] == 12345.67 and r['mes'] == '2026-11', r)
    FG = "EMPREGADOR\nEMPRESA FICTICIA SA\nVALOR PARA FINS RECISORIOS R$ 99.999,99\nDATA LANCAMENTO VALOR TOTAL\nSALDO ANTERIOR 0,00 0,00\n18/11/2026 115-DEPOSITO OUTUBRO 2026 R$ 1.000,00 R$ 10.000,00\n21/11/2026 CREDITO DE JAM 0,004086 R$ 40,86 R$ 10.040,86\n09/11/2026 SAQUE DEP - COD 60 R$ - 100,00 R$ 9.900,00\nHistórico emitido em: 27/12/2026 - 09:03"
    r2 = pg.evaluate("t=>lerExtratoInv(t)", FG)
    t('extrato do FGTS (coluna de saldo): saldo da linha mais recente', r2['v'] and r2['v'][0]['v'] == 10040.86 and r2['mes'] == '2026-11', r2)
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300)
    t('Mais tem o atalho Investimentos e FGTS', pg.locator('.lrow[data-go="inv"]').count() == 1)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    pg.click('#invChk [data-go="inv"]'); pg.wait_for_timeout(400)
    pg.click('[data-inv="inv1"]'); pg.wait_for_timeout(300)
    t('fechamento já vem no mês que passou', pg.locator('#ivM').input_value() == '2026-11')
    with pg.expect_file_chooser() as fc: pg.click('#ivUp')
    fc.value.set_files(f); pg.wait_for_timeout(800)
    t('valor lido do extrato no campo', pg.locator('#ivV').input_value().replace('.', '') in ('12345,67',), pg.locator('#ivV').input_value())
    t('mostra as opções achadas (bruto e líquido)', pg.locator('[data-ivv]').count() >= 2)
    pg.click('#ivOk'); pg.wait_for_timeout(700)
    s = J(pg); bm = [x for x in s['bens'] if x['id'] == 'inv1'][0]
    t('salvo com o mês de fechamento', abs(bm['valor'] - 12345.67) < 0.01 and bm['valorMes'] == '2026-11')
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(400)
    t('lembrete continua com a Previdência', pg.locator('#invChk').count() == 1 and 'Previdência' in pg.inner_text('#invChk') and 'Reserva' not in pg.inner_text('#invChk'))
    pg.click('#invDep'); pg.wait_for_timeout(500)
    t('"Depois" esconde no mês', pg.locator('#invChk').count() == 0 and J(pg)['invOk']['2026-12'])
    t('sem erros na página', not errs, errs)
    b.close()
print(f"investimentos: {ok} ok, {falhas} falhas")
