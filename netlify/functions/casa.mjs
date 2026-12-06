// Casa compartilhada do Essencial · Governança Financeira (versão web, /gf/).
// Privada de ponta a ponta: o servidor guarda só o conteúdo CIFRADO (AES-GCM, chave criada no celular de
// quem compartilha, que viaja só no link, depois do "#", e nunca chega aqui). Sem IP, sem conteúdo aberto.
// Guarda por casa: { v, iv, dados (base64 cifrado), por (nome de quem gravou), em, membros:{hashToken:{nome,papel,em}},
//                    convites:{hashCodigo:{papel,expira,usado}} }. Token e convite só existem no aparelho; aqui, só o hash.
// Papéis: dono (convida, remove, apaga), edita (lê e grava), ve (só lê).
import { getStore } from "@netlify/blobs";
import { createHash, randomBytes } from "node:crypto";

const MAX_PESSOAS = 6, MAX_DADOS = 1_400_000 /* ~1 MB depois de decodificar */, DIAS_CONVITE = 7, MAX_PEDIDOS_MIN = 120;
const H = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
const j = (s, o) => new Response(JSON.stringify(o), { status: s, headers: { ...H, "Content-Type": "application/json" } });
const hash = (t) => createHash("sha256").update("gfcasa26|" + String(t)).digest("hex");
const aleat = (n) => randomBytes(n).toString("base64url");
const ID_OK = /^[A-Za-z0-9_-]{8,40}$/, B64 = /^[A-Za-z0-9+/=]+$/;
const store = () => getStore({ name: "casas", consistency: "strong" });
const nomeOk = (n) => String(n || "").replace(/[<>]/g, "").trim().slice(0, 30) || "Alguém da casa";

// limite de pedidos por casa por minuto (memória da instância; suficiente contra abuso simples)
const ritmo = new Map();
function devagar(id) {
  const m = Math.floor(Date.now() / 60000), k = id + "|" + m, n = (ritmo.get(k) || 0) + 1;
  ritmo.set(k, n);
  if (ritmo.size > 5000) for (const x of ritmo.keys()) if (!x.endsWith("|" + m)) ritmo.delete(x);
  return n > MAX_PEDIDOS_MIN;
}

class Resp extends Error { constructor(s, o) { super("r"); this.s = s; this.o = o; } }
const falha = (s, erro, extra) => { throw new Resp(s, { erro, ...(extra || {}) }); };

async function ler(id) {
  const r = await store().getWithMetadata(id, { type: "json" });
  return r && r.data ? { casa: r.data, etag: r.etag } : null;
}
// Lê, aplica a mudança e grava só se ninguém gravou no meio (onlyIfMatch); senão tenta de novo.
async function mudar(id, fn) {
  for (let t = 0; t < 4; t++) {
    const cur = await ler(id);
    if (!cur) falha(404, "sem_casa");
    const out = fn(cur.casa);
    if (out && out.apagar) { await store().delete(id); return out.resp; }
    const r = await store().setJSON(id, cur.casa, cur.etag ? { onlyIfMatch: cur.etag } : undefined);
    if (r && r.modified === false) continue;
    return out.resp;
  }
  falha(409, "ocupado");
}
const lista = (c, eu) => Object.entries(c.membros).map(([h, m]) => ({ id: h.slice(0, 16), nome: m.nome, papel: m.papel, em: m.em, voce: h === eu }));
function quem(c, tok) {
  const h = hash(tok || "");
  const m = c.membros[h];
  if (!tok || !m) falha(403, "fora");
  return { h, m };
}
function limpaConvites(c) {
  const agora = Date.now();
  for (const [k, x] of Object.entries(c.convites || {})) if (x.expira < agora - 7 * 864e5) delete c.convites[k];
}

export default async (req) => {
  if (req.method !== "POST") return j(405, { erro: "metodo" });
  const origem = req.headers.get("origin");
  if (origem) { try { if (new URL(origem).host !== new URL(req.url).host) return j(403, { erro: "origem" }); } catch (x) { return j(403, { erro: "origem" }); } }
  let b;
  try { b = await req.json(); } catch (x) { return j(400, { erro: "json" }); }
  const acao = String(b.acao || "");
  try {
    if (acao === "criar") {
      if (typeof b.dados !== "string" || !B64.test(b.dados) || typeof b.iv !== "string" || !B64.test(b.iv)) falha(400, "dados");
      if (b.dados.length > MAX_DADOS) falha(413, "grande");
      const id = aleat(9), tok = aleat(32), agora = Date.now();
      const casa = { v: 1, iv: b.iv, dados: b.dados, por: nomeOk(b.nome), em: agora, criada: agora,
        membros: { [hash(tok)]: { nome: nomeOk(b.nome), papel: "dono", em: agora } }, convites: {} };
      const r = await store().setJSON(id, casa, { onlyIfNew: true });
      if (r && r.modified === false) falha(409, "repetido");
      return j(200, { id, tok, v: 1, papel: "dono" });
    }
    const id = String(b.id || "");
    if (!ID_OK.test(id)) falha(400, "id");
    if (devagar(id)) falha(429, "devagar");

    if (acao === "entrar") {
      const cod = String(b.convite || "");
      if (!cod) falha(400, "convite");
      const tok = aleat(32);
      const resp = await mudar(id, (c) => {
        limpaConvites(c);
        const k = hash(cod), cv = c.convites[k];
        if (!cv) falha(403, "convite");
        if (cv.usado) falha(410, "usado");
        if (cv.expira < Date.now()) falha(410, "expirado");
        if (Object.keys(c.membros).length >= MAX_PESSOAS) falha(409, "cheia");
        cv.usado = Date.now();
        c.membros[hash(tok)] = { nome: nomeOk(b.nome), papel: cv.papel === "ve" ? "ve" : "edita", em: Date.now() };
        return { resp: { tok, papel: c.membros[hash(tok)].papel, v: c.v, iv: c.iv, dados: c.dados, por: c.por, em: c.em, membros: lista(c, hash(tok)) } };
      });
      return j(200, resp);
    }

    if (acao === "ler") {
      const cur = await ler(id);
      if (!cur) falha(404, "sem_casa");
      const c = cur.casa, { h, m } = quem(c, b.tok);
      const base = { v: c.v, papel: m.papel, por: c.por, em: c.em, membros: lista(c, h) };
      if (+b.v === c.v) return j(200, { ...base, igual: true });
      return j(200, { ...base, iv: c.iv, dados: c.dados });
    }

    if (acao === "gravar") {
      if (typeof b.dados !== "string" || !B64.test(b.dados) || typeof b.iv !== "string" || !B64.test(b.iv)) falha(400, "dados");
      if (b.dados.length > MAX_DADOS) falha(413, "grande");
      for (let t = 0; t < 4; t++) {
        const cur = await ler(id);
        if (!cur) falha(404, "sem_casa");
        const c = cur.casa, { m } = quem(c, b.tok);
        if (m.papel === "ve") falha(403, "so_ve");
        if (+b.v_base !== c.v) return j(409, { erro: "mudou", v: c.v, iv: c.iv, dados: c.dados, por: c.por, em: c.em });
        c.v++; c.iv = b.iv; c.dados = b.dados; c.por = m.nome; c.em = Date.now();
        const r = await store().setJSON(id, c, cur.etag ? { onlyIfMatch: cur.etag } : undefined);
        if (r && r.modified === false) continue;
        return j(200, { v: c.v, em: c.em });
      }
      falha(409, "ocupado");
    }

    if (acao === "convidar") {
      const cod = aleat(16), expira = Date.now() + DIAS_CONVITE * 864e5;
      await mudar(id, (c) => {
        const { m } = quem(c, b.tok);
        if (m.papel !== "dono") falha(403, "so_dono");
        limpaConvites(c);
        if (Object.keys(c.membros).length >= MAX_PESSOAS) falha(409, "cheia");
        const abertos = Object.values(c.convites).filter((x) => !x.usado && x.expira > Date.now()).length;
        if (abertos >= 10) falha(429, "convites");
        c.convites[hash(cod)] = { papel: b.papel === "ve" ? "ve" : "edita", expira };
        return { resp: true };
      });
      return j(200, { convite: cod, expira });
    }

    if (acao === "membros") {
      const cur = await ler(id);
      if (!cur) falha(404, "sem_casa");
      const { h } = quem(cur.casa, b.tok);
      return j(200, { membros: lista(cur.casa, h) });
    }

    if (acao === "remover") {
      const alvo = String(b.membro || "");
      const resp = await mudar(id, (c) => {
        const { h, m } = quem(c, b.tok);
        if (m.papel !== "dono") falha(403, "so_dono");
        const k = Object.keys(c.membros).find((x) => x.slice(0, 16) === alvo);
        if (!k) falha(404, "sem_pessoa");
        if (k === h) falha(400, "dono");
        delete c.membros[k];
        return { resp: { membros: lista(c, h) } };
      });
      return j(200, resp);
    }

    if (acao === "papel") {
      const alvo = String(b.membro || "");
      const resp = await mudar(id, (c) => {
        const { h, m } = quem(c, b.tok);
        if (m.papel !== "dono") falha(403, "so_dono");
        const k = Object.keys(c.membros).find((x) => x.slice(0, 16) === alvo);
        if (!k || k === h) falha(404, "sem_pessoa");
        c.membros[k].papel = b.papel === "ve" ? "ve" : "edita";
        return { resp: { membros: lista(c, h) } };
      });
      return j(200, resp);
    }

    if (acao === "sair") {
      await mudar(id, (c) => {
        const { h, m } = quem(c, b.tok);
        if (m.papel === "dono") falha(400, "dono");
        delete c.membros[h];
        return { resp: true };
      });
      return j(200, { ok: true });
    }

    if (acao === "apagar") {
      await mudar(id, (c) => {
        const { m } = quem(c, b.tok);
        if (m.papel !== "dono") falha(403, "so_dono");
        return { apagar: true, resp: true };
      });
      return j(200, { ok: true });
    }
    return j(400, { erro: "acao" });
  } catch (e) {
    if (e instanceof Resp) return j(e.s, e.o);
    console.log("casa", e && e.message);
    return j(500, { erro: "servidor" });
  }
};
