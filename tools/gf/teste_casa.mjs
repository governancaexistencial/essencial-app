// Testa netlify/functions/casa.mjs com um stub em memória de @netlify/blobs.
// Uso (na raiz do repositório, com o stub em ../node_modules/@netlify/blobs): node tools/gf/teste_casa.mjs
import f from "../../netlify/functions/casa.mjs";
let ok = 0, fal = 0;
const t = (nome, cond, extra) => { if (cond) ok++; else { fal++; console.log("FALHOU:", nome, extra ?? ""); } };
const call = async (b, h = {}) => { const r = await f(new Request("https://x.netlify.app/.netlify/functions/casa", { method: "POST", headers: { "content-type": "application/json", ...h }, body: JSON.stringify(b) })); let d = {}; try { d = await r.json(); } catch (x) {} return { s: r.status, d }; };
const D = (x) => Buffer.from(JSON.stringify(x)).toString("base64");

let r = await call({ acao: "criar", nome: "André", iv: "aXY=", dados: D({ a: 1 }) });
t("criar", r.s === 200 && r.d.id && r.d.tok && r.d.v === 1 && r.d.papel === "dono", r);
const { id, tok } = r.d;
t("criar sem dados", (await call({ acao: "criar", nome: "x", iv: "aXY=" })).s === 400);
t("criar grande", (await call({ acao: "criar", nome: "x", iv: "aXY=", dados: "A".repeat(1_400_004) })).s === 413);
t("ler sem token", (await call({ acao: "ler", id })).s === 403);
t("ler token errado", (await call({ acao: "ler", id, tok: "errado" })).s === 403);
t("ler casa inexistente", (await call({ acao: "ler", id: "naoexiste123", tok })).s === 404);
r = await call({ acao: "ler", id, tok });
t("ler dono", r.s === 200 && r.d.dados === D({ a: 1 }) && r.d.membros.length === 1 && r.d.membros[0].voce, r);
r = await call({ acao: "ler", id, tok, v: 1 });
t("ler igual (sem dados)", r.s === 200 && r.d.igual && !r.d.dados, r);
t("origem de fora", (await call({ acao: "ler", id, tok }, { origin: "https://mal.com" })).s === 403);

r = await call({ acao: "convidar", id, tok, papel: "edita" });
t("convidar", r.s === 200 && r.d.convite && r.d.expira > Date.now(), r);
const c1 = r.d.convite;
r = await call({ acao: "entrar", id, convite: c1, nome: "Arlete" });
t("entrar", r.s === 200 && r.d.tok && r.d.papel === "edita" && r.d.dados === D({ a: 1 }), r);
const tokA = r.d.tok;
t("convite usado", (await call({ acao: "entrar", id, convite: c1, nome: "Outro" })).d.erro === "usado");
t("convite inventado", (await call({ acao: "entrar", id, convite: "inventado", nome: "Outro" })).s === 403);
t("arlete não convida", (await call({ acao: "convidar", id, tok: tokA })).s === 403);

r = await call({ acao: "gravar", id, tok: tokA, v_base: 1, iv: "aXY=", dados: D({ a: 2 }) });
t("gravar arlete", r.s === 200 && r.d.v === 2, r);
r = await call({ acao: "gravar", id, tok, v_base: 1, iv: "aXY=", dados: D({ a: 3 }) });
t("409 com a última versão", r.s === 409 && r.d.v === 2 && r.d.dados === D({ a: 2 }) && r.d.por === "Arlete", r);
r = await call({ acao: "gravar", id, tok, v_base: 2, iv: "aXY=", dados: D({ a: 4 }) });
t("gravar depois da junção", r.s === 200 && r.d.v === 3, r);
r = await call({ acao: "ler", id, tok: tokA, v: 2 });
t("arlete vê nova versão e quem gravou", r.s === 200 && r.d.v === 3 && r.d.por === "André" && r.d.dados === D({ a: 4 }), r);

// só vê
r = await call({ acao: "convidar", id, tok, papel: "ve" });
r = await call({ acao: "entrar", id, convite: r.d.convite, nome: "Leandro" });
const tokL = r.d.tok;
t("entrar só vê", r.s === 200 && r.d.papel === "ve", r);
t("só vê não grava", (await call({ acao: "gravar", id, tok: tokL, v_base: 3, iv: "aXY=", dados: D({}) })).s === 403);
t("só vê lê", (await call({ acao: "ler", id, tok: tokL })).s === 200);

// remover
r = await call({ acao: "membros", id, tok });
t("membros 3", r.d.membros.length === 3, r);
const arl = r.d.membros.find((m) => m.nome === "Arlete").id, dono = r.d.membros.find((m) => m.voce).id;
t("arlete não remove", (await call({ acao: "remover", id, tok: tokA, membro: dono })).s === 403);
t("dono não remove a si", (await call({ acao: "remover", id, tok, membro: dono })).s === 400);
r = await call({ acao: "remover", id, tok, membro: arl });
t("remover arlete", r.s === 200 && r.d.membros.length === 2, r);
t("removida não lê", (await call({ acao: "ler", id, tok: tokA })).s === 403);
t("removida não grava", (await call({ acao: "gravar", id, tok: tokA, v_base: 3, iv: "aXY=", dados: D({}) })).s === 403);

// sair
t("dono não sai", (await call({ acao: "sair", id, tok })).s === 400);
t("leandro sai", (await call({ acao: "sair", id, tok: tokL })).s === 200);
t("quem saiu não lê", (await call({ acao: "ler", id, tok: tokL })).s === 403);

// expirado
r = await call({ acao: "convidar", id, tok });
const g = globalThis.__BLOBS, chave = [...g.keys()].find((k) => k === "casas/" + id), obj = JSON.parse(g.get(chave).v);
Object.values(obj.convites).forEach((c) => { if (!c.usado) c.expira = Date.now() - 1000; });
g.set(chave, { v: JSON.stringify(obj), etag: '"x1"' });
t("convite expirado", (await call({ acao: "entrar", id, convite: r.d.convite, nome: "X" })).d.erro === "expirado");

// limite de 6 pessoas
let ult;
for (let i = 0; i < 6; i++) { const cv = await call({ acao: "convidar", id, tok }); ult = cv; if (cv.s !== 200) break; await call({ acao: "entrar", id, convite: cv.d.convite, nome: "P" + i }); }
r = await call({ acao: "membros", id, tok });
t("no máximo 6 pessoas", r.d.membros.length === 6 && ult.s === 409, [r.d.membros.length, ult.s]);

// servidor não guarda nada aberto
const cru = g.get("casas/" + id).v;
t("sem conteúdo aberto nem token", !cru.includes(tok) && !cru.includes(tokA) && !/"ip"/.test(cru));

// ritmo
let lim = 0;
for (let i = 0; i < 130; i++) { const x = await call({ acao: "ler", id, tok, v: 99 }); if (x.s === 429) { lim++; break; } }
t("limite de pedidos por minuto", lim === 1);

// apagar
const r2 = await call({ acao: "criar", nome: "Z", iv: "aXY=", dados: D({}) });
t("apagar", (await call({ acao: "apagar", id: r2.d.id, tok: r2.d.tok })).s === 200 && (await call({ acao: "ler", id: r2.d.id, tok: r2.d.tok })).s === 404);
t("ação inválida", (await call({ acao: "xyz", id: r2.d.id })).s === 400);

console.log(`casa.mjs: ${ok} ok, ${fal} falhas`);
process.exit(fal ? 1 : 0);
