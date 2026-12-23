# Conta corrente: colchão, resgate dos investimentos, juros do limite e o PDF do ano (saldo em conta, juros, sem IR).
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_conta.py
import json, datetime as dt
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:300])
S = {"v": 2, "perfil": {"nome": "Teste", "casa": "", "modo": "eu", "renda": 3000}, "familia": {"pessoas": [{"id": "p1", "nome": "Teste"}], "eu": "p1"},
     "ini": {"valor": 500, "mes": "2026-12"}, "marcas": {}, "dividas": [], "assinaturas": [], "cartoes": [], "bancos": [], "fechados": {},
     "ops": {"feitas": {}, "nao": {}, "taxa": {}}, "pin": None, "rend": 0, "livres": {},
     "bens": [{"id": "res", "nome": "Reserva", "tipo": "investimento", "valor": 10000, "destino": True, "taxas": [{"de": "", "am": 1}]}],
     "itens": [{"id": "sal", "nome": "Salário", "tipo": "entrada", "grupo": "entradas", "valor": 3000, "dia": "5", "inicio": "2026-12", "fim": None},
               {"id": "alu", "nome": "Aluguel", "tipo": "saida", "grupo": "casa", "valor": 4000, "dia": "5", "inicio": "2026-12", "fim": None}]}
def ls(pg): return json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    for w in (360, 390):
        ctx = b.new_context(viewport={"width": w, "height": 800}); pg = ctx.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.on("pageerror", lambda e: erros.append(f"{w}: {e}"))
        pg.clock.install(time=dt.datetime(2026, 12, 10, 10, 0))
        pg.goto(URL); pg.evaluate("s=>localStorage.setItem('essencial2',JSON.stringify(s))", S); pg.reload(); pg.wait_for_timeout(600)
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        tx = pg.inner_text("body")
        t(f"{w} conta negativa avisa e sugere resgate", "A conta fica negativa" in tx and "R$ 500" in tx, tx[-800:])
        t(f"{w} saldo em conta no fim do mês", "Saldo previsto em 31/12/2026" in tx)
        # mês seguinte sem resgate: juros do limite estimados
        pg.click("#mN"); pg.wait_for_timeout(300)
        t(f"{w} juros do limite no mês seguinte", "Juros do limite da conta (estimado, 8% ao mês)" in pg.inner_text("body"))
        pg.click("#mP"); pg.wait_for_timeout(300)
        pg.click("#bResg"); pg.wait_for_selector("#rsV")
        t(f"{w} resgate já vem com o valor que falta", pg.input_value("#rsV") == "500", pg.input_value("#rsV"))
        pg.click("#rsOk"); pg.wait_for_timeout(700)
        s = ls(pg)
        t(f"{w} resgate gravado", s.get("resg", {}).get("2026-12", [{}])[0].get("valor") == 500, s.get("resg"))
        tx = pg.inner_text("body")
        t(f"{w} conta não fica mais negativa", "A conta fica negativa" not in tx and "Resgatado dos investimentos" in tx)
        pg.click("#mN"); pg.wait_for_timeout(300)
        t(f"{w} sem juros do limite depois do resgate", "Juros do limite" not in pg.inner_text("body"))
        pg.click("#mP"); pg.wait_for_timeout(300)
        pg.click('[data-rsx="0"]'); pg.click("#cOk"); pg.wait_for_timeout(500)
        t(f"{w} tirar o resgate", not ls(pg).get("resg", {}).get("2026-12"))
        # colchão nos ajustes
        pg.click('.tab[data-t="mais"]'); pg.click('[data-go="fam"]'); pg.wait_for_timeout(300)
        pg.fill("#fCo", "5000"); pg.click("#bSalvaF"); pg.wait_for_timeout(600)
        t(f"{w} colchão salvo", ls(pg).get("colchao") == 5000)
        # PDF do ano
        html = pg.evaluate("gfTeste.relatorio()")
        for x in ("Saldo em conta", "Juros", "Aplicado (guardar)", "bruto", "imposto de renda não foi descontado"):
            t(f"{w} PDF tem: {x}", x in html)
        t(f"{w} PDF sem IR estimado", "IR se sacar" not in html and "depois do IR" not in html)
        t(f"{w} PDF com 4 anos nas colunas (2027 a 2030)", all(f">{y}</th>" in html for y in (2027, 2028, 2029, 2030)))
        # botão PDF do ano em Mais
        pg.click('.tab[data-t="mais"]'); pg.wait_for_timeout(200)
        pg.click("#bRel"); pg.wait_for_timeout(200); pg.click(".sheet #bAno"); pg.wait_for_selector("#anoOk")
        t(f"{w} PDF do ano: explica como salvar", "Salvar como PDF" in pg.inner_text(".sheet"))
        pg.click("#anoOk"); pg.wait_for_timeout(800)
        t(f"{w} PDF do ano: abre para imprimir", pg.locator("#gfPrint").count() == 1 and "mês a mês" in pg.evaluate("document.getElementById('gfPrint').contentDocument.body.innerText"))
        # usuário sem investimentos: nada inventado (sem patrimônio nem página 2) e nomes como cadastrados
        pg.wait_for_timeout(700)  # deixa a gravação pendente terminar antes de trocar os dados por fora
        s2 = dict(S); s2["bens"] = []; s2["itens"] = S["itens"] + [{"id": "ipva", "nome": "IPVA 2027", "tipo": "saida", "grupo": "transporte", "valor": 100, "dia": "10", "inicio": "2027-01", "fim": "2027-01"}]
        pg.evaluate("s=>localStorage.setItem('essencial2',JSON.stringify(s))", s2); pg.reload(); pg.wait_for_timeout(500)
        h2 = pg.evaluate("gfTeste.relatorio()")
        t(f"{w} sem investimentos: sem patrimônio inventado nem página 2", "Patrimônio total" not in h2 and 'class="pb"' not in h2)
        t(f"{w} nome como cadastrado (IPVA 2027)", "IPVA 2027" in h2 and "anos seguintes" not in h2)
        ctx.close()
    t("sem erros de JS", not erros, erros)
    b.close()
print(f"conta: {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
