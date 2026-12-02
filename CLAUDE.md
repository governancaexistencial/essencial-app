# Regras para quem mexe neste repositório (app Essencial)

1. O `main` do GitHub é a versão oficial. Antes de editar ou publicar: `git pull`.
2. Nunca copie um `index.html` de outra pasta (ex.: saída de `build.sh` / `pwa`) por cima deste repositório sem antes trazer para as fontes as mudanças que já estão no `main`. Compare com `git log` / `git diff` antes.
3. Os 4 arquivos do app são iguais e mudam juntos: `index.html`, `familia/index.html`, `hub/index.html`, `hub/familia/index.html`. Atualize também `VERSAO="DD/MM/AAAA HH:MM"`.
4. Toda mudança feita direto aqui (fora do build) entra no registro abaixo, para quem usa o build portar para as fontes.
5. Netlify cobra crédito por publicação: commits só de documentação levam `[skip netlify]` na mensagem.

## Registro de mudanças feitas direto no main

- 30/11/2026 · 780e1be e 496382b (pedido do André, chat de desempenho):
  - Etapa 1: o bloco `<details class="manual" id="manD">` passou para ANTES de `<div class="slots">` (continua fechado, sem `open`). Resumo: **"Comece rápido: marque o que você paga"** / "Toque nos serviços que você assina. Não precisa enviar arquivo." Texto interno: "…envie a fatura abaixo para achar o que você esqueceu."
  - Entre o bloco e os slots: `<p class="lead small orup">Ou envie a fatura do cartão e a conta do celular para achar tudo:</p>`; CSS `.slots{…margin-top:8px}.orup{margin:18px 0 0}`.
  - Título da etapa 1: "Marque o que você paga ou envie seus documentos". Tela inicial: "Leva 1 minuto. Não precisa enviar arquivo."
  - Aviso (toast) agora embaixo da tela: `.toast{top:auto!important;bottom:calc(24px + env(safe-area-inset-bottom))!important}` (antes `.toast{bottom:auto!important}`).
  - Mensagem ao marcar serviço: `` say("st1",`✓ ${BY[id].name}: ${brl(BY[id].price)}/mês (preço de tabela, ajuste depois)`) `` (antes "…entrou na lista. Confira o valor: … é só uma referência.").
- 30/11/2026 · publicação pelo build (chat principal): pergunta de item marcado à mão "Você marcou o X (R$ por mês). Você usa?"; "Minhas respostas" com botões "Alterar" de largura fixa; "Recomeçar do zero" pergunta se mantém ou apaga as metas; meta mensal permite mudar "Começar em" ao alterar; PDF com falha mostra código do erro, botão "Copiar o resumo" e "Reportar este erro por e-mail"; tabela Grátis × Completo com Minhas metas e Relatório do mês. Fontes: site/index.html e mk_pwa.py.
- 30/11/2026 22h50 · chat principal (fonte hub/hub.js): o card "Meu diagnóstico" do início se atualiza quando uma simulação é apagada em "Minhas simulações" (observa a lista) e não mostra mais "· ·" duplicado.
- 01/12/2026 14h50 · build (chat principal): feedback anônimo no fim do plano ("O Essencial te ajudou?" 👍/👎 + comentário opcional de até 200 letras; eventos util_sim/util_nao no track.mjs e comentários no store "feedback", lidos em stats.mjs como "comentarios"); em "Meus serviços", cada serviço tem "Planos e ofertas" (planos menores de TIERS, até 3 ofertas de OFFERS, link oficial para mudar ou cancelar, "Preços conferidos em 27/11/2026"); vitrine mostra a data conferida; favicon.ico, apple-touch-icon-precomposed.png e robots.txt na raiz. Fontes: site/index.html e netlify-src/.
- 02/12/2026 06h30 · build (chat principal): tela inicial com "Começar em 1 minuto" (botão maior, no topo) e "Grátis. Não precisa enviar arquivo nem criar conta."; passo 1 do "como funciona" = "Marque os serviços que você paga…"; "Ver um exemplo" em contorno para quem entra pela 1ª vez; cards Meu mês/Minhas metas/mensagem recolhidos em "Também no app…" só para quem entra pela 1ª vez (hub/hub.js e hub.css); quem chega pelo anúncio (fbclid/utm/Instagram) vai direto à etapa 1 com "Comece rápido" aberto (evento "anuncio" no track.mjs); botão fixo "Continuar para conferir ›" na etapa 1 depois do 1º serviço marcado (some com painel aberto); toast sobe acima dele. Fontes: site/index.html, hub/, netlify-src/, mk_validade.py.
- 02/12/2026 07h15 · build (chat principal): contadores por passo da jornada (anônimos, 1 por aparelho/dia): p_chip (marcou serviço na etapa 1), p_rev (abriu "Confira seus serviços"), tela2/tela3/tela5 (go para essas telas); track.mjs aceita os novos eventos. Fontes: site/index.html e netlify-src/.
