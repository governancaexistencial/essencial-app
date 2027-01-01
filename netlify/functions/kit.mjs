// Kit 2027 da Base: venda pelo Mercado Pago e entrega do PDF só para pagamento aprovado.
// O PDF fica no Netlify Blobs (store "kit"), fora do repositório (que é público).
// GET ?comprar=1          -> cria o pagamento e devolve {url}
// GET ?payment_id=123     -> confere o pagamento; com &baixar=1 devolve o PDF
// GET ?email=x@y.z        -> acha a compra por e-mail e devolve {ok,pid}
// POST ?up=1 (x-chave)    -> guarda o PDF (só quem tem a chave; o código guarda só o hash); &v=fv = versão frente e verso
const ARQ = (q) => q.get("v") === "fv" ? ["caderno-frente-e-verso.pdf", "governe-sua-vida-planner-90-dias-frente-e-verso.pdf"] : ["kit-2027-da-base.pdf", "governe-sua-vida-planner-90-dias.pdf"];
import { getStore } from "@netlify/blobs";
import { createHash } from "node:crypto";
import { inc, rememberPayment, idsFor } from "../lib/count.mjs";

const PRICE = 19.9, ITEM = "ge-kit-2027-da-base", TITLE = "Governe sua Vida · Planner de 90 dias · Governança Existencial";
const KEY_HASH = "82a043d4d557a633844a4fceb23c4b59902e0b19b090fa60f91c71733c9afd45";
// Página amigável quando o download não dá certo: nunca mostrar erro técnico a quem comprou.
const ajuda = (pid, st) => {
  const pend = st === "pending" || st === "in_process";
  if (st === "link") return new Response(`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Governe sua Vida</title><body style="font-family:system-ui,sans-serif;background:#fbf6ea;color:#1f2a44;padding:24px;max-width:480px;margin:auto"><h2>Vamos resolver</h2><p style="line-height:1.5">Este link não abriu. Volte à página do planner e coloque o seu e-mail de novo: o download aparece na hora.</p><a style="display:block;text-align:center;padding:14px;border-radius:10px;background:#1f2a44;color:#fff;text-decoration:none;font-weight:700" href="/kit/planner.html">Abrir a página do planner</a></body>`, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
  const msg = pend ? "Seu pagamento ainda está em análise no Mercado Pago. No Pix costuma ser na hora; no cartão, alguns minutos. Tente de novo daqui a pouco." : "Não consegui liberar o download por este link. Não se preocupe: se o pagamento foi feito, o seu caderno está garantido.";
  const mail = "mailto:contatogovernancaexistencial@gmail.com?subject=" + encodeURIComponent("Governe sua Vida · ajuda") + "&body=" + encodeURIComponent("Olá! Comprei o planner Governe sua Vida e não consegui baixar.\nNúmero do pagamento: " + (pid || "") + "\nE-mail usado no pagamento: ");
  const b = "display:block;text-align:center;padding:14px;border-radius:10px;margin-top:10px;text-decoration:none;font-weight:700";
  return new Response(`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Governe sua Vida · ajuda</title><body style="font-family:system-ui,sans-serif;background:#fbf6ea;color:#1f2a44;padding:24px;max-width:480px;margin:auto"><h2 style="margin-top:8px">${pend ? "Quase lá" : "Vamos resolver"}</h2><p style="line-height:1.5">${msg}</p><a style="${b};background:#1f2a44;color:#fff" href="/kit/#jc">Baixar pelo e-mail do pagamento</a><a style="${b};border:2px solid #b8913a;color:#1f2a44" href="${mail}">Escrever para a gente</a><a style="${b};border:2px solid #b8913a;color:#1f2a44" href="https://ig.me/m/governancaexistencial">Falar no direct</a><p style="font-size:.85rem;color:#6b6f7c;margin-top:18px">Respondemos e enviamos o seu planner.<br>contatogovernancaexistencial@gmail.com</p></body>`, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
};
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const isKit = (p) => {
  const items = (p.additional_info && p.additional_info.items) || [];
  return items.some((i) => i.id === ITEM) || /kit 2027 da base|caderno da base|governe sua vida/i.test(String(p.description || ""));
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
    await store.set(ARQ(q)[0], buf);
    return json({ ok: true, bytes: buf.byteLength });
  }

  const tok = process.env.MP_ACCESS_TOKEN;
  if (!tok) return json({ error: "config" }, 500);
  const H = { headers: { Authorization: "Bearer " + tok } };

  // E-mails semanais (12 semanas): lista do que falta enviar, marcar como enviado e sair da lista.
  const LK = process.env.KIT_LISTA_CHAVE || "";
  const hk = (x) => createHash("sha256").update(String(x)).digest("hex");
  const chaveOk = () => LK && hk(req.headers.get("x-lista") || "") === hk(LK);
  const tokSair = (pid) => hk(LK + ":sair:" + pid).slice(0, 24);
  const mail = getStore({ name: "kitmail", consistency: "strong" });
  // Sequência de e-mails da lista do livro (dias 1, 3 e 5 depois do cadastro com e-mail). Store "leads".
  const leads = getStore({ name: "leads", consistency: "strong" });
  const lkey = (e) => hk(String(e).toLowerCase()).slice(0, 32);
  const tokLead = (k) => hk(LK + ":lead:" + k).slice(0, 24);
  if (q.get("lead")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    let b = {}; try { b = await req.json(); } catch (e) {}
    const email = String(b.email || "").trim().toLowerCase();
    if (!/^\S+@\S+\.\S+$/.test(email)) return json({ error: "email" }, 400);
    const k = lkey(email), old = await leads.get(k, { type: "json" });
    const saiu = /turmasaiu/.test(String(b.o || "")), tu = !saiu && /turma/.test(String(b.o || ""));
    if (saiu) { if (old) { old.turma = 0; old.tsaiu = Date.now(); await leads.setJSON(k, old); } return json({ ok: true, saiu: true }); }
    if (!old) await leads.setJSON(k, { email, o: String(b.o || "").slice(0, 40), em: Date.now(), sent: [], ...(tu ? { turma: 1, tem: Date.now() } : {}) });
    else if (tu && !old.turma) { old.turma = 1; old.tem = Date.now(); delete old.tsaiu; await leads.setJSON(k, old); }
    return json({ ok: true, novo: !old });
  }
  // Janeiro/2027: planner + app grátis, sempre com e-mail (pedido do André em 01/01/2027). Depois de 31/01 volta a venda.
  const GRATIS_ATE = Date.parse("2027-02-01T03:00:00Z");
  const tokG = (k) => hk(LK + ":gratis:" + k).slice(0, 24);
  if (req.method === "POST" && q.get("gratis")) {
    if (!LK) return json({ ok: false, status: "config" }, 500);
    if (Date.now() >= GRATIS_ATE) return json({ ok: false, status: "fim" });
    let b = {}; try { b = await req.json(); } catch (e) {}
    const email = String(b.email || "").trim().toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email) || email.length > 120) return json({ ok: false, status: "email" }, 400);
    const k = lkey(email), old = await leads.get(k, { type: "json" });
    if (!old) await leads.setJSON(k, { email, o: ("plannerjan_" + String(b.o || "")).slice(0, 40), em: Date.now(), sent: [], gratis: Date.now() });
    else if (!old.gratis) { old.gratis = Date.now(); await leads.setJSON(k, old); }
    if (!old || !old.gratis) await inc("kit_gratis");
    return json({ ok: true, g: k, h: tokG(k) });
  }
  if (q.get("uso")) { // quem pegou o planner grátis: abriu o app (1º dia) e em quantos dias usou; nada do que a pessoa escreve vem junto
    const k = String(q.get("g") || "").replace(/[^a-f0-9]/g, "");
    if (!LK || q.get("h") !== tokG(k)) return json({ ok: false }, 400);
    const rec = await leads.get(k, { type: "json" }); if (!rec) return json({ ok: false }, 404);
    const dia = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
    if (rec.appd !== dia) { rec.app = rec.app || Date.now(); rec.appd = dia; rec.dias = (rec.dias || 0) + 1; await leads.setJSON(k, rec); await inc("pl_guso"); }
    return json({ ok: true });
  }
  if (q.get("g")) {
    const k = q.get("g").replace(/[^a-f0-9]/g, "");
    if (!LK || q.get("h") !== tokG(k)) return ajuda("", "link");
    const pdf = await store.get(ARQ(q)[0], { type: "arrayBuffer" });
    if (!pdf) return ajuda("", "arquivo");
    await inc("kit_gratis_bx");
    try { const rec = await leads.get(k, { type: "json" }); if (rec) { rec.bx = rec.bx || Date.now(); rec.bxn = (rec.bxn || 0) + 1; await leads.setJSON(k, rec); } } catch (e) {}
    return new Response(pdf, { headers: { "Content-Type": "application/pdf", "Content-Disposition": 'attachment; filename="' + ARQ(q)[1] + '"', "Cache-Control": "no-store" } });
  }
  if (q.get("leadsair")) {
    const k = q.get("leadsair").replace(/[^a-f0-9]/g, "");
    if (!LK || q.get("h") !== tokLead(k)) return new Response("Link inválido.", { status: 400 });
    const rec = await leads.get(k, { type: "json" }); if (rec) { rec.off = true; await leads.setJSON(k, rec); }
    return new Response("<meta charset=utf-8><meta name=viewport content='width=device-width'><p style='font-family:system-ui;padding:24px'>Pronto. Você não recebe mais os e-mails da lista do livro. Quando o livro sair, quem está na lista é avisado primeiro só se quiser: é só voltar à Biblioteca.</p>", { headers: { "Content-Type": "text/html; charset=utf-8" } });
  }
  if (q.get("leadok")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const k = q.get("leadok").replace(/[^a-f0-9]/g, ""), st = Number(q.get("s") || 0);
    const rec = await leads.get(k, { type: "json" }); if (rec && !rec.sent.includes(st)) { rec.sent.push(st); await leads.setJSON(k, rec); }
    return json({ ok: true });
  }
  if (q.get("todos")) { // campanhas pontuais aprovadas pelo André: todos os contatos com e-mail que não saíram
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const lista = []; const { blobs } = await leads.list();
    for (const bl of blobs) { const rec = await leads.get(bl.key, { type: "json" }); if (!rec || rec.off) continue;
      lista.push({ k: bl.key, email: rec.email, gratis: rec.gratis ? 1 : 0, bx: rec.bx || 0, app: rec.app || 0, dias: rec.dias || 0, appd: rec.appd || "", turma: rec.turma ? 1 : 0, saiu: rec.tsaiu ? 1 : 0, camp: rec.camp || [], sair: u.origin + "/.netlify/functions/kit?leadsair=" + bl.key + "&h=" + tokLead(bl.key) }); }
    return json({ lista, total: blobs.length });
  }
  if (q.get("campok")) { // marca campanha enviada (não manda 2 vezes)
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const k = q.get("campok").replace(/[^a-f0-9]/g, ""), c = String(q.get("c") || "").slice(0, 20);
    const rec = await leads.get(k, { type: "json" }); if (rec) { rec.camp = rec.camp || []; if (!rec.camp.includes(c)) rec.camp.push(c); await leads.setJSON(k, rec); }
    return json({ ok: true });
  }
  if (q.get("leads")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const comprou = new Set();
    try { const r = await fetch("https://api.mercadopago.com/v1/payments/search?status=approved&sort=date_approved&criteria=desc&range=date_approved&begin_date=NOW-100DAYS&end_date=NOW&limit=100", H);
      if (r.ok) for (const p of (await r.json()).results || []) if (ok(p) && p.payer && p.payer.email) comprou.add(String(p.payer.email).toLowerCase()); } catch (e) {}
    const lista = []; const { blobs } = await leads.list();
    for (const bl of blobs) {
      const rec = await leads.get(bl.key, { type: "json" }); if (!rec || rec.off || rec.turma || rec.tsaiu) continue; // Turma 1: recebe os e-mails da turma, não a sequência de venda
      const dias = Math.floor((Date.now() - rec.em) / 864e5);
      for (const st of [1, 3, 5]) {
        if (rec.sent.includes(st) || dias < st || dias > st + 2) continue;
        if (st > 1 && comprou.has(rec.email)) continue;
        lista.push({ k: bl.key, email: rec.email, s: st, sair: u.origin + "/.netlify/functions/kit?leadsair=" + bl.key + "&h=" + tokLead(bl.key) }); break;
      }
    }
    return json({ lista, total: blobs.length });
  }
  const idm = (x) => /^g[a-f0-9]{32}$/.test(String(x)) ? String(x) : String(x).replace(/\D/g, ""); // "g"+chave = quem pegou o planner grátis em janeiro
  if (q.get("sair")) {
    const pid = idm(q.get("sair"));
    if (!LK || q.get("h") !== tokSair(pid)) return new Response("Link inválido.", { status: 400 });
    const rec = (await mail.get(pid, { type: "json" })) || { sent: [] }; rec.off = true; await mail.setJSON(pid, rec);
    return new Response("<meta charset=utf-8><meta name=viewport content='width=device-width'><p style='font-family:system-ui;padding:24px'>Pronto. Você não recebe mais os e-mails semanais do Governe sua Vida.</p>", { headers: { "Content-Type": "text/html; charset=utf-8" } });
  }
  if (q.get("marcar")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const pid = idm(q.get("marcar")), w = Number(q.get("w") || 0);
    const rec = (await mail.get(pid, { type: "json" })) || { sent: [] }; if (!rec.sent.includes(w)) rec.sent.push(w); await mail.setJSON(pid, rec);
    return json({ ok: true });
  }
  // Boas-vindas na hora: compras aprovadas nos últimos 3 dias que ainda não receberam o e-mail "Seu planner chegou".
  if (q.get("bvok")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const pid = q.get("bvok").replace(/\D/g, "");
    const rec = (await mail.get(pid, { type: "json" })) || { sent: [] }; rec.bv = Date.now(); await mail.setJSON(pid, rec);
    return json({ ok: true });
  }
  if (q.get("novas")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const r = await fetch("https://api.mercadopago.com/v1/payments/search?status=approved&sort=date_approved&criteria=desc&range=date_approved&begin_date=NOW-3DAYS&end_date=NOW&limit=50", H);
    if (!r.ok) return json({ error: "mp" }, 502);
    const d = await r.json(), lista = [];
    for (const p of d.results || []) {
      if (!ok(p)) continue;
      const email = String((p.payer && p.payer.email) || "").toLowerCase();
      if (!/^\S+@\S+\.\S+$/.test(email)) continue;
      const pid = String(p.id), rec = (await mail.get(pid, { type: "json" })) || { sent: [] };
      if (rec.bv) continue;
      lista.push({ pid, email });
    }
    return json({ lista });
  }
  if (q.get("semana")) {
    if (!chaveOk()) return json({ error: "chave" }, 403);
    const r = await fetch("https://api.mercadopago.com/v1/payments/search?status=approved&sort=date_approved&criteria=desc&range=date_approved&begin_date=NOW-100DAYS&end_date=NOW&limit=100", H);
    if (!r.ok) return json({ error: "mp" }, 502);
    const d = await r.json(), lista = [], visto = new Set();
    for (const p of d.results || []) {
      if (!ok(p)) continue;
      const email = String((p.payer && p.payer.email) || "").toLowerCase();
      if (!/^\S+@\S+\.\S+$/.test(email) || visto.has(email)) continue; visto.add(email);
      const pid = String(p.id), rec = (await mail.get(pid, { type: "json" })) || { sent: [] };
      if (rec.off) continue;
      const week = Math.floor((Date.now() - Date.parse(p.date_approved || p.date_created)) / 864e5 / 7) + 1;
      if (week >= 1 && week <= 12 && !rec.sent.includes(week)) lista.push({ pid, email, week, sair: u.origin + "/.netlify/functions/kit?sair=" + pid + "&h=" + tokSair(pid) });
      // Dia 2 depois da compra (w=100): "comece por 1 folha".
      const dias = (Date.now() - Date.parse(p.date_approved || p.date_created)) / 864e5;
      if (dias >= 2 && dias < 5 && !rec.sent.includes(100)) lista.push({ pid, email, week: 100, sair: u.origin + "/.netlify/functions/kit?sair=" + pid + "&h=" + tokSair(pid) });
    }
    // Quem pegou o planner grátis em janeiro recebe os mesmos e-mails semanais (semana contada do dia em que pegou).
    try { const { blobs } = await leads.list();
      for (const bl of blobs) {
        const lr = await leads.get(bl.key, { type: "json" }); if (!lr || !lr.gratis || lr.off || visto.has(lr.email)) continue; visto.add(lr.email);
        const pid = "g" + bl.key, rec = (await mail.get(pid, { type: "json" })) || { sent: [] }; if (rec.off) continue;
        const dias = (Date.now() - lr.gratis) / 864e5, week = Math.floor(dias / 7) + 1;
        const base = { pid, email: lr.email, gratis: 1, bx: u.origin + "/.netlify/functions/kit?baixar=1&v=fv&g=" + bl.key + "&h=" + tokG(bl.key), sair: u.origin + "/.netlify/functions/kit?sair=" + pid + "&h=" + tokSair(pid) };
        if (week >= 1 && week <= 12 && !rec.sent.includes(week)) lista.push({ ...base, week });
        if (dias >= 2 && dias < 5 && !rec.sent.includes(100)) lista.push({ ...base, week: 100 });
      } } catch (e) {}
    return json({ lista });
  }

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
      if (!r.ok) return q.get("baixar") ? ajuda(pid) : json({ ok: false, status: "nao_encontrado" });
      const p = await r.json();
      if (!ok(p)) return q.get("baixar") ? ajuda(pid, p.status) : json({ ok: false, status: p.status || "desconhecido" });
      const email = String((p.payer && p.payer.email) || "").toLowerCase() || null;
      if (await rememberPayment(p, [email])) await inc("kit_compra");
      if (!q.get("baixar")) return json({ ok: true, pid: p.id });
      const pdf = await store.get(ARQ(q)[0], { type: "arrayBuffer" });
      if (!pdf) return ajuda(pid, "arquivo");
      await inc("kit_baixou");
      return new Response(pdf, { headers: { "Content-Type": "application/pdf", "Content-Disposition": 'attachment; filename="' + ARQ(q)[1] + '"', "Cache-Control": "no-store" } });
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
