// Testa netlify/functions/ler.mjs com fetch simulado (stub de @netlify/blobs em ../node_modules). Uso: node tools/gf/teste_ler.mjs
process.env.ANTHROPIC_API_KEY='x';
const sse=['event: message_start\ndata: {"type":"message_start"}\n\n','data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"{\\"documento\\":"}}\n\n','data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"\\"outro\\"}"}}\n\n','data: {"type":"message_stop"}\n\n'];
let sent;
globalThis.fetch=async(u,o)=>{sent=JSON.parse(o.body);return new Response(new ReadableStream({start(c){for(const s of sse)c.enqueue(new TextEncoder().encode(s));c.close()}}),{status:200})};
const {default:f}=await import('../../netlify/functions/ler.mjs');
const mk=(b,h={})=>new Request('https://x.netlify.app/.netlify/functions/ler',{method:'POST',headers:{'content-type':'application/json',...h},body:JSON.stringify(b)});
let r=await f(mk({texto:'NETFLIX 55,90 SPOTIFY 21,90 fatura cartao'}),{ip:'1.2.3.4'});
console.log(r.status, await r.text(), sent.model, sent.messages[0].content[0].text.slice(0,60), sent.messages[0].content[0].text.includes('TEXTO:\nNETFLIX'));
r=await f(mk({imagem:'QUJD'}),{ip:'1'});await r.text();console.log('img',sent.model,sent.messages[0].content[0].type);
r=await f(mk({texto:'x'}),{});console.log('vazio',r.status);
r=await f(mk({texto:'a'.repeat(50)},{origin:'https://mal.com'}),{});console.log('origem',r.status);
delete process.env.ANTHROPIC_API_KEY;r=await f(mk({texto:'a'.repeat(50)}),{});console.log('sem chave',r.status);
