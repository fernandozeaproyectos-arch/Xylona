# Xylona · piloto «Lo arruiné» · vertical 1080x1920, 30 fps
import json, math, os, sys, subprocess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance

S = '/tmp/claude-0/s/368799766077/scratchpad/'
A = S + 'anim/'; P = A + 'parts/'; TTS = S + 'tts/lines/'; REPO = '/home/user/xylona/assets/'
W, H, FPS, DUR = 1080, 1920, 30, 35.0
NF = int(DUR * FPS)
SR = 48000

# ---------------------------------------------------------------- timeline
FIN = json.load(open(TTS + 'final.json'))
LINES = {k: (who, txt) for k, who, txt in FIN['lines']}
LDUR = FIN['dur']
LT = dict(L1=0.15, L2=3.80, L3=7.85, L4=13.85, L5=18.55, L6=19.85, L7=22.90, L8=26.30, L9=31.55)
SHOWN = {  # texto en pantalla (con tilde y X); el TTS usa la ortografía fonética
    'L1': 'Ya casi es mi Ratificación. ¡Hoy lo arruiné!',
    'L2': 'En Xylona, a los dieciséis aceptas el oficio que te tocó de bebé.',
    'L3': '«Celóh se ratificará como barrendero, tal como lo dictó su estornudo.»',
    'L4': 'Gracias. Oye, pa… ¿y si no quiero barrer?',
    'L5': 'Celóh…',
    'L6': 'Nadie ha dicho que no. ¡Nunca!',
    'L7': '¿Nadie? ¿Ni una sola vez?',
    'L8': 'Esa pregunta nos va a costar.',
    'L9': 'Yo solo pregunto.'}
SHOTS = [  # (inicio, fin, tipo)
    (0.00, 3.70, 'cel_hook'), (3.70, 7.80, 'wide_intro'), (7.80, 12.85, 'fer_read'),
    (12.85, 13.75, 'wide_clap'), (13.75, 16.60, 'cel_ask'), (16.60, 18.40, 'glass'),
    (18.40, 19.70, 'ary'), (19.70, 22.80, 'fer_roll'), (22.80, 24.60, 'cel_nadie'),
    (24.60, 26.20, 'glance'), (26.20, 28.60, 'fer_cost'), (28.60, 31.00, 'wide_exit'),
    (31.00, 31.45, 'freeze_zoom'), (31.45, 35.00, 'cel_end')]
T_STOP, T_RESTART, T_FREEZE = 16.60, 29.80, 31.00

def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- audio envelopes (lip sync)
ENV = {}
for k in LT:
    a, sr = sf.read(TTS + k + '.wav', dtype='float32')
    hop = sr // FPS; n = len(a) // hop + 1
    r = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    r = r / (np.percentile(r, 95) + 1e-9)
    ENV[k] = r

def mouth_open(who, t):
    for k, st in LT.items():
        if LINES[k][0] != who: continue
        f = int((t - st) * FPS)
        if 0 <= f < len(ENV[k]):
            f2 = f - (f % 2)                       # boca «en dos»: estilo animación clásica
            v = ENV[k][min(f2, len(ENV[k]) - 1)]
            return 0.0 if v < 0.18 else (0.5 if v < 0.55 else 1.0)
    return 0.0

def speaking(who, t):
    return any(LINES[k][0] == who and st <= t <= st + LDUR[k] for k, st in LT.items())

# ---------------------------------------------------------------- assets
FONT_HOOK = A + 'fonts/LuckiestGuy.ttf'
def nunito(size, w='Black'):
    f = ImageFont.truetype(A + 'fonts/Nunito.ttf', size); f.set_variation_by_name(w); return f

bg0 = Image.open(REPO + 'bg/adentro.jpg').convert('RGB')
def bg_for(cx_frac, zoom=1.0, blur=0, desat=0.0, dark=0.0):
    """Recorte vertical del fondo de la cocina."""
    bh = bg0.height / zoom; bw = bh * W / H
    cx = cx_frac * bg0.width; x0 = min(max(cx - bw / 2, 0), bg0.width - bw)
    y0 = (bg0.height - bh) / 2
    im = bg0.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if desat: im = Image.blend(im, ImageOps.grayscale(im).convert('RGB'), desat)
    if dark: im = ImageEnhance.Brightness(im).enhance(1 - dark)
    return im

BG_CLOSE = bg_for(0.66, 1.25, blur=9)
BG_CLOSE_GRAY = Image.blend(BG_CLOSE, ImageOps.grayscale(BG_CLOSE).convert('RGB'), 0.85)
BG_GLASS = bg_for(0.30, 1.5, blur=14, dark=0.35)

# viñeta cálida
yy, xx = np.mgrid[0:H, 0:W]
d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)
VIG = Image.fromarray((np.clip((d - 0.55) * 1.6, 0, 1) * 150).astype(np.uint8), 'L')
VIG_RGBA = Image.new('RGBA', (W, H), (20, 10, 5, 255)); VIG_RGBA.putalpha(VIG)

def fig(name):
    return Image.open(P + name + '.png').convert('RGBA')

# figuras en alta resolución: (imagen, boca (x, y, ancho), pivote del cuello)
CEL = fig('hi_ocelote'); CEL_M = (845, 837, 175); CEL_NECK = (850, 960)
ARY = fig('hi_leon'); ARY_M = (860, 838, 185); ARY_NECK = (860, 990)
FER = fig('hi_leon_padre'); FER_M = (540, 537, 150); FER_NECK = (540, 660)
CHAR = {n: Image.open(REPO + 'char/' + n + '.png').convert('RGBA') for n in ['ocelote', 'leon', 'leon_padre', 'abuelo']}

def draw_mouth(img, m, o, s):
    """Boca abierta caricaturesca sobre la cara (o: 0, 0.5, 1)."""
    if o <= 0: return img
    x, y, w = m; x *= s; y *= s; w *= s
    h = w * (0.28 + 0.34 * o)
    k = 3  # sobremuestreo
    pad = int(w * 0.2)
    L = Image.new('RGBA', (int((w + 2 * pad) * k), int((h + 2 * pad) * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    ox, oy = pad * k, pad * k
    box = [ox, oy - h * k * 0.35, ox + w * k, oy + h * k]
    lw = max(2, int(w * 0.06 * k))
    d.chord(box, 0, 180, fill=(20, 10, 10, 255))                      # contorno
    inner = [box[0] + lw, box[1] + lw, box[2] - lw, box[3] - lw]
    d.chord(inner, 0, 180, fill=(92, 28, 34, 255))
    tw = w * k * 0.5; th = h * k * 0.45
    tongue = Image.new('L', L.size, 0); ImageDraw.Draw(tongue).ellipse([ox + w * k / 2 - tw / 2, oy + h * k - th - lw * 0.3, ox + w * k / 2 + tw / 2, oy + h * k + th * 0.6], fill=255)
    mask_in = Image.new('L', L.size, 0); ImageDraw.Draw(mask_in).chord(inner, 0, 180, fill=255)
    tongue = Image.fromarray(np.minimum(np.array(tongue), np.array(mask_in)))
    L.paste((235, 120, 135, 255), (0, 0), tongue)
    d.line([(box[0] + lw, oy + lw * 0.2), (box[2] - lw, oy + lw * 0.2)], fill=(20, 10, 10, 255), width=lw)
    L = L.resize((L.width // k, L.height // k), Image.LANCZOS)
    img.alpha_composite(L, (int(x - w / 2 - pad), int(y - pad)))
    return img

def place_figure(frame, im, s, anchor_xy, screen_xy, mouth=None, o=0.0, rot=0.0, neck=None, breathe=0.0, gray=False):
    """Escala una figura, le dibuja la boca, la gira desde el cuello y la pega."""
    key = (id(im), s)
    if key not in _cache: _cache[key] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    f = _cache[key].copy()
    if mouth: draw_mouth(f, mouth, o, s)
    if breathe:
        f = f.resize((f.width, int(f.height * (1 + breathe))), Image.BICUBIC)
    if rot:
        cx, cy = (neck[0] * s, neck[1] * s) if neck else (f.width / 2, f.height)
        f = f.rotate(rot, resample=Image.BICUBIC, center=(cx, cy))
    if gray:
        g = ImageOps.grayscale(f.convert('RGB')).convert('RGBA'); g.putalpha(f.getchannel('A')); f = g
    frame.alpha_composite(f, (int(screen_xy[0] - anchor_xy[0] * s), int(screen_xy[1] - anchor_xy[1] * s)))
_cache = {}

# ---------------------------------------------------------------- props
def hourglass(h, t, frozen_at=None, gray=False):
    """Ampolleta: reloj de arena encantada. Devuelve RGBA de alto h."""
    k = 2; w = int(h * 0.58)
    im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    W2, H2 = w * k, h * k
    cap = int(H2 * 0.08); lw = max(2, int(H2 * 0.012))
    wood, sand, glass = (120, 70, 35, 255), (238, 190, 80, 255), (200, 230, 245, 90)
    top, bot = cap, H2 - cap; mid = H2 / 2; neck = W2 * 0.06
    left, right = W2 * 0.14, W2 * 0.86
    bulb = [(left, top), (right, top), (W2 / 2 + neck, mid), (right, bot), (left, bot), (W2 / 2 - neck, mid)]
    d.polygon(bulb, fill=glass)
    # arena de arriba y montón de abajo
    d.polygon([(left + W2 * 0.12, top + H2 * 0.16), (right - W2 * 0.12, top + H2 * 0.16), (W2 / 2 + neck * 0.6, mid - 2), (W2 / 2 - neck * 0.6, mid - 2)], fill=sand)
    d.polygon([(left + 6, bot - 2), (right - 6, bot - 2), (W2 / 2, bot - H2 * 0.15)], fill=sand)
    # chorro de granos
    tt = frozen_at if frozen_at is not None else t
    rng = np.random.default_rng(7)
    span = (bot - H2 * 0.15) - mid
    for i in range(26):
        ph = (tt * 1.9 + i / 26.0) % 1.0
        y = mid + ph * span; x = W2 / 2 + (rng.random() - 0.5) * neck * 0.9
        r = H2 * 0.007
        d.ellipse([x - r, y - r, x + r, y + r], fill=(250, 205, 95, 255))
    if frozen_at is not None:  # granos suspendidos que brillan
        for i in range(8):
            ph = (i / 8.0 + 0.03); y = mid + ph * span; x = W2 / 2
            r = H2 * 0.011; d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 245, 200, 255))
    d.line(bulb + [bulb[0]], fill=(25, 20, 20, 255), width=lw)
    for cy0 in (0, H2 - cap):
        d.rounded_rectangle([0, cy0, W2, cy0 + cap], radius=cap // 3, fill=wood, outline=(25, 20, 20, 255), width=lw)
    for px in (W2 * 0.05, W2 * 0.95):
        d.rectangle([px - lw * 1.5, cap, px + lw * 1.5, H2 - cap], fill=wood, outline=(25, 20, 20, 255), width=max(1, lw // 2))
    d.line([(W2 * 0.3, top + H2 * 0.05), (W2 * 0.36, mid - H2 * 0.12)], fill=(255, 255, 255, 160), width=lw * 2)
    im = im.resize((w, h), Image.LANCZOS)
    if gray:
        g = ImageOps.grayscale(im.convert('RGB')).convert('RGBA'); g.putalpha(im.getchannel('A')); im = g
    return im

def scroll(wd, open_frac=1.0):
    """Pergamino de la invitación, con sello."""
    k = 2; hfull = int(wd * 0.62); h = max(int(hfull * open_frac), int(wd * 0.12))
    im = Image.new('RGBA', (wd * k, (h + int(wd * 0.12)) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lw = int(wd * 0.012 * k); roll = int(wd * 0.065 * k)
    paper = (244, 228, 190, 255); ink = (25, 20, 20, 255)
    d.rectangle([roll * 0.4, roll, wd * k - roll * 0.4, h * k + roll * 0.2], fill=paper, outline=ink, width=lw)
    if open_frac > 0.35:
        for i in range(5):
            yy = roll * 1.8 + i * (h * k - roll * 2.2) / 5
            if yy > h * k - roll * 0.6: break
            d.line([(wd * k * 0.18, yy), (wd * k * (0.82 - 0.12 * (i % 2)), yy)], fill=(120, 95, 70, 255), width=lw)
        sy = h * k - roll * 0.9; d.ellipse([wd * k * 0.72, sy - roll * 0.9, wd * k * 0.72 + roll * 1.8, sy + roll * 0.9], fill=(170, 30, 35, 255), outline=ink, width=lw)
    for cy0 in (0, h * k):
        d.rounded_rectangle([0, cy0, wd * k, cy0 + roll * 1.4], radius=roll // 2, fill=(225, 205, 160, 255), outline=ink, width=lw)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)

def broom(h):
    k = 2; w = int(h * 0.32)
    im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = int(h * 0.02 * k)
    cx = w * k / 2
    d.rectangle([cx - lw * 1.4, 0, cx + lw * 1.4, h * k * 0.62], fill=(150, 95, 50, 255), outline=(25, 20, 20, 255), width=lw)
    d.polygon([(cx - w * k * 0.16, h * k * 0.6), (cx + w * k * 0.16, h * k * 0.6), (w * k * 0.97, h * k), (w * k * 0.03, h * k)], fill=(222, 180, 90, 255), outline=(25, 20, 20, 255))
    for i in range(7):
        x = w * k * (0.12 + i * 0.12); d.line([(cx + (x - cx) * 0.35, h * k * 0.64), (x, h * k * 0.98)], fill=(170, 125, 55, 255), width=max(1, lw // 2))
    d.rectangle([cx - w * k * 0.18, h * k * 0.58, cx + w * k * 0.18, h * k * 0.66], fill=(170, 40, 40, 255), outline=(25, 20, 20, 255), width=lw // 2)
    return im.resize((w, h), Image.LANCZOS)

BROOM = broom(230)

# ---------------------------------------------------------------- escena amplia (la mesa)
CW, CH = 1400, 2490
BG_WIDE = None
def bg_wide():
    global BG_WIDE
    if BG_WIDE is None:
        bh = bg0.height / 1.05; bw = bh * CW / CH; cx = 0.70 * bg0.width
        x0 = min(max(cx - bw / 2, 0), bg0.width - bw)
        BG_WIDE = bg0.resize((CW, CH), Image.LANCZOS, box=(x0, (bg0.height - bh) / 2, x0 + bw, (bg0.height - bh) / 2 + bh)).filter(ImageFilter.GaussianBlur(2.2)).convert('RGBA')
        BG_WIDE.alpha_composite(BROOM, (1230, 330))
    return BG_WIDE

TABLE_Y = 1760
def table_layer():
    im = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, TABLE_Y, CW, CH], fill=(118, 70, 38, 255))
    for i in range(1, 6):
        y = TABLE_Y + i * 120; d.line([(0, y), (CW, y)], fill=(95, 55, 30, 255), width=5)
    d.rectangle([0, TABLE_Y, CW, TABLE_Y + 26], fill=(150, 95, 55, 255))
    d.line([(0, TABLE_Y), (CW, TABLE_Y)], fill=(25, 20, 20, 255), width=8)
    for x in (300, 610, 900, 1170):
        d.ellipse([x - 120, TABLE_Y + 40, x + 120, TABLE_Y + 120], fill=(245, 242, 232, 255), outline=(25, 20, 20, 255), width=6)
        d.ellipse([x - 55, TABLE_Y + 58, x + 55, TABLE_Y + 98], fill=(205, 160, 80, 255))
    # el plato de Celóh tiene un tenedor tirado
    d.line([(1100, TABLE_Y + 140), (1250, TABLE_Y + 110)], fill=(190, 190, 200, 255), width=10)
    return im
TABLE = None

# personajes de la mesa: nombre, centro x, alto en el lienzo
SEATS = [('abuelo', 340, 1350, 'abuelo'), ('leon_padre', 600, 1700, 'ferran'), ('leon', 880, 1450, 'aryeh'), ('ocelote', 1165, 1400, 'celoh')]

def compose_wide(t, clap=False, exit_t=None, glass_state='run', gray_all_but_celoh=False):
    global TABLE
    if TABLE is None: TABLE = table_layer()
    c = bg_wide().copy()
    cel_layer = None
    for name, cx, hh, who in SEATS:
        im = CHAR[name]; s = hh / im.height
        dx, dy = 0, 0
        breath = 0.006 * math.sin(t * 2.1 + cx)
        if clap:
            amp = 26 if who == 'aryeh' else 12
            dy = -abs(math.sin(t * 22 + cx)) * amp
        if who == 'ferran' and exit_t is not None and t > exit_t:
            p = ease((t - exit_t) / 1.3); dx = p * 900; dy += -abs(math.sin((t - exit_t) * 12)) * 18
            if p >= 1: continue
        if who == 'ferran' and exit_t is None:
            hh2 = hh
        key = ('w', name)
        if key not in _cache: _cache[key] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        f = _cache[key]
        if breath: f = f.resize((f.width, int(f.height * (1 + breath))), Image.BICUBIC)
        x = int(cx - f.width / 2 + dx); y = int(TABLE_Y + 420 - f.height + dy)
        if who == 'celoh':
            cel_layer = (f, (x, y)); continue
        c.alpha_composite(f, (x, y))
    # la Ampolleta del abuelo, sobre la mesa
    if glass_state == 'stop': hg = hourglass(300, t, frozen_at=T_STOP)
    else: hg = hourglass(300, t)
    c.alpha_composite(hg, (40, TABLE_Y - 270))
    c.alpha_composite(TABLE)
    if gray_all_but_celoh:
        g = ImageOps.grayscale(c.convert('RGB')); g = Image.merge('RGB', (g.point(lambda v: v * 0.92), g.point(lambda v: v * 0.96), g)).convert('RGBA')
        c = g
    f, (x, y) = cel_layer
    if gray_all_but_celoh:
        c.alpha_composite(f, (x, y)); c.alpha_composite(TABLE.crop((0, 0, CW, CH)) if False else Image.new('RGBA', (1, 1)), (0, 0))
        # vuelve a cubrir con la mesa en gris
        tg = ImageOps.grayscale(TABLE.convert('RGB')).convert('RGBA'); tg.putalpha(TABLE.getchannel('A')); c.alpha_composite(tg)
    else:
        # Celóh detrás de la mesa
        layer = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); layer.alpha_composite(f, (x, y))
        under = c.copy(); c = bg_wide().copy()
        c = Image.alpha_composite(under, layer)
        c.alpha_composite(TABLE)
    return c

def cam(canvas, zoom, cx, cy, shake=0.0, t=0.0):
    """Recorta el lienzo con zoom y lo lleva a 1080x1920."""
    cw = CW / zoom; ch = cw * H / W
    if shake: cx += math.sin(t * 90) * shake; cy += math.cos(t * 77) * shake
    x0 = min(max(cx - cw / 2, 0), CW - cw); y0 = min(max(cy - ch / 2, 0), CH - ch)
    return canvas.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))

# ---------------------------------------------------------------- textos
def text_block(frame, lines, font, y, fill, stroke=10, pop=1.0, spacing=1.08):
    d = ImageDraw.Draw(frame)
    for i, (txt, col) in enumerate(lines):
        f = font if pop == 1.0 else ImageFont.truetype(font.path, int(font.size * pop))
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke)
        x = (W - (bb[2] - bb[0])) / 2 - bb[0]
        d.text((x, y), txt, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += (bb[3] - bb[1]) * spacing

def syll(w):
    v = sum(ch in 'aeiouáéíóúü' for ch in w.lower()); return max(1, v)

def word_times(k):
    words = SHOWN[k].split(); wts = []
    for w in words:
        wt = syll(w) + (0.8 if w[-1] in '.,!?…»' else 0)
        wts.append(wt)
    tot = sum(wts); t0 = LT[k]; out = []; acc = 0
    for w, wt in zip(words, wts):
        out.append((w, t0 + LDUR[k] * acc / tot, t0 + LDUR[k] * (acc + wt) / tot)); acc += wt
    return out

def chunks(wt):
    out, cur = [], []
    for item in wt:
        cur.append(item)
        if len(cur) == 3 or item[0][-1] in '.,!?…»':
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

CAP = {k: chunks(word_times(k)) for k in LT if k != 'L1'}
CAP_FONT = nunito(80)
def captions(frame, t):
    for k, ch in CAP.items():
        for i, c in enumerate(ch):
            st = c[0][1]; en = ch[i + 1][0][1] if i + 1 < len(ch) else c[-1][2] + 0.35
            if st <= t < en:
                pop = 1.0 + 0.14 * (1 - ease((t - st) / 0.12))
                f = nunito(int(80 * pop))
                d = ImageDraw.Draw(frame)
                parts = [w for w, _, _ in c]; txt = ' '.join(parts)
                bb = d.textbbox((0, 0), txt, font=f, stroke_width=9)
                x = (W - (bb[2] - bb[0])) / 2 - bb[0]; y = 1270
                for w, ws, we in c:
                    col = (255, 214, 0) if ws <= t < we + 0.05 else (255, 255, 255)
                    d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
                    x += d.textlength(w + ' ', font=f)
                return

# ---------------------------------------------------------------- planos
def closeup(t, who, bg=None, s=0.92, top=260, gray_bg=False):
    fr = (BG_CLOSE_GRAY if gray_bg else BG_CLOSE).convert('RGBA').copy() if bg is None else bg
    im, m, neck = {'celoh': (CEL, CEL_M, CEL_NECK), 'aryeh': (ARY, ARY_M, ARY_NECK), 'ferran': (FER, FER_M, FER_NECK)}[who]
    o = mouth_open(who, t)
    rot = (1.6 * math.sin(t * 7.0) if speaking(who, t) else 0) + 0.8 * math.sin(t * 1.3)
    breathe = 0.004 * math.sin(t * 2.2)
    place_figure(fr, im, s, (m[0], 0), (W / 2, top + 8 * math.sin(t * 1.1)), mouth=m, o=o, rot=rot, neck=neck, breathe=breathe)
    return fr

def shot_frame(t):
    for st, en, kind in SHOTS:
        if st <= t < en: break
    lt = t - st; p = lt / (en - st)
    if kind == 'cel_hook':
        fr = closeup(t, 'celoh', s=0.84, top=430 - 30 * ease(p))
        fr.alpha_composite(VIG_RGBA)
        hook_font = ImageFont.truetype(FONT_HOOK, 98)
        a1 = ease((t - 0.10) / 0.18); a2 = ease((t - 1.30) / 0.18)
        if a1 > 0: text_block(fr, [('YA CASI ES MI', (255, 255, 255)), ('RATIFICACIÓN.', (255, 255, 255))], hook_font, 95, None, stroke=12, pop=1 + 0.2 * (1 - a1))
        if a2 > 0: text_block(fr, [('HOY LO ARRUINÉ.', (255, 214, 0))], ImageFont.truetype(FONT_HOOK, 112), 1300, None, stroke=13, pop=1 + 0.25 * (1 - a2))
        if t > 2.50: fr = shake_img(fr, (t - 2.50) * 30, 10)
        return fr
    if kind in ('wide_intro', 'wide_clap', 'wide_exit'):
        if kind == 'wide_intro':
            c = compose_wide(t); z = 1.0 + 0.18 * ease(p); return finish(cam(c, z, 760, 1500))
        if kind == 'wide_clap':
            c = compose_wide(t, clap=True); return finish(cam(c, 1.12, 760, 1500))
        c = compose_wide(t, exit_t=28.75, glass_state='stop' if t < T_RESTART else 'run')
        sh = 9 * max(0, 1 - (t - T_RESTART) / 0.4) if t >= T_RESTART else 0
        return finish(cam(c, 1.05, 700, 1480, shake=sh, t=t))
    if kind == 'fer_read' or kind == 'fer_cost' or kind == 'fer_roll':
        fr = BG_CLOSE.convert('RGBA').copy()
        top = 330 - 40 * ease(p)
        fr = closeup(t, 'ferran', bg=fr, s=0.92, top=top)
        of = 1.0 if kind == 'fer_read' else (1 - 0.85 * ease(p) if kind == 'fer_roll' else 0.15)
        sc = scroll(720, of); fr.alpha_composite(sc, (int(W / 2 - sc.width / 2), int(1640 - sc.height)))
        return finish(fr)
    if kind == 'cel_ask' or kind == 'cel_nadie':
        fr = closeup(t, 'celoh', s=0.95 + 0.06 * ease(p), top=250)
        return finish(fr)
    if kind == 'glass':
        fr = BG_GLASS.convert('RGBA').copy()
        z = 1.0 + 0.08 * p; hg = hourglass(int(1150 * z), t, frozen_at=T_STOP)
        fr.alpha_composite(hg, (int(W / 2 - hg.width / 2), int(H * 0.42 - hg.height / 2)))
        return finish(fr)
    if kind == 'ary':
        fr = closeup(t, 'aryeh', s=0.9 + 0.08 * p, top=280)
        return finish(fr)
    if kind == 'glance':
        fr = BG_CLOSE.convert('RGBA').copy()
        lean = 6 * ease(min(p * 3, 1)) * (1 - ease(max(0, (p - 0.75) * 4)))
        ab = CHAR['abuelo']; place_figure(fr, ab, 1.45, (300, 0), (840, 430), rot=lean, neck=(300, 330))
        place_figure(fr, FER, 0.8, (FER_M[0], 0), (270, 380), rot=-lean, neck=FER_NECK)
        return finish(fr)
    if kind == 'freeze_zoom':
        c = compose_wide(T_FREEZE, exit_t=28.75, gray_all_but_celoh=True)
        z = 1.05 + 1.5 * ease(p); return finish(cam(c, z, 1170, 1250 - 150 * ease(p)))
    if kind == 'cel_end':
        fr = closeup(t, 'celoh', s=0.92, top=250, gray_bg=True)
        fr.alpha_composite(VIG_RGBA)
        a = ease((t - 32.85) / 0.35)
        if a > 0:
            band = Image.new('RGBA', (W, 560), (0, 0, 0, int(170 * a))); fr.alpha_composite(band, (0, 1080))
            q = nunito(64)
            text_block(fr, [('¿Qué decidieron por ti', (255, 255, 255)), ('antes de que pudieras', (255, 255, 255)), ('hablar?', (255, 214, 0))], q, 1120, None, stroke=6, pop=1 + 0.1 * (1 - a))
        b = ease((t - 33.3) / 0.3)
        if b > 0:
            text_block(fr, [('XYLONA', (255, 214, 0))], ImageFont.truetype(FONT_HOOK, 92), 110, None, stroke=10)
            text_block(fr, [('se dice «Shilona»', (255, 255, 255))], nunito(46, 'ExtraBold'), 220, None, stroke=6)
        return fr
    raise ValueError(kind)

def shake_img(fr, ph, amp):
    if ph > 6: return fr
    dx = int(math.sin(ph * 2.2) * amp * (1 - ph / 6)); out = Image.new('RGBA', fr.size, (0, 0, 0, 255)); out.alpha_composite(fr, (dx, 0)); return out

def finish(fr):
    fr = fr.convert('RGBA'); fr.alpha_composite(VIG_RGBA); return fr

def render(t):
    fr = shot_frame(t)
    if t < T_FREEZE and not (0 <= t < 3.70): captions(fr, t)
    if 31.45 <= t < 32.85: captions(fr, t)
    return fr.convert('RGB')

# ---------------------------------------------------------------- sonido
def synth_audio():
    N = int(DUR * SR); out = np.zeros(N, np.float32); rng = np.random.default_rng(3)
    def add(sig, t, gain=1.0):
        i = int(t * SR); j = min(N, i + len(sig)); out[i:j] += sig[:j - i] * gain
    tt = lambda d: np.arange(int(d * SR)) / SR
    # voces
    for k, st in LT.items():
        a, sr = sf.read(TTS + k + '.wav', dtype='float32'); add(a, st, 1.0)
    # música: arpegio cálido (punteo tipo cuerda) hasta que la arena se detiene
    def pluck(f, d=1.6):
        n = int(SR / f); buf = rng.uniform(-1, 1, n).astype(np.float32); L = int(d * SR); y = np.zeros(L, np.float32)
        for i in range(L):
            y[i] = buf[i % n]; buf[i % n] = 0.996 * 0.5 * (buf[i % n] + buf[(i + 1) % n])
        return y
    notes = {'C': [261.6, 329.6, 392.0, 523.3], 'Am': [220.0, 261.6, 329.6, 440.0], 'F': [174.6, 220.0, 261.6, 349.2], 'G': [196.0, 246.9, 293.7, 392.0]}
    cache = {}
    beat = 60 / 96
    t0 = 0.0; prog = ['C', 'Am', 'F', 'G'] * 4
    music = np.zeros(N, np.float32)
    for bar, ch in enumerate(prog):
        for i, f in enumerate([0, 1, 2, 3, 2, 1]):
            tt0 = t0 + bar * 6 * beat / 2 + i * beat / 2
            if tt0 > T_STOP: break
            fr = notes[ch][f]
            if fr not in cache: cache[fr] = pluck(fr)
            s = cache[fr]; ii = int(tt0 * SR); jj = min(N, ii + len(s)); music[ii:jj] += s[:jj - ii] * 0.16
        bt = t0 + bar * 6 * beat / 2
        if bt <= T_STOP:
            bf = notes[ch][0] / 2; d = 3 * beat; x = tt(d); s = np.sin(2 * np.pi * bf * x) * np.exp(-x * 1.2) * 0.18
            ii = int(bt * SR); jj = min(N, ii + len(s)); music[ii:jj] += s[:jj - ii]
    music[int(T_STOP * SR):] = 0
    voice = np.abs(out); env = np.convolve(voice, np.ones(4800) / 4800, 'same'); duck = np.where(env > 0.01, 0.45, 1.0)
    duck = np.convolve(duck, np.ones(9600) / 9600, 'same')
    out += music * 0.55 * duck
    # tono de cuarto (silencio total cuando la arena se detiene)
    room = np.cumsum(rng.normal(0, 1, N)).astype(np.float32); room -= np.convolve(room, np.ones(2000) / 2000, 'same'); room *= 0.0009
    room[int(T_STOP * SR):int(18.35 * SR)] = 0
    out += room
    # tenedor que cae
    x = tt(0.9); clink = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * dcy) for f, dcy in [(2380, 9), (3710, 12), (5150, 15), (6900, 20)]) * 0.22
    add(clink.astype(np.float32), 2.50); add(clink.astype(np.float32) * 0.5, 2.67)
    # aplausos, cortados en seco
    ap = np.zeros(int(1.3 * SR), np.float32)
    for i in range(260):
        s0 = rng.integers(0, len(ap) - 800); L = rng.integers(250, 700); b = rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4)); ap[s0:s0 + L] += b
    ap = np.diff(ap, prepend=0) * 0.09
    add(ap, 12.80)
    out[int(T_STOP * SR):int(18.35 * SR)] = np.where(np.arange(int(T_STOP * SR), int(18.35 * SR)) < 0, 0, 0)  # silencio
    # golpe al detenerse la arena
    x = tt(0.5); add((np.sin(2 * np.pi * 55 * x) * np.exp(-x * 6) * 0.35).astype(np.float32), T_STOP)
    # tensión en la mirada
    x = tt(1.6); add((np.sin(2 * np.pi * 110 * x + 0.6 * np.sin(2 * np.pi * 3 * x)) * np.minimum(x * 3, 1) * np.exp(-x * 1.2) * 0.12).astype(np.float32), 24.65)
    # arena que vuelve a caer: silbido + arena
    x = tt(0.7); wh = rng.normal(0, 1, len(x)).astype(np.float32); wh = np.diff(wh, prepend=0) * np.sin(np.pi * x / 0.7) * 0.08
    add(wh, T_RESTART - 0.2)
    sand = np.diff(rng.normal(0, 1, int(1.6 * SR)), prepend=0).astype(np.float32) * 0.035 * np.exp(-np.arange(int(1.6 * SR)) / SR * 1.2)
    add(sand, T_RESTART)
    # campanita del congelado y nota final
    x = tt(2.2); bell = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * dc) * g for f, dc, g in [(1046, 2.2, 0.16), (1568, 3, 0.08), (2093, 4, 0.05)])
    add(bell.astype(np.float32), T_FREEZE)
    x = tt(1.5); add((np.sin(2 * np.pi * 523.3 * x) * np.exp(-x * 2.5) * 0.12 + np.sin(2 * np.pi * 784 * x) * np.exp(-x * 3) * 0.07).astype(np.float32), 32.85)
    # pequeños «pops» de texto del gancho
    x = tt(0.08); pop = (np.sin(2 * np.pi * 900 * x * (1 + 3 * x)) * np.exp(-x * 60) * 0.18).astype(np.float32)
    add(pop, 0.10); add(pop, 1.30)
    sf.write(A + 'mix_raw.wav', np.stack([out, out], 1), SR)

# ---------------------------------------------------------------- render en paralelo
def render_range(args):
    i0, i1, path = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(render(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return path

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        ts = [float(x) for x in sys.argv[2].split(',')]
        for t in ts: render(t).save(A + f'still_{t:05.2f}.jpg', quality=88)
    elif mode == 'audio':
        synth_audio()
    elif mode == 'video':
        from multiprocessing import Pool
        nproc = 4; step = math.ceil(NF / nproc)
        jobs = [(i, min(NF, i + step), A + f'part{i // step}.mp4') for i in range(0, NF, step)]
        with Pool(nproc) as pool: parts = pool.map(render_range, jobs)
        open(A + 'parts.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', A + 'parts.txt', '-c', 'copy', A + 'video_only.mp4'], check=True)
