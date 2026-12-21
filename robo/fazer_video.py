"""Faz o vídeo animado (história + narração) de cada produto de produtos.json
que ainda não tem videos/<n>.mp4.

Uso:  python robo/fazer_video.py            (todos os que faltam)
      python robo/fazer_video.py 3          (só o produto nº 3, refaz)
"""
import io, json, math, os, random, subprocess, sys, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.join(RAIZ, "robo")
FONTES = os.path.join(AQUI, "fontes")
MODELOS = os.path.join(AQUI, "modelos")
W, H, FPS = 1080, 1920, 30
VOZ = os.environ.get("VOZ", "pf_dora")
# Final do vídeo: "eu_quero" (comenta EU QUERO) ou "bio" (link na bio, quando o TikTok liberar o link)
CHAMADA = os.environ.get("CHAMADA", "eu_quero")

# ---------- recursos (baixados uma vez) ----------
def baixar(url, dest):
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        print("baixando", url)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
            f.write(r.read())
    return dest

EMOJIS = {"choque": "1f631", "fogo": "1f525", "dinheiro": "1f911", "amei": "1f60d", "pensando": "1f914", "olhos": "1f440",
          "baixo": "1f447", "balao": "1f4ac", "ok": "2705", "mao": "1f64b", "voando": "1f4b8", "carrinho": "1f6d2",
          "brilho": "2728", "boom": "1f4a5", "estrela": "1f929", "saco": "1f4b0"}

def recursos():
    baixar("https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf", f"{FONTES}/Anton.ttf")
    baixar("https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf", f"{FONTES}/Inter.ttf")
    for c in EMOJIS.values():  # emojis 3D do Google (Noto), 512 px
        baixar(f"https://raw.githubusercontent.com/googlefonts/noto-emoji/main/3D/png/512/emoji_u{c}.png", f"{FONTES}/emoji/{c}.png")
    baixar("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx", f"{MODELOS}/kokoro.onnx")
    baixar("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin", f"{MODELOS}/voices.bin")

A = lambda s: ImageFont.truetype(f"{FONTES}/Anton.ttf", max(1, int(s)))
ease = lambda t: 1 - (1 - max(0, min(1, t))) ** 3
def back(t):
    t = max(0, min(1, t)); c = 2
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

DK = (25, 25, 25); WHITE = (255, 255, 255); GOLD = (255, 205, 60); PINK = (255, 46, 126)
CYAN = (40, 220, 255); NAVY = (10, 16, 46); RED = (235, 40, 40); ORANGE = (255, 120, 30)
SKIN = (246, 200, 160); BROWN = (120, 78, 50); GREEN = (98, 196, 96); BLUE = (60, 90, 160)
GIRL = dict(shirt=(236, 110, 170), pants=(150, 90, 200), girl=True)
OLD = dict(shirt=(150, 120, 90), pants=(90, 80, 70), old=True)
BL = [False]

# ---------- desenho ----------
def person(d, x, y, s=1.0, shirt=GREEN, hair=BROWN, pants=BLUE, skin=SKIN, mood="ok", arm=0, bob=0, old=False, girl=False, look=0):
    y = y - bob; hw = int(70 * s); S = lambda v: int(v * s)
    for dx in (-1, 1):
        d.rounded_rectangle((x + dx * S(30) - S(24), y - S(240), x + dx * S(30) + S(24), y - S(20)), S(20), fill=pants)
        d.rounded_rectangle((x + dx * S(30) - S(34), y - S(36), x + dx * S(30) + S(30), y), S(16), fill=WHITE)
    if girl:
        d.polygon([(x - S(90), y - S(220)), (x + S(90), y - S(220)), (x + S(60), y - S(400)), (x - S(60), y - S(400))], fill=pants)
    d.rounded_rectangle((x - hw, y - S(470), x + hw, y - S(220)), S(40), fill=shirt)
    for dx in (-1, 1):
        ax = x + dx * (hw + S(10)); ay = y - S(440)
        if dx == 1 and arm:
            ex, ey = ax + S(190), ay + S(200) * (1 - arm) - S(70) * arm
        else:
            ex, ey = ax + dx * S(30), ay + S(200)
        d.line((ax, ay, ex, ey), fill=shirt, width=S(44)); d.ellipse((ex - S(24), ey - S(24), ex + S(24), ey + S(24)), fill=skin)
    hr = S(95); hx, hy = x + look * S(8), y - S(560)
    d.ellipse((hx - hr, hy - hr, hx + hr, hy + hr), fill=skin)
    d.ellipse((hx - hr - S(14), hy - S(10), hx - hr + S(18), hy + S(30)), fill=skin)
    d.ellipse((hx + hr - S(18), hy - S(10), hx + hr + S(14), hy + S(30)), fill=skin)
    if old:
        d.pieslice((hx - hr, hy - hr, hx + hr, hy + hr), 200, 340, fill=(225, 225, 225))
        for dx in (-1, 1):
            d.ellipse((hx + dx * S(35) - S(25), hy - S(10), hx + dx * S(35) + S(25), hy + S(30)), outline=DK, width=S(5))
    elif girl:
        c = (60, 35, 25)
        d.pieslice((hx - hr - S(10), hy - hr - S(10), hx + hr + S(10), hy + hr), 180, 360, fill=c)
        d.rounded_rectangle((hx - hr - S(10), hy - S(20), hx - hr + S(30), hy + S(140)), S(20), fill=c)
        d.rounded_rectangle((hx + hr - S(30), hy - S(20), hx + hr + S(10), hy + S(140)), S(20), fill=c)
    else:
        d.pieslice((hx - hr - S(6), hy - hr - S(12), hx + hr + S(6), hy + hr - S(30)), 175, 365, fill=hair)
    ey = hy + S(8)
    for dx in (-1, 1):
        ex = hx + dx * S(34) + look * S(8)
        if mood == "wow":
            d.ellipse((ex - S(16), ey - S(20), ex + S(16), ey + S(20)), fill=DK); d.ellipse((ex - S(6), ey - S(14), ex + S(4), ey - S(4)), fill=WHITE)
        elif BL[0]:
            d.line((ex - S(13), ey, ex + S(13), ey), fill=DK, width=S(6))
        else:
            d.ellipse((ex - S(11), ey - S(13), ex + S(11), ey + S(13)), fill=DK)
    my = hy + S(52)
    if mood in ("happy", "wow"):
        d.pieslice((hx - S(34), my - S(26), hx + S(34), my + S(26)), 0, 180, fill=(150, 40, 40))
    else:
        d.arc((hx - S(24), my - S(14), hx + S(24), my + S(10)), 20, 160, fill=DK, width=S(6))
    d.ellipse((hx - S(60), my - S(20), hx - S(36), my), fill=(240, 160, 150)); d.ellipse((hx + S(36), my - S(20), hx + S(60), my), fill=(240, 160, 150))

def sparkles(d, t, cx, cy, r, n=10, c=WHITE):
    for i in range(n):
        a = i / n * 6.283 + t * 1.5; rr = r + 30 * math.sin(t * 4 + i)
        x = cx + rr * math.cos(a); y = cy + rr * math.sin(a); k = 10 + 6 * math.sin(t * 6 + i * 2)
        d.polygon([(x, y - k * 2), (x + k * .5, y - k * .5), (x + k * 2, y), (x + k * .5, y + k * .5), (x, y + k * 2), (x - k * .5, y + k * .5), (x - k * 2, y), (x - k * .5, y - k * .5)], fill=c)

def rays(d, cx, cy, ang, c1, c2):
    d.rectangle((0, 0, W, H), fill=c2)
    for i in range(16):
        a0 = ang + i * math.pi / 8; R = 2600
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a0 + math.pi / 16), cy + R * math.sin(a0 + math.pi / 16))], fill=c1)

def floor(d, c):
    d.ellipse((90, 1560, 990, 1720), fill=tuple(max(0, v - 40) for v in c))

def stamp(im, s, y, sc, bg=RED, fg=WHITE, size=150, rot=-6):
    if sc <= 0.02: return
    f = A(size); w = ImageDraw.Draw(im).textlength(s, font=f)
    while w > 900 and size > 60:
        size -= 8; f = A(size); w = ImageDraw.Draw(im).textlength(s, font=f)
    tmp = Image.new("RGBA", (int(w + 100), int(size * 1.5)), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
    d.rounded_rectangle((8, 8, w + 92, size * 1.5 - 8), 40, fill=bg, outline=DK, width=10); d.text((50, size * 0.12), s, font=f, fill=fg)
    tmp = tmp.resize((max(1, int(tmp.width * sc)), max(1, int(tmp.height * sc)))).rotate(rot, expand=True, resample=Image.BICUBIC)
    im.paste(tmp, (int((W - tmp.width) / 2), int(y - tmp.height / 2)), tmp)

def bubble(im, s, x, y, sc, tail="l"):
    if sc <= 0.02: return
    f = A(110); w = ImageDraw.Draw(im).textlength(s, font=f)
    tmp = Image.new("RGBA", (int(w + 140), 300), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
    d.rounded_rectangle((10, 10, w + 130, 200), 60, fill=WHITE, outline=DK, width=10)
    tx = 60 if tail == "l" else w + 60
    d.polygon([(tx, 190), (tx + 60, 190), (tx + (0 if tail == "l" else 60), 290)], fill=WHITE, outline=DK)
    d.text((70, 30), s, font=f, fill=DK)
    tmp = tmp.resize((max(1, int(tmp.width * sc)), max(1, int(tmp.height * sc))))
    im.paste(tmp, (int(min(W - tmp.width, max(0, x - tmp.width / 2))), int(y)), tmp)

class Foto:
    def __init__(self, img):
        img = img.convert("RGB")
        if img.width < 900:
            k = 900 / img.width; img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80))
        self.src = img; self.ar = img.height / img.width
        g = Image.new("L", (700, 700), 0); ImageDraw.Draw(g).ellipse((100, 100, 600, 600), fill=255)
        self.glow = g.filter(ImageFilter.GaussianBlur(90))
    def card(self, im, cx, cy, w, rot=0, t=0, maxh=None):
        maxh = maxh or w * 1.1
        if w * self.ar > maxh: w = maxh / self.ar
        w = max(20, int(w)); h = max(20, int(w * self.ar))
        g = self.glow.resize((int(w * 1.9), int(w * 1.9)))
        im.paste(Image.new("RGB", g.size, (255, 245, 200)), (int(cx - g.width / 2), int(cy - g.height / 2)), g.point(lambda v: int(v * .85)))
        p = self.src.resize((w, h), Image.LANCZOS).convert("RGBA")
        sh = Image.new("L", p.size, 0); x0 = int(((t * 0.8) % 1.6 - 0.3) * w * 1.6)
        ImageDraw.Draw(sh).polygon([(x0, 0), (x0 + w * .18, 0), (x0 + w * .18 - h * .5, h), (x0 - h * .5, h)], fill=120)
        p = Image.composite(Image.new("RGBA", p.size, (255, 255, 255, 255)), p, sh)
        m = Image.new("L", p.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), int(w * .07), fill=255); p.putalpha(m)
        fr = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0)); ImageDraw.Draw(fr).rounded_rectangle((0, 0, *fr.size), int(w * .08), fill=(255, 255, 255, 255)); fr.paste(p, (12, 12), p)
        shd = Image.new("RGBA", (fr.width + 60, fr.height + 60), (0, 0, 0, 0)); ImageDraw.Draw(shd).rounded_rectangle((30, 50, fr.width + 30, fr.height + 50), int(w * .08), fill=(0, 0, 0, 90)); shd = shd.filter(ImageFilter.GaussianBlur(16))
        if rot:
            fr = fr.rotate(rot, resample=Image.BICUBIC, expand=True); shd = shd.rotate(rot, resample=Image.BICUBIC, expand=True)
        im.paste(shd, (int(cx - shd.width / 2), int(cy - shd.height / 2) + 10), shd)
        im.paste(fr, (int(cx - fr.width / 2), int(cy - fr.height / 2)), fr)

# ---------- texto falado ----------
def reais(v):
    from num2words import num2words
    return num2words(int(round(v)), lang="pt_BR") + " reais"

def roteiro(p):
    curto = p.get("nome_curto") or "produto"
    preco = float(p["preco"]); antigo = float(p.get("preco_antigo") or preco * 1.6)
    falso = int(math.ceil(antigo * 1.5 / 50) * 50)
    v = (p.get("vantagens") or ["Qualidade top", "Super prático", "Muito bem avaliado"])[:3]
    while len(v) < 3: v.append("Muito bem avaliado")
    o = int(round((1 - preco / antigo) * 100)) if antigo > preco else 0
    n = p["n"]
    fala = [f"Todo mundo achou que esse {curto} custou {reais(falso)}!",
            "Olha o capricho disso!",
            "Aí perguntaram: quanto foi?",
            "E a resposta foi...",
            reais(preco) + "!",
            "! ".join(v) + "!",
            "Agora é disputa! Todo mundo quer um!",
            (f"Corre! Comenta eu quero, que eu te mando o link!" if CHAMADA == "eu_quero" else f"Corre! Link na bio, número {n}, antes que acabe!")]
    legenda = [f"Todo mundo achou que custou R$ {falso}!", "Olha o capricho disso!", "Aí perguntaram: quanto foi?",
               "E a resposta foi...", f"R$ {int(preco)}!", " ".join(x + "!" for x in v), "Todo mundo quer um!", ("Comenta EU QUERO!" if CHAMADA == "eu_quero" else "Corre! Link na bio!")]
    return fala, legenda, dict(falso=falso, preco=preco, antigo=antigo, off=o, vant=v, n=n)

def narrar(frases, pasta):
    if os.environ.get("PREVIA") == "1":  # sem voz: só para ver o visual
        return [(24000, np.zeros(int(24000 * (0.45 + 0.3 * len(f.split()))))) for f in frases]
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{MODELOS}/kokoro.onnx", f"{MODELOS}/voices.bin")
    out = []
    for i, f in enumerate(frases):
        a, sr = k.create(f, voice=VOZ, speed=1.15, lang="pt-br")
        out.append((sr, np.asarray(a, dtype=float)))
    return out

# ---------- vídeo ----------
_EMO = {}
def emoji(im, nome, cx, cy, size, rot=0):
    """Cola um emoji 3D (Noto) centrado em (cx, cy)."""
    size = int(size)
    if size < 8: return
    if nome not in _EMO:
        _EMO[nome] = Image.open(f"{FONTES}/emoji/{EMOJIS[nome]}.png").convert("RGBA")
    e = _EMO[nome].resize((size, size), Image.LANCZOS)
    if rot: e = e.rotate(rot, resample=Image.BICUBIC, expand=True)
    im.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)

def pop(x):
    """0 -> 1 com exagero (entra "estourando")."""
    return back(x) if x > 0 else 0

def fazer(p, foto_img, saida):
    fala, CAPS, X = roteiro(p)
    VO = narrar(fala, None)
    SPK = [len(v) / sr for sr, v in VO]
    DURS = [SPK[i] + (0.9 if i != 3 else 0.6) for i in range(8)]; DURS[7] += 0.8
    starts = list(np.cumsum([0] + DURS[:-1])); DUR = sum(DURS)
    F = Foto(foto_img)
    BEAT = 60 / 128
    random.seed(5)
    conf = [(random.uniform(0, W), random.uniform(-H, 0), random.uniform(500, 1100), random.choice([GOLD, PINK, CYAN, WHITE, ORANGE, (47, 191, 113)]), random.uniform(0, 6)) for _ in range(200)]
    # sombra nas bordas (dá profundidade e destaca o centro)
    vg = Image.new("L", (W // 4, H // 4), 0); ImageDraw.Draw(vg).ellipse((-60, -40, W // 4 + 60, H // 4 + 40), fill=255)
    VIG = vg.filter(ImageFilter.GaussianBlur(40)).resize((W, H)).point(lambda v: int((255 - v) * .55))
    PRETO = Image.new("RGB", (W, H), (0, 0, 0)); BRANCO = Image.new("RGB", (W, H), WHITE)

    def batida(t):  # 1 na batida do bumbo, cai rápido
        return math.exp(-((t % BEAT) / BEAT) * 6)
    def confetti(d, lt):
        for x0, y0, v, c, r in conf:
            y = y0 + v * lt
            if 0 < y < H:
                x = x0 + 50 * math.sin(lt * 4 + r); a = lt * 6 + r
                d.polygon([(x + 18 * math.cos(a), y + 10 * math.sin(a)), (x - 18 * math.cos(a), y - 10 * math.sin(a)),
                           (x - 18 * math.cos(a) + 8, y - 10 * math.sin(a) + 22), (x + 18 * math.cos(a) + 8, y + 10 * math.sin(a) + 22)], fill=c)
    def fundo(im, d, t, cx, cy, vel, c1, c2):
        rays(d, cx, cy, t * vel, c1, c2); im.paste(PRETO, (0, 0), VIG)
    def produto(im, t, lt, cy, w, maxh, rot=0, entra=0.0):
        sc = (pop((lt - entra) * 2.6) if entra is not None else 1) * (1 + .05 * batida(t))
        if sc > 0.02:
            F.card(im, W / 2, cy, int(w * sc), rot=rot, t=t, maxh=maxh * sc)

    def c1(im, d, t, lt):  # gancho: "todo mundo achou que custou R$ X"
        fundo(im, d, t, W / 2, 900, .9, (255, 225, 90), ORANGE)
        produto(im, t, lt, 980, 780, 700, rot=4 * math.sin(lt * 3))
        sparkles(ImageDraw.Draw(im), t, W / 2, 980, 430, 12)
        stamp(im, "ACHARAM QUE CUSTOU", 255, pop(lt * 3), bg=DK, fg=WHITE, size=90, rot=-3)
        tre = int(10 * math.sin(lt * 40) * math.exp(-lt * 2))
        stamp(im, f"R$ {X['falso']}?!", 450 + tre, pop((lt - .25) * 3) * (1 + .04 * batida(t)), bg=WHITE, fg=RED, size=220, rot=-5)
        emoji(im, "choque", 190, 1290 - 20 * abs(math.sin(lt * 6)), 280 * pop((lt - .5) * 3), rot=10 * math.sin(lt * 5))
        emoji(im, "olhos", 900, 1270, 210 * pop((lt - .7) * 3), rot=-8)
    def c2(im, d, t, lt):  # "olha o capricho disso"
        fundo(im, d, t, W / 2, 870, -1.2, (110, 235, 255), (20, 150, 230))
        produto(im, t, lt, 880, 980 * (1 + .06 * lt), 1060, rot=math.sin(lt * 4) * 3)
        sparkles(ImageDraw.Draw(im), t, W / 2, 880, 520, 16)
        stamp(im, "OLHA O CAPRICHO!", 250, pop(lt * 3), bg=WHITE, fg=(20, 120, 200), size=120, rot=-4)
        emoji(im, "amei", 880, 1320 - 25 * abs(math.sin(lt * 5)), 250 * pop((lt - .3) * 3))
        emoji(im, "brilho", 170, 470, 190 * pop((lt - .1) * 3), rot=lt * 60)
    def c3(im, d, t, lt):  # "aí perguntaram: quanto foi?"
        fundo(im, d, t, W / 2, 900, .6, (255, 120, 190), PINK)
        produto(im, t, lt, 880, 680, 700, rot=-5 + 3 * math.sin(lt * 3))
        bubble(im, "QUANTO FOI?", W / 2, 190, pop(lt * 3), tail="l")
        emoji(im, "pensando", 200, 1300, 300 * pop((lt - .2) * 3), rot=12 * math.sin(lt * 4))
        emoji(im, "saco", 890, 1290 - 30 * abs(math.sin(lt * 7)), 230 * pop((lt - .45) * 3))
    def c4(im, d, t, lt):  # suspense: o preço "girando"
        d.rectangle((0, 0, W, H), fill=(8, 8, 24))
        d.polygon([(W / 2 - 140, 0), (W / 2 + 140, 0), (W / 2 + 480, 1500), (W / 2 - 480, 1500)], fill=(55, 55, 90))
        im.paste(PRETO, (0, 0), VIG)
        produto(im, t, lt, 800, 560 * (1 + .12 * ease(lt / 1.5)), 600, entra=None)
        stamp(im, "E A RESPOSTA FOI...", 250, pop(lt * 3), bg=WHITE, fg=DK, size=100, rot=0)
        rnd = random.Random(int(lt / .07)); falso = f"R$ {rnd.randint(10, max(11, X['falso']))}"
        stamp(im, falso, 1230, 1 + .03 * math.sin(lt * 30), bg=NAVY, fg=GOLD, size=190, rot=0)
    def c5(im, d, t, lt):  # revelação do preço
        fundo(im, d, t, W / 2, 620, 2.2, (255, 90, 90), RED); confetti(ImageDraw.Draw(im), lt)
        stamp(im, f"R$ {int(X['antigo'])}", 250, 1, bg=WHITE, fg=(120, 120, 120), size=110, rot=4)
        k = ease(lt * 3); ImageDraw.Draw(im).line((330, 280, 330 + 420 * k, 280 - 60 * k), fill=RED, width=20)
        tre = int(18 * math.sin(lt * 50) * math.exp(-lt * 3))
        stamp(im, f"R$ {int(X['preco'])}!", 560 + tre, pop(lt * 3.2) * (1 + .07 * batida(t)), bg=GOLD, fg=DK, size=300, rot=-6)
        if X["off"]: stamp(im, f"{X['off']}% OFF", 820, pop((lt - .4) * 3), bg=(47, 191, 113), fg=WHITE, size=110, rot=8)
        produto(im, t, lt, 1160, 520, 400, rot=-4 + 4 * math.sin(lt * 5), entra=.3)
        emoji(im, "dinheiro", 170, 1340 - 40 * abs(math.sin(lt * 8)), 260 * pop((lt - .5) * 3))
        emoji(im, "fogo", 910, 1330 - 40 * abs(math.sin(lt * 8 + 1)), 250 * pop((lt - .6) * 3))
    def c6(im, d, t, lt):  # vantagens, uma por uma, ficando na tela
        sp = SPK[5]; cols = [((110, 235, 255), CYAN), ((255, 120, 190), PINK), ((255, 225, 90), GOLD)]
        k = min(2, int(lt / (sp / 3)))
        fundo(im, d, t, W / 2, 620, 1.2, *cols[k])
        produto(im, t, lt, 600, 640, 640, rot=(-4, 4, -2)[k], entra=None)
        for i in range(k + 1):
            a = ease((lt - i * sp / 3) * 4); y = 1010 + i * 135
            if a <= 0: continue
            txt = X["vant"][i].upper(); f = A(78); tw = ImageDraw.Draw(im).textlength(txt, font=f)
            bw = tw + 190; x0 = (W - bw) / 2 + (1 - a) * (-W if i % 2 == 0 else W)
            dd = ImageDraw.Draw(im)
            dd.rounded_rectangle((x0, y, x0 + bw, y + 115), 30, fill=WHITE, outline=DK, width=8)
            dd.text((x0 + 140, y + 8), txt, font=f, fill=DK)
            emoji(im, "ok", x0 + 75, y + 57, 86)
    def c7(im, d, t, lt):  # "agora é disputa"
        fundo(im, d, t, W / 2, 880, .8, (255, 225, 90), GOLD)
        produto(im, t, lt, 880, 640, 650, rot=5 * math.sin(lt * 3), entra=None)
        stamp(im, "TODO MUNDO QUER!", 250, pop(lt * 3), bg=PINK, fg=WHITE, size=125, rot=-4)
        for i, (nome, x0, y0) in enumerate((("mao", -200, 600), ("estrela", W + 200, 700), ("carrinho", -200, 1250), ("mao", W + 200, 1250), ("fogo", W / 2, H + 200))):
            a = ease((lt - i * .18) * 2.5); tx, ty = [(170, 560), (910, 640), (190, 1250), (890, 1240), (W / 2, 1340)][i]
            emoji(im, nome, x0 + (tx - x0) * a, y0 + (ty - y0) * a - 25 * abs(math.sin(lt * 8 + i)), 210 if a > 0 else 0)
    def c8(im, d, t, lt):  # chamada final
        fl = int(lt / 0.25) % 2
        fundo(im, d, t, W / 2, 700, 2, ORANGE if fl else GOLD, GOLD if fl else ORANGE); confetti(ImageDraw.Draw(im), lt)
        stamp(im, "CORRE!", 250, pop(lt * 3) * (1 + .06 * batida(t)), bg=RED, fg=WHITE, size=200, rot=-6)
        produto(im, t, lt, 700, 560, 560, rot=4, entra=None)
        if CHAMADA == "eu_quero":
            stamp(im, "COMENTA \"EU QUERO\"", 1110, pop((lt - .4) * 3) * (1 + .06 * batida(t)), bg=NAVY, fg=GOLD, size=115, rot=0)
            stamp(im, "que eu te mando o link!", 1260, pop((lt - .8) * 3), bg=WHITE, fg=DK, size=70, rot=0)
            emoji(im, "balao", 905, 960 - 30 * abs(math.sin(lt * 6)), 170 * pop((lt - .6) * 3), rot=-10)
            emoji(im, "baixo", 175, 960 + 30 * abs(math.sin(lt * 6)), 170 * pop((lt - .6) * 3))
            return
        stamp(im, f"LINK NA BIO · Nº {X['n']}", 1110, pop((lt - .4) * 3) * (1 + .06 * batida(t)), bg=NAVY, fg=GOLD, size=110, rot=0)
        emoji(im, "baixo", W / 2, 1290 + 30 * abs(math.sin(lt * 6)), 170 * pop((lt - .6) * 3))
    FNS = [c1, c2, c3, c4, c5, c6, c7, c8]

    def cap(im, word, sc):  # legenda palavra por palavra, acima da área que o app cobre
        if sc <= 0.02: return
        f = A(135 * sc); d = ImageDraw.Draw(im); wd = word.upper(); w = d.textlength(wd, font=f); y = 1445
        hot = any(ch.isdigit() for ch in word) or wd.strip("!.,?") in ("CORRE", "BIO", "R$", "EU", "QUERO", "LINK", "DISPUTA", "CAPRICHO")
        if hot: d.rounded_rectangle(((W - w) / 2 - 26, y + 6, (W + w) / 2 + 26, y + 6 + 165 * sc), 30, fill=GOLD, outline=DK, width=8)
        d.text(((W - w) / 2, y), wd, font=f, fill=DK if hot else WHITE, stroke_width=0 if hot else 13, stroke_fill=DK)

    def render(k, t, lt):
        BL[0] = (t % 2.6) < 0.12
        im = Image.new("RGB", (W, H)); FNS[k](im, ImageDraw.Draw(im), t, lt); return im

    def frame(n):
        t = n / FPS; k = max(i for i in range(8) if starts[i] <= t); lt = t - starts[k]
        im = render(k, t, lt)
        # entrada de cena: zoom "soco" + tremida + clarão branco
        z = 1 + 0.16 * math.exp(-lt * 7) + 0.03 * lt / DURS[k] + 0.012 * batida(t)
        cw, ch = int(W / z), int(H / z); sx = int(math.sin(t * 55) * 16 * math.exp(-lt * 5))
        im = im.crop(((W - cw) // 2 + sx, (H - ch) // 2, (W - cw) // 2 + cw + sx, (H - ch) // 2 + ch)).resize((W, H))
        if lt < 0.12:
            im = Image.blend(im, BRANCO, 0.6 * (1 - lt / 0.12))
        words = CAPS[k].split(); sp = SPK[k]; wi = max(0, min(len(words) - 1, int((lt - 0.15) / sp * len(words))))
        cap(im, words[wi], pop((lt - 0.15 - wi * sp / len(words)) * 8))
        d = ImageDraw.Draw(im); d.rectangle((0, H - 18, W, H), fill=(0, 0, 0)); d.rectangle((0, H - 18, W * t / DUR, H), fill=GOLD)
        return im

    # música + efeitos + voz
    SR = 44100; N = int(SR * DUR); aud = np.zeros(N)
    def add(i, sig):
        i = max(0, i); e = min(N, i + len(sig))
        if e > i: aud[i:e] += sig[:e - i]
    B = 60 / 128; kt = np.arange(int(SR * .25)) / SR
    kick = np.sin(2 * np.pi * (50 + 120 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 12)
    rng = np.random.default_rng(1)
    for k in range(int(DUR / B) + 1):
        i = int(k * B * SR); add(i, kick * .8)
        x = np.arange(int(SR * .05)) / SR; add(int((k + .5) * B * SR), rng.uniform(-1, 1, len(x)) * np.exp(-x * 80) * .2)
        if k % 2:
            x = np.arange(int(SR * .15)) / SR; add(i, rng.uniform(-1, 1, len(x)) * np.exp(-x * 25) * .35)
        f = [55, 55, 65.4, 49][(k // 4) % 4]; x = np.arange(int(B * SR * .45)) / SR
        add(int((k + .5) * B * SR), (np.sign(np.sin(2 * np.pi * f * x)) * .15 + np.sin(4 * np.pi * f * x) * .1) * np.exp(-x * 6))
    aud[int(starts[3] * SR):int(starts[4] * SR)] *= 0.15
    x = np.arange(int(SR * 1.2)) / SR; add(int(starts[4] * SR), np.sin(2 * np.pi * (40 + 80 * np.exp(-x * 8)) * x) * np.exp(-x * 3) * .9)
    for st in starts:
        x = np.arange(int(SR * .25)) / SR; add(int(st * SR) - int(SR * .2), rng.uniform(-1, 1, len(x)) * (x / .25) ** 2 * .25)
    aud *= 0.5
    for i, (sr, v) in enumerate(VO):
        idx = np.arange(0, len(v), sr / SR); add(int((starts[i] + 0.15) * SR), np.interp(idx, np.arange(len(v)), v) * 1.5)
    aud = np.tanh(aud * 1.1) * .9
    wav = saida + ".wav"
    with wave.open(wav, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((aud * 32767).astype(np.int16).tobytes())
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)):
        pr.stdin.write(frame(n).tobytes())
    pr.stdin.close(); pr.wait(); os.remove(wav)
    if pr.returncode: raise SystemExit("ffmpeg falhou")

SITE = "https://achadinhosdomercado01.github.io/"

def legenda_post(p):
    _, _, X = roteiro(p)
    curto = p.get("nome_curto") or "achado"
    tag = "".join(ch for ch in curto.lower() if ch.isalnum())
    cta = (f"👉 Comenta EU QUERO que eu te mando o link! (nº {X['n']})" if CHAMADA == "eu_quero"
           else f"👉 Link na bio, procure o nº {X['n']}!")
    gancho = f"Acharam que custou R$ {X['falso']}… 😱 Foi R$ {int(X['preco'])}!"
    return (f"===== INSTAGRAM (Reels) =====\n"
            f"{gancho} {p['titulo']}\n{cta}\n"
            f"#achadinhos #achadinhosdomercadolivre #mercadolivre #promoção #ofertas #{tag}\n\n"
            f"===== YOUTUBE (Shorts) =====\n"
            f"TÍTULO:\n{gancho} #shorts\n\n"
            f"DESCRIÇÃO:\n{p['titulo']}\n{cta}\nTodos os achados: {SITE}\n"
            f"#achadinhos #mercadolivre #ofertas #{tag}\n")

def abrir_imagem(src):
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return Image.open(io.BytesIO(r.read()))
    return Image.open(os.path.join(RAIZ, src))

def main():
    recursos()
    prods = json.load(open(os.path.join(RAIZ, "produtos.json"), encoding="utf-8"))
    so = int(sys.argv[1]) if len(sys.argv) > 1 else None
    os.makedirs(os.path.join(RAIZ, "videos"), exist_ok=True)
    for p in prods:
        out = os.path.join(RAIZ, "videos", f"{p['n']}.mp4")
        if so is not None and p["n"] != so: continue
        if so is None and os.path.exists(out): continue
        print("fazendo vídeo do produto", p["n"], p["titulo"])
        fazer(p, abrir_imagem(p["imagem"]), out)
        open(os.path.join(RAIZ, "videos", f"{p['n']}-legenda.txt"), "w", encoding="utf-8").write(legenda_post(p))
        print("pronto:", out)

if __name__ == "__main__":
    main()
