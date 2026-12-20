# Rotina diária (para colar no Claude do Chrome)

Copie o texto entre as linhas e cole no Claude do Chrome (ou agende para rodar todo dia).

---

**Rotina diária de achadinhos.** Já estou logado no Mercado Livre, no GitHub e no TikTok.

1. Abra o painel de afiliados: https://www.mercadolivre.com.br/afiliados/hub — em "Produtos selecionados para você".
2. Abra https://github.com/achadinhosdomercado01/achadinhosdomercado01.github.io/blob/main/produtos.json e veja quais produtos já existem (não repita nenhum).
3. Escolha 1 produto novo: nota 4.5 ou mais, muitas vendas, de preferência com "Ganhos extras" de 15% ou mais.
4. Clique em "Compartilhar" no produto e copie o meu link de afiliado (começa com https://meli.la/).
5. Abra a página do produto e copie o endereço da foto principal (botão direito na foto → "Copiar endereço da imagem"; costuma começar com https://http2.mlstatic.com/).
6. Abra https://github.com/achadinhosdomercado01/achadinhosdomercado01.github.io/edit/main/produtos.json e adicione um item NOVO no FINAL da lista (antes do `]`), com vírgula depois do item anterior, neste formato:

```json
  {
    "n": PRÓXIMO_NÚMERO,
    "data": "AAAA-MM-DD",
    "titulo": "Nome do produto como está no anúncio",
    "nome_curto": "uma ou duas palavras, ex: fone, garrafa, perfume",
    "categoria": "Categoria curta, ex: Casa, Eletrônicos, Moda, Beleza",
    "preco": 99.90,
    "preco_antigo": 149.90,
    "avaliacao": "4.8 · +5mil vendidos",
    "vantagens": ["Vantagem real 1", "Vantagem real 2", "Vantagem real 3"],
    "imagem": "https://http2.mlstatic.com/....webp",
    "link": "https://meli.la/xxxxxxx"
  }
```

   - Use números com ponto (99.90), sem "R$".
   - As vantagens têm que ser curtas (até 3 palavras) e verdadeiras, tiradas do anúncio.
   - Clique em "Commit changes" para salvar.
7. Espere uns 5 minutos. O robô do GitHub faz o vídeo sozinho. Ele aparece em
   https://github.com/achadinhosdomercado01/achadinhosdomercado01.github.io/tree/main/videos como `NÚMERO.mp4`, junto com `NÚMERO-legenda.txt`.
8. Baixe o vídeo (abra o arquivo e clique no botão de download).
9. Abra https://www.tiktok.com/upload . Me avise para eu escolher o arquivo do vídeo. Depois cole a legenda do arquivo `NÚMERO-legenda.txt`.
10. Antes de clicar em Publicar, me mostre como ficou e espere eu confirmar.

Regras: não compre nada, não mude senha, não aceite termos novos sem me perguntar. Se algo travar, pare e me avise.

---
