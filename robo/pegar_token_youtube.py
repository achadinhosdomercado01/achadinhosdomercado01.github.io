"""Rode UMA VEZ no seu computador para gerar o YT_REFRESH_TOKEN.

    python robo/pegar_token_youtube.py SEU_CLIENT_ID SEU_CLIENT_SECRET

Abre o navegador, você entra na conta do canal e autoriza. O token aparece no terminal:
copie e salve como segredo YT_REFRESH_TOKEN no GitHub. Não salve o token em nenhum arquivo do repositório.
"""
import http.server, json, sys, urllib.parse, urllib.request, webbrowser

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
CID, SEC = sys.argv[1], sys.argv[2]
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
    raise SystemExit(f"Não veio refresh_token: {r}")
print("\nYT_REFRESH_TOKEN =\n" + r["refresh_token"])
