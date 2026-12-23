"""Grátis × Completo do Essencial GF (pessoas fictícias): teste de 30 dias, trava depois, códigos de presente
(AMIGOS, PILOTO27, VIP do mês), volta do Mercado Pago, 'Já comprei' por e-mail, aviso dos últimos dias e o mês sempre grátis.
O Mercado Pago é simulado (checkout e verify respondidos pelo teste). Rodar com: node tools/gf/servidor_teste.mjs 8766."""
import json, datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
U = "http://127.0.0.1:8766/gf/"
def lic_of(e):
    e = e.strip().lower()
    def h(t):
        x = 2166136261
        for ch in t:
            x ^= ord(ch); x = (x * 16777619) & 0xffffffff
        return x
    def b36(n):
        d = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'; r = ''
        while True:
            n, k = divmod(n, 36); r = d[k] + r
            if n == 0: break
        return r.rjust(7, '0')[-4:]
    return b36(h(e + '|ess26')) + '-' + b36(h('ess26|' + e))
def vip(ym): return 'VIP-' + lic_of('vip|' + ym)[:4]
def novo(b, quando, verify=None, chamadas=None):
    c = b.new_context(viewport={'width': 390, 'height': 844}); pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    def rt(r):
        u = r.request.url
        if 'functions/verify' in u or 'functions/checkout' in u:
            if chamadas is not None: chamadas.append(u)
            if 'checkout' in u: return r.fulfill(status=200, content_type='application/json', body=json.dumps({'url': U + '?mp=ok'}))
            return r.fulfill(status=200, content_type='application/json', body=json.dumps(verify or {'ok': False, 'status': 'nao_encontrado'}))
        return r.continue_() if u.startswith('http://127.0.0.1') else r.abort()
    pg.route('**/*', rt); pg.clock.install(time=quando)
    return c, pg, errs
def comecar(pg):
    pg.goto(U); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1200)
    if pg.locator('[data-mo="completo"]').count(): pg.click('[data-mo="completo"]'); pg.wait_for_timeout(300)
def mais(pg):
    pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); return pg.inner_text('.wrap')
def pular(pg, quando):
    pg.clock.set_fixed_time(quando); pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(900)
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1) teste de 30 dias e trava depois
    c, pg, errs = novo(b, dt.datetime(2026, 12, 9, 9, 0))
    comecar(pg)
    m = mais(pg); t('dia 1: Mais mostra o teste grátis com 30 dias', 'Minha assinatura' in m and 'Teste grátis do Completo' in m and 'Faltam 30 dias' in m, m[:200])
    pg.click('.tab[data-t="inicio"]'); pg.wait_for_timeout(300); t('dia 1: faixa no Início com dias e Assinar', pg.locator('.gfav').count() == 1 and '30 dias' in pg.inner_text('.gfav') and 'Assinar ou usar código' in pg.inner_text('.gfav'))
    pg.click('.gfav'); pg.wait_for_timeout(300); t('a faixa abre a oferta com Tenho um código', pg.locator('#gfCod').count() == 1 and pg.locator('#gfPay').count() == 1); pg.click('.sheet [data-x]'); pg.wait_for_timeout(200)
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(400); t('no teste, o Plano abre', 'Faz parte do Completo' not in pg.inner_text('#app'))
    pular(pg, dt.datetime(2027, 1, 4, 9, 0))
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300); t('faltando 4 dias a faixa avisa que acaba', pg.locator('.gfav.fim').count() == 1 and 'acaba em 4 dias' in pg.inner_text('.gfav'))
    pular(pg, dt.datetime(2027, 1, 9, 9, 0))
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(400); t('depois de 30 dias, o Plano fica no Completo', 'Faz parte do Completo' in pg.inner_text('#app'))
    pg.click('.tab[data-t="op"]'); pg.wait_for_timeout(400); t('depois de 30 dias, Propostas fica no Completo', 'Faz parte do Completo' in pg.inner_text('#app'))
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300); txt = pg.inner_text('.wrap')
    t('o mês continua grátis (sem trava)', 'Faz parte do Completo' not in pg.inner_text('#app') and pg.locator('.item .chk').count() > 0)
    antes = pg.locator('.item .chk.on').count()
    pg.locator('.item:not(.lt) .chk:not(.on)').first.click(); pg.wait_for_timeout(300)
    if pg.locator('#pOk').count(): pg.click('#pOk'); pg.wait_for_timeout(300)
    if pg.locator('#gdOk').count(): pg.click('#gdOk'); pg.wait_for_timeout(300)
    t('marcar conta funciona no grátis', pg.locator('.item .chk.on').count() == antes + 1, (antes, pg.locator('.item .chk.on').count()))
    m = mais(pg); t('Mais mostra Grátis', 'Grátis' in m and 'R$ 39,90' in m)
    pg.click('.tab[data-t="inicio"]'); pg.wait_for_timeout(300); t('no grátis, o Início mostra a faixa do Completo', 'Ver o Completo' in pg.inner_text('.gfav'))
    mais(pg)
    pg.click('#bRel'); pg.wait_for_timeout(200); pg.click('.sheet #bAno'); pg.wait_for_timeout(300); t('PDF do ano abre a oferta', 'faz parte do Completo' in pg.inner_text('.sheet') and 'R$ 39,90' in pg.inner_text('.sheet'))
    t('oferta diz que não renova sozinho e tem 7 dias', 'não renova sozinho' in pg.inner_text('.sheet') and '7 dias' in pg.inner_text('.sheet'))
    # código errado e código vencido
    pg.click('#gfCod'); pg.wait_for_timeout(200); pg.fill('#gfC', 'XYZ'); pg.click('#gfCok'); pg.wait_for_timeout(200)
    t('código errado não libera', 'não encontrado' in pg.inner_text('body') and not pg.evaluate("localStorage.getItem('essencial2_lic')"))
    pg.fill('#gfC', 'AMIGOS'); pg.click('#gfCok'); pg.wait_for_timeout(200)
    t('AMIGOS em janeiro/2027 já venceu (valia até dez/2026)', 'valia até' in pg.inner_text('body'))
    pg.fill('#gfC', 'piloto27 '); pg.click('#gfCok'); pg.wait_for_timeout(400)
    L = json.loads(pg.evaluate("localStorage.getItem('essencial2_lic')") or 'null')
    t('PILOTO27 em janeiro libera 1 ano (até 09/01/2028)', L and L['ate'] == '2028-01-09' and L['tipo'] == 'convite', L)
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(400); t('com código, o Plano volta', 'Faz parte do Completo' not in pg.inner_text('#app'))
    m = mais(pg); t('Mais mostra Completo até 09/01/2028', 'Completo até 09/01/2028' in m, m[:200])
    pg.evaluate("localStorage.setItem('essencial2_lic',JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('essencial2_lic')),{ate:'2030-01-01'})))"); pg.reload(); pg.wait_for_timeout(800)
    pg.click('.tab[data-t="plano"]'); pg.wait_for_timeout(300); t('licença mexida à mão não vale', 'Faz parte do Completo' in pg.inner_text('#app'))
    t('sem erros na página (1)', not errs, errs); c.close()
    # 2) VIP do mês
    c, pg, errs = novo(b, dt.datetime(2027, 3, 15, 9, 0)); comecar(pg)
    cod_vip = vip('2027-03'); vip_ant = vip('2027-02')
    pg.evaluate("localStorage.setItem('essencial2_d1','2026-12-01')"); pg.reload(); pg.wait_for_timeout(800)
    mais(pg); pg.click('#gfCod2'); pg.wait_for_timeout(200); pg.fill('#gfC', vip_ant); pg.click('#gfCok'); pg.wait_for_timeout(200)
    t('VIP do mês passado não vale', 'valia até' in pg.inner_text('body'))
    pg.fill('#gfC', cod_vip); pg.click('#gfCok'); pg.wait_for_timeout(400)
    L = json.loads(pg.evaluate("localStorage.getItem('essencial2_lic')") or 'null'); t('VIP do mês libera 1 ano', L and L['ate'] == '2028-03-14', L)
    t('sem erros na página (2)', not errs, errs); c.close()
    # 3) volta do Mercado Pago aprovada
    ch = []
    c, pg, errs = novo(b, dt.datetime(2027, 2, 1, 9, 0), verify={'ok': True, 'pid': 123, 'email': 'cliente@exemplo.com', 'ate': '2028-02-01'}, chamadas=ch); comecar(pg)
    pg.evaluate("localStorage.setItem('essencial2_d1','2026-12-01')")
    pg.goto(U + '?mp=ok&payment_id=123&collection_id=123'); pg.wait_for_timeout(2000)
    L = json.loads(pg.evaluate("localStorage.getItem('essencial2_lic')") or 'null')
    t('volta do pagamento aprovado libera até a data do Mercado Pago', L and L['ate'] == '2028-02-01' and L['tipo'] == 'compra', L)
    t('o endereço fica limpo (sem payment_id)', 'payment_id' not in pg.url, pg.url)
    t('conferiu o pagamento no servidor', any('verify?payment_id=123' in u for u in ch), ch)
    t('sem erros na página (3)', not errs, errs); c.close()
    # 4) assinar chama o checkout do app novo; "Já comprei" por e-mail
    ch = []
    c, pg, errs = novo(b, dt.datetime(2027, 2, 1, 9, 0), verify={'ok': True, 'pid': 77, 'ate': '2027-11-30'}, chamadas=ch); comecar(pg)
    pg.evaluate("localStorage.setItem('essencial2_d1','2026-12-01')"); pg.reload(); pg.wait_for_timeout(800)
    mais(pg); pg.click('#gfVer'); pg.wait_for_timeout(200); pg.click('#gfPay'); pg.wait_for_timeout(1200)
    t('assinar chama o checkout com p=gf', any('checkout?p=gf' in u for u in ch), ch)
    pg.goto(U); pg.wait_for_timeout(800); mais(pg); pg.click('#gfVer'); pg.wait_for_timeout(200); pg.click('#gfRec'); pg.wait_for_timeout(200)
    pg.fill('#gfE', 'Cliente@Exemplo.com'); pg.click('#gfEok'); pg.wait_for_timeout(800)
    L = json.loads(pg.evaluate("localStorage.getItem('essencial2_lic')") or 'null')
    t('Já comprei por e-mail libera', L and L['ate'] == '2027-11-30', L)
    t('e-mail vai em minúsculas para conferir', any('email=cliente%40exemplo.com' in u for u in ch), ch)
    t('sem erros na página (4)', not errs, errs); c.close()
    b.close()
print(f'planos: {ok} ok, {falhas} falhas')
