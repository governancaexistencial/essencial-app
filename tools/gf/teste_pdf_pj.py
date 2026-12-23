"""PDF do ano com empresa (conta PJ): o bloco da empresa vem antes da família e bate com o Mês.
Uso: python3 tools/gf/teste_pdf_pj.py [arquivo_com_o_link_do_plano]
Sem arquivo, monta uma empresa pelas perguntas (dados fictícios). Servidor: node tools/gf/servidor_teste.mjs 8766"""
from playwright.sync_api import sync_playwright
import datetime as dt, re, sys
URL = "http://127.0.0.1:8766/gf/"
ok = falhas = 0
def t(nome, cond, extra=""):
    global ok, falhas
    if cond: ok += 1
    else: falhas += 1; print("FALHOU:", nome, extra)
JS = """(ano)=>{const d=document.createElement('div');d.innerHTML=relatorioAno(ano);
 return [...d.querySelectorAll('table')[0].querySelectorAll('tr')].map(r=>[...r.children].map(c=>c.textContent.trim()))}"""
def num(s):
    s = s.replace('.', '').replace('–', '0')
    return int(s) if re.fullmatch(r'-?\d+', s) else None
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 390, 'height': 844}).new_page()
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.clock.install(time=dt.datetime(2026, 12, 7, 22, 0))
    if len(sys.argv) > 1:
        pg.goto(URL + "#plano=" + open(sys.argv[1]).read().strip()); pg.wait_for_timeout(1500); pg.click('#plOk'); pg.wait_for_timeout(800)
    else:
        pg.goto(URL); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(3000)
        pg.evaluate("localStorage.setItem('essencial2_modo','completo')"); pg.reload(); pg.wait_for_timeout(1000)
        pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(300); (pg.locator('#bEmp').count() or pg.click('[data-go="fam"]')); pg.wait_for_timeout(300); pg.click('#bEmp'); pg.wait_for_timeout(300)
        pg.fill('#eNm', 'Empresa Teste'); pg.fill('#eNv', '20.000'); pg.fill('#eNd', '30'); pg.fill('#eIv', '6'); pg.fill('#eCv', '500'); pg.fill('#eCd', '7'); pg.fill('#ePv', '1.500')
        pg.check('#eFu'); pg.click('#eOk'); pg.wait_for_timeout(500)
    tr = pg.evaluate(JS, 2027)
    nomes = [r[0] for r in tr]
    iE = next(i for i, n in enumerate(nomes) if n.startswith('1 · Empresa'))
    iF = next(i for i, n in enumerate(nomes) if n.startswith('2 · Família'))
    t("empresa vem antes da família", iE < iF)
    meses = ['2026-12'] + ['2027-%02d' % m for m in range(1, 13)]
    q = pg.evaluate("""ks=>ks.map(k=>{const L=itensTudo(k).filter(i=>i.conta==='pj');const s=c=>Math.round(L.filter(i=>catPJ(i)===c).reduce((a,i)=>a+(+i.valor||0),0));return [s('fat'),s('ret'),k]})""", meses)
    fundo = pg.evaluate("""ks=>{let a=0;const o=[];for(let k='2026-12';k<=ks[ks.length-1];k=(m=>{let [y,mm]=m.split('-').map(Number);mm++;if(mm>12){mm=1;y++}return y+'-'+String(mm).padStart(2,'0')})(k)){itensTudo(k).filter(i=>i.conta==='pj').forEach(i=>{const c=catPJ(i);if(c==='apl')a+=+i.valor;if(c==='rsg')a-=+i.valor});if(ks.includes(k)){const nx=k.slice(5)==='12'?(+k.slice(0,4)+1)+'-01':k.slice(0,5)+String(+k.slice(5)+1).padStart(2,'0');const das=itensTudo(nx).filter(i=>i.conta==='pj'&&catPJ(i)==='imp'&&/anterior/i.test(i.nome)).reduce((s,i)=>s+(+i.valor||0),0);o.push(Math.round(resumoPJ(k).fimPrev+a-das))}}return o}""", meses)
    q = [[x[0], x[1], fundo[i]] for i, x in enumerate(q)]
    lin = lambda n: next(r for r in tr if r[0] == n)
    e = [num(x) for x in lin('Notas recebidas')[1:14]]
    s = [num(x) for x in lin('Retiradas (pró-labore e lucro)')[1:14]]
    c = [num(x) for x in lin('Saldo final da empresa')[1:14]]
    t("notas da empresa = contas do Mês", all(abs(a[0] - (b or 0)) <= 1 for a, b in zip(q, e)), f"{q} {e}")
    t("retiradas = contas do Mês", all(abs(a[1] - (b or 0)) <= 1 for a, b in zip(q, s)), f"{s}")
    t("saldo da empresa = Mês menos o imposto da nota a pagar", all(abs(a[2] - (b or 0)) <= 1 for a, b in zip(q, c)), f"{c}")
    ini = [num(x) for x in lin('Saldo inicial da empresa')[1:14]]
    te = [num(x) for x in lin('Total de entradas PJ')[1:14]]
    ts = [num(x) for x in lin('Total de saídas PJ')[1:14]]
    t("empresa fecha: fim = início + entradas − saídas", all(abs(ini[i] + te[i] - ts[i] - c[i]) <= 2 for i in range(13)), f"{ini} {te} {ts} {c}")
    t("empresa: início do mês = fim do mês anterior", all(abs(ini[i] - c[i-1]) <= 1 for i in range(1, 13)), f"{ini} {c}")
    t("família com saldo em conta no próprio bloco", nomes.index('Saldo em conta') > iF)
    if len(sys.argv) > 1: t("saldo da empresa nunca fica negativo", all(x >= 0 for x in c), f"{c}")
    app = pg.evaluate("ks=>ks.map(k=>Math.round(resumo(k).fim))", meses)
    fam = [num(x) for x in lin('Saldo em conta')[1:14]]
    t("saldo da família no PDF = Mês (sem a PJ)", all(abs(a - (b or 0)) <= 1 for a, b in zip(app, fam)), f"{app} {fam}")
    fe = [num(x) for x in lin('Total de entradas')[1:14]]
    fa = pg.evaluate("ks=>ks.map(k=>Math.round(resumo(k).ent))", meses)
    t("entradas da família não incluem a PJ", all(abs(a - (b or 0)) <= 1 for a, b in zip(fa, fe)), f"{fa} {fe}")
print(f"pdf com empresa: {ok} ok, {falhas} falhas")
