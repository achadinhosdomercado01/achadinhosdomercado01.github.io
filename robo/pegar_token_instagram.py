"""Rode no seu computador para ligar (ou renovar) o Instagram no robô.

    python robo/pegar_token_instagram.py            (pergunta no terminal)
    pythonw robo/pegar_token_instagram.py --janela  (pergunta numa janelinha, sem terminal)

No painel da Meta (app Robo Achadinhos > Casos de uso > API do Instagram > Gerar tokens de acesso),
clique em "Gerar token", copie o token e cole aqui. O script confere o token, descobre o ID da
conta e grava IG_USER_ID e IG_ACCESS_TOKEN direto nos segredos do GitHub
(precisa do GitHub CLI logado: gh auth login). O token nunca aparece na tela nem no registro.
"""
import getpass, json, os, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segredos

JANELA = "--janela" in sys.argv
LOG = os.path.join(os.environ.get("TEMP", "."), "ligar_instagram.log")
TITULO = "Ligar o Instagram"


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


def perguntar(texto):
    if JANELA:
        from tkinter import simpledialog
        return (simpledialog.askstring(TITULO, texto, show="*") or "").strip()
    return getpass.getpass(texto + " ").strip()


IG_API = "https://graph.instagram.com/v21.0"
FB_API = "https://graph.facebook.com/v21.0"
# Conta @achadinhosdomercado013 (ID mostrado no painel da Meta); dá para trocar com IG_USER_ID.
ID_PADRAO = os.environ.get("IG_USER_ID") or "17841411402546147"


def _get(url, token, **campos):
    q = urllib.parse.urlencode(dict(campos, access_token=token))
    try:
        return json.loads(urllib.request.urlopen(f"{url}?{q}", timeout=30).read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode(errors="replace").replace(token, "***")[:300])


def conta(token):
    """Devolve (id, usuario, endereco_da_api) da conta do token, ou erro.

    Token do login do Instagram (IGAA...) usa graph.instagram.com; token do login
    unificado/Facebook (EAA...) usa graph.facebook.com com o ID da conta do Instagram."""
    erros = []
    try:
        r = _get(f"{IG_API}/me", token, fields="user_id,username")
        return str(r.get("user_id") or r.get("id")), r.get("username", "?"), IG_API
    except RuntimeError as e:
        erros.append(f"Instagram: {e}")
    try:
        r = _get(f"{FB_API}/{ID_PADRAO}", token, fields="id,username")
        return str(r["id"]), r.get("username", "?"), FB_API
    except RuntimeError as e:
        erros.append(f"Facebook: {e}")
    raise RuntimeError("O token foi recusado.\n" + "\n".join(erros))


if JANELA:
    import tkinter
    tkinter.Tk().withdraw()
open(LOG, "w", encoding="utf-8").close()
TOKEN = "".join(perguntar("Cole o token do Instagram (gerado no painel da Meta):").split()).strip("\"'")
if not TOKEN:
    avisar("Nenhum token colado.", True); raise SystemExit(1)
try:
    uid, user, api = conta(TOKEN)
except RuntimeError as e:
    anotar(f"Tamanho do texto colado: {len(TOKEN)}; começa com {TOKEN[:3]!r}.")
    avisar(str(e), True); raise SystemExit(1)
anotar(f"Token confere: conta @{user} (ID {uid}) via {api}. Tamanho do token: {len(TOKEN)}.")
if segredos.salvar({"IG_USER_ID": uid, "IG_ACCESS_TOKEN": TOKEN, "IG_GRAPH_URL": api}, log=anotar):
    avisar(f"Instagram ligado! Conta @{user} salva no GitHub.")
else:
    avisar("O token confere, mas não deu para gravar no GitHub (veja se o GitHub CLI está logado).", True)
