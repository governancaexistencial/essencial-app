// Contador anônimo do Essencial: só números por dia e por evento.
// Não guarda IP, nome, e-mail, aparelho nem nada da fatura.
import { getStore } from "@netlify/blobs";
const OK = new Set(["open", "ge_t_tu", "ge_tu_sh", "ge_tu_ler", "ge_tu_reg", "ge_tu_pq", "ge_tu_carta", "ge_tu_ent", "ge_tu_canal", "ver_kids", "ver_jov", "ver_apr", "ver_apps", "ver_dia", "ver_des", "ver_pdf", "ver_wa", "kit_v", "tur_v", "tur_app", "tur_gui", "tur_canal", "tur_sem", "tur_sair", "tur_saican", "tur_emg", "tur_jaent", "tur_pl", "pl_v", "pl_c", "pl_gr", "pl_gbx", "pl_gapp", "ge_pl", "tur_rot", "rot_v", "rot_app", "rot_pl", "diag_iab", "kit3_pdf", "kitj_pdf", "demo", "doc", "manual", "plano", "clique_compra", "compra", "convite", "site", "site_app", "util_sim", "util_nao", "anuncio", "p_chip", "p_rev", "tela2", "tela3", "tela5", "imersao_v", "imersao_int", "imersao_ok", "imersao_res", "diag_v", "diag_ini", "diag_res", "diag_pdf", "linkedin", "pilar", "gf_open", "gf_volta", "gf_ini", "gf_ex", "gf_up", "gf_fim", "gf_marca", "gf_pdf", "gf_oferta", "gf_assinar", "gf_codigo", "gf_fb", "ge_open", "ge_volta", "ge_devo", "ge_cofre", "ge_diag", "ge_oferta", "ge_assinar", "ge_cupom", "ge_cap", "ge_o_ig", "ge_o_st", "ge_o_am", "ge_o_dm", "ge_o_pl", "ge_o_tu", "ge_tsem", "ge_tj", "bib_turma", "bib_tcanal", "ge_inst", "ge_app", "ge_fb", "ge_fbv","ge_lista","ge_lista_inicio","ge_lista_livro","ge_lista_diag","ge_lista_pdf","ge_lista_trecho","ge_mom1","ge_mom4","ge_ck","ge_d2","ge_d3","ge_d7","ge_d14","ge_d30","ge_t_pal","ge_t_jor","ge_t_liv", "ge_semlv", "ge_ig", "ge_li", "ge_site", "ge_post", "ge_gf", "ge_ind","ge_vid","ge_vidfim","ge_pil","guia_v","guia_pdf","guia_wa", "apres_v", "apres_int", "apres_ok", "desafio_v", "desafio_pdf", "desafio_app","desafio_img", "ge_pr", "ge_pr_sh", "ge_prv", "ge_pr_sem", "ge_dg_sh", "ge_dg_branco", "ge_dg_link", "bib_ok", "bib_pede", "bib_pl", "pl_tur", "bib_li", "bib_sobre", "sobre_v", "bib_gui", "bib_dia", "bib_des", "bib_apr", "bib_apps", "bib_kids", "bib_jov", "bib_ge", "bib_gf"]);
const H = { "Access-Control-Allow-Origin": "*", "Cache-Control": "no-store" };
export default async (req) => {
  const u = new URL(req.url);
  const e = u.searchParams.get("e") || "";
  const v = u.searchParams.get("v") === "fam" ? "_fam" : "";
  if (e === "fb" && req.method === "POST") {
    // Comentário opcional e anônimo (até 200 letras), sem IP nem aparelho.
    try {
      let t = ((await req.text()) || "").trim().slice(0, 200).replace(/\d[\d .\-\/]{3,}\d/g, "•••");
      if (t) {
        const dia = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10);
        const s = getStore({ name: "feedback", consistency: "strong" });
        const cur = (await s.get(dia, { type: "json" })) || [];
        if (cur.length < 300) { cur.push({ h: new Date(Date.now() - 3 * 36e5).toISOString().slice(11, 16), v: v ? "fam" : "ind", t }); await s.setJSON(dia, cur); }
      }
    } catch (x) {}
    return new Response(null, { status: 204, headers: H });
  }
  // origem da Biblioteca: kv_ visita, bo_ cadastro, kc_ clique no planner, kp_ compra (?o= da página)
  if (!OK.has(e) && !/^(kv|bo|kc|kp)_[a-z0-9]{1,12}$/.test(e)) return new Response(null, { status: 204, headers: H });
  try {
    const dia = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10); // horário de Brasília
    const s = getStore({ name: "metricas", consistency: "strong" });
    const cur = (await s.get(dia, { type: "json" })) || {};
    const k = e + v;
    cur[k] = (cur[k] || 0) + 1;
    await s.setJSON(dia, cur);
  } catch (x) {}
  return new Response(null, { status: 204, headers: H });
};
