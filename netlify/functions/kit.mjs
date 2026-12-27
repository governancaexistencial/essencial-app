// Kit 2027 da Base: venda pelo Mercado Pago e entrega do PDF só para pagamento aprovado.
// O PDF fica no Netlify Blobs (store "kit"), fora do repositório (que é público).
// GET ?comprar=1          -> cria o pagamento e devolve {url}
// GET ?payment_id=123     -> confere o pagamento; com &baixar=1 devolve o PDF
// GET ?email=x@y.z        -> acha a compra por e-mail e devolve {ok,pid}
// POST ?up=1 (x-chave)    -> guarda o PDF (só quem tem a chave; o código guarda só o hash)
import { getStore } from "@netlify/blobs";
import { createHash } from "node:crypto";
import { inc, rememberPayment, idsFor } from "../lib/count.mjs";

const PRICE = 19.9, ITEM = "ge-kit-2027-da-base", TITLE = "Caderno de Atividades 2027 · Governança Existencial";
const KEY_HASH = "82a043d4d557a633844a4fceb23c4b59902e0b19b090fa60f91c71733c9afd45";
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const isKit = (p) => {
  const items = (p.additional_info && p.additional_info.items) || [];
  return items.some((i) => i.id === ITEM) || /kit 2027 da base|caderno de atividades 2027/i.test(String(p.description || ""));
};
const ok = (p) => !!p && p.status === "approved" && Number(p.transaction_amount) >= PRICE - 0.001 && isKit(p);

export default async (req) => {
  const u = new URL(req.url), q = u.searchParams;
  const store = getStore({ name: "kit", consistency: "strong" });

  if (req.method === "POST" && q.get("up")) {
    const k = req.headers.get("x-chave") || "";
    if (createHash("sha256").update(k).digest("hex") !== KEY_HASH) return json({ error: "chave" }, 403);
    const buf = await req.arrayBuffer();
    if (buf.byteLength < 1000) return json({ error: "vazio" }, 400);
    await store.set("kit-2027-da-base.pdf", buf);
    return json({ ok: true, bytes: buf.byteLength });
  }

  const tok = process.env.MP_ACCESS_TOKEN;
  if (!tok) return json({ error: "config" }, 500);
  const H = { headers: { Authorization: "Bearer " + tok } };

  if (q.get("comprar")) {
    const origin = u.origin + "/kit";
    const ref = "kit-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
    const body = {
      items: [{ id: ITEM, title: TITLE, quantity: 1, unit_price: PRICE, currency_id: "BRL" }],
      back_urls: { success: origin + "/?mp=ok", pending: origin + "/?mp=pendente", failure: origin + "/?mp=falhou" },
      auto_return: "approved", external_reference: ref, statement_descriptor: "GOVEXISTENCIAL",
      payment_methods: { installments: 1 }
    };
    await inc("kit_clique");
    try {
      const r = await fetch("https://api.mercadopago.com/checkout/preferences", { method: "POST", headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json", "X-Idempotency-Key": ref }, body: JSON.stringify(body) });
      const d = await r.json();
      if (!r.ok || !d.init_point) return json({ error: "mp" }, 502);
      return json({ url: d.init_point });
    } catch (e) { return json({ error: "rede" }, 502); }
  }

  try {
    const pid = (q.get("payment_id") || "").replace(/\D/g, "");
    if (pid) {
      const r = await fetch("https://api.mercadopago.com/v1/payments/" + pid, H);
      if (!r.ok) return json({ ok: false, status: "nao_encontrado" });
      const p = await r.json();
      if (!ok(p)) return json({ ok: false, status: p.status || "desconhecido" });
      const email = String((p.payer && p.payer.email) || "").toLowerCase() || null;
      if (await rememberPayment(p, [email])) await inc("kit_compra");
      if (!q.get("baixar")) return json({ ok: true, pid: p.id });
      const pdf = await store.get("kit-2027-da-base.pdf", { type: "arrayBuffer" });
      if (!pdf) return json({ ok: false, status: "arquivo" }, 500);
      await inc("kit_baixou");
      return new Response(pdf, { headers: { "Content-Type": "application/pdf", "Content-Disposition": 'attachment; filename="kit-2027-da-base.pdf"', "Cache-Control": "no-store" } });
    }
    const email = String(q.get("email") || "").trim().toLowerCase();
    if (/^\S+@\S+\.\S+$/.test(email)) {
      const list = [];
      try {
        const r = await fetch("https://api.mercadopago.com/v1/payments/search?sort=date_created&criteria=desc&limit=100&payer.email=" + encodeURIComponent(email), H);
        if (r.ok) { const d = await r.json(); for (const p of d.results || []) if (String((p.payer && p.payer.email) || "").toLowerCase() === email && ok(p)) list.push(p); }
      } catch (e) {}
      if (!list.length) for (const id of await idsFor(email)) {
        try { const r = await fetch("https://api.mercadopago.com/v1/payments/" + id, H); if (r.ok) { const p = await r.json(); if (ok(p)) list.push(p); } } catch (e) {}
      }
      if (!list.length) return json({ ok: false, status: "nao_encontrado" });
      return json({ ok: true, pid: list[0].id });
    }
    return json({ ok: false, status: "parametro" }, 400);
  } catch (e) { return json({ ok: false, status: "rede" }, 502); }
};
