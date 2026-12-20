"""Rode no seu computador para ligar (ou renovar) o TikTok no robô.

    python robo/pegar_token_tiktok.py            (pergunta no terminal)
    pythonw robo/pegar_token_tiktok.py --janela  (pergunta em janelinhas, sem terminal)

Ele pergunta o Client key e o Client secret (do portal de desenvolvedores do TikTok; no modo
Sandbox eles ficam em App details > Credentials), abre o navegador para você autorizar com a conta
do TikTok, pede o código que a página tiktok.html mostra e grava TT_CLIENT_KEY, TT_CLIENT_SECRET e
TT_REFRESH_TOKEN direto nos segredos do GitHub (precisa do GitHub CLI logado: gh auth login).
Nenhuma chave aparece na tela nem no registro.

No app do TikTok, o "Redirect URI" precisa ser exatamente:
    https://achadinhosdomercado01.github.io/tiktok.html
"""
import getpass, json, os, secrets, sys, urllib.error, urllib.parse, urllib.request, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segredos

JANELA = "--janela" in sys.argv
LOG = os.path.join(os.environ.get("TEMP", "."), "ligar_tiktok.log")
TITULO = "Ligar o TikTok"
REDIR = "https://achadinhosdomercado01.github.io/tiktok.html"


def anotar(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def avisar(msg, erro=False):
    anotar(msg)
    if JANELA:
        from tkinter import messagebox
        (messagebox.showerror if erro else messagebox.showinfo)(TITULO, msg)
    else:
        print(msg)


def _erro_inesperado(tipo, valor, tb):
    import traceback
    anotar("ERRO: " + "".join(traceback.format_exception(tipo, valor, tb)))
    if JANELA:
        avisar(f"Deu erro: {valor}", True)


sys.excepthook = _erro_inesperado


def perguntar(texto, segredo=False):
    if JANELA:
        from tkinter import simpledialog
        r = simpledialog.askstring(TITULO, texto, show="*" if segredo else None)
    else:
        r = getpass.getpass(texto + " ") if segredo else input(texto + " ")
    return "".join((r or "").split())


if JANELA:
    import tkinter
    tkinter.Tk().withdraw()
open(LOG, "w", encoding="utf-8").close()
KEY = perguntar("Cole o Client key do app do TikTok:")
SEC = perguntar("Cole o Client secret:", segredo=True)
if not KEY or not SEC:
    avisar("Faltou o Client key ou o Client secret.", True); raise SystemExit(1)
anotar(f"Chaves recebidas (key com {len(KEY)} letras, secret com {len(SEC)}). Abrindo o navegador.")

url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": KEY, "scope": "user.info.basic,video.publish", "response_type": "code",
    "redirect_uri": REDIR, "state": secrets.token_urlsafe(16)})
webbrowser.open(url)
code = urllib.parse.unquote(perguntar(
    "Autorize no navegador. Depois a página 'Autorizado!' mostra um código:\n"
    "clique em 'Copiar código' e cole aqui.", segredo=True))
if not code:
    avisar("Nenhum código colado.", True); raise SystemExit(1)
corpo = urllib.parse.urlencode({"client_key": KEY, "client_secret": SEC, "code": code,
                                "grant_type": "authorization_code", "redirect_uri": REDIR}).encode()
req = urllib.request.Request("https://open.tiktokapis.com/v2/oauth/token/", corpo,
                             {"Content-Type": "application/x-www-form-urlencoded"})
try:
    r = json.loads(urllib.request.urlopen(req, timeout=30).read())
except urllib.error.HTTPError as e:
    r = {"erro_http": e.code, "corpo": e.read().decode(errors="replace")[:300]}
if "refresh_token" not in r:
    avisar(f"O TikTok não devolveu o token: {r.get('error_description') or r.get('error') or r}", True)
    raise SystemExit(1)
anotar(f"Token recebido; permissões: {r.get('scope')}.")
if segredos.salvar({"TT_CLIENT_KEY": KEY, "TT_CLIENT_SECRET": SEC, "TT_REFRESH_TOKEN": r["refresh_token"]},
                   log=anotar):
    avisar("TikTok ligado! As 3 chaves foram salvas no GitHub.\n(O token vale 1 ano.)")
else:
    avisar("Consegui o token, mas não deu para gravar no GitHub (veja se o GitHub CLI está logado).", True)
