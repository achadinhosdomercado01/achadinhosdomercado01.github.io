# Rotina diária (para colar no Claude do Chrome)

Copie o texto entre as linhas e cole no Claude do Chrome (ou agende para rodar todo dia).

---

**Rotina diária de achadinhos.** Já estou logado no Mercado Livre, no GitHub, no Instagram e no YouTube.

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
8. Abra o vídeo `NÚMERO.mp4` e o `NÚMERO-legenda.txt` para conferir se ficaram bons (não precisa baixar: o robô posta sozinho).
9. **Publicação (automática):** não poste à mão. O robô do GitHub publica sozinho **2 vídeos por dia: às 7h sobe os 2 no YouTube Shorts agendados para 12h e 16h, e posta no Instagram Reels às 12h e às 19h** (o TikTok é agendado pelo Chrome às 10h para 12h e 20h). Para conferir, abra https://github.com/achadinhosdomercado01/achadinhosdomercado01.github.io/actions e veja se "Publicar vídeos…" ficou verde; o que já saiu fica em `videos/postados.json`.
10. **TikTok (1 toque):** o vídeo chega no TikTok como **privado** ("Só eu"). No celular, abra o TikTok → Perfil → o vídeo novo → "..." → Configurações de privacidade → "Todos". Pronto, ficou público.
11. Depois de publicar, durante o dia, veja os comentários "EU QUERO":
    - Instagram: responda por Direct com o link do site https://achadinhosdomercado01.github.io/ (procure o número do produto).
    - YouTube: responda o comentário com "Mandei! O link está no meu perfil, procure o nº NÚMERO 😉" (não cole links em comentários do YouTube, ele esconde).

eu confirmar.

Regras: não compre nada, não mude senha, não aceite termos novos sem me perguntar. Se algo travar, pare e me avise.

---
