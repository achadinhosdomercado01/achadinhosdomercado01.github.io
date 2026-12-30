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
# Voz: Microsoft (edge-tts), homem animado. Se falhar, usa a voz antiga (Kokoro, "pf_dora").
VOZ = os.environ.get("VOZ", "pt-BR-AntonioNeural")
VOZ_RITMO, VOZ_TOM = os.environ.get("VOZ_RITMO", "+20%"), os.environ.get("VOZ_TOM", "+4Hz")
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

def historia_padrao(p, X):
    """Quando o produto não tem "historia" no produtos.json: gancho de preço genérico."""
    curto = p.get("nome_curto") or "achado"
    onde = "na Shopee" if p.get("loja") == "Shopee" else "no Mercado Livre"
    return {"gancho": {"fala": f"Para tudo! Olha esse {curto}!", "texto": "PARA TUDO!", "emojis": ["😱", "👀"]},
            "problema": {"fala": "Todo mundo me pergunta onde eu comprei.", "texto": "ONDE VOCÊ COMPROU?!", "emojis": ["🤔", "🙋"]},
            "virada": {"fala": f"Achei {onde}!", "texto": f"ACHEI {onde.upper()}", "emojis": ["🛒", "✨"]},
            "produto": {"fala": f"Olha o capricho desse {curto}!", "texto": curto.upper()}}

def roteiro(p):
    """Mini-história: gancho (problema) -> problema -> virada -> produto -> vantagens -> preço -> chamada."""
    preco = float(p["preco"]); antigo = float(p.get("preco_antigo") or preco * 1.6)
    v = (p.get("vantagens") or ["Qualidade top", "Super prático", "Muito bem avaliado"])[:3]
    while len(v) < 3: v.append("Muito bem avaliado")
    o = int(round((1 - preco / antigo) * 100)) if antigo > preco else 0
    X = dict(preco=preco, antigo=antigo, off=o, vant=v, n=p["n"])
    h = p.get("historia") or historia_padrao(p, X)
    cena = lambda tipo, c: dict(tipo=tipo, fala=c["fala"], legenda=c.get("legenda") or c["fala"],
                                texto=(c.get("texto") or "").upper(), emojis=c.get("emojis") or [])
    cenas = [cena(t, h[t]) for t in ("gancho", "problema", "virada", "produto")]
    cenas.append(dict(tipo="vantagens", fala="! ".join(v) + "!", legenda=" ".join(x + "!" for x in v), texto="", emojis=["✅"]))
    cenas.append(dict(tipo="preco", fala=f"E o melhor: só {reais(preco)}!", legenda=f"E o melhor: só R$ {int(preco)}!", texto="", emojis=["🤑", "🔥"]))
    cta = ("Comenta eu quero, que eu te mando o link!" if CHAMADA == "eu_quero" else f"Link na bio, número {p['n']}!")
    cenas.append(dict(tipo="cta", fala=cta, legenda=("Comenta EU QUERO que eu te mando o link!" if CHAMADA == "eu_quero" else f"Link na bio, nº {p['n']}!"),
                      texto="", emojis=["💬", "👇"]))
    X["gancho"] = h["gancho"]["texto"] if h["gancho"].get("texto") else h["gancho"]["fala"]
    X["titulo_yt"] = h.get("titulo")
    return cenas, X

def narrar(frases, pasta):
    if os.environ.get("PREVIA") == "1":  # sem voz: só para ver o visual
        return [(24000, np.zeros(int(24000 * (0.45 + 0.3 * len(f.split()))))) for f in frases]
    try:
        return narrar_edge(frases)
    except Exception as e:
        print("voz da Microsoft falhou, usando a voz antiga:", e)
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{MODELOS}/kokoro.onnx", f"{MODELOS}/voices.bin")
    out = []
    for i, f in enumerate(frases):
        a, sr = k.create(f, voice="pf_dora", speed=1.15, lang="pt-br")
        out.append((sr, np.asarray(a, dtype=float)))
    return out

def narrar_edge(frases):
    import asyncio, tempfile, edge_tts
    sr = 24000; out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(frases):
            mp3 = os.path.join(tmp, f"{i}.mp3")
            for tentativa in range(3):
                try:
                    asyncio.run(edge_tts.Communicate(f, VOZ, rate=VOZ_RITMO, pitch=VOZ_TOM).save(mp3)); break
                except Exception:
                    if tentativa == 2: raise
            pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"],
                                 capture_output=True, check=True).stdout
            a = np.frombuffer(pcm, dtype=np.int16).astype(float) / 32768
            nz = np.nonzero(np.abs(a) > 0.01)[0]  # corta o silêncio do começo e do fim
            if len(nz): a = a[max(0, nz[0] - 600):nz[-1] + 1200]
            out.append((sr, a / (np.abs(a).max() or 1) * .9))
    return out

# ---------- vídeo ----------
_EMO = {}
def codigo_emoji(e):
    if e in EMOJIS: return EMOJIS[e]
    return "_".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F)

def carregar_emoji(e):
    if e not in _EMO:
        c = codigo_emoji(e); dest = f"{FONTES}/emoji/{c}.png"
        try:
            baixar(f"https://raw.githubusercontent.com/googlefonts/noto-emoji/main/3D/png/512/emoji_u{c}.png", dest)
            _EMO[e] = Image.open(dest).convert("RGBA")
        except Exception as erro:
            print("emoji não encontrado:", e, erro); _EMO[e] = None
    return _EMO[e]

def emoji(im, nome, cx, cy, size, rot=0):
    """Cola um emoji 3D (Noto) centrado em (cx, cy). nome = apelido de EMOJIS ou o próprio emoji."""
    size = int(size); e = carregar_emoji(nome)
    if size < 8 or e is None: return
    e = e.resize((size, size), Image.LANCZOS)
    if rot: e = e.rotate(rot, resample=Image.BICUBIC, expand=True)
    im.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)

def pop(x):
    """0 -> 1 com exagero (entra "estourando")."""
    return back(x) if x > 0 else 0

def fazer(p, foto_img, saida):
    CENAS, X = roteiro(p)
    VO = narrar([c["fala"] for c in CENAS], None)
    SPK = [len(v) / sr for sr, v in VO]
    NC = len(CENAS)
    DURS = [SPK[i] + (0.35 if i < 2 else 0.6) for i in range(NC)]; DURS[5] += 0.5; DURS[6] += 1.0
    starts = list(np.cumsum([0] + DURS[:-1])); DUR = sum(DURS)
    # volume da voz em cada instante (os emojis "falam" pulando com a voz)
    ENV = []
    for sr, v in VO:
        jan = max(1, sr // FPS); a = np.abs(v[:len(v) // jan * jan]).reshape(-1, jan).mean(1) if len(v) >= jan else np.zeros(1)
        ENV.append(a / (a.max() or 1))
    def voz(k, lt):
        i = int((lt - .15) * FPS); e = ENV[k]
        return float(e[i]) if 0 <= i < len(e) else 0.0
    F = Foto(foto_img)
    BEAT = 60 / 128
    random.seed(5)
    conf = [(random.uniform(0, W), random.uniform(-H, 0), random.uniform(500, 1100), random.choice([GOLD, PINK, CYAN, WHITE, ORANGE, (47, 191, 113)]), random.uniform(0, 6)) for _ in range(200)]
    vg = Image.new("L", (W // 4, H // 4), 0); ImageDraw.Draw(vg).ellipse((-60, -40, W // 4 + 60, H // 4 + 40), fill=255)
    VIG = vg.filter(ImageFilter.GaussianBlur(40)).resize((W, H)).point(lambda v: int((255 - v) * .6))
    PRETO = Image.new("RGB", (W, H), (0, 0, 0)); BRANCO = Image.new("RGB", (W, H), WHITE)

    def batida(t):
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
    def ator(im, k, lt, e, x, y, size, desde=0.0):
        """Emoji grande que 'fala': cresce e pula com a voz."""
        a = 1 if desde <= 0 else pop((lt - desde) * 3)
        vz = voz(k, lt)
        emoji(im, e, x + 10 * math.sin(lt * 9), y - 40 * vz, size * a * (1 + .12 * vz), rot=8 * math.sin(lt * 5))
    def emo(c, i, padrao):
        return c["emojis"][i] if len(c["emojis"]) > i else padrao

    def gancho(im, d, t, lt, k, c):  # o problema, já na tela desde o 1º quadro
        fundo(im, d, t, W / 2, 1000, .5, (90, 40, 60), (40, 18, 40))
        pal = c["texto"].split(); meio = (len(pal) + 1) // 2
        linhas = [" ".join(pal[:meio]), " ".join(pal[meio:])] if len(pal) > 2 else [c["texto"]]
        for i, lin in enumerate(l for l in linhas if l):
            stamp(im, lin, 280 + i * 270, 1 + .05 * batida(t + i * .1), bg=RED if i == 0 else WHITE, fg=WHITE if i == 0 else RED, size=190, rot=(-4, 3)[i])
        ator(im, k, lt, emo(c, 0, "😩"), W / 2, 1060, 500)
        emoji(im, emo(c, 1, "😤"), 840, 1290 - 30 * abs(math.sin(lt * 7)), 260, rot=-12 + 6 * math.sin(lt * 6))
        if len(c["emojis"]) > 2: emoji(im, c["emojis"][2], 230, 700 + 20 * math.sin(lt * 5), 220, rot=10)
    def problema(im, d, t, lt, k, c):
        fundo(im, d, t, W / 2, 1000, -.5, (70, 70, 110), (30, 30, 60))
        stamp(im, c["texto"], 330, pop(lt * 3), bg=WHITE, fg=DK, size=120, rot=3)
        ator(im, k, lt, emo(c, 0, "😤"), 330, 1000, 380)
        emoji(im, emo(c, 1, "💸"), 760, 960 + 40 * math.sin(lt * 4), 330 * pop((lt - .25) * 3), rot=10 * math.sin(lt * 3))
        if len(c["emojis"]) > 2: emoji(im, c["emojis"][2], 560, 1300, 220 * pop((lt - .45) * 3))
    def virada(im, d, t, lt, k, c):  # "até que eu achei isso..."
        fundo(im, d, t, W / 2, 1300, 1.4, (255, 235, 140), GOLD)
        stamp(im, c["texto"], 300, pop(lt * 3), bg=DK, fg=GOLD, size=115, rot=-3)
        ator(im, k, lt, emo(c, 0, "👀"), 230, 650, 300)
        emoji(im, emo(c, 1, "✨"), 860, 620, 220 * pop((lt - .2) * 3), rot=lt * 50)
        sobe = ease(lt / max(.4, DURS[k] - .2))  # o produto vai surgindo de baixo
        F.card(im, W / 2, 1900 - 820 * sobe, 600, rot=-4 + 3 * math.sin(lt * 3), t=t, maxh=620)
    def mostra(im, d, t, lt, k, c):  # o produto, grande
        fundo(im, d, t, W / 2, 860, -1.2, (110, 235, 255), (20, 150, 230))
        produto(im, t, lt, 880, 960 * (1 + .05 * lt), 1040, rot=math.sin(lt * 4) * 3, entra=None)
        sparkles(ImageDraw.Draw(im), t, W / 2, 880, 520, 16)
        stamp(im, c["texto"], 250, pop(lt * 3), bg=WHITE, fg=(20, 120, 200), size=110, rot=-3)
        emoji(im, emo(c, 0, "😍"), 880, 1320 - 25 * abs(math.sin(lt * 5)), 230 * pop((lt - .3) * 3))
    def vantagens(im, d, t, lt, k, c):
        sp = SPK[k]; cols = [((110, 235, 255), CYAN), ((255, 120, 190), PINK), ((255, 225, 90), GOLD)]
        j = min(2, int(lt / (sp / 3)))
        fundo(im, d, t, W / 2, 620, 1.2, *cols[j])
        produto(im, t, lt, 600, 640, 640, rot=(-4, 4, -2)[j], entra=None)
        for i in range(j + 1):
            a = ease((lt - i * sp / 3) * 4); y = 1010 + i * 135
            if a <= 0: continue
            txt = X["vant"][i].upper(); f = A(78); tw = ImageDraw.Draw(im).textlength(txt, font=f)
            bw = tw + 190; x0 = (W - bw) / 2 + (1 - a) * (-W if i % 2 == 0 else W)
            dd = ImageDraw.Draw(im)
            dd.rounded_rectangle((x0, y, x0 + bw, y + 115), 30, fill=WHITE, outline=DK, width=8)
            dd.text((x0 + 140, y + 8), txt, font=f, fill=DK)
            emoji(im, "✅", x0 + 75, y + 57, 86)
    def preco(im, d, t, lt, k, c):
        fundo(im, d, t, W / 2, 620, 2.2, (255, 90, 90), RED); confetti(ImageDraw.Draw(im), lt)
        stamp(im, f"R$ {int(X['antigo'])}", 250, 1, bg=WHITE, fg=(120, 120, 120), size=110, rot=4)
        q = ease(lt * 3); ImageDraw.Draw(im).line((330, 280, 330 + 420 * q, 280 - 60 * q), fill=RED, width=20)
        tre = int(18 * math.sin(lt * 50) * math.exp(-lt * 3))
        stamp(im, f"R$ {int(X['preco'])}!", 560 + tre, pop((lt - .35) * 3.2) * (1 + .07 * batida(t)), bg=GOLD, fg=DK, size=300, rot=-6)
        if X["off"]: stamp(im, f"{X['off']}% OFF", 820, pop((lt - .7) * 3), bg=(47, 191, 113), fg=WHITE, size=110, rot=8)
        produto(im, t, lt, 1160, 520, 400, rot=-4 + 4 * math.sin(lt * 5), entra=.3)
        emoji(im, "🤑", 170, 1340 - 40 * abs(math.sin(lt * 8)), 260 * pop((lt - .5) * 3))
        emoji(im, "🔥", 910, 1330 - 40 * abs(math.sin(lt * 8 + 1)), 250 * pop((lt - .6) * 3))
    def cta(im, d, t, lt, k, c):
        fl = int(lt / 0.25) % 2
        fundo(im, d, t, W / 2, 700, 2, ORANGE if fl else GOLD, GOLD if fl else ORANGE); confetti(ImageDraw.Draw(im), lt)
        stamp(im, "CORRE!", 250, pop(lt * 3) * (1 + .06 * batida(t)), bg=RED, fg=WHITE, size=200, rot=-6)
        produto(im, t, lt, 700, 560, 560, rot=4, entra=None)
        if CHAMADA == "eu_quero":
            stamp(im, "COMENTA \"EU QUERO\"", 1110, pop((lt - .4) * 3) * (1 + .06 * batida(t)), bg=NAVY, fg=GOLD, size=115, rot=0)
            stamp(im, "que eu te mando o link!", 1260, pop((lt - .8) * 3), bg=WHITE, fg=DK, size=70, rot=0)
        else:
            stamp(im, f"LINK NA BIO · Nº {X['n']}", 1110, pop((lt - .4) * 3) * (1 + .06 * batida(t)), bg=NAVY, fg=GOLD, size=110, rot=0)
        emoji(im, "💬", 905, 960 - 30 * abs(math.sin(lt * 6)), 170 * pop((lt - .6) * 3), rot=-10)
        emoji(im, "👇", 175, 960 + 30 * abs(math.sin(lt * 6)), 170 * pop((lt - .6) * 3))
    DESENHO = dict(gancho=gancho, problema=problema, virada=virada, produto=mostra, vantagens=vantagens, preco=preco, cta=cta)

    def cap(im, word, sc):  # legenda palavra por palavra, acima da área que o app cobre
        if sc <= 0.02: return
        f = A(135 * sc); d = ImageDraw.Draw(im); wd = word.upper(); w = d.textlength(wd, font=f); y = 1445
        while w > W - 80:
            sc *= .9; f = A(135 * sc); w = d.textlength(wd, font=f)
        hot = any(ch.isdigit() for ch in word) or wd.strip("!.,?") in ("CORRE", "BIO", "R$", "EU", "QUERO", "LINK", "SÓ")
        if hot: d.rounded_rectangle(((W - w) / 2 - 26, y + 6, (W + w) / 2 + 26, y + 6 + 165 * sc), 30, fill=GOLD, outline=DK, width=8)
        d.text(((W - w) / 2, y), wd, font=f, fill=DK if hot else WHITE, stroke_width=0 if hot else 13, stroke_fill=DK)

    def render(k, t, lt):
        im = Image.new("RGB", (W, H)); c = CENAS[k]; DESENHO[c["tipo"]](im, ImageDraw.Draw(im), t, lt, k, c); return im

    def frame(n):
        t = n / FPS; k = max(i for i in range(NC) if starts[i] <= t); lt = t - starts[k]
        im = render(k, t, lt)
        soco = math.exp(-lt * 7) if k > 0 else 0  # o 1º quadro já entra pronto, sem efeito escondendo o gancho
        z = 1 + 0.16 * soco + 0.03 * lt / DURS[k] + 0.012 * batida(t)
        cw, ch = int(W / z), int(H / z); sx = int(math.sin(t * 55) * 16 * soco)
        im = im.crop(((W - cw) // 2 + sx, (H - ch) // 2, (W - cw) // 2 + cw + sx, (H - ch) // 2 + ch)).resize((W, H))
        if k > 0 and lt < 0.12:
            im = Image.blend(im, BRANCO, 0.55 * (1 - lt / 0.12))
        words = CENAS[k]["legenda"].split(); sp = SPK[k]; wi = max(0, min(len(words) - 1, int((lt - 0.15) / sp * len(words))))
        cap(im, words[wi], 1 if (k == 0 and wi == 0) else pop((lt - 0.15 - wi * sp / len(words)) * 8))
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
    aud[:int(starts[2] * SR)] *= 0.55  # problema: música mais baixa (tensão)
    aud[int((starts[5] + .0) * SR):int((starts[5] + .35) * SR)] *= 0.15  # respiro antes do preço
    for st in (starts[2], starts[5] + .35):  # "boom" na virada e no preço
        x = np.arange(int(SR * 1.2)) / SR; add(int(st * SR), np.sin(2 * np.pi * (40 + 80 * np.exp(-x * 8)) * x) * np.exp(-x * 3) * .9)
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

def fazer_capa(p, foto_img, saida):
    """Capa (thumb) vertical 1080x1920: o problema em cima, o produto grande e o preço embaixo."""
    _, X = roteiro(p)
    h = p.get("historia") or historia_padrao(p, X)
    g = h["gancho"]; texto = (g.get("texto") or g["fala"]).upper()
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    rays(d, W / 2, 1050, .2, (255, 225, 90), (255, 196, 40))
    vg = Image.new("L", (W // 4, H // 4), 0); ImageDraw.Draw(vg).ellipse((-60, -40, W // 4 + 60, H // 4 + 40), fill=255)
    im.paste(Image.new("RGB", (W, H), (120, 40, 0)), (0, 0), vg.filter(ImageFilter.GaussianBlur(40)).resize((W, H)).point(lambda v: int((255 - v) * .45)))
    pal = texto.split(); meio = (len(pal) + 1) // 2
    linhas = [" ".join(pal[:meio]), " ".join(pal[meio:])] if len(pal) > 2 else [texto]
    for i, lin in enumerate(l for l in linhas if l):
        stamp(im, lin, 290 + i * 250, 1, bg=RED if i == 0 else WHITE, fg=WHITE if i == 0 else RED, size=175, rot=(-4, 3)[i])
    Foto(foto_img).card(im, W / 2, 1060, 760, rot=-3, maxh=700)
    e = g.get("emojis") or ["😱", "👀"]
    emoji(im, e[0], 190, 1380, 300, rot=-10)
    if len(e) > 1: emoji(im, e[1], 900, 760, 230, rot=12)
    stamp(im, f"SÓ R$ {int(X['preco'])}!", 1600, 1, bg=DK, fg=GOLD, size=200, rot=-3)
    if X["off"] >= 5:
        b = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
        pts = [(150 + (150 if k % 2 == 0 else 118) * math.cos(k * math.pi / 12), 150 + (150 if k % 2 == 0 else 118) * math.sin(k * math.pi / 12)) for k in range(24)]
        bd.polygon(pts, fill=RED, outline=DK); bd.text((150, 128), f"-{X['off']}%", font=A(92), fill=WHITE, anchor="mm"); bd.text((150, 205), "OFF", font=A(52), fill=WHITE, anchor="mm")
        b = b.rotate(12, resample=Image.BICUBIC); im.paste(b, (W - 330, 1270), b)
    t = f"nº {p['n']}"; f = A(70); tw = d.textlength(t, font=f)
    d.rounded_rectangle((40, 40, 40 + tw + 60, 140), 50, fill=GOLD, outline=DK, width=6); d.text((70, 48), t, font=f, fill=DK)
    im.save(saida, quality=90)

SITE = "https://achadinhosdomercado01.github.io/"

def legenda_post(p):
    _, X = roteiro(p)
    curto = p.get("nome_curto") or "achado"
    tag = "".join(ch for ch in curto.lower() if ch.isalnum())
    cta = (f"👉 Comenta EU QUERO que eu te mando o link! (nº {X['n']})" if CHAMADA == "eu_quero"
           else f"👉 Link na bio, procure o nº {X['n']}!")
    gancho = X["titulo_yt"] or f"{X['gancho'].capitalize()} 😱 Resolvi com R$ {int(X['preco'])}!"
    if p.get("estilo") == "realista": tag += " #publi"
    shopee = p.get("loja") == "Shopee"  # sem "loja" no produtos.json = Mercado Livre
    loja = "#shopee" if shopee else "#mercadolivre"
    marca = "#achadinhosshopee" if shopee else "#achadinhosdomercadolivre"
    return (f"===== INSTAGRAM (Reels) =====\n"
            f"{gancho} {p['titulo']}\n{cta}\n"
            f"#achadinhos {marca} {loja} #promoção #ofertas #{tag}\n\n"
            f"===== YOUTUBE (Shorts) =====\n"
            f"TÍTULO:\n{gancho} #shorts\n\n"
            f"DESCRIÇÃO:\n{p['titulo']}\n{cta}\nTodos os achados: {SITE}\n"
            f"#achadinhos {loja} #ofertas #{tag}\n\n"
            # No Facebook o link na legenda é clicável, então vai o link de afiliado direto.
            f"===== FACEBOOK (Reels) =====\n"
            f"{gancho} {p['titulo']}\n"
            f"🛒 Compre aqui: {p['link']}\n"
            f"Todos os achados: {SITE}\n"
            f"#achadinhos {loja} #ofertas #{tag}\n")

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
        capa = os.path.join(RAIZ, "videos", f"{p['n']}-capa.jpg")
        if so is not None and p["n"] != so: continue
        if so is None and os.path.exists(out):
            if not os.path.exists(capa) and not p.get("pausado"):
                try:
                    fazer_capa(p, abrir_imagem(p["imagem"]), capa); print("capa feita:", capa)
                except Exception as e:
                    print("capa: erro", e)
            continue
        if p.get("estilo") == "realista":  # vídeo feito fora daqui (robo/realista) e só entra depois do ok do dono
            if not p.get("pausado") and not os.path.exists(out):
                fazer_capa(p, abrir_imagem(p["imagem"]), capa)
                open(os.path.join(RAIZ, "videos", f"{p['n']}-legenda.txt"), "w", encoding="utf-8").write(legenda_post(p))
                print("realista, esperando o vídeo aprovado:", p["n"])
            continue
        print("fazendo vídeo do produto", p["n"], p["titulo"])
        foto = abrir_imagem(p["imagem"])
        fazer(p, foto, out)
        fazer_capa(p, foto, capa)
        open(os.path.join(RAIZ, "videos", f"{p['n']}-legenda.txt"), "w", encoding="utf-8").write(legenda_post(p))
        print("pronto:", out)

if __name__ == "__main__":
    main()
