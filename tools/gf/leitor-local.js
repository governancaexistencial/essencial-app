/* Leitor local do Essencial GF: lê fatura de cartão, conta de telefone, extrato bancário e do FGTS no próprio celular,
   sem enviar nada. Gerado a partir do Essencial; usado quando a leitura por IA não está ligada ou falha. */
(function(){
/* ---- copiado do Essencial (index.html, VERSAO 05/12/2026 21:00): catálogo e leitores de fatura, conta de telefone e extrato ---- */
const C=[
["netflix","Netflix",51.9,"video",/NETFLIX/],["primech","Canal do Prime Video",0,"video",/PRIME ?CANAIS|PRIME ?VIDEO ?CHANNELS|PRIMEVIDEO ?\*? ?CHANNELS|PRIME ?CHANNELS/],["prime","Amazon Prime / Prime Video",19.9,"video",/PRIME ?VIDEO|AMAZON ?PRIME|AMAZONPRIME|AMZN?.{0,6}PRIME/],["disney","Disney+",49.9,"video",/DISNEY/],["paramount","Paramount+",27.9,"video",/PARAMOUNT/],["crunchy","Crunchyroll",19.99,"video",/CRUNCHYROLL/],["max","Max",44.9,"video",/\bHBO|HBOMAX|\bMAX\b|WARNER/],["globo","Globoplay",22.9,"video",/GLOBOPLAY|GLOBO ?PLAY|GLOBO\.COM/],["appletv","Apple TV+",29.9,"video",/APPLE ?TV/],
["spotify","Spotify",23.9,"musica",/SPOTIFY/],["amzmusic","Amazon Music",21.9,"musica",/AMAZON ?MUSIC/],["deezer","Deezer",22.9,"musica",/DEEZER/],["ytp","YouTube Premium",26.9,"musica",/YOUTUBE/],
["gpt","ChatGPT Plus",99.9,"ia",/OPENAI|CHATGPT/],["claude","Claude Pro",110,"ia",/ANTHROPIC|CLAUDE\.AI/],["gplan","Plano Google (One ou AI)",24.99,"ia",/GOOGLE ?ONE|GOOGLE.{0,3}STORAGE|GEMINI|GOOGLE ?AI/],
["apple","Apple (iCloud ou App Store)",16.9,"nuvem",/APPLE\.COM|ICLOUD/],
["ifood","Clube iFood",12.9,"clubes",/IFOOD.{0,10}CLUB|CLUBE ?IFOOD/],["meli","Meli+",9.9,"clubes",/MELI ?\+|MELIPLUS|MELI ?PLUS|MELI ?MAIS/],["uberone","Uber One",9.9,"clubes",/UBER ?\*? ?ONE/],["nesp","Clube Nespresso",90,"clubes",/NESPRESSO/],["acad","Academia",129,"clubes",/SMART ?FIT|BLUEFIT|BODYTECH|ACADEMIA|TOTALPASS|WELLHUB|GYMPASS/],
["tv","TV por assinatura",120,"tel",/\bSKY\b|CLARO ?TV|VIVO ?(TV|PLAY)|TV ASSINATURA/],["cel","Celular e internet",119.9,"tel",/\bVIVO\b|\bCLARO\b|\bTIM\b|\bOI\b/],
["roblox","Roblox",50,"jogos",/ROBLOX/],["ff","Free Fire / Garena",30,"jogos",/GARENA|FREE ?FIRE/],["jogos","Outras compras em jogos",50,"jogos",/SUPERCELL|EPIC ?GAMES|FORTNITE|MOJANG|MINECRAFT|PLAYSTATION|\bPSN\b|SONY ?INTER|XBOX|NINTENDO|STEAM|VALVE|ACTIVISION|BLIZZARD|RIOT|GOOGLE ?\*? ?PLAY/],
["anuid","Anuidade de cartão",45,"banco",/ANUIDADE/],["tarifa","Tarifas do banco",35,"banco",/TARIFA|PACOTE (DE )?SERV|CESTA (DE )?SERV/],
["seguro","Seguro no cartão ou conta",9.9,"oculta",/SEGURO|PROTECAO|PROTEGE/],["sms","Alerta por SMS",5,"oculta",/\bSMS\b/],["aval","Avaliação emergencial de crédito",15,"oculta",/AVAL.{0,12}EMERG/],["cap","Título de capitalização",50,"oculta",/CAPITALIZA/],["juros","Juros e encargos do cartão",0,"oculta",/JUROS|ROTATIVO|ENCARGO|\bMULTA\b|\bIOF\b/]
,["m365","Microsoft 365",45,"nuvem",/MICROSOFT ?365|MSBILL|MICROSOFT ?\*(?! ?XBOX)/],["gpay","Google (pagamento)",0,"outros",/GOOGLE ?BRASIL ?PAGAM|GOOGLE ?\*|GOOGLE PAYMENT/],["gother","Google: apps, jogos e outros",0,"outros",/$^/]
].map(([id,name,price,cat,re])=>({id,name,price,cat,re}));
const BY=Object.fromEntries(C.map(c=>[c.id,c]));
const SUMS=new Set(["roblox","ff","jogos","juros","tarifa","apple","cel","gother"]);
const GPLAN_V=[9.99,24.99,12.5,48.99,96.99,1209.9],YT_V=[26.9,53.9,16.9,21.9,34.9];
const PRIME_CH={3490:"Paramount+",2990:"Telecine",2450:"Reserva Imovision",1990:"Looke ou Diamond Films+"};
const NEEDS=new Set(["banco","oculta"]);
const num=s=>{if(typeof s==="number")return s;s=String(s).trim();const v=parseFloat(s.includes(",")?s.replace(/\./g,"").replace(",","."):s);return isNaN(v)?0:v};
function linesFromOFX(t){const out=[];for(const m of t.matchAll(/<STMTTRN>([\s\S]*?)(<\/STMTTRN>|(?=<STMTTRN>))/gi)){const b=m[1];const g=k=>(b.match(new RegExp("<"+k+">([^<\\r\\n]*)","i"))||[])[1]||"";{const d=g("DTPOSTED");out.push(`${d?d.slice(6,8)+"/"+d.slice(4,6)+" ":""}${g("NAME")} ${g("MEMO")} ${g("TRNAMT")}`)}}return out}
const mask=t=>String(t).replace(/\b\d{2}[- ]?\d{4,5}[- ]?\d{4}\b/g,"••••").replace(/\b\d{4,}\b/g,"••••");
const NORM=x=>x.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toUpperCase();
const AMT=/-?\d{1,3}(?:\.\d{3})*,\d{2}/;
function isOperator(lines){const U=NORM(lines.join(" "));if(/MINHA ?CLARO|NET SERVICOS|CLARO S\.?A\b|SEU NUMERO VIVO|TELEFONICA BRASIL|SEUS NUMEROS TIM|TIM S\.?A\b/.test(U)&&!/LIMITE DE CREDITO|PAGAMENTO MINIMO|LIMITE DISPONIVEL/.test(U))return true;return /TELEFONICA BRASIL|VIVO TOTAL|SEU NUMERO VIVO|CLARO S\.?A|NET SERVICOS|TIM S\.?A|TIM BRASIL|NOTA FISCAL DE FATURA DE SERVICO DE COMUNICACAO|SERVICOS? DE TELECOMUNICAC|ANATEL/.test(U)&&!/CARTAO DE CREDITO|LIMITE DE CREDITO|PAGAMENTO MINIMO/.test(U)&&!/EXTRATO DE CONTA|EXTRATO CONSOLIDADO|DETALHE DOS MOVIMENTOS|SALDO INICIAL|AGENCIA:?\s*\d{3,}.{0,20}CONTA/.test(U)}
function parseOperator(lines){
  const L=lines.map(r=>({raw:r,u:NORM(r)}));const U=L.map(x=>x.u).join("\n");
  const op=/SEUS NUMEROS TIM|TIM S\.?A\b/.test(U)?"TIM":/TELEFONICA BRASIL|\bVIVO\b/.test(U)?"Vivo":/CLARO|NET SERVICOS/.test(U)?"Claro":/\bTIM\b/.test(U)?"TIM":/\bOI\b|\bNIO\b/.test(U)?"Oi/Nio":"Operadora";
  const first=(re)=>{for(const x of L){const m=x.u.match(re);if(m)return m}return null};
  const amtAfter=(u,label)=>{const i=u.indexOf(label);if(i<0)return null;const m=u.slice(i+label.length).match(AMT);return m?num(m[0]):null};
  let total=null;for(const x of L){for(const lab of["TOTAL A PAGAR","VALOR A PAGAR","TOTAL DA FATURA","VALOR TOTAL DA FATURA"]){const v=amtAfter(x.u,lab);if(v!=null&&v>0){total=v;break}}if(total!=null)break}
  const parts=[];let beta=true,plan="",gb=0,speed=0,usage=[],linesInfo=[],services=[];
  if(op==="Vivo"&&/SUBTOTAL VIVO/.test(U)){beta=false;
    const pr=L.find(x=>/VIVO TOTAL\s*-\s*VIVO TOTAL/.test(x.u));plan=pr?(pr.raw.match(/-\s*(Vivo Total[^\d]*\d*)/i)||[])[1]||"":"";plan=plan.trim();
    const cel=first(/(VIVO POS[^0-9]{0,30}?(\d+)\s?GB)/);if(cel)gb=+cel[2];
    const fb=first(/VIVO FIBRA (\d+)\s?MBPS/);if(fb)speed=+fb[1];
    const tvr=L.find(x=>/VIVO TV [A-Z]/.test(x.u)&&!/SUBTOTAL|DESCONTO/.test(x.u));const tvn=tvr?(tvr.raw.match(/(Vivo TV [A-Za-zÀ-ú]+)/i)||[])[1]:"";
    for(const x of L){const m=x.u.match(/SUBTOTAL VIVO (TV|FIBRA|CELULAR|FIXO|INTERNET)\b/);if(!m)continue;const v=amtAfter(x.u,m[0]);if(v==null)continue;
      const k={TV:"op_tv",FIBRA:"op_fibra",CELULAR:"op_cel",FIXO:"op_fixo",INTERNET:"op_net"}[m[1]];if(parts.some(p=>p.key===k))continue;
      const nm={op_tv:tvn||"TV da Vivo",op_fibra:speed?`Vivo Fibra ${speed} Mega`:"Internet de casa (Vivo Fibra)",op_cel:gb?`Celular Vivo Pós Família ${gb} GB`:"Celular Vivo",op_fixo:"Telefone fixo Vivo",op_net:"Internet Vivo"}[k];
      parts.push({key:k,name:nm,price:v,s:x.raw.replace(/\s+/g," ").trim().slice(0,60)})}
    const um=first(/DADOS CONSUMIDOS GB\s+((?:\d+[.,]\d+\s*){2,})/);if(um)usage=um[1].trim().split(/\s+/).map(num).filter(v=>v>=0);
    let cur=null;for(const x of L){const nm=x.raw.match(/SEU N[UÚ]MERO VIVO:?\s*([\d\- ]+)/i);if(nm){cur={tail:nm[1].replace(/\D/g,"").slice(-4),gb:null};linesInfo.push(cur);continue}
      if(cur&&cur.gb===null&&/FRANQUIA DE INTERNET/.test(x.u)){const vals=[...x.u.matchAll(/(\d+[.,]\d+)\s?(GB|MB)/g)];if(!vals.length)cur.gb=0;else{const last=vals[vals.length-1];let q=num(last[1]);if(last[2]==="MB")q=q/1024;cur.gb=vals.length===1&&/^\s*FRANQUIA DE INTERNET\s+\d/.test(x.u)?0:q}}}
    let inS=false;for(const x of L){if(/SERVICOS DIGITAIS INCLUSOS/.test(x.u)){inS=true;continue}if(inS){if(/SUBTOTAL|SEU NUMERO|PLANO CONTRATADO|BONIFICA|OUTROS LANCAMENTOS/.test(x.u)){inS=false;continue}const n=x.raw.trim().split(/\s{2,}/)[0];if(n&&/\s-\s+-/.test(x.raw)&&/^[A-Za-zÀ-ú0-9+ .']{2,30}$/.test(n)&&!/PERIODO|INCLUSO|TELEFONICA|SERVI[CÇ]O DIGITAL|SERVI[CÇ]OS DIGITAIS|^VIVO|DESCONTO|B[OÔ]NUS/i.test(n)&&!services.includes(n))services.push(n)}}
  }else if(op==="TIM"&&/TOTAL GERAL/.test(U)){beta=false;
    total=null;for(const x of L){const v=amtAfter(x.u,"TOTAL GERAL");if(v!=null&&v>0){total=v;break}}
    const pr=L.find(x=>/TIM (CONTROLE|BLACK|POS)/.test(x.u)&&/\(/.test(x.raw))||L.find(x=>/TIM (CONTROLE|BLACK|POS)/.test(x.u));
    plan=pr?((pr.raw.match(/(TIM\s+(?:Controle|Black|P[óo]s)[A-Za-zÀ-ú ]*?(?:\s\d+(?:\s\d)?)?)(?=\s*\(|\s{2,}|\s+\d{1,3},\d{2}|$)/i)||[])[1]||""):"";plan=plan.replace(/\s+/g," ").trim();
    const ph=first(/\b\d{2}\s?9?\d{4}-?(\d{4})\s+TIM\b/);const tail=ph?ph[1]:"";
    const g=first(/(\d+(?:[.,]\d+)?)\s?GB\s+INTERNET/);if(g)gb=num(g[1].includes(",")?g[1]:g[1]+",00");
    for(const x of L){if(!/INCLUID/.test(x.u)||/INTERNET|MINUTOS|DDD|SMS/.test(x.u))continue;const n=x.raw.replace(/^\s*\d+\s+/,"").split(/\s+-\s|\s{2,}|\s\d{2}\/\d{2}/)[0].trim();if(n&&n.length<=30&&!services.includes(n))services.push(n)}
    linesInfo=[];var ptail=tail;
    if(total!=null)parts.push({key:"op_cel"+(tail?"_"+tail:""),name:(plan||"Plano TIM")+(tail?` · final ${tail}`:""),price:total,s:"Total geral da conta TIM"});
    var acct=tail?"TIM"+tail:"";
  }else if(op==="Claro"&&/TOTAL (INTERNET|CELULAR|TV|FIXO|TELEFONE)/.test(U)){beta=false;
    total=null;for(const x of L){for(const lab of["VALOR TOTAL","TOTAL A PAGAR","VALOR A PAGAR"]){const v=amtAfter(x.u,lab);if(v!=null&&v>0){total=v;break}}if(total!=null)break}
    const sp=first(/(\d{2,4})\s?MEGA/);if(sp)speed=+sp[1];const g=first(/(\d+)\s?GB/);if(g)gb=+g[1];
    const seen={};for(const x of L){const m=x.u.match(/^\s*TOTAL (INTERNET|CELULAR|TV|FIXO|TELEFONE)\b/);if(!m||seen[m[1]])continue;const v=amtAfter(x.u,m[0].trim());if(v==null)continue;seen[m[1]]=1;
      const k={INTERNET:"op_fibra",CELULAR:"op_cel",TV:"op_tv",FIXO:"op_fixo",TELEFONE:"op_fixo"}[m[1]];
      const nm={op_fibra:speed?`Claro Fibra ${speed} Mega`:"Internet de casa (Claro)",op_cel:gb?`Celular Claro ${gb} GB`:"Celular Claro",op_tv:"TV Claro",op_fixo:"Telefone fixo Claro"}[k];
      parts.push({key:k,name:nm,price:v,s:x.raw.replace(/\s+/g," ").trim().slice(0,60)})}
    if(/SEM FIDELIZACAO/.test(U))plan=(plan?plan+" · ":"")+"sem fidelidade";
  }else{
    for(const x of L){if(/\bSUBTOTAL\b|\bTOTAL\b|ICMS|PIS|COFINS|FUST|FUNTTEL|TRIBUT|IMPOSTO|MULTA|JUROS|VENCIMENTO|PAGAMENTO/.test(x.u))continue;
      if(!/PLANO|\bPOS\b|CONTROLE|BLACK|FIBRA|ULTRAFIBRA|BANDA LARGA|INTERNET|\bTV\b|MULTI|COMBO|DEPENDENTE|LINHA ADICIONAL|SERVICOS? (ADICIONAIS|DIGITAIS)|PACOTE|DESCONTO/.test(x.u))continue;
      const m=x.u.match(AMT);if(!m)continue;const v=num(m[0]);if(!v||Math.abs(v)>2000)continue;
      const cat=/\bTV\b/.test(x.u)?"op_tv":/FIBRA|BANDA LARGA|INTERNET FIXA|ULTRAFIBRA/.test(x.u)?"op_fibra":/DESCONTO/.test(x.u)?"op_desc":/PLANO|\bPOS\b|CONTROLE|BLACK|DEPENDENTE|LINHA/.test(x.u)?"op_cel":"op_x";
      const key=cat+"_"+parts.length;const t=x.raw.replace(/\s+/g," ").trim();parts.push({key,name:t.replace(AMT,"").replace(/R\$/g,"").trim().slice(0,48)||"Item da conta",price:v,s:t.slice(0,60)})}
    const g=first(/(\d{2,3})\s?GB/);if(g)gb=+g[1];const sp=first(/(\d{3,4})\s?(MEGA|MBPS|MB\b)/);if(sp)speed=+sp[1];
    const um=[...U.matchAll(/(\d+[.,]\d+)\s?GB\s*(UTILIZAD|CONSUMID)/g)].map(m=>num(m[1]));if(um.length)usage=um;
  }
  const promos=[];{const yr=(U.match(/\d{2}\/\d{2}\/(20\d{2})/)||[])[1];const pe=(U.match(/(\d{2})\/(\d{2})\s+A\s+(\d{2})\/(\d{2})/)||[]);
    for(const x0 of L){const x={...x0,u:x0.u.replace(/[\u2212\u2013]/g,"-")};if(!/DESCONTO|PROMO|BONUS/.test(x.u)||/DESCONTO\(S\)|TOTAL|ICMS|FRANQUIA\(S\)/.test(x.u))continue;const m=x.u.replace(/\d{2}\/\d{2}\s+A\s+\d{2}\/\d{2}/g," ").replace(/\d{2}\/\d{2}\/\d{4}/g," ").match(/\b(\d{1,2})\s?(?:\/|DE)\s?(3|6|12|18|24)\b/);const d=(x.u.match(/-\s?\d{1,3}(?:\.\d{3})*,\d{2}/)||[])[0];if(!m||!d||+m[1]>+m[2]||+m[1]<1)continue;
      let end=null;if(yr&&pe[3]){const dt=new Date(+yr,+pe[4]-1,+pe[3]);if(+pe[4]<+pe[2])dt.setFullYear(+yr+(+pe[2]===12&&+pe[4]===1?1:0));dt.setMonth(dt.getMonth()+(+m[2]-+m[1]));end=dt.toISOString().slice(0,10)}
      const pl=L.find(y=>y!==x0&&/PLANO|CONTROLE|POS|FAMILIA|BLACK/.test(y.u)&&AMT.test(y.u)&&!/DESCONTO|TOTAL/.test(y.u));const fa=pl?[...pl.u.matchAll(new RegExp(AMT.source,"g"))]:[];
      promos.push({tail:typeof ptail!=="undefined"?ptail:"",i:+m[1],n:+m[2],disc:Math.abs(num(d.replace(/\s/g,""))),full:null,end});if(promos.length>=4)break}}
  const sum=parts.reduce((a,p)=>a+p.price,0);const ok=total!=null&&Math.abs(sum-total)<=0.05;promos.forEach(p=>{const b=total!=null?total:sum;if(b>0)p.full=+(b+p.disc).toFixed(2)});
  return{op,plan,total,parts,sum,ok,beta,gb,speed,usage,lines:linesInfo.length||null,linesInfo,services:services.slice(0,14),promos,acct:typeof acct!=="undefined"?acct:""};
}
let lastUnknown=[];
function isExtrato(lines){const U=NORM(lines.join(" "));return !/INSS|PREVIDENCIA SOCIAL|BENEFICIO PREVIDENC|HISCRE|DEMONSTRATIVO DE PAGAMENTO|HOLERITE|CONTRACHEQUE/.test(U)&&/EXTRATO|SALDO ANTERIOR|SALDO DO DIA|SALDO DISPONIVEL|CONTA CORRENTE|LANCAMENTOS DA CONTA/.test(U)&&!/FATURA DO CARTAO|LIMITE DE CREDITO|PAGAMENTO MINIMO|TOTAL DA FATURA|VENCIMENTO DA FATURA/.test(U)&&!(/CARTAO DE CREDITO/.test(U)&&!/AGENCIA|EXTRATO DE|CONTA CORRENTE/.test(U))}
function parseExtrato(lines){const ext={};const pix={};const auto=[];const slug=t=>NORM(t).replace(/[^A-Z0-9]+/g,"_").replace(/^_|_$/g,"").slice(0,24).toLowerCase();
  const debitLines=[];const AMG=/-?\d{1,3}(?:\.\d{3})*,\d{2}\s?(D|C|-)?/g;
  /* juntar linhas: no Santander o nome vem na linha de baixo e juros/IOF vêm sem data */
  const rows=[];let cur=null,date="",stop=false;const meta={};let holder="";
  const LN=lines.map(r=>r.replace(/-\s*R\$\s*/g,"-").replace(/R\$\s*/g,""));const WD=/^\s*(SEGUNDA|TERCA|QUARTA|QUINTA|SEXTA|SABADO|DOMINGO)\b/;let pend="",prevHdr=false;
  const isDated=x=>/^\s*\d{2}\/\d{2}(\/\d{2,4})?\s/.test(NORM(x||""));
  for(let ix=0;ix<LN.length;ix++){const raw=LN[ix];const L=NORM(raw);if(!L.trim())continue;
    if(!holder){const hm=L.match(/(?:NOME|TITULAR):?\s+([A-Z][A-Z ]{3,})/);if(hm)holder=hm[1].trim()}
    if(!meta.taxa){const m=L.match(/LIMITE DA CONTA.*?\d{2}\/\d{2}\/\d{2,4}\s+\d{2}\/\d{2}\/\d{2,4}\s+(\d+,\d{2})/);if(m)meta.taxa=num(m[1])}
    if(!meta.cet){const m=L.match(/CET[^0-9]*?(\d+,\d{2})\s*%\s*A\.?A/);if(m)meta.cet=num(m[1])}
    {const m=L.match(/SALDO (?:DE CONTA CORRENTE )?EM \d{2}\/\d{2}\s+([\d.]+,\d{2})(-)?/);if(m&&m[2])meta.neg=num(m[1]);else if(m&&rows.length)meta.neg=0}
    if(prevHdr){const am=[...L.matchAll(/(-?)[\d.]+,\d{2}/g)];if(am.length){const last=am[am.length-1];meta.neg=last[1]?num(last[0].replace("-","")):0}prevHdr=false}
    if(/SALDO FINAL/.test(L)&&!/\d,\d{2}/.test(L)){prevHdr=true;continue}
    if(rows.length&&!/^\s*\d{2}\/\d{2}/.test(L)&&!/\d,\d{2}/.test(L)&&/SALDOS POR PER|CREDITOS CONTRATADOS|POUPAN|PACOTE DE SERVI|INVESTIMENTOS/.test(L)){stop=true}
    if(rows.length&&/^\s*TOTAL\b/.test(L)){stop=true}
    if(stop)continue;
    if(WD.test(L)||/DETALHE DOS MOVIMENTOS|^\s*DATA\s+(DESCRI|HISTOR)/.test(L))continue;
    const dm=L.match(/^\s*(\d{2}\/\d{2})(\/\d{2,4})?\s/);const hasAmt=/\d,\d{2}/.test(L);
    if(dm){const rest=L.replace(/^\s*\d{2}\/\d{2}(\/\d{2,4})?/,"");const own=/[A-Z]{3}/.test(rest);if(pend&&own){if(cur&&!cur.cont)cur.cont=pend;pend=""}date=dm[1];cur={date,raw:(pend?date+" "+pend+" "+raw.trim().replace(/^\s*\d{2}\/\d{2}(\/\d{2,4})?/,""):raw.trim()),cont:""};pend="";rows.push(cur);continue}
    if(!/[A-Z]{3}/.test(L))continue;
    if(!hasAmt){let nx=ix+1;while(nx<LN.length&&!NORM(LN[nx]).trim())nx++;
      if(isDated(LN[nx])&&!/^\s*PERIODO/.test(L)){pend=raw.trim();continue}
      if(cur&&!cur.cont&&!/^\s*PERIODO|^\s*SALDO/.test(L))cur.cont=raw.trim();continue}
    if(!cur)continue;
    if(!/^\s*PERIODO/.test(L)){cur={date,raw:date+" "+raw.trim(),cont:""};rows.push(cur)}}
  const clean=t=>t.replace(/^\s*\d{2}\/\d{2}(\/\d{2,4})?/,"").replace(/-?\d{1,3}(?:\.\d{3})*,\d{2}\s?[DC-]?/g,"").replace(/\b\d{5,}\b/g,"").replace(/\s[DC]\b/g,"").replace(/\s+-(\s+-)*\s*$/,"").replace(/\s+/g," ").trim();
  for(const r of rows){const L=NORM(r.raw);const am=[...L.matchAll(AMG)];if(!am.length)continue;
    if(/RECEBID|SALARIO|PROVENTO|RENDIMENTO|ESTORNO|DEVOLUC|CREDITO EM CONTA|DEPOSITO|RESGATE|^\s*\d{2}\/\d{2}\s+SALDO/.test(L))continue;
    /* tudo que sai sozinho da conta: débito automático, Pix automático e prestações debitadas pelo banco */
    {const FIN=/CREDITO IMOBILIARIO|PREST(ACAO)? CR|FINANCIAMENTO|CONSORCIO|EMPRESTIMO|PARCELA (DE )?CREDITO/;
     if(/DEB(ITO)?\.? ?AUT|DEBITO AUTOMATICO|PIX AUTOMATICO/.test(L)||FIN.test(L)){const v0=Math.abs(num(am[0][0].replace(/\s?[DC-]$/,"")));
      if(v0){const fin=FIN.test(L),fat=!fin&&/CART|FAT/.test(L);const tel=!fat&&/VIVO|CLARO|\bTIM\b|\bOI\b|TELEFON|CELULAR/.test(NORM(r.raw+" "+r.cont));
        const base=clean(r.raw),c2=clean(r.cont);const U2=NORM(r.raw+" "+r.cont);const band=(U2.match(/\b(VISA|MASTER(?:CARD)?|ELO|AMEX|HIPERCARD)\b/)||[])[1];
        const who=fat?`Fatura do cartão${band?" "+band.charAt(0)+band.slice(1).toLowerCase().replace("card",""):""}${c2?` · ${c2.replace(/\s*\(.*$/,"").replace(/^banco\s+/i,"")}`:""}`:fin?(/IMOBILIARIO|CR IM/.test(U2)?"Financiamento imobiliário":/CONSORCIO/.test(U2)?"Consórcio":/EMPRESTIMO/.test(U2)?"Empréstimo":"Prestação de crédito"):(c2||base.replace(/d[eé]b(ito)?\.?\s*aut(om[aá]tico)?\.?|pix autom[aá]tico( enviado)?/ig,"").trim());
        auto.push({d:+r.date.slice(0,2),tipo:/PIX AUTOMATICO/.test(L)?"Pix automático":fin?"Prestação debitada pelo banco":"Débito automático",who:(mask(who)||"Sem nome").slice(0,48),v:v0,k:fat?"fatura":fin?"fixo":tel?"tel":"var"})}}}
    if(/GASTOS? (COM )?CARTAO|FAT(URA)?\.? ?CART|PAGTO? (DE )?CART|PAGAMENTO (DE )?FATURA|CREDITO IMOBILIARIO|PREST(ACAO)? CR|FINANCIAMENTO|APLICACAO|INVEST/.test(L))continue;
    const tok=am[0][0];const v=Math.abs(num(tok.replace(/\s?[DC-]$/,"")));if(!v)continue;
    const isDeb=/-\d|\sD$|-$/.test(tok)||/DEB|PAGAMENTO|PAGTO|PIX ENVIADO|PIX AUTOMATICO|PIX TRANSF|TARIFA|COMPRA|SEGURO|CAPITALIZ|JUROS|IOF/.test(L);if(!isDeb)continue;
    const keep1=t=>{let i=0;return t.replace(/-?\d{1,3}(?:\.\d{3})*,\d{2}\s?[DC-]?/g,m=>i++?"":m)};const full=(keep1(r.raw)+" "+r.cont).trim();
    const juros=/JUROS|IOF|ENCARGOS|ADIANT\w* A DEPOSITANTE/.test(L);
    if(!juros&&v>5000)continue;
    const tarifa=/TARIFA|PACOTE (DE )?SERV|CESTA/.test(L);if(!juros&&!tarifa){debitLines.push(full);if(Object.keys(detect([full])).length)continue}
    const desc=clean(r.raw),cont=clean(r.cont);const D=NORM(desc);const s1=mask(full.replace(/\s+/g," ").trim().slice(0,80));
    const put=(k,name,cat,val,add)=>{const e=ext[k]||(ext[k]={name,cat,v:0,n:0,s:s1,sum:0,mo:{},ls:[]});if(e.ls&&e.ls.length<15)e.ls.push({t:(desc+" "+cont).trim(),v:val});e.n++;e.mo[r.date.slice(3,5)]=1;if(add){e.sum+=val;e.v=e.sum/Object.keys(e.mo).length}else e.v=Math.max(e.v,val)};
    if(juros)put("ext_juros","Juros e IOF do cheque especial","juros",v,true);
    else if(/MENSALIDADE|PACOTE (DE )?SERV|CESTA/.test(D))put("ext_tarifa","Tarifa do pacote do banco","banco",v,true);
    else if(/TARIFA/.test(D))put("ext_taravul","Tarifas avulsas do banco","banco",v,true);
    else if(/SEGURO/.test(D))put("ext_seg_"+slug(cont||D.replace(/.*SEGURO/,"SEGURO")),"Seguro no extrato: "+mask(cont||desc).slice(0,30),"oculta",v,false);
    else if(/CAPITALIZ/.test(D))put("ext_cap","Título de capitalização (extrato)","oculta",v,false);
    else if(/DEB(ITO)?\.? ?AUT|DEBITO AUTOMATICO|\bDA\b/.test(D)){const m=(cont||desc.replace(/d[eé]b(ito)?\.?\s*aut(om[aá]tico)?\.?/i,"")).replace(/^[\s\-:.]+|[\s\-]+$/g,"").trim();const tel=/VIVO|CLARO|\bTIM\b|\bOI\b|NET SERV|TELEFON|CELULAR/.test(NORM(desc+" "+cont));
      put(tel?"ext_tel":"ext_da_"+slug(m||"debito"),tel?`Conta de telefone em débito automático (${mask(m)||"operadora"})`:"Débito automático: "+(mask(m)||"sem nome").slice(0,30),tel?"tel":"outros",v,false)}
    else if(/PIX AUTOMATICO/.test(D)){const nm=(cont||desc.replace(/pix autom[aá]tico( enviado)?/i,"")).replace(/^[\s\-:]+|[\s\-]+$/g,"").trim();put("ext_pixa_"+slug(nm||"pix"),"Pix automático: "+(mask(nm)||"sem nome").slice(0,30),"outros",v,false)}
    else if(/BOLETO|TITULO|PAGTO|PAGAMENTO/.test(D)&&!/CARTAO|FATURA|PIX/.test(D)){const nm=(cont||desc).replace(/pagamento de|pag(amen)?to\.?|boleto|t[ií]tulo|\bde\b/gi," ").replace(/\s+/g," ").trim();put("ext_bol_"+slug(nm||"boleto"),"Boleto: "+(mask(nm)||"sem nome").slice(0,30),"oculta",v,false)}
    else if(/PIX/.test(D)){const who=(cont||desc.replace(/pix\s*(enviado|transf\w*|pagamento|-)?/i,"")).replace(/^\s*(REM|DES):\s*/i,"").replace(/^[\s\-:]+/,"").trim();const hw=holder.split(" ").slice(0,2).join(" ");if(hw&&NORM(who).startsWith(hw))continue;const k=slug(who)+"_"+Math.round(v*100);(pix[k]=pix[k]||{who,v,n:0,s:s1}).n++}}
  for(const[k,p]of Object.entries(pix))if(p.n>=2)ext["ext_pix_"+k]={name:`Pix repetido: ${mask(p.who).slice(0,26)||"sem nome"}`,cat:"outros",v:p.v,n:p.n,s:p.s};
  for(const e of Object.values(ext)){e.v=+e.v.toFixed(2);delete e.sum;e.months=Object.keys(e.mo||{}).length;delete e.mo}
  if(ext.ext_juros)ext.ext_juros.meta=meta;
  return{ext,debitLines,auto}}
function detect(lines){
  const found={};lastUnknown=[];
  for(const raw of lines){
    const L=raw.normalize("NFD").replace(/[̀-ͯ]/g,"").toUpperCase();
    if(/\bPAGAMENTOS?\b|\bTOTAL\b|\bSALDO\b|\bLIMITE\b|VENCIMENTO|MINIMO|MAXIMO|%|\bCET\b|TAXA|A\.M\.|AO MES|AO ANO|SIMULA|PARCELE|PARCELAMENTO DA FATURA|\bSE (VOCE|PAGAR|OPTAR)|PROXIMA|FUTURA|EXEMPLO|COM E SEM JUROS|CONSOLIDADO|OBRIGACOES|RESUMO|HISTORICO|ANTERIOR|CREDITOS|DESPESAS\/DEBITOS/.test(L))continue;
    const am=[...L.matchAll(/-?\d{1,3}(?:\.\d{3})*,\d{2}|-?\d+\.\d{2}\b/g)];if(!am.length)continue;
    const v=Math.abs(num(am[am.length-1][0]));if(!v||v>5000)continue;
    let c=C.find(c=>c.re.test(L));if(!c){if(/^\s*\d{2}\/\d{2}/.test(L)&&lastUnknown.length<40)lastUnknown.push(mask(raw.replace(/\s+/g," ").trim().slice(0,70)));continue}
    if(NEEDS.has(c.cat)&&!/(^|\s)\d{2}\/\d{2}(\/\d{2,4})?\b|\d{4}-\d{2}-\d{2}/.test(L))continue;
    const dt=(L.match(/^\s*(\d{2}\/\d{2}|\d{2} ?(?:JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ))/)||[])[1]||"";let gv=false;if(c.id==="gpay"){const near=(arr)=>arr.some(x=>Math.abs(x-v)<0.02);c=BY[near(GPLAN_V)?"gplan":near(YT_V)?"ytp":"gother"];gv=c.id!=="gother"}
    let cid=c.id;if(cid==="primech"){cid="primech_"+Math.round(v*100);ensureDyn(cid);c=BY[cid]}
    const f=found[cid]||(found[cid]={v:0,n:1,a:{},s:raw.replace(/\s+/g," ").trim().slice(0,70),ls:[]});if(f.ls&&f.ls.length<15)f.ls.push({t:raw.replace(/\s+/g," ").trim().slice(0,80),v});if(SUMS.has(cid)){f.v+=v}else{const k=v.toFixed(2);const ds=f.a[k]||(f.a[k]=[]);if(dt&&!ds.includes(dt))ds.push(dt);f.v=Math.max(f.v,v);f.n=Math.max(1,...Object.values(f.a).map(x=>x.length))}
    if(dt&&!f.d){const dd=parseInt(dt,10);if(dd>=1&&dd<=31)f.d=dd}
    if(gv&&f.s&&!/pelo valor/.test(f.s))f.s+=" · identificado pelo valor";
  }
  return found;
}

/* ---- adaptador: resultado do Essencial → formato que o app revisa (o mesmo da leitura por IA) ---- */
function ensureDyn(id){if(BY[id])return;const c=+String(id).split("_")[1]||0,g=PRIME_CH[c];BY[id]={id,name:g?"Canal do Prime Video ("+g+")":"Canal do Prime Video",price:c/100,cat:"video",re:/$^/}}
const ASSCAT=new Set(["video","musica","ia","nuvem","clubes","jogos","tel"]);
const r2=v=>Math.round((+v||0)*100)/100;
function catGasto(u){return /SUPERMERC|MERCADO|ATACAD|ASSAI|CARREFOUR|PAO DE ACUCAR|HORTIFRUTI|SACOLAO|EXTRA |DIA %|OXXO/.test(u)?"mercado":/IFOOD|RESTAUR|LANCHON|PADARIA|PIZZ|BURGER|MC ?DONALD|OUTBACK|CAFE|BAR |RAPPI|SUSHI|CHURRASC/.test(u)?"restaurantes":/UBER|99 ?(APP|POP|TAXI)|POSTO|SHELL|IPIRANGA|PETROBRAS|COMBUST|PEDAGIO|SEM PARAR|CONECTCAR|ESTACION|ZUL ?DIGITAL/.test(u)?"transporte":/DROGA|FARMA|RAIA|PANVEL|PACHECO|CLINIC|LABORAT|HOSPITAL|ODONTO|MEDIC|DENTIST/.test(u)?"saude":/AMAZON|MERCADO ?LIVRE|MERCADOLIVRE|MAGALU|MAGAZINE|SHOPEE|AMERICANAS|SHEIN|ALIEXPRESS|RENNER|RIACHUELO|C&A|CENTAURO|NETSHOES|ZARA/.test(u)?"compras":/LEROY|TELHA|CASA ?SHOW|TOK ?STOK|CAMICADO|ELETRO|MADEIRA/.test(u)?"casa":/CINEMA|INGRESSO|SYMPLA|TEATRO|SHOW|PARQUE|VIAGEM|HOTEL|AIRBNB|BOOKING|DECOLAR|LATAM|GOL |AZUL /.test(u)?"lazer":/ESCOLA|COLEGIO|FACULD|CURSO|LIVRARIA|UDEMY|ALURA/.test(u)?"educacao":"outros"}
const IGN=/\bPAGAMENTOS?\b|\bTOTAL\b|\bSALDO\b|\bLIMITE\b|VENCIMENTO|MINIMO|MAXIMO|\bCET\b|TAXA|A\.M\.|AO MES|AO ANO|SIMULA|PARCELE|PARCELAMENTO DA FATURA|PROXIMA|FUTURA|EXEMPLO|CONSOLIDADO|RESUMO|HISTORICO|ANTERIOR|ESTORNO|CREDITO|DEVOLUC|ANUIDADE|JUROS|IOF|ENCARGO|MULTA/;
function comprasCartao(lines){const gastos=[],parc=[];
  for(const raw of lines){const u=NORM(raw);if(!/^\s*\d{2}[\/ ](\d{2}|JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)/.test(u)||IGN.test(u))continue;
    const am=[...u.matchAll(/-?\d{1,3}(?:\.\d{3})*,\d{2}/g)];if(!am.length)continue;const vt=am[am.length-1][0];if(vt.startsWith("-"))continue;const v=num(vt);if(!v||v>20000)continue;
    let desc=raw.replace(/^\s*\d{2}[\/ ]\S+/,"").replace(/-?\d{1,3}(?:\.\d{3})*,\d{2}/g,"").replace(/R\$/g,"").replace(/\s+/g," ").trim();
    const ub=u.replace(/^\s*\d{2}[\/ ]\S+/,"");const pm=ub.match(/(?:PARC(?:ELA)?\.?\s*)?\b(\d{1,2})\s?(?:\/|DE)\s?(\d{1,2})\b(?!\/)/);
    if(pm&&+pm[2]>1&&+pm[1]>=1&&+pm[1]<=+pm[2]&&+pm[2]<=48&&!/^\s*\d{2}\/\d{2}\s*$/.test(pm[0])){const at=+pm[1],tt=+pm[2];const nm=desc.replace(/(?:PARC(?:ELA)?\.?\s*)?\b\d{1,2}\s?(?:\/|DE)\s?\d{1,2}\b/i,"").trim().slice(0,40)||"Compra parcelada";
      parc.push({nome:mask(nm),tipo:"cartao",parcela:r2(v),parcelas_restantes:tt-at,saldo:r2(v*(tt-at)),juros:0});continue}
    if(desc.length<2)continue;const sc=C.find(c=>c.re.test(u));gastos.push({descricao:mask(desc).slice(0,60),valor:r2(v),categoria:sc&&(ASSCAT.has(sc.cat)||sc.id==="m365"||sc.id==="apple")?"assinaturas":catGasto(u)})}
  return {gastos:gastos.slice(0,200),parc}}
function entradasExtrato(lines){const out={};for(const raw of lines){const u=NORM(raw);if(!/SALARIO|PROVENTO|PRO ?LABORE|PAGTO SAL|FOLHA|APOSENT|BENEFICIO INSS|INSS BENEF|PENSAO|ALUGUEL RECEB|CRED(ITO)? SAL/.test(u))continue;
    const am=[...u.matchAll(/\d{1,3}(?:\.\d{3})*,\d{2}/g)];if(!am.length)continue;const v=num(am[0][0]);if(!v)continue;const d=(u.match(/^\s*(\d{2})\//)||[])[1];
    const nome=/APOSENT|INSS|BENEFICIO/.test(u)?"Aposentadoria ou benefício":/PRO ?LABORE/.test(u)?"Pró-labore":/ALUGUEL/.test(u)?"Aluguel recebido":/PENSAO/.test(u)?"Pensão":"Salário";
    const k=nome;if(!out[k]||v>out[k].valor)out[k]={nome,tipo:"entrada",grupo:"entradas",valor:r2(v),dia:d?+d:0}}return Object.values(out)}
function assDeFound(found){const ass=[],contas=[],out={};
  for(const[id,f]of Object.entries(found)){const c=BY[id]||{name:id,cat:"outros"};const v=r2(f.v);if(!v)continue;
    if(id==="anuid"){out.anuidade={banco:"",valor_ano:r2(v*12)};continue}
    if(id==="tarifa"){out.tarifa=v;continue}
    if(id==="juros"||id==="gother"||id==="gpay")continue;
    if(id==="cel"){contas.push({nome:"Celular e internet",tipo:"saida",grupo:"casa",valor:v,dia:f.d||0});continue}
    if(c.cat==="oculta"){contas.push({nome:c.name,tipo:"saida",grupo:"outros",valor:v,dia:f.d||0});continue}
    if(ASSCAT.has(c.cat)||id==="m365"||id==="apple")ass.push({nome:c.name,valor:v,ciclo:"mensal",dia:f.d||0})}
  return {ass,contas,...out}}
const grupoDe=(nome,g)=>{if(g!=="outros")return g;const u=NORM(nome);return /SABESP|SANEP|CEDAE|COPASA|EMBASA|COMPESA|ENEL|CPFL|LIGHT|CEMIG|COPEL|CELESC|COELBA|ENERGISA|EQUATORIAL|NEOENERGIA|COMGAS|NATURGY|ULTRAGAZ|AGUA|ENERGIA|\bLUZ\b|\bGAS\b|CONDOMIN|ALUGUEL|IPTU/.test(u)?"casa":/ESCOLA|COLEGIO|FACULD|EDUCAC|CURSO/.test(u)?"filhos":/UNIMED|AMIL|SULAMERICA|BRADESCO SAUDE|HAPVIDA|NOTREDAME|PORTO SAUDE|PLANO DE SAUDE|ODONTO/.test(u)?"saude":/SEGURO AUTO|DETRAN|IPVA|ESTACION/.test(u)?"transporte":g};
function gfLeitorLocal(texto){
  let lines=String(texto||"").split(/\r?\n/);
  if(/<OFX>|<STMTTRN>/i.test(texto))lines=linesFromOFX(texto);
  lines=lines.map(x=>x.replace(/ /g," ")).filter(x=>x.trim());
  const U=NORM(lines.join(" "));
  const J={documento:"outro",contas:[],assinaturas:[],dividas:[],gastos:[]};
  if(/FGTS/.test(U)&&/(SALDO|DEPOSITO)/.test(U)&&!/CARTAO DE CREDITO/.test(U)){J.documento="extrato_fgts";
    let best=0;for(const raw of lines){const u=NORM(raw);if(/SALDO (TOTAL|DISPONIVEL|PARA FINS|ATUAL|FINAL)|VALOR PARA FINS RESCISORIOS|SALDO DA CONTA/.test(u)){const am=[...u.matchAll(/\d{1,3}(?:\.\d{3})*,\d{2}/g)];if(am.length)best=Math.max(best,num(am[am.length-1][0]))}}
    if(best)J.fgts={saldo:best};return J}
  if(isOperator(lines)){J.documento="conta_telefone";const p=parseOperator(lines);const tot=r2(p.total!=null?p.total:p.sum);
    J.operadora={nome:p.op,plano:p.plan||"",valor_mes:tot,servicos_inclusos:(p.services||[]).map(s=>typeof s==="string"?s:(s.name||s.n||"")).filter(Boolean)};
    if(tot>0)J.contas.push({nome:"Conta "+p.op+(p.plan?" ("+p.plan+")":""),tipo:"saida",grupo:"casa",valor:tot,dia:0});
    return J}
  if(isExtrato(lines)){J.documento="extrato_banco";const r=parseExtrato(lines);
    const seen=new Set();
    (r.auto||[]).forEach(a=>{const k=NORM(a.who)+"|"+a.v;if(seen.has(k))return;seen.add(k);
      const grupo=a.k==="fatura"?"cartoes":a.k==="tel"?"casa":a.k==="fixo"?(/IMOBILI/.test(NORM(a.who))?"casa":"outros"):"outros";
      if(a.k==="fixo"&&/EMPRESTIMO|PRESTACAO DE CREDITO/.test(NORM(a.who))){J.dividas.push({nome:a.who,tipo:"emprestimo",parcela:r2(a.v),parcelas_restantes:0,saldo:0,juros:0});return}
      J.contas.push({nome:a.who,tipo:"saida",grupo,valor:r2(a.v),dia:a.d||0})});
    for(const[k,e]of Object.entries(r.ext||{})){if(k==="ext_juros"){const m=e.meta||{};if(m.neg||e.v){J.dividas.push({nome:"Cheque especial",tipo:"cheque",parcela:0,parcelas_restantes:0,saldo:r2(m.neg||0),juros:+m.taxa||0})}continue}
      if(k==="ext_tarifa"){J.banco={nome:"",tarifa_pacote_mes:r2(e.v)};continue}if(k==="ext_taravul")continue;
      if(k.startsWith("ext_bol_")&&(e.n||1)<2)continue;
      const nm=e.name.replace(/^(Débito automático|Pix automático|Pix repetido|Boleto): /,"");if([...seen].some(s=>s.startsWith(NORM(nm))))continue;
      J.contas.push({nome:nm,tipo:"saida",grupo:e.cat==="tel"?"casa":"outros",valor:r2(e.v),dia:0})}
    const fa=assDeFound(detect(r.debitLines||[]));J.assinaturas=fa.ass;const temTel=J.contas.some(c=>/VIVO|CLARO|\bTIM\b|\bOI\b|TELEF|CELULAR/.test(NORM(c.nome)));J.contas.push(...fa.contas.filter(c=>!(temTel&&c.nome==="Celular e internet")));J.contas.forEach(c=>{c.grupo=grupoDe(c.nome,c.grupo)});
    J.contas.push(...entradasExtrato(lines));
    const bn=(U.match(/\b(ITAU|BRADESCO|SANTANDER|BANCO DO BRASIL|CAIXA|NUBANK|INTER|C6|SAFRA|SICOOB|SICREDI|BTG|ORIGINAL|NEON|PAGBANK|MERCADO PAGO)\b/)||[])[1];
    if(bn){J.banco=J.banco||{nome:"",tarifa_pacote_mes:0};J.banco.nome=bn.charAt(0)+bn.slice(1).toLowerCase()}
    return J}
  J.documento="fatura_cartao";const fa=assDeFound(detect(lines));J.assinaturas=fa.ass;J.contas.push(...fa.contas);if(fa.anuidade)J.anuidade=fa.anuidade;
  const bn=(U.match(/\b(ITAU|BRADESCO|SANTANDER|BANCO DO BRASIL|CAIXA|NUBANK|INTER|C6|SAFRA|XP|BTG|MERCADO PAGO|PICPAY|PORTO|NEON|WILL|PAN)\b/)||[])[1];
  if(bn||fa.tarifa)J.banco={nome:bn?bn.charAt(0)+bn.slice(1).toLowerCase():"",tarifa_pacote_mes:fa.tarifa||0};
  if(J.anuidade&&bn)J.anuidade.banco=J.banco.nome;
  const cc=comprasCartao(lines);J.gastos=cc.gastos;J.dividas=cc.parc;
  return J}
window.gfLeitorLocal=gfLeitorLocal;window.gfComprasCartao=comprasCartao;

})();
