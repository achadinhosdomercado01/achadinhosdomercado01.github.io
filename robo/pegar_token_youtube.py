"""Rode UMA VEZ no seu computador para ligar o YouTube no robô.

    python robo/pegar_token_youtube.py            (pergunta no terminal)
    pythonw robo/pegar_token_youtube.py --janela  (pergunta em janelinhas, sem terminal)

Ele pergunta o ID do cliente e a chave secreta (do Google Cloud), abre o navegador para você
autorizar com a conta do canal e grava YT_CLIENT_ID, YT_CLIENT_SECRET e YT_REFRESH_TOKEN
direto nos segredos do GitHub (precisa do GitHub CLI logado: gh auth login).
"""
import getpass, http.server, json, os, sys, urllib.error, urllib.parse, urllib.request, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segredos

JANELA = "--janela" in sys.argv
LOG = os.path.join(os.environ.get("TEMP", "."), "ligar_youtube.log")


def anotar(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def _erro_inesperado(tipo, valor, tb):
    import traceback
    anotar("ERRO: " + "".join(traceback.format_exception(tipo, valor, tb)))
    if JANELA:
        avisar(f"Deu erro: {valor}", True)


sys.excepthook = _erro_inesperado


def avisar(msg, erro=False):
    """Mostra a mensagem (terminal ou janelinha) e anota no registro (sem chaves)."""
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    if JANELA:
        from tkinter import messagebox
        (messagebox.showerror if erro else messagebox.showinfo)("Ligar o YouTube", msg)
    else:
        print(msg)


def perguntar(texto, segredo=False):
    if JANELA:
        from tkinter import simpledialog
        return (simpledialog.askstring("Ligar o YouTube", texto, show="*" if segredo else None) or "").strip()
    return (getpass.getpass(texto + " ") if segredo else input(texto + " ")).strip()


if JANELA:
    import tkinter
    tkinter.Tk().withdraw()
open(LOG, "w", encoding="utf-8").close()
CID = perguntar("Cole o ID do cliente OAuth (termina em .apps.googleusercontent.com):")
SEC = perguntar("Cole a chave secreta do cliente:", segredo=True)
if not CID or not SEC:
    avisar("Faltou o ID ou a chave secreta.", True); raise SystemExit(1)
anotar("ID e chave recebidos; abrindo o navegador para autorizar.")
PORTA = 8765
REDIR = f"http://localhost:{PORTA}/"
codigo = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        codigo["c"] = (q.get("code") or [None])[0]
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write("Pronto! Pode fechar esta aba e voltar.".encode())

    def log_message(self, *a):
        pass


url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": CID, "redirect_uri": REDIR, "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload",
    "access_type": "offline", "prompt": "consent"})
print("Abrindo o navegador... se não abrir, cole este endereço:\n", url) if not JANELA else None
webbrowser.open(url)
srv = http.server.HTTPServer(("localhost", PORTA), H)
while "c" not in codigo:
    srv.handle_request()
anotar("Navegador respondeu.")
if not codigo["c"]:
    avisar("A autorização foi negada no navegador.", True); raise SystemExit(1)
corpo = urllib.parse.urlencode({"code": codigo["c"], "client_id": CID, "client_secret": SEC,
                                "redirect_uri": REDIR, "grant_type": "authorization_code"}).encode()
try:
    r = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", corpo).read())
except urllib.error.HTTPError as e:
    avisar(f"O Google recusou: {e.read().decode(errors='replace')[:400]}", True); raise SystemExit(1)
if "refresh_token" not in r:
    avisar("O Google não devolveu o token.", True); raise SystemExit(1)
if segredos.salvar({"YT_CLIENT_ID": CID, "YT_CLIENT_SECRET": SEC, "YT_REFRESH_TOKEN": r["refresh_token"]},
                   log=lambda m: open(LOG, "a", encoding="utf-8").write(m + "\n")):
    avisar("YouTube ligado! As 3 chaves foram salvas no GitHub.")
else:
    avisar("Consegui o token, mas não deu para gravar no GitHub (veja se o GitHub CLI está logado).", True)
