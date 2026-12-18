# Xylona · piloto «El estornudo» · vertical 1080x1920, 30 fps, 20 s
import json, math, os, sys, subprocess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance

S = '/tmp/claude-0/s/368799766077/scratchpad/'
A = S + 'anim/'; P = A + 'parts/'; TTS = S + 'tts2/lines/'; REPO = '/home/user/xylona/assets/'
OUT = A + 'out2/'; os.makedirs(OUT, exist_ok=True)
W, H, FPS, DUR = 1080, 1920, 30, 26.0
NF = int(DUR * FPS)
SR = 48000

# ---------------------------------------------------------------- línea de tiempo
FIN = json.load(open(TTS + 'final.json'))
LINES = {k: (who, txt) for k, who, txt in FIN['lines']}
LDUR = FIN['dur']
LT = dict(L1=0.15, B1=3.80, L2=4.90, L2b=7.50, L3=11.40, B2=13.25, L4=14.85, L5=16.35, L6=21.55)
SHOWN = {
    'L1': 'En mi pueblo, tu carrera la decide tu primer estornudo.',
    'L2': 'Teco estornudó hacia una almohada.',
    'L2b': 'Le pagan por dormir.',
    'L3': 'Mi primo, hacia un acantilado.',
    'L4': 'Carrera cortísima.',
    'L5': 'A mí me tocó la escoba. Pregunté si podía cambiar.',
    'L6': '…Yo solo pregunto.'}
SNEEZE1, SNEEZE2 = LT['B1'] + 0.50, LT['B2'] + 0.50     # instante del «¡chú!»
STAMP1, STAMP2 = SNEEZE1 + 0.30, 17.70
T_BLACK = SNEEZE2 + 0.45
C_B, C_C, C_D, C_E, C_F = 3.60, 7.20, 11.20, 16.20, 20.50
T_SWEEP = 19.65
SHOTS = [(0.00, C_B, 'hook'), (C_B, C_C, 'bebe_teco'), (C_C, C_D, 'teco'),
         (C_D, T_BLACK, 'acantilado'), (T_BLACK, C_E, 'negro'), (C_E, C_F, 'escoba'),
         (C_F, DUR, 'alfombra')]
T_Q, T_LOGO = 23.20, 23.70
T_ZOOM = 8.95

def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def back(x):            # rebote al aparecer
    x = min(max(x, 0.0), 1.0); c = 1.9; return max(0.05, 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2)

# ---------------------------------------------------------------- sincronía de labios
ENV = {}
for k in LT:
    a, sr = sf.read(TTS + k + '.wav', dtype='float32')
    hop = sr // FPS; n = len(a) // hop + 1
    r = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    ENV[k] = r / (np.percentile(r, 95) + 1e-9)

def mouth_open(keys, t):
    for k in keys:
        f = int((t - LT[k]) * FPS)
        if 0 <= f < len(ENV[k]):
            v = ENV[k][f - (f % 2)]
            return 0.0 if v < 0.18 else (0.5 if v < 0.55 else 1.0)
    return 0.0

def speaking(keys, t):
    return any(LT[k] <= t <= LT[k] + LDUR[k] for k in keys)

# ---------------------------------------------------------------- recursos
FONT_HOOK = A + 'fonts/LuckiestGuy.ttf'
def hookf(size): return ImageFont.truetype(FONT_HOOK, size)
def nunito(size, w='Black'):
    f = ImageFont.truetype(A + 'fonts/Nunito.ttf', size); f.set_variation_by_name(w); return f

def crop_v(img, cx, cy, zoom=1.0, blur=0, dark=0.0):
    """Recorte vertical 9:16 de un fondo horizontal."""
    bh = img.height / zoom; bw = bh * W / H
    x0 = min(max(cx * img.width - bw / 2, 0), img.width - bw)
    y0 = min(max(cy * img.height - bh / 2, 0), img.height - bh)
    im = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if dark: im = ImageEnhance.Brightness(im).enhance(1 - dark)
    return im.convert('RGBA')

BGI = {n: Image.open(REPO + f'bg/{n}.jpg').convert('RGB') for n in ['adentro', 'cuarto', 'pueblo']}
BG_CLOSE = crop_v(BGI['adentro'], 0.66, 0.5, 1.25, blur=9)
BG_BEBE = crop_v(BGI['cuarto'], 0.45, 0.55, 1.0, blur=10)
BG_TECO = crop_v(BGI['cuarto'], 0.25, 0.6, 1.0, blur=7, dark=0.05)
BG_RUG = crop_v(BGI['adentro'], 0.36, 0.62, 1.15, blur=4, dark=0.25)

yy, xx = np.mgrid[0:H, 0:W]
d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)
VIG = Image.fromarray((np.clip((d - 0.55) * 1.6, 0, 1) * 150).astype(np.uint8), 'L')
VIG_RGBA = Image.new('RGBA', (W, H), (20, 10, 5, 255)); VIG_RGBA.putalpha(VIG)

CEL = Image.open(P + 'hi_ocelote.png').convert('RGBA'); CEL_M = (845, 837, 175); CEL_NECK = (850, 960)
LOGO = Image.open(REPO + 'logo.png').convert('RGBA')
_cache = {}

def draw_mouth(img, m, o, s):
    if o <= 0: return img
    x, y, w = m; x *= s; y *= s; w *= s
    h = w * (0.28 + 0.34 * o); k = 3; pad = int(w * 0.2)
    L = Image.new('RGBA', (int((w + 2 * pad) * k), int((h + 2 * pad) * k)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(L); ox, oy = pad * k, pad * k
    box = [ox, oy - h * k * 0.35, ox + w * k, oy + h * k]; lw = max(2, int(w * 0.06 * k))
    dd.chord(box, 0, 180, fill=(20, 10, 10, 255))
    inner = [box[0] + lw, box[1] + lw, box[2] - lw, box[3] - lw]
    dd.chord(inner, 0, 180, fill=(92, 28, 34, 255))
    tw = w * k * 0.5; th = h * k * 0.45
    tongue = Image.new('L', L.size, 0); ImageDraw.Draw(tongue).ellipse([ox + w * k / 2 - tw / 2, oy + h * k - th - lw * 0.3, ox + w * k / 2 + tw / 2, oy + h * k + th * 0.6], fill=255)
    mask_in = Image.new('L', L.size, 0); ImageDraw.Draw(mask_in).chord(inner, 0, 180, fill=255)
    tongue = Image.fromarray(np.minimum(np.array(tongue), np.array(mask_in)))
    L.paste((235, 120, 135, 255), (0, 0), tongue)
    dd.line([(box[0] + lw, oy + lw * 0.2), (box[2] - lw, oy + lw * 0.2)], fill=(20, 10, 10, 255), width=lw)
    L = L.resize((L.width // k, L.height // k), Image.LANCZOS)
    img.alpha_composite(L, (int(x - w / 2 - pad), int(y - pad)))
    return img

def place_figure(frame, im, s, anchor_xy, screen_xy, mouth=None, o=0.0, rot=0.0, neck=None, breathe=0.0):
    key = (id(im), s)
    if key not in _cache: _cache[key] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    f = _cache[key].copy()
    if mouth: draw_mouth(f, mouth, o, s)
    if breathe: f = f.resize((f.width, int(f.height * (1 + breathe))), Image.BICUBIC)
    if rot:
        cx, cy = (neck[0] * s, neck[1] * s) if neck else (f.width / 2, f.height)
        f = f.rotate(rot, resample=Image.BICUBIC, center=(cx, cy))
    frame.alpha_composite(f, (int(screen_xy[0] - anchor_xy[0] * s), int(screen_xy[1] - anchor_xy[1] * s)))

INK = (25, 20, 20, 255)

def broom(h):
    k = 2; w = int(h * 0.32)
    im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); lw = int(h * 0.02 * k)
    cx = w * k / 2
    dd.rectangle([cx - lw * 1.4, 0, cx + lw * 1.4, h * k * 0.62], fill=(150, 95, 50, 255), outline=INK, width=lw)
    dd.polygon([(cx - w * k * 0.16, h * k * 0.6), (cx + w * k * 0.16, h * k * 0.6), (w * k * 0.97, h * k), (w * k * 0.03, h * k)], fill=(222, 180, 90, 255), outline=INK)
    for i in range(7):
        x = w * k * (0.12 + i * 0.12); dd.line([(cx + (x - cx) * 0.35, h * k * 0.64), (x, h * k * 0.98)], fill=(170, 125, 55, 255), width=max(1, lw // 2))
    dd.rectangle([cx - w * k * 0.18, h * k * 0.58, cx + w * k * 0.18, h * k * 0.66], fill=(170, 40, 40, 255), outline=INK, width=lw // 2)
    return im.resize((w, h), Image.LANCZOS)

BROOM_BIG = broom(1250).rotate(-9, resample=Image.BICUBIC, expand=True)
BROOM_RUG = broom(820).rotate(7, resample=Image.BICUBIC, expand=True)

def pillow(w, h):
    k = 2; im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); lw = 6 * k
    dd.rounded_rectangle([lw, lw, w * k - lw, h * k - lw], radius=int(h * k * 0.42), fill=(246, 243, 236, 255), outline=INK, width=lw)
    dd.arc([w * k * 0.18, h * k * 0.18, w * k * 0.82, h * k * 0.8], 200, 340, fill=(205, 200, 190, 255), width=lw)
    return im.resize((w, h), Image.LANCZOS)

PILLOW_S = pillow(420, 260)
PILLOW_BIG = pillow(1060, 360)

def hourglass_icon(h):
    k = 2; w = int(h * 0.62); im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); lw = max(2, int(h * 0.05 * k))
    cap = h * k * 0.11
    dd.polygon([(w * k * 0.18, cap), (w * k * 0.82, cap), (w * k * 0.53, h * k / 2), (w * k * 0.82, h * k - cap), (w * k * 0.18, h * k - cap), (w * k * 0.47, h * k / 2)], fill=(215, 238, 250, 255), outline=INK)
    dd.polygon([(w * k * 0.26, h * k - cap - 2), (w * k * 0.74, h * k - cap - 2), (w * k * 0.5, h * k * 0.66)], fill=(232, 190, 90, 255))
    for y0 in (0, h * k - cap):
        dd.rounded_rectangle([0, y0, w * k - 1, y0 + cap], radius=int(cap / 3), fill=(150, 95, 50, 255), outline=INK, width=lw // 2)
    return im.resize((w, h), Image.LANCZOS)

HG = hourglass_icon(170)

# ---------------------------------------------------------------- bebés
def baby(kind, t, t_sneeze, face_dir=1):
    """Bebé en su canasta. face_dir: 1 estornuda a la derecha, -1 a la izquierda."""
    k = 2; Wd, Hd = 560, 560
    im = Image.new('RGBA', (Wd * k, Hd * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); lw = 6 * k
    cx = Wd * k / 2
    # canasta
    dd.ellipse([cx - 230 * k, 300 * k, cx + 230 * k, 540 * k], fill=(165, 105, 55, 255), outline=INK, width=lw)
    for i in range(1, 6):
        y = 300 * k + i * 40 * k
        dd.arc([cx - 230 * k, 300 * k - 20 * k + i * 6 * k, cx + 230 * k, y + 60 * k], 15, 165, fill=(120, 75, 40, 255), width=lw // 2)
    # cobija
    dd.ellipse([cx - 205 * k, 255 * k, cx + 205 * k, 395 * k], fill=(240, 228, 200, 255), outline=INK, width=lw)
    dd.ellipse([cx - 150 * k, 270 * k, cx + 120 * k, 360 * k], fill=(225, 150, 160, 255), outline=INK, width=lw // 2)
    # cabeza en capa aparte (gira desde el cuello)
    hd = Image.new('RGBA', im.size, (0, 0, 0, 0)); hdd = ImageDraw.Draw(hd)
    hx, hy, r = cx, 200 * k, 108 * k
    col = {'teco': (110, 190, 80, 255), 'primo': (238, 172, 72, 255)}[kind]
    if kind == 'primo':
        for sx in (-1, 1):
            ex = hx + sx * r * 0.62
            hdd.polygon([(ex - 42 * k, hy - r * 0.55), (ex + sx * 30 * k, hy - r * 1.28), (ex + 46 * k * sx * -0 + 40 * k, hy - r * 0.6)] if sx > 0 else
                        [(ex + 42 * k, hy - r * 0.55), (ex - 30 * k, hy - r * 1.28), (ex - 40 * k, hy - r * 0.6)], fill=col, outline=INK)
    hdd.ellipse([hx - r, hy - r, hx + r, hy + r * 0.92], fill=col, outline=INK, width=lw)
    if kind == 'primo':
        for (sx, sy, sr) in [(-0.55, -0.55, 13), (0.5, -0.62, 11), (-0.15, -0.8, 10), (0.7, -0.2, 9), (-0.75, -0.1, 9)]:
            hdd.ellipse([hx + sx * r - sr * k, hy + sy * r - sr * k, hx + sx * r + sr * k, hy + sy * r + sr * k], fill=(120, 70, 30, 255))
    # fases del estornudo
    pre = t_sneeze - 0.55
    if t < pre: ph = 'idle'
    elif t < t_sneeze: ph = 'in'
    elif t < t_sneeze + 0.6: ph = 'out'
    else: ph = 'after'
    ey = hy - r * 0.05; ew = 22 * k
    for sx in (-1, 1):
        ex = hx + sx * r * 0.42 + face_dir * r * 0.08
        if ph in ('in', 'out'):
            hdd.line([(ex - ew, ey - 6 * k), (ex + ew * 0.2 * sx, ey + 4 * k), (ex + ew, ey - 6 * k)] if True else [], fill=INK, width=lw)
        elif ph == 'after':
            hdd.arc([ex - ew, ey - ew, ex + ew, ey + ew], 200, 340, fill=INK, width=lw)
        else:
            hdd.ellipse([ex - 15 * k, ey - 18 * k, ex + 15 * k, ey + 18 * k], fill=INK)
            hdd.ellipse([ex - 6 * k, ey - 13 * k, ex + 3 * k, ey - 4 * k], fill=(255, 255, 255, 255))
    for sx in (-1, 1):
        ex = hx + sx * r * 0.62 + face_dir * r * 0.08
        hdd.ellipse([ex - 20 * k, hy + r * 0.25 - 12 * k, ex + 20 * k, hy + r * 0.25 + 12 * k], fill=(240, 120, 130, 140))
    nx, ny = hx + face_dir * r * 0.12, hy + r * 0.28
    nose_s = 1.35 if ph == 'in' else 1.0
    hdd.ellipse([nx - 14 * k * nose_s, ny - 9 * k * nose_s, nx + 14 * k * nose_s, ny + 9 * k * nose_s], fill=(90, 40, 40, 255))
    my = hy + r * 0.52
    if ph == 'out':
        hdd.ellipse([nx - 30 * k, my - 18 * k, nx + 30 * k, my + 26 * k], fill=(92, 28, 34, 255), outline=INK, width=lw // 2)
    elif ph == 'in':
        hdd.ellipse([nx - 10 * k, my - 6 * k, nx + 10 * k, my + 12 * k], fill=(92, 28, 34, 255), outline=INK, width=lw // 2)
    else:
        hdd.arc([nx - 22 * k, my - 18 * k, nx + 22 * k, my + 8 * k], 20, 160, fill=INK, width=lw // 2)
    if ph == 'idle': rot = 3 * math.sin(t * 3)
    elif ph == 'in': rot = -face_dir * -1 * 16 * ease((t - pre) / 0.55) * 1  # se echa hacia atrás
    elif ph == 'out': rot = -face_dir * 14 * (1 - ease((t - t_sneeze) / 0.6)) - 0
    else: rot = 2 * math.sin(t * 3)
    if ph == 'in': rot = face_dir * 16 * ease((t - pre) / 0.55)
    hd = hd.rotate(rot, resample=Image.BICUBIC, center=(hx, hy + r * 0.9))
    im.alpha_composite(hd)
    BS = 1.4
    im = im.resize((int(Wd * BS), int(Hd * BS)), Image.LANCZOS)
    # boca en coordenadas finales (para las gotitas)
    a = math.radians(rot)
    mx0, my0 = (nx - hx) / k, (my - (hy + r * 0.9)) / k
    mx = hx / k + mx0 * math.cos(a) + my0 * math.sin(a); my2 = (hy + r * 0.9) / k - mx0 * math.sin(a) + my0 * math.cos(a)
    mx *= BS; my2 *= BS
    return im, (mx, my2), ph

def feather(t):
    k = 2; im = Image.new('RGBA', (90 * k, 300 * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.ellipse([8 * k, 10 * k, 82 * k, 230 * k], fill=(250, 250, 255, 255), outline=INK, width=4 * k)
    for i in range(9):
        y = 40 * k + i * 20 * k; dd.line([(45 * k, y + 14 * k), (18 * k + (i % 2) * 50 * k, y)], fill=(200, 200, 215, 255), width=2 * k)
    dd.line([(45 * k, 20 * k), (45 * k, 295 * k)], fill=INK, width=4 * k)
    return im.resize((90, 300), Image.LANCZOS)
FEATHER = feather(0)

def spray(frame, origin, direction, t_rel, n=28, seed=1):
    if not (0 <= t_rel < 0.7): return
    rng = np.random.default_rng(seed); dd = ImageDraw.Draw(frame)
    for i in range(n):
        ang = rng.normal(0, 0.35); sp = rng.uniform(500, 1300)
        dist = sp * t_rel * (1 - 0.35 * t_rel)
        x = origin[0] + direction * math.cos(ang) * dist; y = origin[1] + math.sin(ang) * dist + 300 * t_rel ** 2
        rr = rng.uniform(5, 13) * (1 - t_rel / 0.9)
        dd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 235, 255, int(230 * (1 - t_rel / 0.7))), outline=(60, 110, 150, int(200 * (1 - t_rel / 0.7))), width=2)

def achu(frame, pos, t_rel, rot=-8):
    if not (0 <= t_rel < 0.75): return
    sc = back(t_rel / 0.15) if t_rel < 0.15 else 1.0
    f = hookf(int(150 * sc))
    L = Image.new('RGBA', (900, 320), (0, 0, 0, 0)); dd = ImageDraw.Draw(L)
    bb = dd.textbbox((0, 0), '¡ACHÚ!', font=f, stroke_width=12)
    dd.text(((900 - bb[2]) / 2, (320 - bb[3]) / 2), '¡ACHÚ!', font=f, fill=(255, 214, 0), stroke_width=12, stroke_fill=(0, 0, 0))
    L = L.rotate(rot, resample=Image.BICUBIC)
    if t_rel > 0.55: L.putalpha(L.getchannel('A').point(lambda v: int(v * (1 - (t_rel - 0.55) / 0.2))))
    frame.alpha_composite(L, (int(pos[0] - 450), int(pos[1] - 160)))

def stamp(frame, text, t_rel, center, rot=-12, size=120):
    if t_rel < 0: return 0.0
    sc = 2.3 - 1.3 * ease(t_rel / 0.13) if t_rel < 0.13 else 1.0
    f = hookf(int(size * sc))
    tmp = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
    bb = tmp.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]; pad = int(36 * sc)
    L = Image.new('RGBA', (tw + 2 * pad + 20, th + 2 * pad + 20), (0, 0, 0, 0)); dd = ImageDraw.Draw(L)
    red = (205, 35, 45, 235)
    dd.rounded_rectangle([10, 10, L.width - 10, L.height - 10], radius=int(20 * sc), outline=red, width=int(14 * sc))
    dd.text((10 + pad - bb[0], 10 + pad - bb[1]), text, font=f, fill=red)
    # textura de sello gastado
    rng = np.random.default_rng(len(text)); a = np.array(L.getchannel('A')).astype(np.float32)
    a *= (rng.uniform(0.75, 1.0, a.shape) > 0.08)
    L.putalpha(Image.fromarray(a.astype(np.uint8)))
    halo = L.getchannel('A').point(lambda v: 255 if v > 20 else 0).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1))
    Wt = Image.new('RGBA', L.size, (255, 255, 255, 255)); Wt.putalpha(halo); Wt.alpha_composite(L); L = Wt
    L = L.rotate(rot, resample=Image.BICUBIC, expand=True)
    frame.alpha_composite(L, (int(center[0] - L.width / 2), int(center[1] - L.height / 2)))
    return max(0.0, 1 - t_rel / 0.25) if t_rel < 0.25 else 0.0

# ---------------------------------------------------------------- Teco dormido
def teco_sleep():
    t = Image.open(REPO + 'char/lagarto.png').convert('RGBA'); dd = ImageDraw.Draw(t)
    green = (91, 170, 72, 255)
    for box in ([114, 22, 194, 80], [236, 20, 316, 80]):
        dd.ellipse(box, fill=green)
        dd.arc([box[0] + 8, box[1] - 4, box[2] - 8, box[3] - 8], 20, 160, fill=INK, width=6)
    return t.rotate(90, resample=Image.BICUBIC, expand=True)
TECO = teco_sleep()

def medal(sz):
    k = 2; im = Image.new('RGBA', (sz * k, int(sz * 1.6) * k), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.polygon([(sz * k * 0.25, 0), (sz * k * 0.5, sz * k * 0.7), (sz * k * 0.75, 0)], fill=(200, 40, 50, 255), outline=INK)
    dd.ellipse([0, sz * k * 0.55, sz * k, sz * k * 1.55], fill=(240, 195, 60, 255), outline=INK, width=4 * k)
    dd.ellipse([sz * k * 0.2, sz * k * 0.75, sz * k * 0.8, sz * k * 1.35], outline=(190, 140, 30, 255), width=4 * k)
    return im.resize((sz, int(sz * 1.6)), Image.LANCZOS)
MEDAL = medal(120)

# ---------------------------------------------------------------- acantilado
def cliff_bg():
    g = np.linspace(0, 1, H)[:, None]
    top = np.array([95, 160, 225]); bot = np.array([215, 232, 245])
    arr = (top * (1 - g) + bot * g)[:, None, :].repeat(W, 1)[:, :, 0, :] if False else np.repeat((top * (1 - g) + bot * g)[:, None, :], W, 1)
    sky = Image.fromarray(arr.astype(np.uint8), 'RGB').convert('RGBA'); dd = ImageDraw.Draw(sky)
    for cx, cy, sc in ((260, 300, 1.0), (820, 520, 0.8), (640, 180, 0.6)):
        for ox, oy, r in ((-90, 10, 70), (0, -20, 95), (95, 10, 70), (40, 30, 70)):
            dd.ellipse([cx + ox * sc - r * sc, cy + oy * sc - r * sc, cx + ox * sc + r * sc, cy + oy * sc + r * sc], fill=(255, 255, 255, 235))
    # montañas lejanas y valle muy abajo
    dd.polygon([(0, 1700), (160, 1560), (330, 1660), (520, 1500), (720, 1640), (900, 1530), (1080, 1620), (1080, 1920), (0, 1920)], fill=(150, 175, 205, 255))
    dd.polygon([(0, 1820), (250, 1740), (520, 1800), (800, 1730), (1080, 1790), (1080, 1920), (0, 1920)], fill=(120, 160, 120, 255))
    for x in range(560, 1080, 36):
        y = 1790 + (x * 7) % 30; dd.polygon([(x, y - 34), (x - 12, y), (x + 12, y)], fill=(70, 120, 80, 255))
    # roca
    rock = [(0, 1230), (130, 1215), (300, 1232), (470, 1222), (640, 1240), (655, 1300), (620, 1400), (670, 1520), (610, 1650), (650, 1780), (600, 1920), (0, 1920)]
    dd.polygon(rock, fill=(125, 98, 76, 255)); dd.line(rock, fill=INK, width=8)
    for pts in ([(120, 1380), (200, 1470), (170, 1600)], [(380, 1310), (450, 1420)], [(520, 1500), (470, 1640), (520, 1760)], [(250, 1700), (330, 1820)]):
        dd.line(pts, fill=(85, 62, 48, 255), width=7)
    dd.polygon([(0, 1210), (130, 1198), (300, 1212), (470, 1202), (650, 1222), (645, 1250), (0, 1262)], fill=(96, 170, 70, 255), outline=INK)
    return sky
BG_CLIFF = cliff_bg()

# ---------------------------------------------------------------- alfombra
def rug_frame(t):
    fr = BG_RUG.copy(); dd = ImageDraw.Draw(fr)
    # alfombra en el piso (vista algo cenital)
    x0, x1, yb, yt = 90, 990, 1560, 1340
    dd.polygon([(x0 + 60, yt), (x1 - 60, yt), (x1, yb), (x0, yb)], fill=(150, 40, 40, 255), outline=INK)
    dd.line([(x0 + 60, yt), (x1 - 60, yt), (x1, yb), (x0, yb), (x0 + 60, yt)], fill=INK, width=7)
    # bulto del tamaño de Celóh: perfil que respira y se agita
    wig = 0.0
    if C_F + 0.6 <= t < C_F + 1.0: wig = math.sin((t - C_F - 0.6) * 40) * 10
    if speaking(['L6'], t): wig = 12 * mouth_open(['L6'], t) + 3 * math.sin(t * 30)
    br = 6 * math.sin(t * 2.4)
    xs = np.linspace(170, 900, 90)
    prof = []
    for x in xs:
        u = (x - 170) / 730
        h = (230 * math.sin(math.pi * u) ** 0.7 + 110 * math.exp(-((u - 0.16) / 0.08) ** 2)) * (back((t - C_F) / 0.3) if t - C_F < 0.3 else 1.0)   # cuerpo + cabeza
        h += br * math.sin(math.pi * u) + wig * math.sin(math.pi * u * 2.0 + t * 8) * math.sin(math.pi * u)
        prof.append((x, 1450 - h))
    poly = [(170, 1452)] + prof + [(900, 1452)]
    dd.polygon(poly, fill=(170, 52, 50, 255))
    dd.line(prof, fill=INK, width=7)
    # franjas doradas siguiendo la forma
    for off in (0.25, 0.55):
        pts = [(x, 1450 - (1450 - y) * off) for x, y in prof]
        dd.line(pts, fill=(225, 175, 70, 255), width=12)
    # sombra suave a lo largo
    dd.line([(x, y + 22) for x, y in prof[8:-8]], fill=(120, 30, 30, 255), width=10)
    # flecos
    for i in range(16):
        x = x0 + 20 + i * (x1 - x0 - 40) / 15
        dd.line([(x, yb), (x + 3, yb + 28)], fill=(235, 205, 140, 255), width=6)
    # cola de Celóh asomando (se mueve)
    tw = 0.0
    if speaking(['L6'], t): tw = 0.5
    ang = 0.35 * math.sin(t * 3.2) + tw * math.sin(t * 14)
    base = (905, 1425); pts = []
    for i in range(16):
        u = i / 15
        pts.append((base[0] + 150 * u, base[1] + 40 * u - 190 * u * u * (1 + 0.6 * ang) - 40 * math.sin(u * 3) * ang))
    for i in range(len(pts) - 1):
        col = (238, 172, 72, 255) if i % 3 != 2 else (70, 40, 20, 255)
        dd.line([pts[i], pts[i + 1]], fill=INK, width=56)
    for i in range(len(pts) - 1):
        col = (238, 172, 72, 255) if (i // 2) % 2 == 0 else (70, 40, 20, 255)
        dd.line([pts[i], pts[i + 1]], fill=col, width=42)
    ex, ey = pts[-1]; dd.ellipse([ex - 26, ey - 26, ex + 26, ey + 26], fill=(40, 25, 15, 255), outline=INK, width=5)
    # escoba recargada junto al bulto
    fr.alpha_composite(BROOM_RUG, (40, 1560 - BROOM_RUG.height + 40))
    if t - C_F < 0.6:            # polvo del golpe
        q = (t - C_F) / 0.6; rng = np.random.default_rng(3)
        for i in range(26):
            a = rng.uniform(math.pi, 2 * math.pi); r0 = rng.uniform(60, 420) * (0.4 + q)
            x = 540 + math.cos(a) * r0 * 1.3; y = 1460 + math.sin(a) * r0 * 0.5; rr = rng.uniform(20, 50)
            dd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(205, 185, 155, int(190 * (1 - q))))
    return fr

# ---------------------------------------------------------------- textos
def text_center(frame, txt, font, y, fill, stroke=10):
    dd = ImageDraw.Draw(frame)
    bb = dd.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    dd.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return bb[3] - bb[1]

def syll(w):
    return max(1, sum(ch in 'aeiouáéíóúü' for ch in w.lower()))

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

CAP = {k: chunks(word_times(k)) for k in SHOWN if k != 'L1'}
CAP_Y = {'L2': 1560, 'L2b': 1560, 'L3': 1560, 'L4': 900, 'L5': 1270, 'L6': 1000}
def captions(frame, t):
    for k, ch in CAP.items():
        for i, c in enumerate(ch):
            st = c[0][1]; en = ch[i + 1][0][1] if i + 1 < len(ch) else c[-1][2] + 0.35
            if k == 'L4': en = min(en, C_E)
            if k == 'L2b': en = min(en, T_ZOOM)
            if st <= t < en:
                pop = 1.0 + 0.14 * (1 - ease((t - st) / 0.12))
                f = nunito(int(80 * pop)); dd = ImageDraw.Draw(frame)
                txt = ' '.join(w for w, _, _ in c)
                bb = dd.textbbox((0, 0), txt, font=f, stroke_width=9)
                x = (W - (bb[2] - bb[0])) / 2 - bb[0]; y = CAP_Y[k]
                for w, ws, we in c:
                    col = (255, 214, 0) if ws <= t < we + 0.05 else (255, 255, 255)
                    dd.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
                    x += dd.textlength(w + ' ', font=f)
                return

HOOK = [('EN MI PUEBLO,', 0.15, (255, 255, 255), 90), ('TU CARRERA', 0.95, (255, 255, 255), 125), ('LA DECIDE', 1.65, (255, 255, 255), 125), ('UN ESTORNUDO', 2.25, (255, 214, 0), 125)]
def hook_text(frame, t):
    y = 150
    for txt, st, col, sz in HOOK:
        if t < st: break
        sc = back((t - st) / 0.18) if t - st < 0.18 else 1.0
        y += text_center(frame, txt, hookf(int(sz * sc)), y, col, stroke=12) * 1.12 + 6

# ---------------------------------------------------------------- planos
def closeup(t, keys, top=330, s=0.92, extra=None, dx=0.0, spin=0.0):
    fr = BG_CLOSE.copy()
    o = mouth_open(keys, t)
    rot = (1.6 * math.sin(t * 7.0) if speaking(keys, t) else 0) + 0.8 * math.sin(t * 1.3)
    place_figure(fr, CEL, s, (CEL_M[0], 0), (W / 2 + dx, top + 8 * math.sin(t * 1.1)), mouth=CEL_M, o=o, rot=rot + spin, neck=CEL_NECK, breathe=0.004 * math.sin(t * 2.2))
    if extra: extra(fr)
    return fr

def baby_scene(t, kind, t_sneeze, bg, target):
    fr = bg.copy()
    if kind == 'teco':
        fr.alpha_composite(PILLOW_S, (640, 1110))
        if t >= t_sneeze + 0.05:   # la almohada «brilla»: destino elegido
            gl = 0.5 + 0.5 * math.sin((t - t_sneeze) * 10)
            dd = ImageDraw.Draw(fr)
            for i in range(6):
                a = i * math.pi / 3 + t * 2; cx, cy = 850 + math.cos(a) * 240, 1240 + math.sin(a) * 170
                rr = 10 + 8 * gl; dd.polygon([(cx, cy - rr * 2), (cx + rr * 0.5, cy), (cx, cy + rr * 2), (cx - rr * 0.5, cy)], fill=(255, 225, 90, 255))
        bx, by = -40, 780; fdir = 1
    else:
        bx, by = -10, 610; fdir = 1
    im, mouth, ph = baby(kind, t, t_sneeze, fdir)
    # tambaleo al borde del acantilado
    if kind == 'primo' and t > t_sneeze + 0.05:
        r = ease((t - t_sneeze - 0.05) / 0.4) * -16
        im = im.rotate(r, resample=Image.BICUBIC, center=(700, 750), expand=False)
    fr.alpha_composite(im, (bx, by))
    if t < t_sneeze - 0.1:
        a = 25 * math.sin(t * 18)
        f = FEATHER.rotate(60 + a, resample=Image.BICUBIC, expand=True)
        fr.alpha_composite(f, (int(bx + mouth[0] + 40), int(by + mouth[1] - f.height / 2 - 40)))
    spray(fr, (bx + mouth[0] + 30, by + mouth[1]), fdir, t - t_sneeze)
    achu(fr, (min(bx + mouth[0] + 300, 700), by + mouth[1] - 420), t - t_sneeze)
    return fr

def teco_scene(t):
    fr = BG_TECO.copy()
    fr.alpha_composite(PILLOW_BIG, (10, 1180))
    br = 1 + 0.012 * math.sin(t * 2.6)
    tc = TECO.resize((int(TECO.width * 0.98), int(TECO.height * 0.98 * br)), Image.LANCZOS)
    fr.alpha_composite(tc, (40, 1270 - tc.height + 40))
    fr.alpha_composite(MEDAL, (520, 1000 - 60))
    # letrero
    dd = ImageDraw.Draw(fr)
    dd.rounded_rectangle([250, 330, 830, 560], radius=24, fill=(150, 95, 50, 255), outline=INK, width=8)
    dd.rounded_rectangle([272, 352, 808, 538], radius=16, outline=(240, 195, 60, 255), width=6)
    f1 = hookf(60); f2 = hookf(84)
    for txt, f, y in (('EMPLEADO', f1, 372), ('DEL AÑO', f2, 440)):
        bb = dd.textbbox((0, 0), txt, font=f); dd.text(((W - bb[2]) / 2, y), txt, font=f, fill=(255, 225, 120))
    # Zzz
    for i in range(3):
        ph = ((t * 0.7) + i / 3) % 1
        f = hookf(int(60 + 40 * ph))
        dd.text((120 + 60 * ph + i * 10, 1020 - 330 * ph), 'Z', font=f, fill=(255, 255, 255, int(255 * (1 - ph))), stroke_width=6, stroke_fill=(0, 0, 0))
    # le pagan: relojes de arena que caen y se apilan
    for i in range(7):
        tt0 = C_C + 0.1 + i * 0.25
        if t < tt0: continue
        x = 640 + (i * 97) % 340; yf = 1180 - (i % 3) * 70
        y = min(yf, 600 + 2600 * (t - tt0) ** 2)
        rot = (i * 37) % 30 - 15
        fr.alpha_composite(HG.rotate(rot, expand=True, resample=Image.BICUBIC), (int(x), int(y)))
    if t > T_ZOOM:
        z = 1 + 0.75 * ease((t - T_ZOOM) / 0.6); cx, cy = 540, 445 + (1 - ease((t - T_ZOOM) / 0.6)) * 500
        cw, ch = W / z, H / z; x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        fr = fr.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    return fr

SWEEPER = broom(1500).rotate(-72, resample=Image.BICUBIC, expand=True)
def escoba_scene(t):
    p = ease((t - T_SWEEP) / 0.5) if t > T_SWEEP else 0.0
    dx = 1350 * p ** 1.3
    def extra(fr):
        fr.alpha_composite(BROOM_BIG, (int(650 + dx), 600 + int(6 * math.sin(t * 1.4))))
    fr = closeup(t, ['L5'], top=330, extra=extra, dx=dx, spin=-25 * p)
    sh = stamp(fr, 'BARRENDERO', t - STAMP2, (540 + dx, 1650), rot=-10, size=118)
    if t > T_SWEEP - 0.2:
        # una escoba gigante entra desde la izquierda y lo barre como polvo
        q = ease((t - T_SWEEP + 0.2) / 0.7)
        fr.alpha_composite(SWEEPER, (int(-SWEEPER.width + 380 + 1500 * q), 900))
        rng = np.random.default_rng(7); dd = ImageDraw.Draw(fr)
        for i in range(40):
            x = W / 2 + dx - 300 + rng.uniform(-200, 250); y = rng.uniform(900, 1850)
            rr = rng.uniform(25, 70) * (0.5 + p); al = int(170 * min(1, p * 3) * (1 - max(0, p - 0.7) / 0.3))
            if al > 0: dd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 180, 150, al))
    return fr, sh

def shot_frame(t):
    typ = next(s for s in SHOTS if s[0] <= t < s[1])[2]
    shake = 0.0
    if typ == 'hook':
        fr = closeup(t, ['L1'], top=560, s=0.92); hook_text(fr, t)
    elif typ == 'bebe_teco':
        fr = baby_scene(t, 'teco', SNEEZE1, BG_BEBE, None)
        shake = stamp(fr, 'DORMILÓN', t - STAMP1, (540, 300), rot=-9, size=130)
    elif typ == 'teco':
        fr = teco_scene(t)
        shake = 0
    elif typ == 'acantilado':
        fr = baby_scene(t, 'primo', SNEEZE2, BG_CLIFF, None)
    elif typ == 'negro':
        fr = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    elif typ == 'escoba':
        fr, shake = escoba_scene(t)
    else:
        fr = rug_frame(t)
    if shake:
        dx = int(math.sin(t * 160) * 22 * shake); dy = int(math.cos(t * 140) * 16 * shake)
        o = Image.new('RGBA', fr.size, (0, 0, 0, 255)); o.alpha_composite(fr, (dx, dy)); fr = o
    if typ != 'negro': fr.alpha_composite(VIG_RGBA)
    # sacudida al estornudar
    for ts in (SNEEZE1, SNEEZE2):
        if 0 <= t - ts < 0.25:
            a = 1 - (t - ts) / 0.25; dx = int(math.sin(t * 170) * 20 * a)
            o = Image.new('RGBA', fr.size, (0, 0, 0, 255)); o.alpha_composite(fr, (dx, 0)); fr = o
    return fr

def end_card(fr, t):
    if t >= T_Q:
        a = ease((t - T_Q) / 0.3)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(L)
        dd.rectangle([0, 0, W, 1080], fill=(10, 8, 6, int(150 * a)))
        y = 170
        for i, line in enumerate(['¿Quién eligió', 'lo que vas', 'a estudiar?']):
            sc = back((t - T_Q - i * 0.08) / 0.2) if t - T_Q - i * 0.08 < 0.2 else 1.0
            if t - T_Q - i * 0.08 < 0: break
            y += text_center(L, line, nunito(int(104 * sc)), y, (255, 255, 255), stroke=10) * 1.18
        fr.alpha_composite(L)
    if t >= T_LOGO:
        a = ease((t - T_LOGO) / 0.3)
        sc = back((t - T_LOGO) / 0.3) if t - T_LOGO < 0.3 else 1.0
        lw_ = int(880 * sc); lg = LOGO.resize((lw_, int(lw_ * LOGO.height / LOGO.width)), Image.LANCZOS)
        glow = lg.getchannel('A').filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.85))
        G = Image.new('RGBA', lg.size, (255, 245, 220, 255)); G.putalpha(glow); G.alpha_composite(lg); lg = G
        lg.putalpha(lg.getchannel('A').point(lambda v: int(v * a)))
        fr.alpha_composite(lg, ((W - lg.width) // 2, 860 - lg.height // 2))

def render(t):
    fr = shot_frame(t)
    if t >= C_B: captions(fr, t)
    end_card(fr, t)
    return fr.convert('RGB')

# ---------------------------------------------------------------- sonido
def synth_audio():
    N = int(DUR * SR); out = np.zeros(N, np.float32); rng = np.random.default_rng(3)
    tt = lambda d: np.arange(int(d * SR)) / SR
    def add(buf, sig, t, gain=1.0):
        i = int(t * SR); j = min(N, i + len(sig)); buf[i:j] += sig[:j - i] * gain
    voice = np.zeros(N, np.float32)
    for k, st in LT.items():
        a, sr = sf.read(TTS + k + '.wav', dtype='float32'); add(voice, a, st, 0.8 if k.startswith('B') else 1.0)
    # música: punteo juguetón, se corta en seco en la alfombra
    def pluck(f, d=1.2):
        n = int(SR / f); buf = rng.uniform(-1, 1, n).astype(np.float32); L = int(d * SR); y = np.zeros(L, np.float32)
        for i in range(L):
            y[i] = buf[i % n]; buf[i % n] = 0.995 * 0.5 * (buf[i % n] + buf[(i + 1) % n])
        return y
    music = np.zeros(N, np.float32); cache = {}
    notes = {'C': [261.6, 329.6, 392.0, 523.3], 'Am': [220.0, 261.6, 329.6, 440.0], 'F': [174.6, 220.0, 261.6, 349.2], 'G': [196.0, 246.9, 293.7, 392.0]}
    beat = 60 / 118; prog = ['C', 'Am', 'F', 'G'] * 6; T_MUS_END = C_F
    for bar, ch in enumerate(prog):
        for i, f in enumerate([0, 2, 1, 3, 2, 1, 0, 2]):
            t0 = bar * 4 * beat + i * beat / 2
            if t0 > T_MUS_END: break
            if T_BLACK - 0.05 < t0 < C_E: continue           # silencio en negro
            fr = notes[ch][f]
            if fr not in cache: cache[fr] = pluck(fr)
            add(music, cache[fr], t0, 0.15)
        bt = bar * 4 * beat
        if bt <= T_MUS_END and not (T_BLACK - 0.05 < bt < C_E):
            x = tt(2 * beat); add(music, (np.sin(2 * np.pi * notes[ch][0] / 2 * x) * np.exp(-x * 2) * 0.2).astype(np.float32), bt)
    music[int(T_MUS_END * SR):] = 0
    music[int((T_BLACK - 0.05) * SR):int(C_E * SR)] = 0
    env = np.convolve(np.abs(voice), np.ones(4800) / 4800, 'same'); duck = np.convolve(np.where(env > 0.01, 0.45, 1.0), np.ones(9600) / 9600, 'same')
    out += voice + music * 0.6 * duck
    pop = (np.sin(2 * np.pi * 900 * tt(0.08) * (1 + 3 * tt(0.08))) * np.exp(-tt(0.08) * 60) * 0.2).astype(np.float32)
    for st in (0.15, 1.05, 1.75): add(out, pop, st)
    # «whoosh» en los cortes
    def whoosh(d=0.35, g=0.08):
        x = tt(d); n = rng.normal(0, 1, len(x)).astype(np.float32); n = np.convolve(n, np.ones(30) / 30, 'same')
        return n * np.sin(np.pi * x / d) ** 2 * g * 4
    for c in (C_B, C_C, C_D, C_E): add(out, whoosh(), c - 0.15)
    add(out, whoosh(0.5, 0.06), T_ZOOM - 0.05)
    # sellos: golpe seco
    def thud():
        x = tt(0.35); return (np.sin(2 * np.pi * 70 * x) * np.exp(-x * 14) * 0.6 + rng.normal(0, 1, len(x)) * np.exp(-x * 60) * 0.15).astype(np.float32)
    add(out, thud(), STAMP1); add(out, thud(), STAMP2)
    # destellos de la almohada
    x = tt(0.6); add(out, (sum(np.sin(2 * np.pi * f * x) for f in (1760, 2637)) * np.exp(-x * 5) * 0.05).astype(np.float32), SNEEZE1 + 0.05)
    # ronquidos de Teco
    for st in (C_C + 0.1, C_C + 1.4, C_C + 2.7):
        x = tt(0.7); n = rng.normal(0, 1, len(x)).astype(np.float32)
        sn = np.convolve(n, np.ones(60) / 60, 'same') * (np.sin(2 * np.pi * 38 * x) > 0) * np.sin(np.pi * x / 0.7) * 0.5
        add(out, sn.astype(np.float32), st)
    # monedas de tiempo: clinc de cristal al caer
    for i in range(7):
        x = tt(0.25); c = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 25) for f in (3100 + i * 90, 4700)) * 0.06
        add(out, c.astype(np.float32), C_C + 0.1 + i * 0.25 + 0.25)
    # viento en el acantilado
    x = tt(T_BLACK - C_D); n = np.convolve(rng.normal(0, 1, len(x)), np.ones(200) / 200, 'same').astype(np.float32)
    add(out, n * (0.6 + 0.4 * np.sin(x * 2.3)) * 0.5, C_D)
    # silbido de caída en negro
    x = tt(0.9); f = 1400 - 900 * x / 0.9
    add(out, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / 0.9) * 0.07).astype(np.float32), T_BLACK + 0.05)
    # alfombra: tono grave y crujido
    x = tt(DUR - C_F); add(out, (np.sin(2 * np.pi * 55 * x) * np.minimum(x * 2, 1) * 0.05).astype(np.float32), C_F)
    x = tt(0.4); add(out, (np.convolve(rng.normal(0, 1, len(x)), np.ones(8) / 8, 'same') * np.exp(-x * 8) * 0.15).astype(np.float32), C_F + 0.6)
    x = tt(0.3); add(out, (np.sin(2 * np.pi * 90 * x) * np.exp(-x * 12) * 0.5 + np.convolve(rng.normal(0, 1, len(x)), np.ones(40) / 40, 'same') * np.exp(-x * 15) * 0.6).astype(np.float32), C_F)
    for k_, st in enumerate((T_SWEEP - 0.2, T_SWEEP + 0.15)):
        x = tt(0.35); n = rng.normal(0, 1, len(x)); n = n - np.convolve(n, np.ones(6) / 6, 'same')
        add(out, (n * np.sin(np.pi * x / 0.35) ** 2 * 0.18).astype(np.float32), st)
    x = tt(0.45); f = 500 + 1500 * (x / 0.45) ** 1.5
    add(out, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / 0.45) * 0.09).astype(np.float32), T_SWEEP)
    # campanita final
    x = tt(2.0); bell = sum(np.sin(2 * np.pi * f * x) * np.exp(-x * dc) * g for f, dc, g in [(1046, 2.2, 0.14), (1568, 3, 0.07), (2093, 4, 0.04)])
    add(out, bell.astype(np.float32), T_Q)
    sf.write(A + 'mix2_raw.wav', np.stack([out, out], 1), SR)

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
