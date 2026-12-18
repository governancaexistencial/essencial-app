# Casa compartilhada de ponta a ponta: dois (três) celulares contra o servidor local que roda a casa.mjs de verdade.
# Uso (na raiz): node tools/gf/servidor_teste.mjs 8766 &  depois  python3 tools/gf/teste_casa_ui.py
import json, base64, time, urllib.request
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8766/gf/"
ok = 0; fal = []
def t(nome, cond, extra=""):
    global ok
    if cond: ok += 1
    else: fal.append(nome); print("FALHOU:", nome, extra)

def ls(pg, k):
    v = pg.evaluate(f"localStorage.getItem('{k}')")
    return json.loads(v) if v else None

def api(b):
    rq = urllib.request.Request("http://127.0.0.1:8766/.netlify/functions/casa", data=json.dumps(b).encode(), headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(rq) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")

def novo(b, w, erros, nome):
    ctx = b.new_context(viewport={"width": w, "height": 780})
    pg = ctx.new_page()
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.on("pageerror", lambda e: erros.append(f"{nome}: {e}"))
    return pg

def mes(pg):
    pg.click('.tab[data-t="mes"]'); pg.wait_for_timeout(300)

def ids_mk(pg):
    return pg.eval_on_selector_all("[data-mk]", "els=>els.map(e=>e.dataset.mk)")

def marca_ids(pg):
    s = ls(pg, "essencial2") or {}
    return {i for k, v in (s.get("marcas") or {}).items() for i in v}

def toast_txt(pg):
    return " ".join(pg.eval_on_selector_all(".toast", "els=>els.map(e=>e.textContent)"))

with sync_playwright() as p:
    b = p.chromium.launch()
    erros = []
    A = novo(b, 390, erros, "Ana"); B = novo(b, 360, erros, "Bia")
    A.goto(URL); A.wait_for_timeout(800)
    A.click('[data-start="ex"]'); A.wait_for_timeout(400)
    A.click('.tab[data-t="mais"]'); A.click('[data-go="fam"]'); A.wait_for_timeout(300)
    t("card mostra compartilhar", A.is_visible("#bCasaNova") and "nem nós conseguimos ler" in A.inner_text("body"))
    A.click("#bCasaNova"); A.wait_for_selector("#cwOk"); A.click("#cwOk")
    A.wait_for_selector("#cwL", timeout=8000)
    link = A.input_value("#cwL")
    t("link de convite com chave depois do #", "#casa=" in link and "&k=" in link and "&c=" in link, link)
    t("botão WhatsApp", "wa.me" in (A.get_attribute("#cwWa", "href") or ""))
    cwA = ls(A, "essencial2_cw")
    t("Ana é dono", cwA and cwA["papel"] == "dono" and cwA["tok"])
    s, d = api({"acao": "ler", "id": cwA["id"], "tok": cwA["tok"]})
    cru = base64.b64decode(d.get("dados", ""))
    t("servidor só tem conteúdo cifrado", s == 200 and b"Exemplo" not in cru and b"Ana" not in cru and len(cru) > 100)
    t("chave não vai ao servidor", cwA["k"] not in json.dumps(d))
    A.click(".sheet [data-x]") if A.is_visible(".sheet [data-x]") else None
    A.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")

    # Bia entra pelo link
    B.goto(link); B.wait_for_selector("#cwN2", timeout=8000)
    t("hash limpo da barra", "#" not in B.url, B.url)
    t("convite mostra quem convidou", "Ana convidou você" in B.inner_text(".sheet"))
    B.fill("#cwN2", "Carlos"); B.click("#cwOk2"); B.wait_for_timeout(1200)
    cwB = ls(B, "essencial2_cw"); sB = ls(B, "essencial2")
    t("Bia entrou (edita)", cwB and cwB["papel"] == "edita")
    t("mesmos dados da casa", sB and sB["perfil"]["casa"] == "Família Exemplo")
    euB = B.evaluate("localStorage.getItem('essencial2_eu_'+JSON.parse(localStorage.getItem('essencial2_cw')).id)")
    t("reconheceu quem é (nome igual)", euB == "p2", euB)

    # marcar num e ver no outro
    mes(A); ids = ids_mk(A)
    t("tem contas para marcar", len(ids) >= 6, len(ids))
    A.click(f'[data-mk="{ids[0]}"]'); A.wait_for_timeout(300)
    if A.locator('#gdOk').count(): A.click('#gdOk')
    A.wait_for_timeout(1500)
    B.evaluate("gfCasa.puxar()"); B.wait_for_timeout(800)
    t("marcação do Ana chegou na Bia", ids[0] in marca_ids(B))
    t("aviso 'Atualizado por Ana'", "Atualizado por Ana" in toast_txt(B), toast_txt(B))
    mes(B)
    t("aparece marcado na tela da Bia", B.is_visible(f'.chk.on[data-mk="{ids[0]}"]'))
    sB = ls(B, "essencial2")
    m = [v for k, v in sB["marcas"].items() if ids[0] in v][0][ids[0]]
    t("marcação guarda quem pagou (Ana)", m["por"] == "p1")

    # editar ao mesmo tempo
    A.click(f'[data-mk="{ids[1]}"]'); B.click(f'[data-mk="{ids[2]}"]')
    A.wait_for_timeout(2500)
    A.evaluate("gfCasa.puxar()"); B.evaluate("gfCasa.puxar()"); A.wait_for_timeout(1200); B.wait_for_timeout(300)
    A.evaluate("gfCasa.puxar()"); B.evaluate("gfCasa.puxar()"); A.wait_for_timeout(1000)
    mA, mB = marca_ids(A), marca_ids(B)
    t("edição simultânea: as duas marcações ficam nos dois", {ids[0], ids[1], ids[2]} <= mA and {ids[0], ids[1], ids[2]} <= mB, (mA, mB))

    # desmarcar também vai (não volta na junção)
    A.click(f'[data-mk="{ids[1]}"]'); A.wait_for_selector("#cOk"); A.click("#cOk"); A.wait_for_timeout(1500)
    B.evaluate("gfCasa.puxar()"); B.wait_for_timeout(800)
    t("desmarcação chegou e não voltou", ids[1] not in marca_ids(B) and ids[1] not in marca_ids(A))

    # busca automática (~15 s)
    A.click(f'[data-mk="{ids[3]}"]'); A.wait_for_timeout(17000)
    t("busca automática a cada 15 s", ids[3] in marca_ids(B))

    # sem internet: grava no aparelho e envia quando voltar
    urllib.request.urlopen("http://127.0.0.1:8766/__offline?on=1").read()
    mes(B); B.click(f'[data-mk="{ids[4]}"]'); B.wait_for_timeout(1500)
    t("sem internet: fica pendente no aparelho", (ls(B, "essencial2_cw") or {}).get("sujo") is True and ids[4] in marca_ids(B))
    urllib.request.urlopen("http://127.0.0.1:8766/__offline?on=0").read()
    B.evaluate("dispatchEvent(new Event('online'))"); B.wait_for_timeout(1500)
    A.evaluate("gfCasa.puxar()"); A.wait_for_timeout(800)
    t("voltou a internet: enviou", ids[4] in marca_ids(A) and not (ls(B, "essencial2_cw") or {}).get("sujo"))

    # papel "só vê" e "sair da casa"
    A.click('.tab[data-t="mais"]'); A.click('[data-go="fam"]'); A.wait_for_timeout(300)
    A.click("#bCasaCod"); A.click('[data-cwp="ve"]'); A.click("#cwOk3"); A.wait_for_selector("#cwL")
    link2 = A.input_value("#cwL"); A.evaluate("document.querySelectorAll('.sheet').forEach(x=>x.remove())")
    C = novo(b, 390, erros, "Leo")
    C.goto(link2); C.wait_for_selector("#cwN2"); C.fill("#cwN2", "Leo"); C.click("#cwOk2"); C.wait_for_timeout(1200)
    t("pergunta quem é quando o nome não bate", C.is_visible("[data-quem0]"))
    C.click('[data-quem0="p2"]'); C.wait_for_timeout(200)
    t("Leo entrou só vendo", (ls(C, "essencial2_cw") or {}).get("papel") == "ve")
    mes(C); C.click(f'[data-mk="{ids[5]}"]'); C.wait_for_timeout(1500)
    t("só vê: avisa", "só vê" in toast_txt(C), toast_txt(C))
    A.evaluate("gfCasa.puxar()"); A.wait_for_timeout(600)
    t("só vê: não chega nos outros", ids[5] not in marca_ids(A))
    C.click('.tab[data-t="mais"]'); C.click('[data-go="fam"]'); C.wait_for_timeout(300)
    C.click("#bCasaSai"); C.click("#cOk"); C.wait_for_timeout(1000)
    t("Leo saiu da casa", ls(C, "essencial2_cw") is None and ls(C, "essencial2") is not None)

    # link usado de novo
    D = novo(b, 360, erros, "Outro")
    D.goto(link); D.wait_for_selector("#cwN2"); D.fill("#cwN2", "Intruso"); D.click("#cwOk2"); D.wait_for_timeout(800)
    t("convite usado é recusado", "já foi usado" in D.inner_text(".sheet"))

    # remover a Bia
    A.evaluate("gfCasa.puxar()"); A.wait_for_timeout(800)
    A.click('.tab[data-t="mais"]'); A.click('[data-go="fam"]'); A.wait_for_timeout(300)
    body = A.inner_text("body")
    t("lista de pessoas com papel", "Carlos" in body and "Vê e altera" in body and "Leo" not in body, body[-600:])
    A.screenshot(path="/tmp/claude-0/-home-claude-essencial-app/58dae277-6e5a-510d-954e-8414765e18c5/scratchpad/casa_fam.png", full_page=True)
    A.click('[data-cwnome="Carlos"]'); A.click("#cOk"); A.wait_for_timeout(800)
    B.evaluate("gfCasa.puxar()"); B.wait_for_timeout(800)
    t("removida vê o aviso", "não faz mais parte" in B.inner_text("body"))
    t("removida fica com a cópia e sem acesso", ls(B, "essencial2_cw") is None and ls(B, "essencial2") is not None)
    s, d = api({"acao": "ler", "id": cwB["id"], "tok": cwB["tok"]})
    t("servidor bloqueia a removida (403)", s == 403)
    s, d = api({"acao": "gravar", "id": cwB["id"], "tok": cwB["tok"], "v_base": 1, "iv": "aXY=", "dados": "AAAA"})
    t("removida não grava (403)", s == 403)

    # parar de compartilhar
    A.click("#bCasaSai"); A.click("#cOk"); A.wait_for_timeout(800)
    s, d = api({"acao": "ler", "id": cwA["id"], "tok": cwA["tok"]})
    t("parar de compartilhar apaga do servidor", s == 404 and ls(A, "essencial2_cw") is None and ls(A, "essencial2"))
    t("sem erros de JS", not erros, erros)
    b.close()
print(f"casa (2 celulares): {ok} ok, {len(fal)} falhas")
raise SystemExit(1 if fal else 0)
