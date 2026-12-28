"""Confere quais vídeos já estão PÚBLICOS no YouTube e anota "no_ar" em videos/postados.json.

O site só mostra o produto quando existe "no_ar" (ou o número do Reel publicado). Agendado não vale.
Se um vídeo que estava no ar sair do ar (privado ou apagado), a marca é retirada.
"""
import datetime, json, os, sys, urllib.error, urllib.parse, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTADOS = os.path.join(RAIZ, "videos", "postados.json")
BRASILIA = datetime.timezone(datetime.timedelta(hours=-3))


def publico(vid):
    """True = público; False = privado, agendado ou apagado; None = não deu para saber (não mexe em nada)."""
    alvo = urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    pedido = urllib.request.Request(f"https://www.youtube.com/oembed?format=json&url={alvo}",
                                    headers={"User-Agent": "Mozilla/5.0"})
    try:
        urllib.request.urlopen(pedido, timeout=30).read()
        return True
    except urllib.error.HTTPError as e:
        return False if e.code in (400, 401, 403, 404) else None
    except Exception:
        return None


def main():
    with open(POSTADOS, encoding="utf-8") as f:
        dados = json.load(f)
    hoje, mudou = datetime.datetime.now(BRASILIA).strftime("%Y-%m-%d"), False
    for n in sorted(dados, key=int):
        r = dados[n]
        if not r.get("youtube"):
            continue
        p = publico(r["youtube"])
        if p is True and not r.get("no_ar"):
            r["no_ar"], mudou = hoje, True
            print(f"nº {n}: está no ar -> o produto aparece no site")
        elif p is False and r.pop("no_ar", None):
            mudou = True
            print(f"nº {n}: saiu do ar -> o produto some do site")
        elif p is None:
            print(f"nº {n}: não deu para conferir agora")
    if mudou:
        with open(POSTADOS, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    sys.exit(main())
