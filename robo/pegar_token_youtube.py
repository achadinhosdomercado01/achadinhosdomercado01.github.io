"""Rode UMA VEZ no seu computador para ligar o YouTube no robô.

    python robo/pegar_token_youtube.py

Ele pergunta o ID do cliente e a chave secreta (do Google Cloud), abre o navegador para você
autorizar com a conta do canal e grava YT_CLIENT_ID, YT_CLIENT_SECRET e YT_REFRESH_TOKEN
direto nos segredos do GitHub (precisa do GitHub CLI logado: gh auth login).
"""
import getpass, http.server, json, os, sys, urllib.parse, urllib.request, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segredos

CID = input("ID do cliente OAuth (termina em .apps.googleusercontent.com): ").strip()
SEC = getpass.getpass("Chave secreta do cliente (não aparece enquanto digita): ").strip()
if not CID or not SEC:
    raise SystemExit("Faltou o ID ou a chave secreta.")
PORTA = 8765
REDIR = f"http://localhost:{PORTA}/"
codigo = {}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        codigo["c"] = (q.get("code") or [None])[0]
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        self.wfile.write("Pronto! Pode fechar esta aba e voltar ao terminal.".encode())

    def log_message(self, *a):
        pass


url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": CID, "redirect_uri": REDIR, "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload",
    "access_type": "offline", "prompt": "consent"})
print("Abrindo o navegador... se não abrir, cole este endereço:\n", url)
webbrowser.open(url)
srv = http.server.HTTPServer(("localhost", PORTA), H)
while "c" not in codigo:
    srv.handle_request()
if not codigo["c"]:
    raise SystemExit("A autorização foi negada.")
corpo = urllib.parse.urlencode({"code": codigo["c"], "client_id": CID, "client_secret": SEC,
                                "redirect_uri": REDIR, "grant_type": "authorization_code"}).encode()
r = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", corpo).read())
if "refresh_token" not in r:
    raise SystemExit(f"O Google não devolveu o token: {r}")
if segredos.salvar({"YT_CLIENT_ID": CID, "YT_CLIENT_SECRET": SEC, "YT_REFRESH_TOKEN": r["refresh_token"]}):
    print("\nYouTube ligado! O robô já pode publicar.")
else:
    print("\nNão deu para gravar no GitHub. Salve à mão em Settings -> Secrets -> Actions:")
    print("YT_CLIENT_ID =", CID, "\nYT_CLIENT_SECRET = (a chave que você digitou)\nYT_REFRESH_TOKEN =", r["refresh_token"])
