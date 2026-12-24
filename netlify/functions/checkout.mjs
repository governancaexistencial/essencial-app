// Cria o pagamento no Mercado Pago (Checkout Pro). Preço e produto ficam fixos aqui, no servidor.
const PRICE = 39.9, ITEM = "essencial-completo-1ano", TITLE = "Essencial Completo · 1º ano";
// Essencial GF (app novo, financeira.*): mesmo preço, item próprio e volta para /gf/.
const ITEM_GF = "essencial-gf-completo-1ano", TITLE_GF = "Essencial GF Completo · 1 ano";
// App da Governança Existencial (app.*, pasta /app/): mesmo preço, item próprio e volta para /app/.
const ITEM_GE = "ge-app-completo-1ano", TITLE_GE = "Governança Existencial Completo · 1 ano";
import { inc } from "../lib/count.mjs";
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

export default async (req) => {
  const tok = process.env.MP_ACCESS_TOKEN;
  if (!tok) return json({ error: "config" }, 500);
  const prod = new URL(req.url).searchParams.get("p"), gf = prod === "gf", ge = prod === "ge";
  const origin = gf ? new URL(req.url).origin + "/gf" : ge ? new URL(req.url).origin + "/app" : (process.env.APP_URL || new URL(req.url).origin).replace(/\/$/, "");
  const ref = "ess-" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  const body = {
    items: [{ id: ge ? ITEM_GE : gf ? ITEM_GF : ITEM, title: ge ? TITLE_GE : gf ? TITLE_GF : TITLE, quantity: 1, unit_price: PRICE, currency_id: "BRL" }],
    back_urls: { success: origin + "/?mp=ok", pending: origin + "/?mp=pendente", failure: origin + "/?mp=falhou" },
    auto_return: "approved",
    external_reference: ref,
    statement_descriptor: ge ? "GOVEXISTENCIAL" : "ESSENCIAL",
    payment_methods: { installments: 1 }
  };
  await inc(ge ? "ge_clique_compra" : gf ? "gf_clique_compra" : "clique_compra", new URL(req.url).searchParams.get("v") === "fam");
  try {
    const r = await fetch("https://api.mercadopago.com/checkout/preferences", {
      method: "POST",
      headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json", "X-Idempotency-Key": ref },
      body: JSON.stringify(body)
    });
    const d = await r.json();
    if (!r.ok || !d.init_point) return json({ error: "mp", detail: d && d.message }, 502);
    return json({ url: d.init_point, ref });
  } catch (e) {
    return json({ error: "rede" }, 502);
  }
};
