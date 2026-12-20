"""Rode UMA VEZ no seu computador para ligar o TikTok no robô.

    python robo/pegar_token_tiktok.py

Ele pergunta o Client key e o Client secret (do portal de desenvolvedores do TikTok), abre o navegador
para você autorizar com a conta do TikTok e grava TT_CLIENT_KEY, TT_CLIENT_SECRET e TT_REFRESH_TOKEN
direto nos segredos do GitHub (precisa do GitHub CLI logado: gh auth login).

No app do TikTok, o "Redirect URI" precisa ser exatamente:
    https://achadinhosdomercado01.github.io/tiktok.html
"""
import getpass, json, os, secrets, sys, urllib.parse, urllib.request, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segredos

REDIR = "https://achadinhosdomercado01.github.io/tiktok.html"
KEY = input("Client key do app do TikTok: ").strip()
SEC = getpass.getpass("Client secret (não aparece enquanto digita): ").strip()
if not KEY or not SEC:
    raise SystemExit("Faltou o Client key ou o Client secret.")

url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": KEY, "scope": "user.info.basic,video.publish", "response_type": "code",
    "redirect_uri": REDIR, "state": secrets.token_urlsafe(16)})
print("Abrindo o navegador... se não abrir, cole este endereço:\n", url)
webbrowser.open(url)
code = input("\nDepois de autorizar, a página mostra um código. Cole aqui: ").strip()
code = urllib.parse.unquote(code)
corpo = urllib.parse.urlencode({"client_key": KEY, "client_secret": SEC, "code": code,
                                "grant_type": "authorization_code", "redirect_uri": REDIR}).encode()
req = urllib.request.Request("https://open.tiktokapis.com/v2/oauth/token/", corpo,
                             {"Content-Type": "application/x-www-form-urlencoded"})
r = json.loads(urllib.request.urlopen(req).read())
if "refresh_token" not in r:
    raise SystemExit(f"O TikTok não devolveu o token: {r}")
if segredos.salvar({"TT_CLIENT_KEY": KEY, "TT_CLIENT_SECRET": SEC, "TT_REFRESH_TOKEN": r["refresh_token"]}):
    print("\nTikTok ligado! O robô já pode publicar. (Este token vale 1 ano: rode o script de novo antes de vencer.)")
else:
    print("\nNão deu para gravar no GitHub. Salve à mão em Settings -> Secrets -> Actions:")
    print("TT_CLIENT_KEY =", KEY, "\nTT_CLIENT_SECRET = (o que você digitou)\nTT_REFRESH_TOKEN =", r["refresh_token"])
