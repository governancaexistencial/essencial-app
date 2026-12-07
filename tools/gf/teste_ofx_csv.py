"""Extrato exportado pelo app do banco (OFX e CSV), lido no celular, sem IA.
Rodar com o servidor de teste: node tools/gf/servidor_teste.mjs 8766"""
from playwright.sync_api import sync_playwright
import datetime as dt
URL = "http://127.0.0.1:8766/gf/"
ok = falhas = 0
def t(n, c, e=""):
    global ok, falhas
    if c: ok += 1
    else: falhas += 1; print("FALHOU:", n, str(e)[:500])
OFX = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261105120000[-3:BRT]<TRNAMT>8500.00<MEMO>SALARIO EMPRESA XYZ LTDA</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261106<TRNAMT>-189.90<MEMO>DEB AUTOMATICO SABESP</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261108<TRNAMT>-21.90<MEMO>SPOTIFY</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261110<TRNAMT>-2350.00<MEMO>FINANCIAMENTO IMOBILIARIO</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261115<TRNAMT>-49.90<MEMO>TARIFA PACOTE DE SERVICOS</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""
CSV = """Data;Descrição;Valor;Saldo
05/11/2026;SALARIO EMPRESA XYZ LTDA;8.500,00;9.000,00
06/11/2026;DEB AUTOMATICO SABESP;-189,90;8.810,10
08/11/2026;SPOTIFY;-21,90;8.788,20
10/11/2026;FINANCIAMENTO IMOBILIARIO;-2.350,00;6.438,20
15/11/2026;TARIFA PACOTE DE SERVICOS;-49,90;6.388,30
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, mime, buf in (("extrato.ofx", "application/x-ofx", OFX), ("extrato.csv", "text/csv", CSV)):
        pg = b.new_context(viewport={'width': 390, 'height': 844}).new_page(); erros = []
        pg.on('pageerror', lambda e: erros.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.clock.install(time=dt.datetime(2026, 12, 7, 13, 0))
        pg.goto(URL); pg.wait_for_timeout(500); pg.click('[data-start="ex"]'); pg.wait_for_timeout(3500)
        conv = pg.evaluate("([t,n])=>extratoArquivo(t,n)", [buf, nome])
        t(f"{nome}: virou linhas de extrato", conv.count("/11/2026") == 5 and "-189,90" in conv and "8.500,00" in conv, conv)
        pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)
        pg.set_input_files("#fileIn", files=[{"name": nome, "mimeType": mime, "buffer": buf.encode()}])
        try:
            pg.wait_for_selector("#rOk", timeout=15000); body = pg.inner_text(".sheet")
        except Exception as e:
            body = pg.inner_text("body")
        for x in ("SABESP", "Spotify", "Salário"):
            t(f"{nome}: achou {x}", x.lower() in body.lower(), body[:600])
        t(f"{nome}: sem erro na página", not erros, erros)
    b.close()
print(f"ofx/csv: {ok} ok, {falhas} falhas")
