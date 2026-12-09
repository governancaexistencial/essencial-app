"""Toca em todos os botões de cada tela (família de exemplo, fictícia) nos estados teste e grátis, modos completo e simples.
Falha se aparecer erro na página ou se um botão não fizer nada (nem tela nova, nem janela, nem aviso, nem mudança).
Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
SNAP = "(()=>document.querySelector('#app').innerHTML.length+'|'+document.querySelectorAll('.sheet,.ov,.toast,.errbar').length+'|'+location.hash+'|'+(document.querySelector('.tab.on')||{}).textContent+'|'+(()=>{let h=0;const x=document.querySelector('#app').innerHTML;for(let i=0;i<x.length;i++)h=(h*31+x.charCodeAt(i))|0;return h})())()"
IGNORA = ('bHome',)  # vai para o Início (já está nele em algumas telas)
with sync_playwright() as p:
    b = p.chromium.launch()
    for estado in ('teste', 'gratis'):
        for modo in ('completo', 'simples'):
            pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); dlg=[0]
            def _dl(d):
                dlg[0]+=1; d.dismiss()
            pg.on('dialog', _dl)
            pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
            pg.clock.install(time=dt.datetime(2026, 12, 9, 9, 0))
            pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1200)
            d1 = '2026-12-09' if estado == 'teste' else '2026-10-01'
            pg.evaluate(f"localStorage.setItem('essencial2_d1','{d1}');localStorage.setItem('essencial2_modo','{modo}');sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
            selo = pg.locator('.selo').first.inner_text() if pg.locator('.selo').count() else ''
            t(f'{estado}/{modo}: selo do plano no topo', ('Teste' in selo) if estado == 'teste' else (selo == 'Grátis'), selo)
            tabs = [x.get_attribute('data-t') for x in pg.locator('.tab[data-t]').all()]
            mortos = []
            for tb in tabs:
                pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove())"); pg.evaluate(f"document.querySelector('.tab[data-t=\"{tb}\"]').click()"); pg.wait_for_timeout(300)
                t(f'{estado}/{modo}/{tb}: versão e "Enviar erro ou sugestão" na tela', 'Versão de' in pg.inner_text('#app'))
                n = pg.locator('#app .wrap button:visible').count()
                for j in range(min(n, 40)):
                    pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove())")
                    if not pg.locator(f'.tab[data-t="{tb}"].on').count(): pg.evaluate(f"document.querySelector('.tab[data-t=\"{tb}\"]').click()"); pg.wait_for_timeout(250)
                    bs = pg.locator('#app .wrap button:visible')
                    if j >= bs.count(): break
                    bt = bs.nth(j); nome = (bt.inner_text() or bt.get_attribute('aria-label') or bt.get_attribute('id') or '?').strip().split('\n')[0][:40]
                    if (bt.get_attribute('id') or '') in IGNORA: continue
                    antes = pg.evaluate(SNAP); e0 = len(errs); d0 = dlg[0]
                    if 'on' in (bt.get_attribute('class') or '').split(): continue
                    try: bt.click(timeout=2000)
                    except Exception as ex: mortos.append(f'{tb}: {nome} (não clicável)'); continue
                    pg.wait_for_timeout(250)
                    depois = pg.evaluate(SNAP)
                    if len(errs) > e0: t(f'{estado}/{modo}/{tb}: "{nome}" sem erro', False, errs[e0:])
                    if antes == depois and dlg[0] == d0 and not pg.locator('details[open]').count():
                        pg.wait_for_timeout(400); antes = pg.evaluate(SNAP)
                        try: pg.locator('#app .wrap button:visible', has_text=nome[:20]).first.click(timeout=2000)
                        except Exception: pass
                        pg.wait_for_timeout(400)
                        if pg.evaluate(SNAP) == antes and dlg[0] == d0: mortos.append(f'{tb}: {nome}')
                    pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove())")
            t(f'{estado}/{modo}: nenhum botão sem efeito', not mortos, mortos)
            # botões bloqueados no grátis levam para a oferta (não ficam mortos)
            if estado == 'gratis' and modo == 'completo':
                pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove());document.querySelector('.tab[data-t=\"plano\"]').click()"); pg.wait_for_timeout(300)
                t('grátis: aba Plano mostra como liberar (assinar ou código)', 'Assinar' in pg.inner_text('#app') or 'código' in pg.inner_text('#app'))
            # enviar erro ou sugestão abre e valida
            pg.evaluate("document.querySelectorAll('.sheet,.ov').forEach(x=>x.remove());document.querySelector('.tab[data-t=\"mes\"]').click()"); pg.wait_for_timeout(300); pg.evaluate("document.querySelector('[data-fb]').click()"); pg.wait_for_timeout(300)
            t(f'{estado}/{modo}: janela de erro/sugestão abre', pg.locator('#fbX').count() == 1)
            pg.click('#fbOk'); pg.wait_for_timeout(200)
            t(f'{estado}/{modo}: pede o texto antes de enviar', pg.locator('#fbErr:visible').count() == 1)
            t(f'{estado}/{modo}: sem erros na página', not errs, errs)
            pg.close()
    b.close()
print(f'botões: {ok} ok, {falhas} falhas')
