// Servidor local para testes: arquivos estáticos do repositório + funções do Netlify de verdade
// (casa.mjs; ler.mjs só com resposta simulada). Precisa do stub de @netlify/blobs em ../node_modules.
// Uso (na raiz): node tools/gf/servidor_teste.mjs 8766
import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import casa from "../../netlify/functions/casa.mjs";
import copia from "../../netlify/functions/copia.mjs";

const PORTA = +process.argv[2] || 8766, RAIZ = path.resolve(".");
const TIPOS = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".json": "application/json", ".webmanifest": "application/manifest+json", ".png": "image/png", ".ico": "image/x-icon", ".svg": "image/svg+xml" };
let offline = false; // para testar "sem internet": GET /__offline?on=1
http.createServer(async (rq, rs) => {
  const u = new URL(rq.url, "http://" + (rq.headers.host || "127.0.0.1:" + PORTA));
  if (u.pathname === "/__offline") { offline = u.searchParams.get("on") === "1"; rs.end("ok"); return; }
  if (u.pathname === "/.netlify/functions/casa" || u.pathname === "/.netlify/functions/copia") {
    if (offline) { rq.socket.destroy(); return; }
    const chunks = []; for await (const c of rq) chunks.push(c);
    const req = new Request(u.href, { method: rq.method, headers: rq.headers, body: rq.method === "POST" ? Buffer.concat(chunks) : undefined });
    const r = await (u.pathname.endsWith("copia") ? copia : casa)(req);
    rs.writeHead(r.status, Object.fromEntries(r.headers)); rs.end(Buffer.from(await r.arrayBuffer())); return;
  }
  if (u.pathname === "/.netlify/functions/ler") { rs.writeHead(200, { "content-type": "application/json" }); rs.end('{"ok":false}'); return; }
  let p = path.join(RAIZ, decodeURIComponent(u.pathname));
  if (!p.startsWith(RAIZ)) { rs.writeHead(403); rs.end(); return; }
  if (p.endsWith("/")) p += "index.html";
  try { const b = await readFile(p); rs.writeHead(200, { "content-type": TIPOS[path.extname(p)] || "application/octet-stream" }); rs.end(b); }
  catch (e) { rs.writeHead(404); rs.end("404"); }
}).listen(PORTA, "127.0.0.1", () => console.log("servidor de teste em http://127.0.0.1:" + PORTA));
