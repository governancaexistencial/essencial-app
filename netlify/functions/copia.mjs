// Cópia de segurança cifrada do Essencial · Governança Financeira (/gf/).
// O celular cifra tudo (AES-GCM) com uma chave que só sai da digital ou do rosto da pessoa (passkey com a extensão PRF,
// guardada na conta Google ou Apple dela) e manda só o conteúdo cifrado. Aqui não há nome, e-mail, IP nem chave:
// só um id e o hash de um token, os dois derivados da passkey no celular. Nem quem cuida do servidor consegue ler.
import { getStore } from "@netlify/blobs";
import { createHash } from "node:crypto";

const MAX_DADOS = 1_400_000, MAX_PEDIDOS_MIN = 30;
const ID_OK = /^[a-f0-9]{32}$/, TK_OK = /^[a-f0-9]{64}$/, B64 = /^[A-Za-z0-9+/=]+$/;
const H = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
const j = (s, o) => new Response(JSON.stringify(o), { status: s, headers: { ...H, "Content-Type": "application/json" } });
const hash = (t) => createHash("sha256").update("gfcopia26|" + String(t)).digest("hex");
const store = () => getStore({ name: "copias", consistency: "strong" });
const ritmo = new Map();
function devagar(id) {
  const m = Math.floor(Date.now() / 60000), k = id + "|" + m, n = (ritmo.get(k) || 0) + 1;
  ritmo.set(k, n);
  if (ritmo.size > 5000) for (const x of ritmo.keys()) if (!x.endsWith("|" + m)) ritmo.delete(x);
  return n > MAX_PEDIDOS_MIN;
}

export default async (req) => {
  if (req.method !== "POST") return j(405, { erro: "metodo" });
  const origem = req.headers.get("origin");
  if (origem && new URL(origem).host !== new URL(req.url).host) return j(403, { erro: "origem" });
  let b;
  try { b = await req.json(); } catch (x) { return j(400, { erro: "json" }); }
  const { acao, id, tk } = b || {};
  if (!ID_OK.test(String(id || "")) || !TK_OK.test(String(tk || ""))) return j(400, { erro: "id" });
  if (devagar(id)) return j(429, { erro: "limite" });
  const s = store();
  const atual = await s.get(id, { type: "json" });
  if (atual && atual.th !== hash(tk)) return j(403, { erro: "token" });
  if (acao === "ler") {
    if (!atual) return j(404, { erro: "sem_copia" });
    return j(200, { ok: true, iv: atual.iv, dados: atual.dados, em: atual.em });
  }
  if (acao === "gravar") {
    const iv = String(b.iv || ""), dados = String(b.dados || "");
    if (!B64.test(iv) || iv.length > 40 || !B64.test(dados) || dados.length > MAX_DADOS) return j(400, { erro: "dados" });
    const em = Date.now();
    await s.setJSON(id, { th: hash(tk), iv, dados, em });
    return j(200, { ok: true, em });
  }
  if (acao === "apagar") {
    if (atual) await s.delete(id);
    return j(200, { ok: true });
  }
  return j(400, { erro: "acao" });
};
