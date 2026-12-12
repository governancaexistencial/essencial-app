#!/usr/bin/env python3
"""Gera essencial-app/gf/index.html (versão web, sem conta) a partir do app do Claude.
Uso: python3 build_gf.py ORIGEM.html DESTINO_REPO VERSAO
Cada troca precisa achar o texto exatamente 1 vez (ou falha), para nada mudar sem querer."""
import sys, re, json, pathlib

src, repo, versao = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
h = pathlib.Path(src).read_text(encoding="utf-8")

def troca(old, new, n=1):
    global h
    c = h.count(old)
    if c != n:
        sys.exit(f"ERRO: esperava {n}x, achei {c}x: {old[:80]!r}")
    h = h.replace(old, new)

# ---------- prompt da leitura: vai para o servidor (o navegador não manda instruções) ----------
m = re.search(r"const prompt=`(.*?)`;\n", h, re.S)
if not m:
    sys.exit("ERRO: prompt não encontrado")
p = m.group(1)
p = p.replace("${imgs.length?'a imagem anexada':'o texto abaixo'}", "{{FONTE}}")
p = p.replace("${texto?'\\n\\nTEXTO:\\n'+texto:''}", "")
if "${" in p:
    sys.exit("ERRO: sobrou variável no prompt: " + p[p.index("${"):][:60])

# ---------- cabeçalho ----------
troca("<title>Governança Financeira</title>",
      '<title>Essencial · Governança Financeira</title>\n<meta name="robots" content="noindex,nofollow">'
      '\n<meta name="description" content="Contas do mês, onde pagar menos e o hábito de guardar. Grátis, sem conta, os dados ficam no seu celular.">')

# ---------- ponte: sem conta, dados no aparelho, leitura pelo servidor ----------
ponte = r"""<script>
/* Essencial · Governança Financeira (versão web) — gerado por build_gf.py. Não editar à mão. */
window.GF_WEB=true;window.GF_VERSAO="__VERSAO__";
async function gfImg(file){const url=URL.createObjectURL(file);try{const im=new Image();await new Promise((ok,er)=>{im.onload=ok;im.onerror=er;im.src=url});
  const k=Math.min(1,1600/Math.max(im.width,im.height));const c=document.createElement('canvas');c.width=Math.round(im.width*k);c.height=Math.round(im.height*k);
  c.getContext('2d').drawImage(im,0,0,c.width,c.height);return c.toDataURL('image/jpeg',0.85).split(',')[1]}finally{URL.revokeObjectURL(url)}}
async function gfLer(prompt,opts){const i=prompt.indexOf('\n\nTEXTO:\n');const body={texto:i>=0?prompt.slice(i+9):''};
  const imgs=(opts&&opts.images)||[];if(imgs.length)body.imagem=await gfImg(imgs[0]);
  const r=await fetch('/.netlify/functions/ler',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
  if(r.status===429){const e=new Error('limite');e.code='rate_limited';throw e}
  if(r.status===503){const e=new Error('off');e.code='indisponivel';throw e}
  if(!r.ok||!r.body)throw new Error('srv'+r.status);
  const rd=r.body.getReader(),dec=new TextDecoder();let t='';for(;;){const {done,value}=await rd.read();if(done)break;t+=dec.decode(value,{stream:true})}
  if(t.indexOf('\u0000ERRO')>=0)throw new Error('srv');return {text:t}}
gfLer.limits=async()=>({images:true});
/* leitura no próprio celular (leitor do Essencial): sem IA, sem enviar nada */
async function gfLerLocal(prompt,opts){if(opts&&opts.images&&opts.images.length){const e=new Error('foto');e.code='foto';throw e}
  const i=prompt.indexOf('\n\nTEXTO:\n');const t=i>=0?prompt.slice(i+9):'';if(!window.gfLeitorLocal||t.trim().length<20){const e=new Error('vazio');throw e}
  return {text:JSON.stringify(window.gfLeitorLocal(t))}}
gfLerLocal.limits=async()=>({images:false});
/* com a IA ligada: tenta a IA; se cair, passar do limite ou der erro, lê no celular (menos foto) */
async function gfLerMisto(prompt,opts){try{return await gfLer(prompt,opts)}catch(e){if(opts&&opts.images&&opts.images.length)throw e;return gfLerLocal(prompt,opts)}}
gfLerMisto.limits=async()=>({images:true});
window.GF_IA=false;
window.claude={use:async n=>{if(n!=='sample')return null;try{const r=await fetch('/.netlify/functions/ler',{cache:'no-store'});const d=await r.json();if(d&&d.ok){window.GF_IA=true;return gfLerMisto}}catch(e){}return gfLerLocal}};
</script>
""".replace("__VERSAO__", versao)
leitor = (pathlib.Path(__file__).parent / 'leitor-local.js').read_text(encoding='utf-8')
troca('<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>\n',
      '<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>\n<script>\n' + leitor + '</script>\n' + ponte)

# ---------- nome ----------
troca('<span class="bname">Governança Financeira</span>', '<span class="bname">Essencial · Governança Financeira</span>')
troca("Governança Financeira, um app da Governança Existencial.", "Essencial · Governança Financeira, um app da Governança Existencial.")
troca("A Governança Financeira é o app da Governança Existencial", "O Essencial · Governança Financeira é o app da Governança Existencial")
troca("const fn='Governanca Financeira Resumo '", "const fn='Essencial Resumo '") if "const fn='Governanca Financeira Resumo '" in h else None
h = h.replace("blob(),fn='Governanca Financeira Resumo '", "blob(),fn='Essencial Resumo '")

# ---------- casa compartilhada: na web, cifrada de ponta a ponta (netlify/functions/casa.mjs; código cw* na fonte) ----------
troca('<button data-start="casa">Entrar na casa da família</button>', '<button data-start="casa">Entrar com um link da família</button>')

# ---------- privacidade (honesta para a versão web) ----------
troca("Sem senha de banco. Seus dados ficam numa área só sua.", "Grátis. Sem conta e sem senha de banco. Seus dados ficam no seu celular.")
troca("<li>Seus dados ficam numa área só sua, na sua conta. Nem quem criou o app consegue ver.</li><li>Na casa compartilhada, só quem tem o código e acesso de Editor vê as contas da casa.</li><li>Faturas e extratos são lidos para sugerir as contas e não ficam guardados: só o que você confirma entra no app.</li>",
      "<li>Não tem conta nem cadastro. Suas contas ficam só neste celular, neste navegador: nem quem criou o app consegue ver.</li>"
      "<li>${window.GF_IA?'Faturas e extratos em PDF são lidos aqui no celular; foto vai para a leitura por inteligência artificial no nosso servidor e não fica guardada.':'Faturas, contas e extratos são lidos aqui no celular e não vão para servidor nenhum.'} Só o que você confirma entra no app. PDF com senha: a senha fica só no celular.</li>"
      "<li>Na casa compartilhada, as contas ficam guardadas cifradas no nosso servidor; só quem tem o link abre; nem nós conseguimos ler. Quem compartilhou pode remover uma pessoa a qualquer momento.</li>"
      "<li>Com a digital ou o rosto ativos, o app guarda uma cópia cifrada no nosso servidor para você recuperar tudo num celular novo. A chave fica só na sua conta Google ou Apple: nós não conseguimos ler.</li>"
      "<li>Sem a digital ativa, se limpar o navegador ou trocar de celular, os dados não vão junto. Antes, toque em \"Copiar meus dados\" e guarde a cópia.</li>"
      "<li>Contamos só números anônimos de uso (quantas pessoas abrem o app, terminam as perguntas e marcam contas), no máximo uma vez por dia em cada celular. Sem nome, sem valores e sem as suas contas.</li>")

# ---------- leitura de faturas ----------
troca("<p>Aqui o Claude lê a fatura ou o extrato e sugere contas, assinaturas e dívidas. Neste acesso a leitura não está disponível: abra o app pelo Claude, ou coloque tudo pela conversa.</p>",
      "<p>A leitura automática de faturas chega em breve. Por enquanto, coloque as contas à mão: leva poucos minutos e o app já monta o mês e as propostas.</p>")
troca("O Claude lê e sugere as contas fixas, as assinaturas e as parcelas. Você confere e escolhe o que entra.</p><p class=\"mut\">Foto (JPG ou PNG), PDF, CSV ou OFX.",
      "O app lê fatura do cartão, conta do telefone e extrato do banco e sugere as contas fixas, as assinaturas e as parcelas. Você confere e escolhe o que entra.</p><p class=\"mut\">${window.GF_IA?'PDF, CSV, OFX ou foto. O PDF é lido aqui no celular; a foto vai para a leitura por inteligência artificial no nosso servidor e não fica guardada.':'PDF, CSV ou OFX, lidos aqui no celular: nada é enviado. Foto e print ainda não: baixe o PDF no app do banco ou da operadora.'}")
troca("O Claude está lendo ${esc(file.name)}…", "Lendo ${esc(file.name)}… pode levar até 30 segundos.")
troca("err&&err.code==='not_granted'?'A leitura pelo Claude não foi autorizada. Você pode colocar tudo pela conversa.'",
      "err&&err.code==='foto'?'Foto e print ainda não dá para ler. Baixe o PDF da fatura ou do extrato no app do banco ou da operadora e envie de novo.':err&&err.code==='indisponivel'?'A leitura de faturas está fora do ar agora. Coloque as contas à mão ou tente mais tarde.'")
troca("'Muitas leituras seguidas. Tente de novo em alguns minutos.'", "'Você chegou ao limite de leituras de hoje. Amanhã libera de novo; até lá, coloque as contas à mão.'")
troca("Confira o que o Claude achou", "Confira o que o app achou")


troca("'Não consegui ler este arquivo. Tente uma foto mais nítida ou outro formato.'",
      "'Não consegui ler este arquivo. Se for PDF do banco ou da operadora, baixe de novo e tente outra vez; se não der, coloque as contas à mão.'")

# ---------- conversa: na versão web entende frases simples (sem IA, para não gastar nem expor dados) ----------
troca("  if(sample){try{const ctx=L.map", "  if(sample&&sample.json){try{const ctx=L.map")
troca("${sample?'O Claude entende o que você escreve", "${sample&&sample.json?'O Claude entende o que você escreve")

# ---------- app instalável (ícone escudo, nome "Essencial GF") ----------
troca('<meta name="theme-color" content="#13254a">',
      '<meta name="theme-color" content="#13254a">\n<link rel="manifest" href="/gf/manifest.webmanifest">\n<link rel="icon" type="image/png" href="/gf/icon-192.png">\n<link rel="apple-touch-icon" href="/gf/apple-touch-icon.png">\n<meta name="apple-mobile-web-app-title" content="Essencial GF">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">')
h = h.replace("window.claude={use:", "if('serviceWorker' in navigator)addEventListener('load',()=>navigator.serviceWorker.register('/gf/sw.js',{scope:'/gf/'}).catch(()=>{}));\nwindow.claude={use:", 1)

# ---------- "Instalar no celular" em Mais (some quando já está instalado) ----------
troca('h+=`<button class="lrow" id="bOne">',
      'h+=`${window.gfInstalado&&gfInstalado()?\'\':\'<button class="lrow" id="bInst"><span class="t"><b style="font-weight:600">Instalar no celular</b><br><span class="mut" style="font-size:12.5px">Ícone na tela inicial, abre como app</span></span></button>\'}<button class="lrow" id="bOne">')
h = h.replace("window.claude={use:", r"""let gfInst=null;addEventListener('beforeinstallprompt',e=>{e.preventDefault();gfInst=e});
window.gfInstalado=()=>matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
async function gfInstalar(){if(gfInst){gfInst.prompt();try{const r=await gfInst.userChoice;if(r.outcome==='accepted')toast('Pronto: o Essencial GF está na sua tela inicial.')}catch(x){}gfInst=null;return}
  const ios=/iphone|ipad|ipod/i.test(navigator.userAgent);
  sheet('<h2>Instalar no celular</h2>'+(ios?'<ol style="padding-left:20px;margin-top:0"><li>Abra este link no Safari.</li><li>Toque no botão compartilhar (quadrado com a seta para cima).</li><li>Toque em "Adicionar à Tela de Início".</li></ol>':'<ol style="padding-left:20px;margin-top:0"><li>Abra este link no Chrome.</li><li>Toque nos três pontinhos, no canto de cima.</li><li>Toque em "Instalar app" ou "Adicionar à tela inicial".</li></ol>')+'<p class="mut">O ícone do escudo aparece na tela inicial com o nome Essencial GF. Seus dados continuam só no celular.</p><div class="acts"><button class="btn pri full" data-x>Entendi</button></div>')}
document.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('#bInst'))gfInstalar()});
window.claude={use:""", 1)

# ---------- "Instalar no celular" também na capa e no fim das perguntas ----------
INST = "${window.gfInstalado&&gfInstalado()?'':'<span>·</span><button id=\"bInst\">Instalar no celular</button>'}"
troca('<button id="bComo">Como funciona</button>', '<button id="bComo">Como funciona</button>' + INST)
troca('<div class="acts"><button class="btn gold full" id="cvFim">Ver minhas contas</button></div>',
      '<div class="acts"><button class="btn gold full" id="cvFim">Ver minhas contas</button></div>'
      "${window.gfInstalado&&gfInstalado()?'':'<div class=\"links\"><button id=\"bInst\">Instalar no celular: ícone na tela inicial</button></div>'}")

sobra = [l.strip()[:120] for l in h.splitlines() if "Claude" in l and "Claude, da Anthropic" not in l]
out = repo / "gf" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(h, encoding="utf-8")

fn = (repo / "netlify" / "functions" / "ler.mjs")
t = fn.read_text(encoding="utf-8")
t = re.sub(r"const PROMPT = .*?;\n", lambda _: "const PROMPT = " + json.dumps(p, ensure_ascii=False) + ";\n", t, count=1, flags=re.S)
fn.write_text(t, encoding="utf-8")
print("ok", out, len(h), "bytes; prompt", len(p), "letras")
print("Linhas que ainda citam 'Claude' (conferir):", *sobra, sep="\n  ")
