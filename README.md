# Achadinhos do Mercado_01

Página de links da bio + robô que faz vídeos de achadinhos (afiliados Mercado Livre).

- **Site:** https://jaderlucaslucas0-creator.github.io/achadinhosdomercado_01/ (lê `produtos.json`; o produto de número mais alto vira o "Produto do dia").
- **Produtos:** `produtos.json` — cada item tem número, título, preço, foto e link de afiliado.
- **Vídeos:** toda vez que `produtos.json` muda, o GitHub Actions roda `robo/fazer_video.py` e salva `videos/<n>.mp4` e `videos/<n>-legenda.txt` para cada produto novo.
- **Rotina diária:** veja `ROTINA.md` (texto para o Claude do Chrome).

## Ligar o site (uma vez só)
Settings → Pages → Source: "Deploy from a branch" → Branch: `main` / `(root)` → Save.

## Refazer um vídeo
Actions → "Fazer vídeos dos produtos novos" → Run workflow → digite o número.
