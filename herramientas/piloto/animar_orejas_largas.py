# Xylona · «Orejas largas» · vertical 1080x1920, 30 fps
import json, math, os, sys, subprocess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
sys.argv_saved = sys.argv; sys.argv = ['x']
import pilot2 as P2                      # utilidades del piloto (fuentes, figuras, bocas, sellos)
sys.argv = sys.argv_saved
from pilot2 import ease, back, hookf, nunito, crop_v, place_figure, text_center, INK, CEL, CEL_M, CEL_NECK, BG_CLOSE, VIG_RGBA, LOGO

S = '/tmp/claude-0/s/368799766077/scratchpad/'
A = S + 'anim/'; TTS = S + 'tts3/lines/'; REPO = '/home/user/xylona/assets/'
OUT = A + 'out3/'; os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 30
SR = 48000

FIN = json.load(open(TTS + 'final.json'))
LINES = {k: (who, txt) for k, who, txt in FIN['lines']}
LDUR = FIN['dur']
LT = dict(L1=0.15, Q1=5.55, A1=6.90, Q2=8.75, A2=10.05, Q3=12.15, A3=14.10, Q4=16.25, A4=21.35, L9=26.85)
SHOWN = {'Q1': 'Pa, ¿por qué barro?', 'A1': 'Pues porque te tocó.', 'Q2': '¿Por qué me tocó?', 'A2': 'Pues porque estornudaste.',
         'Q3': '¿Y por qué decide el estornudo?', 'A3': 'Porque así ha sido siempre.', 'Q4': '¿Y por qué así ha sido siempre?',
         'A4': 'Tú no viste nada.', 'L9': 'Ahora entiendo los sombreros.'}
T_SPLIT, T_EARS, T_HAT, T_PLAZA, T_END = 5.30, 19.45, 20.85, 22.95, 26.65
HAT_FLY = [23.65, 24.15, 24.65]
T_Q, T_LOGO = 28.90, 29.40
DUR = 31.5; NF = int(DUR * FPS)

ENV = {}
for k in LT:
    a, sr = sf.read(TTS + k + '.wav', dtype='float32')
    hop = sr // FPS; n = len(a) // hop + 1
    r = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    ENV[k] = r / (np.percentile(r, 95) + 1e-9)

def keys_of(who): return [k for k in LT if LINES[k][0] == who]
def mouth_open(who, t):
    for k in keys_of(who):
        f = int((t - LT[k]) * FPS)
        if 0 <= f < len(ENV[k]):
            v = ENV[k][f - (f % 2)]
            return 0.0 if v < 0.18 else (0.5 if v < 0.55 else 1.0)
    return 0.0
def speaking(who, t): return any(LT[k] <= t <= LT[k] + LDUR[k] for k in keys_of(who))

# ---------------------------------------------------------------- recursos
FER = Image.open(A + 'parts/hi_leon_padre.png').convert('RGBA'); FER_M = (540, 537, 150); FER_NECK = (540, 660)
FER_EARS = [(330, 215, 1), (850, 215, -1)]          # base de cada oreja en la imagen de Ferrán (x, y, lado)
PANEL_H = 950
BG_TOP = crop_v(P2.BGI['adentro'], 0.66, 0.5, 1.25, blur=9).crop((0, 300, W, 300 + PANEL_H))
BG_BOT = crop_v(P2.BGI['adentro'], 0.18, 0.5, 1.25, blur=9).crop((0, 450, W, 450 + PANEL_H))
BG_PLAZA = crop_v(P2.BGI['pueblo'], 0.45, 0.5, 1.0, blur=2)

def ear(length, width, col, inner=(240, 160, 170, 255)):
    """Oreja larga (de burro): hoja con interior rosa; la base queda abajo al centro."""
    k = 2; L = max(int(length), 4); Wd = int(width)
    im = Image.new('RGBA', ((Wd + 20) * k, (L + 20) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = (Wd + 20) * k / 2
    def leaf(w, h, y0):
        pts = []
        for i in range(41):
            u = i / 40; y = y0 + h * (1 - u)
            x = w / 2 * math.sin(math.pi * min(1, u * 1.08)) ** 0.75 * (1 - 0.25 * u)
            pts.append((cx + x, y))
        for i in range(40, -1, -1):
            u = i / 40; y = y0 + h * (1 - u)
            x = w / 2 * math.sin(math.pi * min(1, u * 1.08)) ** 0.75 * (1 - 0.25 * u)
            pts.append((cx - x, y))
        return pts
    outer = leaf(Wd * k, L * k, 10 * k)
    d.polygon(outer, fill=col); d.line(outer + [outer[0]], fill=INK, width=7 * k)
    inn = leaf(Wd * k * 0.5, L * k * 0.82, 10 * k + L * k * 0.12)
    d.polygon(inn, fill=inner)
    return im.resize((Wd + 20, L + 20), Image.LANCZOS)

def paste_ear(frame, base, length, width, col, lean):
    e = ear(length, width, col)
    e = e.rotate(lean, resample=Image.BICUBIC, expand=True, center=None)
    # la base del hoja (abajo al centro) se coloca en «base»
    a = math.radians(lean); bx, by = 0, (e.height) / 2
    frame.alpha_composite(e, (int(base[0] - e.width / 2 - math.sin(a) * (length / 2)), int(base[1] - e.height / 2 - math.cos(a) * (length / 2))))

def tophat(w, h):
    k = 2; im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = 6 * k
    brim = int(h * k * 0.07) if h < 900 else 60 * k
    d.rounded_rectangle([int(w * k * 0.12), 0, int(w * k * 0.88), h * k - brim // 2], radius=12 * k, fill=(38, 34, 40, 255), outline=INK, width=lw)
    d.rectangle([int(w * k * 0.12) + lw, h * k - brim * 2.4, int(w * k * 0.88) - lw, h * k - brim * 1.3], fill=(170, 40, 40, 255))
    d.ellipse([0, h * k - brim * 1.3, w * k, h * k], fill=(30, 27, 32, 255), outline=INK, width=lw)
    return im.resize((w, h), Image.LANCZOS)

def newspaper(w, h):
    k = 2; im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w * k - 1, h * k - 1], fill=(236, 230, 214, 255), outline=INK, width=6 * k)
    d.line([(w * k / 2, 0), (w * k / 2, h * k)], fill=(170, 160, 140, 255), width=3 * k)
    f = hookf(int(h * k * 0.16))
    for half, t1 in ((0, 'LA GACETA'), (1, 'DE XYLONA')):
        x0 = half * w * k / 2; bb = d.textbbox((0, 0), t1, font=f)
        d.text((x0 + (w * k / 2 - bb[2]) / 2, h * k * 0.08), t1, font=f, fill=(40, 35, 30))
        for i in range(6):
            y = h * k * (0.36 + i * 0.1); d.line([(x0 + 30 * k, y), (x0 + w * k / 2 - 30 * k, y)], fill=(140, 130, 115, 255), width=5 * k)
    return im.resize((w, h), Image.LANCZOS)
PAPER = newspaper(900, 300)

# ---------------------------------------------------------------- subtítulos
def syll(w): return max(1, sum(ch in 'aeiouáéíóúü' for ch in w.lower()))
def word_times(k):
    words = SHOWN[k].split(); wts = [syll(w) + (0.8 if w[-1] in '.,!?…»' else 0) for w in words]
    tot = sum(wts); out = []; acc = 0
    for w, wt in zip(words, wts):
        out.append((w, LT[k] + LDUR[k] * acc / tot, LT[k] + LDUR[k] * (acc + wt) / tot)); acc += wt
    return out
def chunks(wt):
    out, cur = [], []
    for item in wt:
        cur.append(item)
        if len(cur) == 3 or item[0][-1] in '.,!?…»': out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CAP = {k: chunks(word_times(k)) for k in SHOWN}
def cap_y(k):
    if k == 'L9': return 1270
    return 815 if LINES[k][0] == 'celoh' else 985
def captions(frame, t):
    for k, ch in CAP.items():
        for i, c in enumerate(ch):
            st = c[0][1]; en = ch[i + 1][0][1] if i + 1 < len(ch) else c[-1][2] + 0.3
            if st <= t < en:
                pop = 1.0 + 0.14 * (1 - ease((t - st) / 0.12))
                f = nunito(int(76 * pop)); d = ImageDraw.Draw(frame)
                txt = ' '.join(w for w, _, _ in c); bb = d.textbbox((0, 0), txt, font=f, stroke_width=9)
                x = (W - (bb[2] - bb[0])) / 2 - bb[0]; y = cap_y(k)
                for w, ws, we in c:
                    col = (255, 214, 0) if ws <= t < we + 0.05 else (255, 255, 255)
                    d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0)); x += d.textlength(w + ' ', font=f)

HOOK = [('EN MI PUEBLO,', 0.15, (255, 255, 255), 84), ('SI PREGUNTAS 4 VECES', 0.95, (255, 255, 255), 92),
        ('«¿POR QUÉ?»', 1.75, (255, 214, 0), 130), ('TE CRECEN', 2.40, (255, 255, 255), 112), ('LAS OREJAS', 2.85, (255, 255, 255), 112)]
def hook_text(fr, t):
    y = 110
    for txt, st, col, sz in HOOK:
        if t < st: break
        sc = back((t - st) / 0.18) if t - st < 0.18 else 1.0
        y += text_center(fr, txt, hookf(int(sz * sc)), y, col, stroke=12) * 1.12 + 6

# ---------------------------------------------------------------- planos
def celoh_full(t, top_mouth=None):
    fr = BG_CLOSE.copy()
    o = mouth_open('celoh', t); rot = (1.6 * math.sin(t * 7) if speaking('celoh', t) else 0) + 0.8 * math.sin(t * 1.3)
    place_figure(fr, CEL, 0.92, (CEL_M[0], 0), (W / 2, (top_mouth or 560) + 8 * math.sin(t * 1.1)), mouth=CEL_M, o=o, rot=rot, neck=CEL_NECK)
    return fr

QS = ['Q1', 'Q2', 'Q3', 'Q4']
def q_count(t): return sum(t >= LT[q] for q in QS)

def split_frame(t):
    fr = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    # panel de arriba: Celóh
    top = BG_TOP.copy()
    o = mouth_open('celoh', t)
    rot = (1.6 * math.sin(t * 7) if speaking('celoh', t) else 0) + 0.8 * math.sin(t * 1.3)
    lean = 0.0
    if t > T_EARS: lean = 10 * ease((t - T_EARS) / 0.3)            # se echa para atrás del susto
    if t > T_HAT + 0.3: lean *= max(0, 1 - (t - T_HAT - 0.3) / 0.5)
    place_figure(top, CEL, 0.66, (CEL_M[0], CEL_M[1]), (W / 2, 735 + 6 * math.sin(t * 1.1)), mouth=CEL_M, o=o, rot=rot + lean, neck=CEL_NECK)
    fr.alpha_composite(top, (0, 0))
    # panel de abajo: Ferrán
    bot = BG_BOT.copy()
    o = mouth_open('ferran', t)
    rot = (1.4 * math.sin(t * 6.3) if speaking('ferran', t) else 0) + 0.6 * math.sin(t * 1.1 + 1)
    if LT['Q3'] < t < T_EARS: rot += 1.2 * math.sin(t * 13) * 0.4   # incómodo
    s = 0.95; mx, my = W / 2, 640
    place_figure(bot, FER, s, (FER_M[0], FER_M[1]), (mx, my + 5 * math.sin(t * 1.0)), mouth=FER_M, o=o, rot=rot, neck=FER_NECK)
    # periódico: lo baja en la segunda respuesta
    drop = ease((t - LT['A2'] + 0.3) / 0.4) * 140 if t > LT['A2'] - 0.3 else 0
    bot.alpha_composite(PAPER, (int((W - PAPER.width) / 2), int(700 + drop)))
    # gotas de sudor
    if LT['A3'] < t < T_EARS:
        d = ImageDraw.Draw(bot)
        for j, (sx, ph) in enumerate(((780, 0.0), (300, 0.45))):
            if t < LT['A3'] + 0.6 + j * 1.2: continue
            u = ((t - LT['A3']) * 0.9 + ph) % 1; x = sx; y = 230 + u * 220
            d.polygon([(x, y - 34), (x - 17, y), (x + 17, y)], fill=(150, 210, 255, 255)); d.ellipse([x - 17, y - 14, x + 17, y + 20], fill=(150, 210, 255, 255), outline=INK, width=4)
    fr.alpha_composite(bot, (0, PANEL_H + 20))
    # división
    ImageDraw.Draw(fr).rectangle([0, PANEL_H, W, PANEL_H + 20], fill=(20, 16, 14, 255))
    # orejas que crecen y atraviesan la división
    head_top_y = PANEL_H + 20 + my
    if T_EARS <= t < T_HAT + 0.12:
        g = (t - T_EARS) / 0.45
        L = 1250 * (back(g) if g < 1 else 1.0) + 15 * math.sin(t * 20) * (1 if g > 1 else 0)
        for (ex, ey, side) in FER_EARS:
            bx = mx + (ex - FER_M[0]) * s; by = head_top_y + (ey - FER_M[1]) * s
            paste_ear(fr, (bx, by + 40), max(L, 10), 200, (205, 140, 70, 255), lean=side * (8 + 3 * math.sin(t * 9)))
        if t - T_EARS < 0.9:
            sc = back((t - T_EARS) / 0.15) if t - T_EARS < 0.15 else 1.0
            Lt = Image.new('RGBA', (W, 300), (0, 0, 0, 0)); text_center(Lt, '¡FUUUM!', hookf(int(150 * sc)), 70, (255, 214, 0), stroke=12)
            fr.alpha_composite(Lt.rotate(8, resample=Image.BICUBIC), (0, 560))
    # sombrero altísimo
    if t >= T_HAT:
        q = ease((t - T_HAT) / 0.16)
        hat = HAT_FER
        hx = mx - hat.width / 2; hy = head_top_y + (60 - FER_M[1]) * s - hat.height + 70
        fr.alpha_composite(hat, (int(hx), int(hy - (1 - q) * 1600)))
    # contador de «¿por qué?»
    n = q_count(t)
    if n:
        st = LT[QS[n - 1]]; sc = back((t - st) / 0.2) if t - st < 0.2 else 1.0
        B = Image.new('RGBA', (560, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(B)
        d.rounded_rectangle([5, 5, 555, 145], radius=40, fill=(20, 16, 14, 230), outline=(255, 214, 0, 255), width=6)
        f = hookf(78); txt = f'¿POR QUÉ? {n}/4'; bb = d.textbbox((0, 0), txt, font=f)
        d.text(((560 - bb[2]) / 2, (150 - bb[3]) / 2 - 4), txt, font=f, fill=(255, 214, 0) if n == 4 else (255, 255, 255))
        B = B.resize((int(560 * sc), int(150 * sc)), Image.LANCZOS)
        fr.alpha_composite(B, (int((W - B.width) / 2), int(60 + (150 - B.height) / 2)))
    # sacudida
    if T_EARS <= t < T_EARS + 0.5:
        a = 1 - (t - T_EARS) / 0.5; dx = int(math.sin(t * 150) * 24 * a); dy = int(math.cos(t * 120) * 14 * a)
        o2 = Image.new('RGBA', fr.size, (0, 0, 0, 255)); o2.alpha_composite(fr, (dx, dy)); fr = o2
    return fr

HAT_FER = tophat(640, 1500)

# plaza: tres adultos con sombrero altísimo
def head_info(im):
    a = np.array(im.getchannel('A')) > 40
    ys = np.where(a.any(1))[0]; y0 = ys[0]
    row = np.where(a[y0 + int(im.height * 0.06)])[0]
    return y0, (row[0] + row[-1]) / 2, row[-1] - row[0]
PLAZA = []
for name, x, hgt, col, hy_off in (('gavilan', 210, 980, (130, 85, 45, 255), 0.05), ('sabio', 540, 1150, (120, 125, 135, 255), 0.07), ('lagarto', 880, 1000, (95, 172, 75, 255), 0.03)):
    im = Image.open(REPO + f'char/{name}.png').convert('RGBA'); s = hgt / im.height
    im = im.resize((int(im.width * s), hgt), Image.LANCZOS)
    y0, cx, hw = head_info(im)
    PLAZA.append(dict(im=im, x=x, foot=1800, y0=y0 + int(hgt * hy_off), cx=cx, hw=max(hw, 150), col=col))
HATS = [tophat(int(p['hw'] * 1.35), 520) for p in PLAZA]

def plaza_frame(t):
    fr = BG_PLAZA.copy(); d = ImageDraw.Draw(fr)
    for i, p in enumerate(PLAZA):
        ox = p['x'] - p['cx']; oy = p['foot'] - p['im'].height
        hx, hy = ox + p['cx'], oy + p['y0']
        tf = HAT_FLY[i]
        if t >= tf:                                    # orejas detrás de la cabeza
            g = (t - tf) / 0.35; L = 700 * (back(g) if g < 1 else 1.0) + 12 * math.sin(t * 18) * (g > 1)
            for side in (-1, 1):
                paste_ear(fr, (hx + side * p['hw'] * 0.3, hy + 70), max(L, 10), 150, p['col'], lean=side * 12)
        fr.alpha_composite(p['im'], (int(ox), int(oy)))
        hat = HATS[i]
        if t < tf:
            fr.alpha_composite(hat, (int(hx - hat.width / 2), int(hy - hat.height + 90 + 4 * math.sin(t * 3 + i))))
        elif t < tf + 1.2:
            q = (t - tf) / 1.2
            hr = hat.rotate(-q * 540, resample=Image.BICUBIC, expand=True)
            fr.alpha_composite(hr, (int(hx - hr.width / 2 + 1300 * q), int(hy - hat.height + 90 - 900 * q + 600 * q * q)))
    # viento
    for j in range(9):
        ph = (t * 1.7 + j * 0.37) % 1; y = 260 + j * 150 + 40 * math.sin(j)
        x0 = -300 + ph * 1700
        d.line([(x0, y), (x0 + 260, y - 10)], fill=(255, 255, 255, 170), width=7)
    return fr

def end_card(fr, t):
    if t >= T_Q:
        a = ease((t - T_Q) / 0.3)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        d.rectangle([0, 0, W, 1080], fill=(10, 8, 6, int(150 * a)))
        y = 150
        for i, line in enumerate(['¿A quién le preguntaste', '«¿por qué?»', 'hasta que se enojó?']):
            if t - T_Q - i * 0.08 < 0: break
            sc = back((t - T_Q - i * 0.08) / 0.2) if t - T_Q - i * 0.08 < 0.2 else 1.0
            y += text_center(L, line, nunito(int(86 * sc)), y, (255, 214, 0) if i == 1 else (255, 255, 255), stroke=10) * 1.2
        fr.alpha_composite(L)
    if t >= T_LOGO:
        a = ease((t - T_LOGO) / 0.3); sc = back((t - T_LOGO) / 0.3) if t - T_LOGO < 0.3 else 1.0
        lw_ = int(880 * sc); lg = LOGO.resize((lw_, int(lw_ * LOGO.height / LOGO.width)), Image.LANCZOS)
        glow = lg.getchannel('A').filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.85))
        G = Image.new('RGBA', lg.size, (255, 245, 220, 255)); G.putalpha(glow); G.alpha_composite(lg); lg = G
        lg.putalpha(lg.getchannel('A').point(lambda v: int(v * a)))
        fr.alpha_composite(lg, ((W - lg.width) // 2, 860 - lg.height // 2))

def render(t):
    if t < T_SPLIT:
        fr = celoh_full(t); hook_text(fr, t)
    elif t < T_PLAZA:
        fr = split_frame(t)
    elif t < T_END:
        fr = plaza_frame(t)
    else:
        fr = celoh_full(t)
    fr.alpha_composite(VIG_RGBA)
    captions(fr, t)
    end_card(fr, t)
    return fr.convert('RGB')

# ---------------------------------------------------------------- sonido
def synth_audio():
    N = int(DUR * SR); out = np.zeros(N, np.float32); rng = np.random.default_rng(5)
    tt = lambda d: np.arange(int(d * SR)) / SR
    def add(buf, sig, t, g=1.0):
        i = int(t * SR); j = min(N, i + len(sig)); buf[i:j] += sig[:j - i] * g
    voice = np.zeros(N, np.float32)
    for k, st in LT.items():
        a, sr = sf.read(TTS + k + '.wav', dtype='float32'); add(voice, a, st)
    def pluck(f, d=1.1):
        n = int(SR / f); b = rng.uniform(-1, 1, n).astype(np.float32); L = int(d * SR); y = np.zeros(L, np.float32)
        for i in range(L):
            y[i] = b[i % n]; b[i % n] = 0.995 * 0.5 * (b[i % n] + b[(i + 1) % n])
        return y
    music = np.zeros(N, np.float32); cache = {}
    notes = {'C': [261.6, 329.6, 392.0, 523.3], 'Am': [220.0, 261.6, 329.6, 440.0], 'F': [174.6, 220.0, 261.6, 349.2], 'G': [196.0, 246.9, 293.7, 392.0]}
    beat = 60 / 112; prog = ['C', 'Am', 'F', 'G'] * 8
    quiet = [(LT['Q4'] + 0.2, T_PLAZA - 0.1)]
    for bar, ch in enumerate(prog):
        for i, fi in enumerate([0, 2, 1, 3, 2, 1, 0, 2]):
            t0 = bar * 4 * beat + i * beat / 2
            if t0 > T_Q - 0.2 or any(a <= t0 < b for a, b in quiet): continue
            fr = notes[ch][fi]
            if fr not in cache: cache[fr] = pluck(fr)
            add(music, cache[fr], t0, 0.14)
    env = np.convolve(np.abs(voice), np.ones(4800) / 4800, 'same'); duck = np.convolve(np.where(env > 0.01, 0.45, 1.0), np.ones(9600) / 9600, 'same')
    out += voice + music * 0.6 * duck
    pop = (np.sin(2 * np.pi * 900 * tt(0.08) * (1 + 3 * tt(0.08))) * np.exp(-tt(0.08) * 60) * 0.2).astype(np.float32)
    for _, st, _, _ in HOOK: add(out, pop, st)
    # campanita del contador (más aguda cada vez)
    for i, q in enumerate(QS):
        x = tt(0.5); add(out, (np.sin(2 * np.pi * (880 * 1.19 ** i) * x) * np.exp(-x * 9) * 0.12).astype(np.float32), LT[q])
    # tensión en el silencio
    x = tt(T_EARS - LT['Q4'] - LDUR['Q4']); add(out, (np.sin(2 * np.pi * 98 * x + 0.8 * np.sin(2 * np.pi * 5 * x)) * np.minimum(x * 2, 1) * 0.07).astype(np.float32), LT['Q4'] + LDUR['Q4'])
    x = tt(0.12)
    for st in np.arange(LT['Q4'] + LDUR['Q4'] + 0.2, T_EARS - 0.1, 0.5):   # tic de reloj
        add(out, (rng.normal(0, 1, len(x)) * np.exp(-x * 80) * 0.12).astype(np.float32), st)
    # ¡fuuum!: globo que se infla + resorte
    x = tt(0.55); f = 180 + 900 * (x / 0.55) ** 1.4
    add(out, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / 0.55) * 0.12 + np.convolve(rng.normal(0, 1, len(x)), np.ones(25) / 25, 'same') * 0.2 * np.sin(np.pi * x / 0.55)).astype(np.float32), T_EARS)
    def boing(t0, f0=220, g=0.13):
        x = tt(0.7); add(out, (np.sin(2 * np.pi * (f0 + 60 * np.sin(2 * np.pi * 9 * x)) * x) * np.exp(-x * 4) * g).astype(np.float32), t0)
    boing(T_EARS + 0.45)
    # sombrero que cae: golpe
    x = tt(0.3); add(out, (np.sin(2 * np.pi * 75 * x) * np.exp(-x * 14) * 0.55 + rng.normal(0, 1, len(x)) * np.exp(-x * 50) * 0.12).astype(np.float32), T_HAT + 0.14)
    # viento y sombreros
    x = tt(T_END - T_PLAZA); n = np.convolve(rng.normal(0, 1, len(x)), np.ones(150) / 150, 'same').astype(np.float32)
    add(out, n * (0.6 + 0.4 * np.sin(x * 3)) * 0.9, T_PLAZA)
    for i, tf in enumerate(HAT_FLY):
        x = tt(0.35); add(out, (np.convolve(rng.normal(0, 1, len(x)), np.ones(12) / 12, 'same') * np.sin(np.pi * x / 0.35) * 0.25).astype(np.float32), tf - 0.05)
        boing(tf + 0.3, 200 + 40 * i, 0.12)
    x = tt(2.0); add(out, sum(np.sin(2 * np.pi * f * x) * np.exp(-x * dc) * g for f, dc, g in [(1046, 2.2, 0.14), (1568, 3, 0.07), (2093, 4, 0.04)]).astype(np.float32), T_Q)
    sf.write(A + 'mix3_raw.wav', np.stack([out, out], 1), SR)

def render_range(args):
    i0, i1, path = args
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(render(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return path

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        for t in [float(x) for x in sys.argv[2].split(',')]: render(t).save(OUT + f'still_{t:05.2f}.jpg', quality=85)
    elif mode == 'audio':
        synth_audio()
    elif mode == 'video':
        from multiprocessing import Pool
        nproc = 4; step = math.ceil(NF / nproc)
        jobs = [(i, min(NF, i + step), OUT + f'part{i // step}.mp4') for i in range(0, NF, step)]
        with Pool(nproc) as pool: parts = pool.map(render_range, jobs)
        open(OUT + 'parts.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', OUT + 'parts.txt', '-c', 'copy', OUT + 'video_only.mp4'], check=True)
