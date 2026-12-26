"""Responde quem comentar "EU QUERO" nos Reels do Instagram, mandando o link de afiliado no Direct.

Uso (no GitHub Actions):  python robo/responder.py [teste|valer]
  teste  -> só mostra o que faria e quais permissões o token tem; não manda nada.
  valer  -> manda o link por mensagem privada e responde o comentário em público.

Segredos: IG_USER_ID, IG_ACCESS_TOKEN, IG_GRAPH_URL (os mesmos do postar.py).
Guarda o que já respondeu em videos/respondidos.json, para nunca responder duas vezes.
"""
import json
import os
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTADOS = os.path.join(RAIZ, "videos", "postados.json")
RESPONDIDOS = os.path.join(RAIZ, "videos", "respondidos.json")
PRODUTOS = os.path.join(RAIZ, "produtos.json")
GRAPH = (os.environ.get("IG_GRAPH_URL") or "https://graph.instagram.com/v21.0").rstrip("/")
SITE = "https://achadinhosdomercado01.github.io/"
PALAVRAS = ("quero", "link", "eu quero")


def http(method, url, params=None, corpo_json=None):
    tok = os.environ["IG_ACCESS_TOKEN"]
    params = dict(params or {}, access_token=tok)
    if method == "GET":
        url = url + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url)
    elif corpo_json is not None:
        url = url + "?" + urllib.parse.urlencode({"access_token": tok})
        req = urllib.request.Request(url, json.dumps(corpo_json).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
    else:
        req = urllib.request.Request(url, urllib.parse.urlencode(params).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {url.split('?')[0]} -> HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")


def normal(txt):
    txt = unicodedata.normalize("NFKD", txt or "").encode("ascii", "ignore").decode().lower()
    return " ".join(txt.split())


def pediu_link(txt):
    t = normal(txt)
    return any(p in t for p in PALAVRAS)


def carregar(caminho, padrao):
    if os.path.exists(caminho):
        return json.load(open(caminho, encoding="utf-8"))
    return padrao


def salvar(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def comentarios(media_id):
    r = http("GET", f"{GRAPH}/{media_id}/comments", {"fields": "id,text,username,timestamp", "limit": 50})
    for _ in range(20):  # até ~1000 comentários por vídeo
        yield from r.get("data", [])
        prox = r.get("paging", {}).get("next")  # o "next" já vem com o token e os campos
        if not prox:
            break
        r = json.loads(urllib.request.urlopen(prox, timeout=60).read())


def main():
    modo = (sys.argv[1] if len(sys.argv) > 1 else "teste").strip().lower()
    valer = modo == "valer"
    uid = os.environ["IG_USER_ID"]
    print(f"Modo: {'VALENDO (manda mensagens)' if valer else 'TESTE (não manda nada)'}")

    if not valer:
        try:
            perms = http("GET", f"{GRAPH}/me/permissions").get("data", [])
            print("Permissões do token:", ", ".join(p["permission"] for p in perms if p.get("status") == "granted") or "(nenhuma listada)")
        except Exception as e:
            print(f"Não consegui listar as permissões: {e}")

    eu = http("GET", f"{GRAPH}/{uid}", {"fields": "username"}).get("username", "")
    produtos = {str(p["n"]): p for p in carregar(PRODUTOS, [])}
    postados = carregar(POSTADOS, {})
    feitos = carregar(RESPONDIDOS, {})
    novos, falhas = 0, 0

    for n, reg in sorted(postados.items(), key=lambda x: int(x[0])):
        media = reg.get("instagram")
        prod = produtos.get(n)
        if not media or not prod or not prod.get("link"):
            continue
        if not str(media).isdigit():  # "agendado": o Reel ainda não saiu ou o postar.py ainda não achou o id dele
            print(f"nº {n}: ainda sem o id do Reel, pulando.")
            continue
        try:
            lista = list(comentarios(media))
        except Exception as e:
            falhas += 1
            print(f"nº {n}: não consegui ler os comentários: {e}")
            continue
        try:
            total = http("GET", f"{GRAPH}/{media}", {"fields": "comments_count"}).get("comments_count")
        except Exception:
            total = "?"
        print(f"nº {n}: {len(lista)} comentário(s) visíveis para o robô (o Instagram diz {total} no total)")
        for c in lista:
            cid, quem = c["id"], c.get("username", "")
            if not valer:
                motivo = ("já respondido" if cid in feitos else "é da própria conta" if quem == eu
                          else "pede o link" if pediu_link(c.get("text")) else "não pede o link")
                print(f"  comentário de @{quem}: \"{c.get('text', '')[:60]}\" -> {motivo}")
            if cid in feitos or quem == eu or not pediu_link(c.get("text")):
                continue
            nome = prod.get("nome_curto") or "produto"
            dm = (f"Oi! Aqui está o link do {nome} (nº {n}) que você pediu 👇\n{prod['link']}\n\n"
                  f"Corre que o preço pode mudar! Mais achadinhos: {SITE}")
            print(f"  -> @{quem}: \"{c.get('text', '')[:60]}\"")
            if not valer:
                print(f"     (teste) mandaria no Direct: {prod['link']}")
                continue
            res = {"n": int(n), "usuario": quem}
            try:
                http("POST", f"{GRAPH}/{uid}/messages",
                     corpo_json={"recipient": {"comment_id": cid}, "message": {"text": dm}})
                res["direct"] = True
                publico = "Te mandei o link no Direct! 📩"
            except Exception as e:
                res["direct"] = False
                res["erro_direct"] = str(e)[:300]
                print(f"     Direct FALHOU: {e}")
                publico = f"O link está no nosso site (perfil) — procure o nº {n} 😉"
            try:
                http("POST", f"{GRAPH}/{cid}/replies", {"message": publico})
                res["resposta"] = True
            except Exception as e:
                res["resposta"] = False
                print(f"     resposta pública FALHOU: {e}")
            if not res["direct"] and not res["resposta"]:
                falhas += 1
                continue  # tenta de novo na próxima rodada
            feitos[cid] = res
            novos += 1
            print(f"     ok (Direct: {'sim' if res['direct'] else 'não'})")

    if valer:
        salvar(RESPONDIDOS, feitos)
    print(f"Respondidos agora: {novos}")
    if falhas:
        raise SystemExit(f"{falhas} falha(s)")


if __name__ == "__main__":
    main()
