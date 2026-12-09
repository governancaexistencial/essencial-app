# Essencial GF (/gf/) — fontes e build

- `fonte-app.html`: fonte do app (é o mesmo HTML do artifact "Governança Financeira" no Claude, slug 2182ff26-6e36-4727-937e-235afff3a965). Toda mudança no app é feita AQUI e também republicada no artifact. O código da casa compartilhada da web (`cw*`) e do link do plano (`lerHash`, `planoOferta`) fica na fonte, mas só roda quando `window.GF_WEB` existe (a versão do Claude continua com o banco do Claude).
- `leitor-local.js`: leitor de fatura do cartão, conta de telefone, extrato do banco e do FGTS no próprio celular (código copiado do Essencial + adaptador para o formato da leitura por IA). O build coloca ele na versão web; sem a chave da IA é ele que lê; com a chave, a IA lê e ele entra se a IA falhar (menos foto).
- `build_gf.py`: gera `gf/index.html` e o PROMPT de `netlify/functions/ler.mjs`.
  Uso (na raiz do repositório): `python3 tools/gf/build_gf.py tools/gf/fonte-app.html . "DD/MM/AAAA HH:MM"` (data e hora reais de Brasília: aparece no app como "Versão de …"; atualize também VERSAO_APP na fonte)
  Cada troca precisa achar o texto exatamente 1 vez; se a fonte mudar e uma troca falhar, ajuste a troca.
- Nunca editar `gf/index.html` à mão. O repositório é público: nunca colocar dados da família aqui (o link pessoal do plano é gerado fora do repositório).

## Testes (todos locais; o sandbox não acessa o site)
Precisa de um stub de `@netlify/blobs` em `../node_modules/@netlify/blobs` (fora do repositório; em memória, com `getWithMetadata` e `onlyIfMatch`/`onlyIfNew`).
1. `node tools/gf/teste_casa.mjs` — função da casa compartilhada (criar, convidar, entrar, ler, gravar, 409, remover, só vê, convite usado/expirado, limites).
2. `node tools/gf/teste_ler.mjs` — leitura de faturas com fetch simulado.
3. `node tools/gf/servidor_teste.mjs 8766 &` (estáticos + casa.mjs de verdade) e então:
   - `python3 tools/gf/teste_casa_ui.py` — dois/três celulares: compartilhar, entrar pelo link, marcar e ver no outro, edição simultânea, sem internet, só vê, sair, remover.
   - `python3 tools/gf/teste_ui.py [pasta_fotos]` — revisão geral em 360 e 390 px.
   - `python3 tools/gf/teste_saldos.py` — dez fechado sem marcar → jan/fev: pendentes separados (a receber, a pagar, a guardar), saldo real x previsto com data, Reabrir direto, mesmo saldo previsto fechando ou reabrindo, PDF com Real/Previsto.
   - `python3 tools/gf/teste_pendentes.py` — dez → jan → fev com o relógio simulado: contas não pagas viram pendentes, saldo só com o que foi pago, marcar depois ajusta tudo, dívida quitada para de cobrar.
   - `python3 tools/gf/teste_leitura_local.py PASTA_PDFJS PASTA_PDFS` — lê PDFs de fatura, conta Vivo, extrato e PDF com senha no navegador (pdf.js servido localmente).
   - `python3 tools/gf/teste_plano.py plano_hash.txt planilha_tot.json` — link pessoal do plano (arquivos com dados reais ficam FORA do repositório).

## Link pessoal do plano
`https://<host>/gf/#plano=<JSON do importar/familia, deflate-raw, base64url>`. O "#" não sai do celular. Quando a planilha mudar: atualizar `importar/familia` no banco do artifact, gerar o link de novo e mandar ao o dono (atualizar mantém marcações, metas e itens manuais).
