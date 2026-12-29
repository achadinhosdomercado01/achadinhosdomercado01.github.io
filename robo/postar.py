"""Publica no YouTube (Shorts), no Instagram (Reels) e no TikTok os vídeos de videos/ que ainda não foram publicados.

Uso:  python robo/postar.py            -> publica todos os que faltam
      python robo/postar.py 3          -> publica só o nº 3 (se ainda não foi)

Segredos (variáveis de ambiente / GitHub Secrets). Sem os de uma rede, ela é pulada:
  YouTube:   YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
  Instagram: IG_USER_ID, IG_ACCESS_TOKEN
  TikTok:    TT_CLIENT_KEY, TT_CLIENT_SECRET, TT_REFRESH_TOKEN
Opcional:    VIDEO_BASE_URL  (padrão: o site do GitHub Pages)
             LIMITE          (quantos vídeos publicar por rodada; 0 ou vazio = todos)

O que já foi publicado fica anotado em videos/postados.json, para nunca postar duas vezes.
"""
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEOS = os.path.join(RAIZ, "videos")
POSTADOS = os.path.join(VIDEOS, "postados.json")
BASE_URL = os.environ.get("VIDEO_BASE_URL", "https://achadinhosdomercado01.github.io/videos/").rstrip("/") + "/"
# "API do Instagram com login do Instagram" (não precisa de página do Facebook).
# Se o seu token for do login do Facebook, defina IG_GRAPH_URL=https://graph.facebook.com/v21.0
GRAPH = (os.environ.get("IG_GRAPH_URL") or "https://graph.instagram.com/v21.0").rstrip("/")


# ---------- utilidades ----------
def http(method, url, data=None, headers=None, timeout=120):
    """Faz uma requisição e devolve (status, headers, corpo_bytes). Erros HTTP viram SystemExit com a mensagem."""
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"{method} {url.split('?')[0]} -> HTTP {e.code}: {corpo[:800]}")


def ler_legenda(n):
    """Lê videos/<n>-legenda.txt e devolve {'instagram', 'yt_titulo', 'yt_descricao'}."""
    txt = open(os.path.join(VIDEOS, f"{n}-legenda.txt"), encoding="utf-8").read()
    partes, atual = {}, None
    for linha in txt.splitlines():
        s = linha.strip()
        if s.startswith("=====") and s.endswith("====="):
            atual = "instagram" if "INSTAGRAM" in s.upper() else "youtube" if "YOUTUBE" in s.upper() else None
            partes[atual] = []
            continue
        if atual:
            partes[atual].append(linha)
    ig = "\n".join(partes.get("instagram", [])).strip()
    yt = "\n".join(partes.get("youtube", []))
    titulo, desc, campo = [], [], None
    for linha in yt.splitlines():
        s = linha.strip().upper()
        if s.startswith("TÍTULO:") or s.startswith("TITULO:"):
            campo = titulo; continue
        if s.startswith("DESCRIÇÃO:") or s.startswith("DESCRICAO:"):
            campo = desc; continue
        if campo is not None:
            campo.append(linha)
    t = " ".join(x.strip() for x in titulo if x.strip())
    t = t.replace("<", "").replace(">", "")[:100]  # regras do YouTube
    d = "\n".join(desc).strip().replace("<", "").replace(">", "")[:5000]
    if not ig or not t:
        raise RuntimeError(f"legenda do nº {n} está incompleta")
    return {"instagram": ig[:2200], "yt_titulo": t, "yt_descricao": d}


def carregar_postados():
    if os.path.exists(POSTADOS):
        return json.load(open(POSTADOS, encoding="utf-8"))
    return {}


def salvar_postados(p):
    with open(POSTADOS, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


# ---------- YouTube ----------
def youtube_token():
    corpo = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    _, _, r = http("POST", "https://oauth2.googleapis.com/token", corpo,
                   {"Content-Type": "application/x-www-form-urlencoded"})
    return json.loads(r)["access_token"]


BRASILIA = datetime.timezone(datetime.timedelta(hours=-3))


def hoje():
    return datetime.datetime.now(BRASILIA).strftime("%Y-%m-%d")


def horario(hora, folga_min=10):
    """"16:00" (Brasília) de hoje -> datetime; None se vazio."""
    if not hora:
        return None
    h, m = (int(x) for x in hora.split(":"))
    return datetime.datetime.now(BRASILIA).replace(hour=h, minute=m, second=0, microsecond=0)


def horario_youtube(hora, dia=None):
    """Se a hora (Brasília) ainda está a mais de 10 min, devolve em UTC no formato do YouTube; senão None (publica já)."""
    alvo = horario(hora)
    if alvo and dia:  # dia = "AAAA-MM-DD" (agendar a semana); sem dia, vale hoje
        a, m, d = (int(x) for x in dia.split("-"))
        alvo = alvo.replace(year=a, month=m, day=d)
    if not alvo or alvo - datetime.datetime.now(BRASILIA) < datetime.timedelta(minutes=10):
        return None
    return alvo.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def horas(var):
    return [h.strip() for h in (os.environ.get(var) or "").split(",") if h.strip()]


def postar_youtube(n, leg, token, hora=None, dia=None):
    caminho = os.path.join(VIDEOS, f"{n}.mp4")
    tamanho = os.path.getsize(caminho)
    quando = horario_youtube(hora, dia)
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    if quando:  # sobe agora como privado e o próprio YouTube deixa público no horário
        status.update(privacyStatus="private", publishAt=quando)
        print(f"  YouTube: agendado para {quando} (UTC)")
    meta = {
        "snippet": {"title": leg["yt_titulo"], "description": leg["yt_descricao"],
                    "categoryId": "26", "defaultLanguage": "pt-BR"},
        "status": status,
    }
    _, h, _ = http("POST",
                   "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                   json.dumps(meta).encode(),
                   {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                    "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(tamanho)})
    destino = h["Location"]
    with open(caminho, "rb") as f:
        _, _, r = http("PUT", destino, f.read(),
                       {"Authorization": f"Bearer {token}", "Content-Type": "video/mp4"}, timeout=900)
    vid = json.loads(r)
    status = vid.get("status", {}).get("privacyStatus")
    if quando and not vid.get("status", {}).get("publishAt"):
        print("  AVISO: o YouTube não guardou o agendamento; o vídeo ficou privado.")
    elif not quando and status != "public":
        print(f"  AVISO: o YouTube deixou o vídeo como '{status}'. Projetos da API não verificados só podem "
              "enviar vídeos privados; veja o README.")
    capa = os.path.join(VIDEOS, f"{n}-capa.jpg")
    if os.path.exists(capa):
        try:
            http("POST", f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid['id']}",
                 open(capa, "rb").read(), {"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
            print("  YouTube: capa colocada.")
        except Exception as e:  # canal sem verificação por telefone não pode usar capa própria
            print(f"  YouTube: não deu para colocar a capa ({str(e)[:200]})")
    return vid["id"]


# ---------- Instagram ----------
def esperar_url(url, tamanho, tentativas=30):
    """Espera o GitHub Pages publicar o vídeo (até ~10 min)."""
    for _ in range(tentativas):
        try:
            _, h, _ = http("HEAD", url, timeout=30)
            if int(h.get("Content-Length", "0")) == tamanho:
                return
        except Exception:
            pass
        time.sleep(20)
    raise RuntimeError(f"o vídeo não ficou disponível em {url}")


def ig_campos(leg, tipo, n=None):
    if tipo == "STORIES":
        return {"media_type": "STORIES"}
    c = {"media_type": "REELS", "caption": leg["instagram"], "share_to_feed": "true"}
    if n is not None and os.path.exists(os.path.join(VIDEOS, f"{n}-capa.jpg")):
        c["cover_url"] = f"{BASE_URL}{n}-capa.jpg"  # capa feita pelo robô
    return c


def ig_container_upload(n, leg, uid, tok, tipo="REELS"):
    """Envia o arquivo direto para a Meta (upload "resumable"), sem a Meta precisar baixar do site."""
    caminho = os.path.join(VIDEOS, f"{n}.mp4")
    corpo = urllib.parse.urlencode(dict(ig_campos(leg, tipo, n), upload_type="resumable", access_token=tok)).encode()
    _, _, r = http("POST", f"{GRAPH}/{uid}/media", corpo)
    resp = json.loads(r)
    container = resp["id"]
    versao = GRAPH.rsplit("/", 1)[-1]
    destino = resp.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{versao}/{container}"
    dados = open(caminho, "rb").read()
    http("POST", destino, dados, {"Authorization": f"OAuth {tok}", "offset": "0",
                                  "file_size": str(len(dados))}, timeout=900)
    return container


def ig_container_url(n, leg, uid, tok, tipo="REELS"):
    url = f"{BASE_URL}{n}.mp4"
    esperar_url(url, os.path.getsize(os.path.join(VIDEOS, f"{n}.mp4")))
    corpo = urllib.parse.urlencode(dict(ig_campos(leg, tipo, n), video_url=url, access_token=tok)).encode()
    _, _, r = http("POST", f"{GRAPH}/{uid}/media", corpo)
    return json.loads(r)["id"]


def ig_esperar(container, tok):
    """Espera a Meta processar o vídeo. Devolve None se ficou pronto, ou o motivo da recusa."""
    for _ in range(60):  # até ~10 min processando
        _, _, r = http("GET", f"{GRAPH}/{container}?" + urllib.parse.urlencode(
            {"fields": "status_code,status", "access_token": tok}))
        st = json.loads(r)
        if st.get("status_code") == "FINISHED":
            return None
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            return f"Instagram recusou o vídeo: {st}"
        time.sleep(10)
    return "Instagram demorou demais para processar o vídeo"


def postar_instagram(n, leg, tipo="REELS"):
    """Publica o vídeo como Reel (com legenda) ou como Story (tipo="STORIES").
    A Meta às vezes recusa um envio sem motivo ("ProcessingFailedError", 2207076),
    então tenta de novo com um envio novo antes de desistir."""
    uid, tok = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    tentativas = [ig_container_upload, ig_container_upload, ig_container_url, ig_container_upload, ig_container_url]
    erro = None
    for i, criar in enumerate(tentativas, 1):
        if i > 1:
            print(f"  tentando de novo ({i}/{len(tentativas)}) daqui a 60 s...")
            time.sleep(60)
        try:
            container = criar(n, leg, uid, tok, tipo)
        except Exception as e:
            erro = f"envio ({criar.__name__}) falhou: {e}"
            print(f"  {erro}")
            continue
        erro = ig_esperar(container, tok)
        if erro is None:
            corpo = urllib.parse.urlencode({"creation_id": container, "access_token": tok}).encode()
            _, _, r = http("POST", f"{GRAPH}/{uid}/media_publish", corpo)
            return json.loads(r)["id"]
        print(f"  {erro}")
    raise RuntimeError(erro)


# ---------- TikTok ----------
TT = "https://open.tiktokapis.com/v2"


def tiktok_token():
    corpo = urllib.parse.urlencode({
        "client_key": os.environ["TT_CLIENT_KEY"], "client_secret": os.environ["TT_CLIENT_SECRET"],
        "grant_type": "refresh_token", "refresh_token": os.environ["TT_REFRESH_TOKEN"],
    }).encode()
    _, _, r = http("POST", f"{TT}/oauth/token/", corpo, {"Content-Type": "application/x-www-form-urlencoded"})
    r = json.loads(r)
    if "access_token" not in r:
        raise RuntimeError(f"TikTok não renovou o token: {r}")
    return r["access_token"]


def tt_post(caminho, token, dados):
    _, _, r = http("POST", f"{TT}{caminho}", json.dumps(dados).encode(),
                   {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    r = json.loads(r)
    if r.get("error", {}).get("code", "ok") != "ok":
        raise RuntimeError(f"TikTok {caminho}: {r['error']}")
    return r.get("data", {})


def postar_tiktok(n, leg, token):
    caminho = os.path.join(VIDEOS, f"{n}.mp4")
    tamanho = os.path.getsize(caminho)
    opcoes = tt_post("/post/publish/creator_info/query/", token, {}).get("privacy_level_options", [])
    privacidade = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opcoes else (opcoes or ["SELF_ONLY"])[-1]
    if privacidade != "PUBLIC_TO_EVERYONE":
        print(f"  AVISO: o TikTok só deixou publicar como '{privacidade}'. Apps ainda não aprovados pelo "
              "TikTok só postam como privado; veja o README.")
    d = tt_post("/post/publish/video/init/", token, {
        "post_info": {"title": leg["instagram"], "privacy_level": privacidade,
                      "disable_duet": False, "disable_comment": False, "disable_stitch": False},
        "source_info": {"source": "FILE_UPLOAD", "video_size": tamanho,
                        "chunk_size": tamanho, "total_chunk_count": 1},
    })
    with open(caminho, "rb") as f:
        http("PUT", d["upload_url"], f.read(),
             {"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{tamanho - 1}/{tamanho}"}, timeout=900)
    for _ in range(60):  # até ~10 min processando
        st = tt_post("/post/publish/status/fetch/", token, {"publish_id": d["publish_id"]})
        if st.get("status") == "PUBLISH_COMPLETE":
            return d["publish_id"]
        if st.get("status") == "FAILED":
            raise RuntimeError(f"TikTok recusou o vídeo: {st.get('fail_reason')}")
        time.sleep(10)
    raise RuntimeError("TikTok demorou demais para processar o vídeo")


# ---------- Story dos Reels agendados no Meta Business Suite ----------
def achar_reel(n, postados, publicados):
    """Acha o Reel agendado do nº n: pelo "(nº X)" da legenda ou, se o Reel saiu SEM legenda,
    pelo dia e horário marcados (no dia, o nº menor sai no 1º horário e o maior no 2º)."""
    m = next((x for x in publicados if f"(nº {n})" in (x.get("caption") or "")), None)
    if m:
        return m
    dia = postados[n].get("instagram_em")
    do_dia = sorted((k for k, r in postados.items() if dia and r.get("instagram_em") == dia), key=int)
    hs = horas("IG_HORAS") or ["12:00", "19:00"]
    if len(do_dia) != len(hs):
        return None  # sem certeza de qual é: melhor não adivinhar
    hora = hs[do_dia.index(n)]
    usados = {str(r.get("instagram")) for r in postados.values()}
    certos = []
    for x in publicados:
        if (x.get("caption") or "").strip() or str(x["id"]) in usados or x.get("media_product_type") != "REELS":
            continue
        quando = datetime.datetime.strptime(x["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(BRASILIA)
        alvo = quando.replace(hour=int(hora[:2]), minute=int(hora[3:]), second=0)
        if quando.strftime("%Y-%m-%d") == dia and abs((quando - alvo).total_seconds()) <= 45 * 60:
            certos.append(x)
    return certos[0] if len(certos) == 1 else None


def stories_dos_agendados(postados):
    """Reels agendados à mão (instagram = "agendado") não ganham Story sozinhos.
    Quando o Reel aparece publicado no perfil, posta o mesmo vídeo no Story."""
    uid, tok = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    faltam = [n for n, r in postados.items() if r.get("instagram") == "agendado" and "instagram_story" not in r]
    if not faltam:
        return
    agora = datetime.datetime.now(BRASILIA) + datetime.timedelta(minutes=10)
    hoje_ag = [n for n, r in postados.items() if r.get("instagram_em") == hoje() and str(r.get("instagram", "")).startswith(("agendado", "1"))]
    esperado = min(len(hoje_ag), sum(1 for h in horas("IG_HORAS") if horario(h) <= agora)) if horas("IG_HORAS") else 0
    for volta in range(9):  # o Reel agendado pode levar alguns minutos para aparecer
        _, _, r = http("GET", f"{GRAPH}/{uid}/media?" + urllib.parse.urlencode(
            {"fields": "id,caption,media_product_type,timestamp", "limit": 25, "access_token": tok}))
        publicados = json.loads(r).get("data", [])
        achados = 0
        for n in list(faltam):
            m = achar_reel(n, postados, publicados)
            if not m:
                continue
            reg = postados[n]; reg["instagram"] = m["id"]; achados += 1
            if not (m.get("caption") or "").strip():
                print(f"nº {n}: ATENÇÃO, o Reel saiu SEM LEGENDA; coloque a legenda no Instagram")
            if reg.get("instagram_em") != hoje():  # vídeo antigo: guarda o id, mas não enche o Story de coisa velha
                print(f"nº {n}: Reel antigo encontrado (id {m['id']}), sem Story")
                salvar_postados(postados); faltam.remove(n)
                continue
            print(f"nº {n}: Reel agendado já saiu (id {m['id']}); postando o Story...")
            try:
                reg["instagram_story"] = postar_instagram(int(n), ler_legenda(int(n)), "STORIES")
                print(f"nº {n}: Story do Instagram ok -> id {reg['instagram_story']}")
            except Exception as e:
                print(f"nº {n}: Story do Instagram não saiu: {e}")
            salvar_postados(postados); faltam.remove(n)
        ja = sum(1 for n in hoje_ag if "instagram_story" in postados[n] or not str(postados[n].get("instagram")).startswith("agendado"))
        if not faltam or ja >= esperado:
            break
        print("  esperando o Reel agendado aparecer no perfil...")
        time.sleep(60)


# ---------- principal ----------
def agendar_semana_youtube():
    """SEMANA=1: agenda no YouTube, cada um às 12:00 do seu "postar_em", os vídeos dos próximos 7 dias que ainda não subiram."""
    postados, token, falhas = carregar_postados(), None, 0
    with open(os.path.join(RAIZ, "produtos.json"), encoding="utf-8") as f:
        produtos = json.load(f)
    hora = (horas("YT_HORAS") or ["12:00"])[0]
    fim = (datetime.datetime.now(BRASILIA) + datetime.timedelta(days=6)).strftime("%Y-%m-%d")
    for p in sorted(produtos, key=lambda x: x["n"]):
        n, dia = p["n"], p.get("postar_em") or ""
        if p.get("pausado") or not hoje() <= dia <= fim or "youtube" in postados.get(str(n), {}):
            continue
        if not all(os.path.exists(os.path.join(VIDEOS, f"{n}{x}")) for x in (".mp4", "-legenda.txt")):
            print(f"nº {n}: sem vídeo ou legenda, pulando."); continue
        if not horario_youtube(hora, dia):
            print(f"nº {n}: já passou das {hora} de {dia}, pulando."); continue
        try:
            token = token or youtube_token()
            vid = postar_youtube(n, ler_legenda(n), token, hora, dia)
            postados.setdefault(str(n), {}).update(youtube=vid, youtube_em=dia, youtube_hora=hora)
            salvar_postados(postados)
            print(f"nº {n}: YouTube agendado para {dia} {hora} -> https://youtube.com/shorts/{vid}")
        except Exception as e:
            falhas += 1; print(f"nº {n}: YouTube FALHOU: {e}")
    if falhas:
        raise SystemExit(f"{falhas} agendamento(s) falharam")


def main():
    if os.environ.get("SEMANA") == "1":
        return agendar_semana_youtube()
    so = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].strip() else None
    tem_yt = all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    tem_ig = all(os.environ.get(k) for k in ("IG_USER_ID", "IG_ACCESS_TOKEN"))
    tem_tt = all(os.environ.get(k) for k in ("TT_CLIENT_KEY", "TT_CLIENT_SECRET", "TT_REFRESH_TOKEN"))
    redes = (os.environ.get("REDES") or "").lower()  # ex.: "youtube" -> só o YouTube nesta rodada
    if redes:
        tem_yt, tem_ig, tem_tt = tem_yt and "youtube" in redes, tem_ig and "instagram" in redes, tem_tt and "tiktok" in redes
        print(f"Nesta rodada: só {redes}")
    if tem_ig:
        try:
            stories_dos_agendados(carregar_postados())
        except Exception as e:
            print(f"Story dos agendados: erro {e}")
    # Nos horários agendados: até N vídeos por dia em cada rede (N = horários em YT_HORAS / IG_HORAS).
    #   YouTube: sobe de manhã já agendado, cada vídeo num horário livre de hoje.
    #   Instagram: só posta quando já chegou um horário que ainda não teve vídeo (evita adiantar o 2º).
    cotas = None
    if os.environ.get("POR_DIA") == "1":
        regs = carregar_postados().values()
        de_hoje = lambda rede: [r for r in regs if r.get(f"{rede}_em") == hoje()]
        agora = datetime.datetime.now(BRASILIA) + datetime.timedelta(minutes=10)
        yt_livres = [h for h in horas("YT_HORAS") if h not in {r.get("youtube_hora") for r in de_hoje("youtube")}]
        ig_cota = sum(1 for h in horas("IG_HORAS") if horario(h) <= agora) - len(de_hoje("instagram"))
        cotas = {"youtube": len(yt_livres), "instagram": max(ig_cota, 0), "tiktok": 0}
        print(f"Cota de hoje ({hoje()}): {cotas}; horários livres no YouTube: {yt_livres}")
        tem_yt, tem_ig, tem_tt = tem_yt and cotas["youtube"] > 0, tem_ig and cotas["instagram"] > 0, False
    if not tem_yt: print("YouTube: segredos não configurados, pulando.")
    if not tem_ig: print("Instagram: segredos não configurados, pulando.")
    if not tem_tt: print("TikTok: segredos não configurados, pulando.")
    if not (tem_yt or tem_ig or tem_tt):
        return

    numeros = sorted(int(f[:-4]) for f in os.listdir(VIDEOS) if f.endswith(".mp4") and f[:-4].isdigit())
    if so:
        numeros = [x for x in numeros if str(x) == so.strip()]
    postados = carregar_postados()
    token, tt_tok, falhas = None, None, 0
    try:  # produtos com "pausado": true (preço subiu ou acabou) ficam de fora
        pausados = {str(p["n"]) for p in json.load(open(os.path.join(os.path.dirname(VIDEOS), "produtos.json"),
                                                        encoding="utf-8")) if p.get("pausado")}
    except Exception:
        pausados = set()
    if not so:  # vídeo com "postar_em" no futuro espera o dia dele (sem isso, o número menor passaria na frente)
        futuros = {str(p["n"]) for p in json.load(open(os.path.join(os.path.dirname(VIDEOS), "produtos.json"),
                                                       encoding="utf-8")) if (p.get("postar_em") or "") > hoje()}
        if futuros: print("Ainda não é o dia:", ", ".join(f"nº {x}" for x in numeros if str(x) in futuros) or "nenhum na fila")
        numeros = [x for x in numeros if str(x) not in futuros]

    limite = int(os.environ.get("LIMITE") or 0)  # 0 = sem limite
    feitos = 0
    for n in numeros:
        if limite and feitos >= limite:
            print(f"Limite de {limite} vídeo(s) por horário atingido; o resto fica para o próximo horário.")
            break
        if str(n) in pausados:
            print(f"nº {n}: produto pausado (preço mudou ou acabou), pulando.")
            continue
        reg = postados.setdefault(str(n), {})
        if cotas is not None:
            tem_yt, tem_ig = tem_yt and cotas["youtube"] > 0, tem_ig and cotas["instagram"] > 0
            if not (tem_yt or tem_ig):
                if not reg: del postados[str(n)]
                print("Cota de hoje cumprida."); break
        falta = ((tem_yt and "youtube" not in reg) or (tem_ig and "instagram" not in reg)
                 or (tem_tt and "tiktok" not in reg))
        if not falta:
            continue
        if not os.path.exists(os.path.join(VIDEOS, f"{n}-legenda.txt")):
            print(f"nº {n}: sem legenda, pulando."); continue
        feitos += 1
        leg = ler_legenda(n)
        if tem_yt and "youtube" not in reg:
            try:
                token = token or youtube_token()
                hora = yt_livres.pop(0) if cotas is not None else None
                reg["youtube"] = postar_youtube(n, leg, token, hora)
                reg["youtube_em"] = hoje()
                if hora:
                    reg["youtube_hora"] = hora
                if cotas is not None: cotas["youtube"] -= 1
                print(f"nº {n}: YouTube ok -> https://youtube.com/shorts/{reg['youtube']}")
                salvar_postados(postados)
            except Exception as e:
                falhas += 1; print(f"nº {n}: YouTube FALHOU: {e}")
        if tem_ig and "instagram" not in reg:
            try:
                reg["instagram"] = postar_instagram(n, leg)
                reg["instagram_em"] = hoje()
                if cotas is not None: cotas["instagram"] -= 1
                print(f"nº {n}: Instagram ok -> id {reg['instagram']}")
                salvar_postados(postados)
                try:
                    reg["instagram_story"] = postar_instagram(n, leg, "STORIES")
                    print(f"nº {n}: Story do Instagram ok -> id {reg['instagram_story']}")
                    salvar_postados(postados)
                except Exception as e:
                    print(f"nº {n}: Story do Instagram não saiu (o Reel saiu normal): {e}")
            except Exception as e:
                falhas += 1; print(f"nº {n}: Instagram FALHOU: {e}")
        if tem_tt and "tiktok" not in reg:
            try:
                tt_tok = tt_tok or tiktok_token()
                reg["tiktok"] = postar_tiktok(n, leg, tt_tok)
                reg["tiktok_em"] = hoje()
                print(f"nº {n}: TikTok ok -> publish_id {reg['tiktok']}")
                salvar_postados(postados)
            except Exception as e:
                falhas += 1; print(f"nº {n}: TikTok FALHOU: {e}")
        if not reg:
            del postados[str(n)]
    salvar_postados(postados)
    if falhas:
        raise SystemExit(f"{falhas} publicação(ões) falharam")


if __name__ == "__main__":
    main()
