// Helpers compartilhados: contador anônimo (mesmo formato do track.mjs) e índice de compras por e-mail (só hash).
import { getStore } from "@netlify/blobs";
import { createHash } from "node:crypto";
export const dia = () => new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10);
export async function inc(e, fam) {
  try {
    const s = getStore({ name: "metricas", consistency: "strong" });
    const d = dia(), k = e + (fam ? "_fam" : "");
    const cur = (await s.get(d, { type: "json" })) || {};
    cur[k] = (cur[k] || 0) + 1;
    await s.setJSON(d, cur);
  } catch (x) {}
}
const H = (email) => "m-" + createHash("sha256").update("ess26|" + String(email).trim().toLowerCase()).digest("hex").slice(0, 32);
export async function rememberPayment(p, emails) {
  try {
    const s = getStore({ name: "compras", consistency: "strong" });
    const key = "p-" + p.id;
    const seen = await s.get(key);
    if (!seen) await s.set(key, "1");
    for (const em of emails.filter(Boolean)) {
      const k = H(em);
      const list = (await s.get(k, { type: "json" })) || [];
      if (!list.includes(String(p.id))) { list.push(String(p.id)); await s.setJSON(k, list); }
    }
    return !seen;
  } catch (x) { return false; }
}
export async function idsFor(email) {
  try { const s = getStore({ name: "compras", consistency: "strong" }); return (await s.get(H(email), { type: "json" })) || []; } catch (x) { return []; }
}
