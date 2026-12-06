// Leitura de faturas e extratos do Essencial · Governança Financeira (versão web, /gf/).
// - O texto ou a foto chega, vai para a API da Anthropic e a resposta volta em fluxo. Nada é guardado.
// - As instruções (PROMPT) ficam aqui no servidor: o navegador só manda o documento.
// - Limite: 8 leituras por aparelho/dia (código diário anônimo, sem IP guardado) e 300 no total por dia.
// - Precisa da variável ANTHROPIC_API_KEY no Netlify; sem ela, responde 503 e o app avisa.
// O PROMPT é escrito pelo build_gf.py a partir do app; não editar à mão.
import { getStore } from "@netlify/blobs";
import { createHash } from "node:crypto";
import { inc, dia } from "../lib/count.mjs";

const PROMPT = "Você organiza as finanças de uma família brasileira. Leia {{FONTE}} (fatura de cartão, conta de telefone, extrato bancário ou extrato do FGTS) e devolva APENAS um JSON neste formato:\n{\"documento\":\"fatura_cartao|conta_telefone|extrato_banco|extrato_fgts|outro\",\"contas\":[{\"nome\":\"\",\"tipo\":\"saida|entrada\",\"grupo\":\"casa|filhos|saude|transporte|mercado|cartoes|outros|entradas\",\"valor\":0,\"dia\":0,\"parcela_atual\":0,\"parcelas_total\":0,\"termina\":\"\"}],\"assinaturas\":[{\"nome\":\"\",\"valor\":0,\"ciclo\":\"mensal|anual\",\"dia\":0}],\"dividas\":[{\"nome\":\"\",\"tipo\":\"cartao|emprestimo|financiamento|cheque|consignado|outro\",\"parcela\":0,\"parcelas_restantes\":0,\"saldo\":0,\"juros\":0}],\"anuidade\":{\"banco\":\"\",\"valor_ano\":0},\"banco\":{\"nome\":\"\",\"tarifa_pacote_mes\":0},\"operadora\":{\"nome\":\"\",\"plano\":\"\",\"valor_mes\":0,\"servicos_inclusos\":[]},\"fgts\":{\"saldo\":0},\"gastos\":[{\"descricao\":\"\",\"valor\":0,\"categoria\":\"mercado|restaurantes|transporte|saude|compras|casa|lazer|assinaturas|educacao|outros\"}]}\nRegras: \"contas\" só o que se repete todo mês, sem compras avulsas. No extrato bancário, coloque em \"contas\" os débitos que se repetem (aluguel, condomínio, consórcio, escola, convênio, parcela de empréstimo) e as entradas que se repetem (salário, pró-labore, aluguel recebido) com tipo \"entrada\". Se o documento mostrar o número da parcela (ex.: 3/10 ou PARC 03/10), preencha parcela_atual e parcelas_total; se mostrar a data final, preencha \"termina\" como AAAA-MM. \"assinaturas\" são serviços recorrentes (streaming, música, apps, IA, nuvem, academia). \"dividas\": compras parceladas do cartão (parcelas_restantes = quantas faltam depois desta; 3/10 = 7; saldo = parcela x restantes), empréstimos, financiamentos, rotativo, cheque especial. Juros % ao mês só se estiver no documento. Se houver anuidade, preencha \"anuidade\". Em \"banco\", o banco emissor e, se houver, a tarifa mensal do pacote de serviços. Na conta de telefone, preencha \"operadora\" com o nome, o plano, o valor do mês e os serviços incluídos no plano (apps, streaming, nuvem, IA), escritos como aparecem. No extrato do FGTS, preencha \"fgts.saldo\" com o saldo total. Na fatura de cartão, liste em \"gastos\" cada compra do período (descrição e valor exatamente como aparecem, sem pagamentos, estornos ou encargos), com a categoria. Deixe zerado o que não estiver no documento: não estime. Números com ponto decimal. Nunca inclua número de cartão, conta, CPF ou endereço.";
const LIM_APARELHO = 8, LIM_DIA = 300, MAX_TEXTO = 30000, MAX_IMG = 5_500_000;
const H = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
const j = (s, o) => new Response(JSON.stringify(o), { status: s, headers: { ...H, "Content-Type": "application/json" } });

async function cota(ip) {
  try {
    const s = getStore({ name: "gf_ler", consistency: "strong" });
    const d = dia();
    const k = createHash("sha256").update("gf26|" + d + "|" + ip).digest("hex").slice(0, 20);
    const cur = (await s.get(d, { type: "json" })) || { total: 0, a: {} };
    if (cur.total >= LIM_DIA || (cur.a[k] || 0) >= LIM_APARELHO) return false;
    cur.total++; cur.a[k] = (cur.a[k] || 0) + 1;
    await s.setJSON(d, cur);
    return true;
  } catch (x) { return true; } // se o contador falhar, não trava quem está usando
}

export default async (req, context) => {
  if (req.method === "GET") return j(200, { ok: !!process.env.ANTHROPIC_API_KEY }); // o app pergunta se a leitura está ligada
  if (req.method !== "POST") return j(405, { erro: "metodo" });
  const origem = req.headers.get("origin");
  if (origem && new URL(origem).host !== new URL(req.url).host) return j(403, { erro: "origem" });
  const key = process.env.ANTHROPIC_API_KEY;
  if (!key) return j(503, { erro: "indisponivel" });

  let b;
  try { b = await req.json(); } catch (x) { return j(400, { erro: "json" }); }
  const texto = typeof b.texto === "string" ? b.texto.slice(0, MAX_TEXTO) : "";
  const imagem = typeof b.imagem === "string" && b.imagem.length <= MAX_IMG && /^[A-Za-z0-9+/=]+$/.test(b.imagem) ? b.imagem : "";
  if (!imagem && texto.trim().length < 20) return j(400, { erro: "vazio" });

  const ip = context?.ip || req.headers.get("x-nf-client-connection-ip") || "sem-ip";
  if (!(await cota(ip))) return j(429, { erro: "limite" });
  inc("gf_ler");

  const content = imagem
    ? [{ type: "image", source: { type: "base64", media_type: "image/jpeg", data: imagem } },
       { type: "text", text: PROMPT.replace("{{FONTE}}", "a imagem anexada") }]
    : [{ type: "text", text: PROMPT.replace("{{FONTE}}", "o texto abaixo") + "\n\nTEXTO:\n" + texto }];

  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({
      model: imagem ? "claude-sonnet-5-5" : "claude-haiku-5-5",
      max_tokens: 6000, temperature: 0, stream: true,
      messages: [{ role: "user", content }],
    }),
  });
  if (!r.ok || !r.body) { console.log("anthropic", r.status, (await r.text()).slice(0, 300)); return j(502, { erro: "leitura" }); }

  // Repassa só o texto da resposta, em fluxo (o Netlify permite até 60 s em fluxo).
  const enc = new TextEncoder(), dec = new TextDecoder();
  const out = new ReadableStream({
    async start(ctrl) {
      const rd = r.body.getReader(); let buf = "";
      try {
        for (;;) {
          const { done, value } = await rd.read(); if (done) break;
          buf += dec.decode(value, { stream: true });
          let i;
          while ((i = buf.indexOf("\n")) >= 0) {
            const linha = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
            if (!linha.startsWith("data:")) continue;
            try {
              const ev = JSON.parse(linha.slice(5));
              if (ev.type === "content_block_delta" && ev.delta?.type === "text_delta") ctrl.enqueue(enc.encode(ev.delta.text));
              else if (ev.type === "error") ctrl.enqueue(enc.encode("\u0000ERRO"));
            } catch (x) {}
          }
        }
      } catch (x) { ctrl.enqueue(enc.encode("\u0000ERRO")); }
      ctrl.close();
    },
  });
  return new Response(out, { status: 200, headers: { ...H, "Content-Type": "text/plain; charset=utf-8" } });
};
