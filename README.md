# Achadinhos do Mercado_01

Página de links da bio + robô que faz vídeos de achadinhos (afiliados Mercado Livre).

- **Site:** https://achadinhosdomercado01.github.io/ (lê `produtos.json`; o produto só aparece quando o vídeo dele está público de verdade (`no_ar` ou número do Reel em `videos/postados.json`, anotado por `robo/conferir_no_ar.py`); agendado não vale; `"liberado": true` ou `false` no produto manda mais que a regra; o de número mais alto entre os que aparecem vira o "Achado do dia").
- **Produtos:** `produtos.json` — cada item tem número, título, preço, foto e link de afiliado.
- **Vídeos:** toda vez que `produtos.json` muda, o GitHub Actions roda `robo/fazer_video.py` e salva `videos/<n>.mp4` e `videos/<n>-legenda.txt` para cada produto novo.
- **Rotina diária:** veja `ROTINA.md` (texto para o Claude do Chrome).

## Ligar o site (uma vez só)
Settings → Pages → Source: "Deploy from a branch" → Branch: `main` / `(root)` → Save.

## Publicação automática (YouTube Shorts + Instagram Reels + TikTok)
O fluxo **"Publicar vídeos no YouTube, Instagram e TikTok"** (`robo/postar.py`) publica sozinho **1 vídeo por dia, às 12:00 (Brasília), no YouTube e no Instagram**, na ordem dos números (se tiver vários prontos, sai um por dia). Publica como **público**, usando as legendas de `videos/<n>-legenda.txt`. O que já foi publicado fica em `videos/postados.json` (nunca posta duas vezes). Para publicar na hora: Actions → "Publicar vídeos…" → Run workflow (publica todos os pendentes, ou só o número que você digitar). Para mudar os horários, edite as linhas `cron` em `.github/workflows/publicar.yml` (estão em UTC: horário de Brasília + 3).

Sem as chaves abaixo, a rede é simplesmente pulada. Salve cada uma em **Settings → Secrets and variables → Actions → New repository secret**.

**YouTube** (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`)
1. Em https://console.cloud.google.com crie um projeto e ative a **YouTube Data API v3**.
2. Tela de consentimento OAuth: tipo "Externo", adicione seu e-mail como usuário de teste e **publique o app** ("Em produção"; em modo de teste o token vence em 7 dias).
3. Credenciais → Criar ID do cliente OAuth → **App para computador**. Copie o ID e a chave secreta.
4. No seu computador (com o GitHub CLI logado: `gh auth login`): `python robo/pegar_token_youtube.py`. Ele pede o ID e a chave secreta, abre o navegador para você autorizar com a conta do canal e **grava os 3 segredos no GitHub sozinho**.
5. **Atenção:** projetos novos da API não verificados pelo Google só conseguem enviar vídeos **privados**. Para sair público, peça a auditoria em https://support.google.com/youtube/contact/yt_api_form (o robô avisa no log se o vídeo ficou privado).

**Instagram** (`IG_USER_ID`, `IG_ACCESS_TOKEN`)
1. A conta precisa ser **profissional** (Criador de conteúdo ou Empresa).
2. Em https://developers.facebook.com crie um app, adicione o produto **Instagram → API com login do Instagram** e, em "Gerar tokens de acesso", conecte a conta com a permissão `instagram_business_content_publish`.
3. Copie o **ID da conta** (`IG_USER_ID`) e o **token** (`IG_ACCESS_TOKEN`). Esse token dura 60 dias: renove antes de vencer.
4. O Instagram baixa o vídeo do site (GitHub Pages), então o site precisa estar ligado.

**TikTok** (`TT_CLIENT_KEY`, `TT_CLIENT_SECRET`, `TT_REFRESH_TOKEN`)
1. Em https://developers.tiktok.com crie um app, adicione os produtos **Login Kit** e **Content Posting API** (com "Direct Post" ligado) e os escopos `user.info.basic` e `video.publish`.
2. No Login Kit, cadastre o Redirect URI: `https://achadinhosdomercado01.github.io/tiktok.html`.
3. No seu computador: `pythonw robo/pegar_token_tiktok.py --janela` (ou `python robo/pegar_token_tiktok.py` no terminal). Ele pede o Client key e o Client secret, abre o TikTok para você autorizar, e você cola o código que a página mostrar. Os 3 segredos vão para o GitHub sozinhos. O token vale 1 ano.
4. **Atenção:** o app está em modo **Sandbox** e não foi para a revisão do TikTok (o TikTok costuma recusar apps que postam sozinhos). Por isso os vídeos saem como **privados**: abra o vídeo no app do TikTok e mude a privacidade para "Todos" (1 toque por vídeo).

## Refazer um vídeo
Actions → "Fazer vídeos dos produtos novos" → Run workflow → digite o número.

## Resposta automática do "EU QUERO" (Instagram)

O workflow **Responder "EU QUERO" no Instagram** roda de 15 em 15 minutos (`robo/responder.py`). Quem comentar "quero" ou "link" num Reel recebe o link de afiliado do produto no **Direct**, e o comentário ganha uma resposta pública ("Te mandei o link no Direct! 📩"). Se o Direct falhar, a resposta pública manda procurar o nº no site. Cada comentário é respondido uma vez só (anotado em `videos/respondidos.json`).
Para testar sem mandar nada: Actions → Responder "EU QUERO" → Run workflow → modo `teste`.
No TikTok e no YouTube a resposta continua sendo à mão.

## Stories e conferência de preço

- Quando o Reel sai no Instagram, o robô posta o mesmo vídeo nos **Stories** (fica em `instagram_story` no `videos/postados.json`). Se o Story falhar, o Reel continua valendo.
- Toda manhã a tarefa do produto do dia confere no Mercado Livre o preço dos vídeos que ainda vão sair. Se o preço mudou e o vídeo ainda não saiu em nenhuma rede, ela atualiza o preço e o vídeo é refeito. Se ficou caro demais ou acabou, ela marca `"pausado": true` no `produtos.json` e o robô pula esse número (e `"esgotado": true` esconde do site).

## Horários agendados (1 vídeo por dia, sem atraso do GitHub)

- **YouTube:** às 7h o robô sobe o vídeo do dia como privado, com `publishAt` para 12h; o próprio YouTube deixa público na hora certa.
- **Instagram:** o Agendador de Tarefas do Windows do PC do dono ("Achadinhos - Instagram 19h", com horários 12h e 19h; script em `%USERPROFILE%\Achadinhos\disparar-instagram.ps1`) roda `gh workflow run publicar.yml -f redes=instagram -f limite=1`. Os horários de 12h e 19h do próprio GitHub ficam de reserva; o das 19h só posta se o das 12h não saiu.
- **TikTok:** a tarefa do Claude das 10h agenda o vídeo do dia no TikTok Studio para 12h.
- **Cota:** nos horários agendados (e com `limite`) saem no máximo 1 vídeo por dia em cada rede (`youtube_em`, `youtube_hora`, `instagram_em`, `tiktok_em` em `videos/postados.json`).
- **Produtos:** a tarefa das 5h mantém 4 produtos na fila (até 3 novos por dia).
