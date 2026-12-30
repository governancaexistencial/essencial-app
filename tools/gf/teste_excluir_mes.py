"""Excluir conta (pedido do André em 30/12/2026): conta que existe num mês só mostra um botão só ("Excluir de <mês>");
conta de vários meses continua com "Daqui para frente" e "De todos os meses". Família fictícia. Rodar com: node tools/gf/servidor_teste.mjs 8766"""
import datetime as dt, sys
from playwright.sync_api import sync_playwright
ok = falhas = 0
def t(n, c, x=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, x)
BASE = """S.itens=[{id:'sal',nome:'Salário',tipo:'entrada',grupo:'entradas',valor:3000,dia:'05',inicio:'2026-12'},
{id:'um',nome:'Curso de dezembro',tipo:'saida',grupo:'filhos',valor:400,dia:'30',inicio:'2026-12',fim:'2026-12'},
{id:'alu',nome:'Aluguel',tipo:'saida',grupo:'casa',valor:2000,dia:'10',inicio:'2026-12'}];
S.assinaturas=[];S.dividas=[];S.marcas={};S.fechados={};S.gastosC=[];S.cartoes=[];S.eventos=[];S.familia.eu=S.familia.eu||'p1';
S.bens=[];S.ini={mes:'2026-12',valor:0};S.exemplo=false"""
W = int(sys.argv[1]) if len(sys.argv) > 1 else 360
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': W, 'height': 800}, device_scale_factor=3); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1') else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 30, 12, 0))
    pg.goto('http://127.0.0.1:8766/gf/'); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{const S=JSON.parse(localStorage.getItem('essencial2'));" + BASE + ";localStorage.setItem('essencial2',JSON.stringify(S));localStorage.setItem('essencial2_modo','completo')})()")
    pg.evaluate("sessionStorage.clear()"); pg.reload(); pg.wait_for_timeout(1000)
    def abrir(nome):
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        pg.locator(f'text={nome}').first.scroll_into_view_if_needed(); pg.locator(f'text={nome}').first.click(); pg.wait_for_timeout(400)
        if not pg.locator('#cDel').count():
            pg.get_by_role('button', name='Alterar ou excluir').first.click(); pg.wait_for_timeout(300)
        pg.click('#cDel'); pg.wait_for_timeout(300)
    abrir('Curso de dezembro')
    sh = pg.locator('.sheet').last; tx = sh.inner_text()
    t('conta de 1 mês: um botão só', pg.locator('#eA').count() == 0 and 'Excluir de dez/26' in tx, tx)
    t('conta de 1 mês: diz que existe só em dez/26', 'existe só em dez/26' in tx, tx)
    pg.screenshot(path=f'/home/claude/previa-plano/excluir_1mes_{W}.png')
    pg.click('#eT'); pg.wait_for_timeout(1200)
    st = pg.evaluate("JSON.parse(localStorage.getItem('essencial2'))")
    t('saiu da lista', not any(i['id'] == 'um' for i in st['itens']))
    t('foi para a lixeira', any((x.get('obj') or x.get('it') or x.get('dados') or {}).get('id') == 'um' or 'Curso de dezembro' in str(x) for x in (st.get('lixeira') or [])), st.get('lixeira'))
    t('as outras contas continuam', {i['id'] for i in st['itens']} >= {'sal', 'alu'})
    pg.wait_for_timeout(3500); abrir('Aluguel')
    tx = pg.locator('.sheet').last.inner_text()
    t('conta de vários meses: dois botões', pg.locator('#eA').count() == 1 and 'De todos os meses' in tx and 'De dez/26 em diante' in tx, tx)
    pg.screenshot(path=f'/home/claude/previa-plano/excluir_varios_{W}.png')
    t('sem erros na página', not errs, errs)
    b.close()
print(f"excluir conta: {ok} ok, {falhas} falhas")
