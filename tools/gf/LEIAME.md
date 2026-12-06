# Essencial GF (/gf/) — fontes e build

- `fonte-app.html`: fonte do app (é o mesmo HTML do artifact "Governança Financeira" no Claude, slug 2182ff26-6e36-4727-937e-235afff3a965). Toda mudança no app é feita AQUI e também republicada no artifact.
- `build_gf.py`: gera `gf/index.html` e o PROMPT de `netlify/functions/ler.mjs`.
  Uso (na raiz do repositório): `python3 tools/gf/build_gf.py tools/gf/fonte-app.html . "DD/MM/AAAA HH:MM"`
  Cada troca precisa achar o texto exatamente 1 vez; se a fonte mudar e uma troca falhar, ajuste a troca.
- `teste_ui.py` (Playwright, 360/390 px, com a leitura simulada) e `teste_ler.mjs` (função ler com fetch simulado; precisa de um stub de @netlify/blobs). Ajuste os caminhos antes de rodar.
- Nunca editar `gf/index.html` à mão.
