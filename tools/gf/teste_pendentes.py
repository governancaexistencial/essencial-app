# Contas não pagas viram pendentes do mês seguinte; saldo conta só o que foi pago; marcar depois ajusta tudo.
# Simula dezembro → janeiro → fevereiro mudando o relógio do navegador.
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_pendentes.py
import json, datetime as dt
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:300])

S = {"v": 2, "criado": 0, "perfil": {"nome": "Teste", "casa": "", "modo": "eu", "renda": 6000, "diaRenda": "05"},
     "familia": {"pessoas": [{"id": "p1", "nome": "Teste"}], "eu": "p1"}, "ini": {"valor": 5000, "mes": "2026-12", "por": "p1", "em": 0},
     "itens": [
        {"id": "sal", "nome": "Salário", "tipo": "entrada", "grupo": "entradas", "valor": 6000, "dia": "5", "inicio": "2026-12", "fim": None, "auto": False},
        {"id": "alu", "nome": "Aluguel", "tipo": "saida", "grupo": "casa", "valor": 2000, "dia": "5", "inicio": "2026-12", "fim": None, "auto": False},
        {"id": "luz", "nome": "Luz", "tipo": "saida", "grupo": "casa", "valor": 300, "dia": "15", "inicio": "2026-12", "fim": None},
        {"id": "esc", "nome": "Escola", "tipo": "saida", "grupo": "filhos", "valor": 1000, "dia": "20", "inicio": "2026-12", "fim": None},
        {"id": "net", "nome": "Internet", "tipo": "saida", "grupo": "casa", "valor": 150, "dia": "10", "inicio": "2026-12", "fim": None},
        {"id": "pcar", "nome": "Parcela do carro", "tipo": "saida", "grupo": "dividas", "valor": 1000, "dia": "12", "inicio": "2026-12", "fim": None, "div": "car"}],
     "marcas": {}, "dividas": [{"id": "emp", "nome": "Empréstimo", "saldo": 1000, "parcela": 500, "juros": 0, "dia": "8"},
                                {"id": "car", "nome": "Carro", "saldo": 3000, "parcela": 1000, "juros": 0, "dia": "12"}],
     "assinaturas": [], "cartoes": [], "bancos": [], "bens": [], "fechados": {}, "ops": {"feitas": {}, "nao": {}, "taxa": {}}, "pin": None, "rend": 0, "rendBase": None, "livres": {}}

def ls(pg): return json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
def body(pg): return pg.inner_text("body")
def ir(pg, quando):
    pg.clock.set_fixed_time(quando); pg.reload(); pg.wait_for_timeout(700)
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    for w in (360, 390):
        ctx = b.new_context(viewport={"width": w, "height": 800}); pg = ctx.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.on("pageerror", lambda e: erros.append(f"{w}: {e}"))
        pg.clock.install(time=dt.datetime(2026, 12, 10, 10, 0))
        pg.goto(URL); pg.evaluate("s=>localStorage.setItem('essencial2',JSON.stringify(s))", S)
        ir(pg, dt.datetime(2026, 12, 10, 10, 0))
        ids = pg.eval_on_selector_all("[data-mk]", "e=>e.map(x=>x.dataset.mk)")
        t(f"{w} dívida ligada a uma conta não aparece duas vezes", "pcar" in ids and "dv_car" not in ids, ids)
        for i in ("sal", "alu", "net"):
            pg.click(f'[data-mk="{i}"]'); pg.wait_for_timeout(150)
        pg.wait_for_timeout(700)
        pg.click("#bFecha"); pg.wait_for_timeout(300)
        sh = pg.inner_text(".sheet")
        t(f"{w} fechar avisa que vão como pendentes", "4 contas sem marcar" in sh and "pendentes" in sh and "R$ 8.850" in sh, sh)
        pg.click("#fOk"); pg.wait_for_timeout(700)
        s = ls(pg)
        t(f"{w} saldo final de dez só com o que foi pago", s["fechados"]["2026-12"]["saldoFinal"] == 8850, s["fechados"])

        # ---- janeiro ----
        ir(pg, dt.datetime(2027, 1, 6, 10, 0))
        tx = body(pg)
        t(f"{w} jan começa com o saldo real de dez", "R$ 8.850" in tx)
        pend = pg.eval_on_selector_all(".chk[data-pk]", "e=>e.map(x=>x.dataset.pk)")
        t(f"{w} 4 pendentes de dez no topo de jan", sorted(pend) == sorted(["2026-12|luz", "2026-12|esc", "2026-12|pcar", "2026-12|dv_emp"]), pend)
        t(f"{w} pendente mostra quando venceu", "era de dez/26" in tx and "A pagar de meses anteriores" in tx)
        pg.screenshot(path=f"/tmp/claude-0/-home-claude-essencial-app/58dae277-6e5a-510d-954e-8414765e18c5/scratchpad/pend_jan{w}.png", full_page=True)
        # paga a luz em janeiro com juros
        pg.click('.chk[data-pk="2026-12|luz"]'); pg.wait_for_selector("#pkV")
        t(f"{w} pergunta juros ou multa", "juros ou multa" in pg.inner_text(".sheet"))
        pg.fill("#pkV", "320"); pg.click("#pkA"); pg.wait_for_timeout(700)
        s = ls(pg); m = s["marcas"]["2026-12"]["luz"]
        t(f"{w} luz paga em jan com juros", m["pagoEm"] == "2027-01" and m["valor"] == 320, m)
        t(f"{w} saldo de jan desconta os 320", "Saldo real até agora\nR$ 8.530" in body(pg), body(pg)[-500:])
        t(f"{w} pendente paga aparece marcada em jan", pg.is_visible('.chk.on[data-pk="2026-12|luz"]'))
        # escola: já tinha pago em dezembro
        pg.click('.chk[data-pk="2026-12|esc"]'); pg.wait_for_selector("#pkB"); pg.click("#pkB"); pg.wait_for_timeout(700)
        tx = body(pg)
        t(f"{w} já pago em dez: some dos pendentes e ajusta o início", not pg.locator('[data-pk="2026-12|esc"]').count() and "R$ 7.850" in tx)
        # volta a dezembro e marca o empréstimo lá
        pg.click("#mP"); pg.wait_for_timeout(300)
        pg.click('[data-mk="dv_emp"]'); pg.wait_for_timeout(700)
        s = ls(pg)
        t(f"{w} marcar em dez (fechado) abate a dívida", next(d for d in s["dividas"] if d["id"] == "emp")["saldo"] == 500)
        pg.click("#mN"); pg.wait_for_timeout(300)
        tx = body(pg)
        t(f"{w} jan se ajusta sozinho (início 7.350)", "R$ 7.350" in tx and not pg.locator('[data-pk="2026-12|dv_emp"]').count(), tx[:400])
        # desmarcar a luz paga em jan devolve como pendente
        pg.click('.chk[data-pk="2026-12|luz"]'); pg.click("#cOk"); pg.wait_for_timeout(600)
        t(f"{w} desmarcar pendente paga volta a pendente", pg.is_visible('.chk[data-pk="2026-12|luz"]:not(.on)'))
        pg.click('.chk[data-pk="2026-12|luz"]'); pg.wait_for_selector("#pkV"); pg.fill("#pkV", "320"); pg.click("#pkA"); pg.wait_for_timeout(600)

        # ---- fevereiro (jan não foi fechado, mas já passou) ----
        ir(pg, dt.datetime(2027, 2, 6, 10, 0))
        pend = pg.eval_on_selector_all(".chk[data-pk]", "e=>e.map(x=>x.dataset.pk)")
        t(f"{w} carro de dez continua pendente em fev", "2026-12|pcar" in pend, pend)
        t(f"{w} contas não marcadas de jan viram pendentes em fev", "2027-01|alu" in pend and "2027-01|sal" in pend, pend)
        t(f"{w} luz paga em jan não volta", "2026-12|luz" not in pend)
        # quita o empréstimo pagando a parcela de jan
        pg.click('.chk[data-pk="2027-01|dv_emp"]'); pg.wait_for_selector("#pkA"); pg.click("#pkA"); pg.wait_for_timeout(700)
        s = ls(pg); d = next(d for d in s["dividas"] if d["id"] == "emp")
        t(f"{w} empréstimo quitado", d["saldo"] == 0 and d.get("quitadaEm") == "2027-01", d)
        ids = pg.eval_on_selector_all("[data-mk]", "e=>e.map(x=>x.dataset.mk)")
        t(f"{w} dívida quitada não cobra mais", "dv_emp" not in ids, ids)
        pg.click("#mN"); pg.wait_for_timeout(300)
        t(f"{w} nem no mês seguinte", "dv_emp" not in pg.eval_on_selector_all("[data-mk]", "e=>e.map(x=>x.dataset.mk)"))
        pg.click("#bFecha"); pg.wait_for_timeout(300)
        t(f"{w} não deixa fechar mês futuro", "Ainda não dá para fechar" in pg.inner_text(".sheet"))
        pg.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
        pg.click('.tab[data-t="inicio"]'); pg.wait_for_timeout(300)
        t(f"{w} Início avisa contas de meses anteriores", "de meses anteriores sem pagar" in body(pg))
        ctx.close()
    t("sem erros de JS", not erros, erros)
    b.close()
print(f"pendentes: {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
