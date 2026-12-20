"""Grava segredos no GitHub Actions do repositório usando o GitHub CLI (gh), sem mostrar os valores."""
import shutil, subprocess

REPO = "achadinhosdomercado01/achadinhosdomercado01.github.io"


def salvar(segredos, log=print):
    """segredos: {"NOME": "valor"}. Devolve True se gravou todos."""
    if not shutil.which("gh"):
        log("O GitHub CLI (gh) não está instalado: https://cli.github.com  (depois rode: gh auth login)")
        return False
    ok = True
    for nome, valor in segredos.items():
        r = subprocess.run(["gh", "secret", "set", nome, "-R", REPO], input=valor.encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0:
            log(f"  segredo {nome} salvo no GitHub")
        else:
            ok = False
            log(f"  não consegui salvar {nome}: {r.stderr.decode(errors='replace').strip()}")
    return ok
