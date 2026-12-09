# Contas extras com família fictícia: meses escolhidos (conta anual), parcela de dívida com divV (só a parcela abate),
# desmarcar devolve o saldo da dívida, virada de ano (saldo de dez vira o início de jan), empresa: nota, DAS do mês
# seguinte e retirada ligada à família, e "Por grupo" igual ao topo.
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_contas_extra.py
import json, re, datetime as dt
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:300])
num = lambda s: int(re.sub(r"\D", "", s))
S = {"v": 2, "criado": 0, "perfil": {"nome": "Teste", "casa": "", "modo": "eu", "renda": 8000, "diaRenda": "05", "empresa": "Empresa Teste"},
     "familia": {"pessoas": [{"id": "p1", "nome": "Teste"}], "eu": "p1"}, "ini": {"valor": 2000, "mes": "2026-12", "por": "p1", "em": 0},
     "pjIni": {"mes": "2026-12", "valor": 1000, "manual": True},
     "itens": [
        {"id": "sal", "nome": "Salário", "tipo": "entrada", "grupo": "entradas", "valor": 8000, "dia": "5", "inicio": "2026-12", "fim": None},
        {"id": "alu", "nome": "Aluguel", "tipo": "saida", "grupo": "casa", "valor": 2500, "dia": "5", "inicio": "2026-12", "fim": None},
        {"id": "seg", "nome": "Seguro anual", "tipo": "saida", "grupo": "transporte", "valor": 1200, "dia": "10", "inicio": "2026-12", "fim": None, "meses": [3]},
        {"id": "car", "nome": "Carro (parcela + IPVA)", "tipo": "saida", "grupo": "dividas", "valor": 1100, "dia": "15", "inicio": "2026-12", "fim": None, "div": "d1", "divV": 1000},
        {"id": "pas", "nome": "Cartões: passivo antigo", "tipo": "saida", "grupo": "dividas", "valor": 700, "dia": "21", "inicio": "2026-12", "fim": "2027-02"},
        {"id": "nf", "nome": "Nota do cliente", "tipo": "entrada", "grupo": "pj", "conta": "pj", "valor": 10000, "dia": "30", "inicio": "2026-12", "fim": None},
        {"id": "das", "nome": "DAS da nota do mês anterior", "tipo": "saida", "grupo": "pj", "conta": "pj", "valor": 600, "dia": "20", "inicio": "2027-01", "fim": None},
        {"id": "ret", "nome": "Lucro para Teste", "tipo": "saida", "grupo": "pj", "conta": "pj", "valor": 9000, "dia": "30", "inicio": "2027-01", "fim": None, "liga": "lt"},
        {"id": "luc", "nome": "Teste · lucro", "tipo": "entrada", "grupo": "entradas", "valor": 9000, "dia": "30", "inicio": "2027-01", "fim": None, "chave": "lt"}],
     "marcas": {}, "dividas": [{"id": "d1", "nome": "Financiamento do carro", "saldo": 20000, "juros": 0, "parcela": 1000}],
     "assinaturas": [], "cartoes": [], "bancos": [], "bens": [], "fechados": {}, "ops": {"feitas": {}, "nao": {}, "taxa": {}},
     "pin": None, "rend": 0, "rendBase": None, "livres": {}}
def st(pg): return json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
def topo(pg): return " ".join(pg.inner_text(".top").split())
def vai(pg, n):
    for _ in range(n): pg.locator(".top").get_by_text("›").click(); pg.wait_for_timeout(150)
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    pg = b.new_context(viewport={"width": 390, "height": 800}).new_page()
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.on("pageerror", lambda e: erros.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.clock.install(time=dt.datetime(2026, 12, 3, 10, 0))
    pg.goto(URL); pg.evaluate("s=>{localStorage.setItem('essencial2',JSON.stringify(s));localStorage.setItem('essencial2_modo','completo')}", S); pg.reload(); pg.wait_for_timeout(800)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    tp = topo(pg)
    # dez: saídas = aluguel 2500 + carro 1100 + passivo 700 = 4300 (seguro só em março)
    t("dez: saídas sem o seguro anual", "R$ 4.300" in tp, tp)
    # marcar a parcela do carro: dívida cai só 1000 (divV), não 1100
    pg.click('.chk[data-mk="car"]'); pg.wait_for_timeout(300)
    if pg.query_selector("#cOk"): pg.click("#cOk")
    pg.wait_for_timeout(1500)
    d = st(pg)["dividas"][0]["saldo"]
    t("divV: dívida cai só a parcela", abs(d - 19000) < 0.5, d)
    pg.click('.chk[data-mk="car"]'); pg.wait_for_timeout(300)
    if pg.query_selector("#cOk"): pg.click("#cOk")
    pg.wait_for_timeout(1500)
    d = st(pg)["dividas"][0]["saldo"]
    t("desmarcar devolve a dívida", abs(d - 20000) < 0.5, d)
    # Por grupo = topo (gasto + passivo antigo)
    tx = pg.eval_on_selector(".gdet", "e=>e.textContent") if pg.query_selector(".gdet") else ""
    g = re.search(r"Gasto do mês: (R\$ [\d.]+)", tx); s = re.search(r"Sai no mês \(igual ao topo\)\s*(R\$ [\d.]+)", tx)
    t("Por grupo: gasto sem o passivo", g and num(g.group(1)) == 3600, tx[:200])
    t("Por grupo: gasto + passivo = topo", s and num(s.group(1)) == 4300, tx[-200:])
    # março: seguro anual aparece
    vai(pg, 3); tp = topo(pg)
    t("mar: seguro anual entra (aluguel+carro+seguro)", "R$ 4.800" in tp and "mar/27" in tp, tp)
    # virada de ano: previsto de dez vira o início de jan
    pg.evaluate("sessionStorage.clear()"); pg.goto(URL); pg.wait_for_timeout(500); pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
    txd = pg.inner_text("#app"); m = re.search(r"Saldo previsto em 31/12/2026[^R]*(R\$ [\d.]+)", txd)
    vai(pg, 1); txj = pg.inner_text("#app"); m2 = re.search(r"Saldo em 01/01/2027[^\n]*\n?[^R]*(R\$ [\d.]+)", txj)
    t("virada: fim de dez = início de jan", m and m2 and num(m.group(1)) == num(m2.group(1)), (m and m.group(1), m2 and m2.group(1)))
    t("dez: previsto = 2000 + 8000 − 4300", m and num(m.group(1)) == 5700, m and m.group(1))
    # empresa em jan: início = 1000 + nota de dez 10000; fim = + nota 10000 − DAS 600 − retirada 9000
    pg.click('[data-vpj="1"]'); pg.wait_for_timeout(300); tp = topo(pg)
    t("PJ jan: saldo previsto 11.400", "R$ 11.400" in tp and "R$ 11.000" in tp, tp)
    # marcar a retirada na PJ marca o lucro na família
    pg.click('.chk[data-mk="ret"]'); pg.wait_for_timeout(300)
    if pg.query_selector("#cOk"): pg.click("#cOk")
    pg.wait_for_timeout(1500)
    mc = st(pg)["marcas"].get("2027-01", {})
    t("retirada marcada liga o lucro da família", "ret" in mc and "luc" in mc, list(mc))
    t("sem erros na tela", not erros, erros)
    b.close()
print(f"contas extras: {ok} ok, {len(fal)} falhas")
