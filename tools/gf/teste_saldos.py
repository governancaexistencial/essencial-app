# Saldos mês a mês (pedido do dono em 06/12): fechar sem marcar, pendentes separados (a receber, a pagar, a guardar),
# Reabrir direto no topo, mesmo saldo previsto fechando ou reabrindo, sem contar pendente duas vezes em fev/mar.
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_saldos.py
import json, datetime as dt
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:8766/gf/"
ok = 0; fal = []
def t(n, c, e=""):
    global ok
    if c: ok += 1
    else: fal.append(n); print("FALHOU:", n, str(e)[:400])
S = {"v": 2, "criado": 0, "perfil": {"nome": "Teste", "casa": "", "modo": "eu", "renda": 10000, "diaRenda": "05"},
     "familia": {"pessoas": [{"id": "p1", "nome": "Teste"}], "eu": "p1"}, "ini": {"valor": 5000, "mes": "2026-12", "por": "p1", "em": 0},
     "itens": [
        {"id": "sal", "nome": "Salário", "tipo": "entrada", "grupo": "entradas", "valor": 10000, "dia": "5", "inicio": "2026-12", "fim": None, "auto": False},
        {"id": "alu", "nome": "Aluguel", "tipo": "saida", "grupo": "casa", "valor": 3000, "dia": "5", "inicio": "2026-12", "fim": None, "auto": False},
        {"id": "gs", "nome": "Guardar a sobra", "tipo": "saida", "grupo": "guardar", "valor": 0, "dia": "20", "inicio": "2026-12", "fim": None, "sobra": True}],
     "marcas": {}, "dividas": [], "assinaturas": [], "cartoes": [], "bancos": [], "bens": [], "fechados": {},
     "ops": {"feitas": {}, "nao": {}, "taxa": {}}, "pin": None, "rend": 0, "rendBase": None, "livres": {}}
def body(pg): return pg.inner_text("#app")
def saldo_prev(tx):
    i = tx.find("Saldo previsto em"); return tx[i:i+95].replace("\n", " ")
with sync_playwright() as p:
    b = p.chromium.launch(); erros = []
    for w in (360, 390):
        pg = b.new_context(viewport={"width": w, "height": 800}).new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.on("pageerror", lambda e: erros.append(f"{w}: {e}"))
        pg.clock.install(time=dt.datetime(2026, 12, 10, 10, 0))
        pg.goto(URL); pg.evaluate("s=>localStorage.setItem('essencial2',JSON.stringify(s))", S); pg.reload(); pg.wait_for_timeout(700)
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        tx = body(pg)
        top = " ".join(pg.inner_text(".top").split())
        t(f"{w} dez: cabeçalho Plano x Real", "Entradas Saídas Guardar Plano R$ 10.000 R$ 3.000" in top and "Real R$ 0 R$ 0 R$ 0" in top, top)
        t(f"{w} dez: saldo previsto com data", "Saldo previsto em 31/12/2026" in tx and "R$ 5.000" in saldo_prev(tx), saldo_prev(tx))
        prev_aberto_jan = None
        # fecha dezembro sem marcar nada
        pg.click("#bFecha"); pg.wait_for_selector("#fOk")
        sh = pg.inner_text(".sheet")
        t(f"{w} resumo: real e sem marcar separados", "Saldo real em 31/12/2026" in sh and "A receber" in sh and "A pagar" in sh and "A guardar" in sh, sh)
        pg.click("#fOk"); pg.wait_for_timeout(500)
        tx = body(pg)
        t(f"{w} jan: saldo inicial real com data", "Saldo em 01/01/2027" in tx and "real: fim de dez/26" in tx, tx[:600])
        t(f"{w} jan: a receber de antes separado", "A receber de meses anteriores · R$ 10.000" in tx, tx[:900])
        t(f"{w} jan: a pagar de antes separado", "A pagar de meses anteriores · R$ 3.000" in tx)
        t(f"{w} jan: o que não foi investido em dez volta no disponível de jan (23/12)", "A guardar de meses anteriores" not in tx and "Disponível para investir" in tx and "R$ 14.000" in tx, tx[tx.find("Disponível"):tx.find("Disponível")+80])
        top = " ".join(pg.inner_text(".top").split())
        t(f"{w} jan: plano soma pendentes", "Plano R$ 20.000 R$ 6.000" in top and "recebimento" in top, top)
        jan_fechado = saldo_prev(tx)
        t(f"{w} jan: saldo previsto fecha a conta", "R$ 5.000" in jan_fechado, jan_fechado)
        # fevereiro: nada de pendente contado de novo
        pg.click("#mN"); pg.wait_for_timeout(300); tx = body(pg)
        t(f"{w} fev: sem pendente repetido", "de meses anteriores" not in tx, tx[:700])
        t(f"{w} fev: saldo inicial previsto com data", "Saldo em 01/02/2027" in tx and "previsto: se tudo de jan/27" in tx, tx[:500])
        t(f"{w} fev: saldo previsto igual", "R$ 5.000" in saldo_prev(tx), saldo_prev(tx))
        # volta para dezembro: aviso de fechado com Reabrir direto
        pg.click("#mP"); pg.click("#mP"); pg.wait_for_timeout(300); tx = body(pg)
        t(f"{w} dez fechado: aviso no topo com saldo real", "Dezembro fechado" in tx and "Saldo real em 31/12/2026: R$ 5.000" in tx, tx[:500])
        pg.click("#bReabre"); pg.wait_for_timeout(1500); tx = body(pg)
        s = json.loads(pg.evaluate("localStorage.getItem('essencial2')"))
        t(f"{w} reabrir direto (sem resumo)", "2026-12" not in s["fechados"] and "Dezembro fechado" not in tx and not pg.query_selector(".sheet"), (s["fechados"], "Dezembro fechado" in tx, bool(pg.query_selector(".sheet"))))
        pg.click("#mN"); pg.wait_for_timeout(300); tx = body(pg)
        t(f"{w} jan com dez aberto: sem pendentes", "de meses anteriores" not in tx)
        t(f"{w} jan com dez aberto: mesmo saldo previsto", saldo_prev(tx) == jan_fechado, (saldo_prev(tx), jan_fechado))
        # marca o salário de dez em jan (pendente recebido depois): saldo real de jan sobe
        pg.click("#mP"); pg.click("#bFecha"); pg.wait_for_selector("#fOk"); pg.click("#fOk"); pg.wait_for_timeout(400)
        pg.click('.chk[data-pk="2026-12|sal"]'); pg.wait_for_timeout(500)
        sh = pg.query_selector(".sheet")
        if sh:
            btn = pg.query_selector(".sheet .btn.pri") or pg.query_selector(".sheet #pkA")
            if btn: btn.click(); pg.wait_for_timeout(400)
        tx = body(pg)
        t(f"{w} jan: recebido de dez entra no real", "Saldo real até agora\nR$ 15.000" in tx, tx[tx.find('Já aconteceu'):tx.find('Já aconteceu')+300])
        t(f"{w} jan: previsto continua fechando", "R$ 5.000" in saldo_prev(tx), saldo_prev(tx))
        # PDF do ano: colunas dizem real ou previsto
        html = pg.evaluate("(()=>{try{return relatorioAno(2027)}catch(e){return 'ERRO '+e}})()")
        t(f"{w} pdf: real e previsto no cabeçalho", "Previsto" in html and "Real: só o marcado" in html, html[:300])
    print("erros JS:", erros)
    t("sem erros de JS", not erros, erros)
print(f"saldos: {ok} ok, {len(fal)} falhas")
