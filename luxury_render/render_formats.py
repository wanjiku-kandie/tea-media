"""The Lounge Collective: luxury cut, 'What your lounge collection says about you' (hook option B).
Usage: python3 -I render3.py SRC.mp4 CLIPDIR FONTDIR OUT_VIDEO.mp4 [preview_dir]
Grid: the source track's 124 BPM, 1 beat = 14.5 frames at 30 fps. Transitions are centred on beats.
"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, CLIPS, FONTS, OUT = sys.argv[1:5]
PREVIEW = sys.argv[5] if len(sys.argv) > 5 else None
FMT = os.environ.get("FMT", "reel")   # reel | tiktok | story (9:16) | square (1:1) | feed34 (3:4, Instagram's grid size)
SW, SH = 1080, 1920                    # source footage size
W, H = {"square": (1080, 1080), "feed34": (1080, 1440)}.get(FMT, (1080, 1920))
FPS = 30
# Layout per format. Captions keep clear of each platform's UI:
#  reel: Instagram's caption/username overlay | tiktok: right-hand buttons + bottom caption |
#  story: top ~250 px and bottom ~340 px | square/feed34: no overlay, tighter frame.
LAY = {
 "reel":   dict(name_y=1370, tr=(1452, 1508), tt_y=1330, tl_y=1410, maxw=920, chair_y=860, chair_s=1.0, line_y=1400, dy=0,
                pol_w=290, rows=(650, 1090), curate_y=1450, end_s=1.0),
 "tiktok": dict(name_y=1210, tr=(1292, 1348), tt_y=1170, tl_y=1250, maxw=820, chair_y=820, chair_s=1.0, line_y=1330, dy=-40,
                pol_w=290, rows=(600, 1040), curate_y=1380, end_s=1.0),
 "story":  dict(name_y=1330, tr=(1412, 1468), tt_y=1290, tl_y=1370, maxw=900, chair_y=860, chair_s=1.0, line_y=1380, dy=0,
                pol_w=290, rows=(650, 1090), curate_y=1430, end_s=1.0),
 "square": dict(name_y=842, tr=(922, 976), tt_y=812, tl_y=892, maxw=940, chair_y=430, chair_s=0.74, line_y=930, dy=-420,
                pol_w=240, rows=(250, 600), curate_y=900, end_s=0.74),
 "feed34": dict(name_y=1166, tr=(1248, 1302), tt_y=1136, tl_y=1216, maxw=940, chair_y=600, chair_s=0.9, line_y=1230, dy=-240,
                pol_w=270, rows=(410, 820), curate_y=1180, end_s=1.0),
}[FMT]
# Where each clip is framed when the format is shorter than the 9:16 source (window centre, source pixels)
WIN = {"square": dict(oak_sofa=640, oak_arm=1380, oak_table=1380, gold_sofa=1150, gold_arm=1140, gold_table=1250, hero_tree=1000, hero_gold=1300, _bg=700),
       "feed34": dict(oak_sofa=820, oak_arm=1200, oak_table=1200, gold_sofa=1120, gold_arm=1120, gold_table=1200, hero_tree=980, hero_gold=1200, _bg=800)}.get(FMT, {})
# Shots whose burned-in label sat over furniture: framed only from the picture above the label (source rows < 1392),
# so no painted area is ever on screen. Horizontal framing point per clip (source pixels).
SAFE_Y = 1392
SAFE_CX = dict(gold_sofa=9999, gold_arm=9999, gold_table=9999, hero_tree=9999, hero_gold=9999)   # right-anchored: keeps the corner logo whole
def frame_safe(arr, name):
    s_ = max(1.0, H / SAFE_Y); wh, ww = H / s_, W / s_
    cx = min(max(SAFE_CX[name], ww / 2), SW - ww / 2); y1 = SAFE_Y; y0 = y1 - wh
    return np.asarray(Image.fromarray(arr).resize((W, H), Image.LANCZOS, box=(cx - ww / 2, y0, cx + ww / 2, y1)))
def framed(arr, name): return frame_safe(arr, name) if name in SAFE_CX else frame_win(arr, name)
def frame_win(arr, name):
    """Crop a 9:16 source frame to this format's height around the clip's framing point."""
    if H == SH: return arr
    c = WIN.get(name, SH // 2); y0 = int(min(max(c - H / 2, 0), SH - H))
    return arr[y0:y0 + H]
BPM = float(os.environ.get("BPM", "124.137931"))   # default = the source track (1 beat = 14.5 frames)
BEAT = FPS * 60 / BPM
def F(b): return int(round(b * BEAT))

PAPER = (240, 236, 230); INK = (20, 19, 18); CREAM_TXT = (243, 238, 230); GOLD = (201, 161, 91)
_fc = {}
def font(n, s):
    """n = 'File.ttf' or 'File.ttf:weight' for a variable font."""
    if (n, s) not in _fc:
        fn, _, w = n.partition(":"); f = ImageFont.truetype(os.path.join(FONTS, fn), s)
        if w: f.set_variation_by_axes([int(w)])
        _fc[(n, s)] = f
    return _fc[(n, s)]
# Brand type: Figtree, the closest open-licence match to the Lounge Collective wordmark
# (wide geometric grotesque, slanted-cut t, flat e, tight letter-spacing).
F_XB = "Figtree.ttf:800"; F_B = "Figtree.ttf:700"; F_SB = "Figtree.ttf:600"; F_M = "Figtree.ttf:500"; F_R = "Figtree.ttf:400"
TIGHT = -0.025   # the wordmark's tight tracking
# Metallic golds (vertical gradients with a soft highlight band), used by name in place of a colour.
GOLDS = {
    "gold": [(0.0, (170, 128, 56)), (0.30, (200, 158, 86)), (0.55, (146, 104, 40)), (1.0, (104, 72, 26))],      # antique, on cream
    "gold_lt": [(0.0, (248, 230, 186)), (0.32, (228, 194, 124)), (0.58, (204, 160, 84)), (1.0, (172, 128, 58))],  # champagne, over footage
}
def gold_fill(name, h):
    st = GOLDS[name]; y = np.linspace(0, 1, h); col = np.zeros((h, 3), np.float32)
    for (a, ca), (b, cb) in zip(st, st[1:]):
        m = (y >= a) & (y <= b); t = ((y[m] - a) / (b - a))[:, None]
        col[m] = np.array(ca) * (1 - t) + np.array(cb) * t
    return col

def expo_out(t): t = min(max(t, 0.0), 1.0); return 1 - 2 ** (-10 * t) if t < 1 else 1.0
def sine_io(t): t = min(max(t, 0.0), 1.0); return -(math.cos(math.pi * t) - 1) / 2

# ---------------- IO ----------------
def read_frames(path, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start:.3f}"] if start is not None else []) + ["-i", path]
    cmd += (["-t", f"{dur:.3f}"] if dur is not None else []) + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, SH, SW, 3)
_clips = {}
def clip(name):
    if name not in _clips:
        if len(_clips) >= 3: _clips.pop(next(iter(_clips)))
        _clips[name] = read_frames(os.path.join(CLIPS, name + ".mp4"))
    return _clips[name]
def sample(frames, x):
    """Frame at fractional index x (linear blend)."""
    x = min(max(x, 0), len(frames) - 1); a = int(x); t = x - a; b = min(a + 1, len(frames) - 1)
    if t < 0.04 or a == b: return frames[a]
    return ((1 - t) * frames[a].astype(np.float32) + t * frames[b].astype(np.float32)).astype(np.uint8)

def zoom(arr, z, cx=0.5, cy=0.5):
    z = max(z, 1.0); cx = min(max(cx, 0.0), 1.0); cy = min(max(cy, 0.0), 1.0)
    if abs(z - 1) < 1e-4 and cx == 0.5 and cy == 0.5: return arr
    w2, h2 = W / z, H / z; x0 = (W - w2) * cx; y0 = (H - h2) * cy
    return np.asarray(Image.fromarray(arr).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w2, y0 + h2)))

# ---------------- grade (footage only) ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - 0.11 * np.clip(((xx / W - 0.5) ** 2 / 0.30 + (yy / H - 0.5) ** 2 / 0.42) - 0.35, 0, None) ** 1.2
VIG = np.clip(VIG, 0.8, 1)[..., None].astype(np.float32)
_lut = np.linspace(0, 1, 256)
_c = 0.5 + (_lut - 0.5) * 1.06 - 0.06 * np.sin(2 * np.pi * _lut) / (2 * np.pi)       # soft S
_c = np.where(_c > 0.78, 0.78 + (_c - 0.78) * 0.72, _c)                               # highlight roll-off
_c = 0.035 + _c * (1 - 0.035)                                                         # soft blacks
CURVE = (np.clip(_c, 0, 1) * 255).astype(np.float32)
def grade(arr):
    f = CURVE[arr]                                     # curve via LUT
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    # warmth: cream highlights, warm-brown shadows
    hi = np.clip((lum - 0.45) / 0.55, 0, 1); lo = 1 - np.clip(lum / 0.45, 0, 1)
    r = r * (1 + 0.025 * hi) + 4 * lo; g = g * (1 + 0.008 * hi) + 1.5 * lo; b = b * (1 - 0.04 * hi) - 2 * lo
    # reds -> oxblood: desaturate 12%, darken 6% where strongly red
    mx = np.maximum(g, b); red = np.clip((r - mx) / (r + 1) * 2.2 - 0.6, 0, 1)
    L = 0.299 * r + 0.587 * g + 0.114 * b
    r = r + (L - r) * 0.12 * red; g = g + (L - g) * 0.12 * red; b = b + (L - b) * 0.12 * red
    k = 1 - 0.06 * red; r *= k; g *= k; b *= k
    out = np.stack([r, g, b], -1) * VIG
    # halation: warm glow from highlights, computed at quarter resolution
    small = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    s = np.asarray(small).astype(np.float32); sl = s.mean(-1, keepdims=True)
    glow = np.clip(sl - 200, 0, None) / 55 * np.array([255, 190, 140], np.float32)
    glow = Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
    out = out + np.asarray(glow).astype(np.float32) * 0.16
    return np.clip(out, 0, 255).astype(np.uint8)

def gold_sheen(arr, t):
    """One diagonal light sweep over brushed-gold surfaces (colour-keyed), t in 0..1."""
    if t <= 0 or t >= 1: return arr
    f = arr.astype(np.float32); r, g, b = f[..., 0], f[..., 1], f[..., 2]
    sat = (r - b) / (r + 1); mask = ((r > g) & (g > b) & (sat > 0.18) & (sat < 0.55) & (r > 110)).astype(np.float32)
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    u = (xx / W) * math.cos(math.radians(20)) + (yy / H) * math.sin(math.radians(20)) * 1.4
    c = -0.3 + 1.9 * sine_io(t); band = np.exp(-((u - c) / 0.09) ** 2)
    add = (band * mask * 0.30 * 255)[..., None] * np.array([1.0, 0.94, 0.78], np.float32)
    return np.clip(f + add, 0, 255).astype(np.uint8)

# ---------------- type ----------------
_tc = {}
def text(t, fname, size, fill, tracking=0.0, shadow=False, sh_alpha=0.42):
    """t: a string, or a tuple of runs (string, font, fill) set on one baseline. fill: RGB(A) or a GOLDS name."""
    key = (t, fname, size, fill, tracking, shadow, sh_alpha)
    if key in _tc: return _tc[key]
    runs = t if isinstance(t, tuple) else ((t, fname, fill),)
    fonts = [font(r[1], size) for r in runs]
    asc = max(f.getmetrics()[0] for f in fonts); desc = max(f.getmetrics()[1] for f in fonts); pad = 40 if shadow else 6
    total = sum(f.getlength(c) + tracking * size for (s_, _, _), f in zip(runs, fonts) for c in s_)
    im = Image.new("RGBA", (int(total) + 2 * pad + 10, asc + desc + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    masks = {}
    x = pad
    for (s_, _, fl), f in zip(runs, fonts):
        if isinstance(fl, str):
            if fl not in masks: masks[fl] = Image.new("L", im.size, 0)
            dd = ImageDraw.Draw(masks[fl]); col = 255
        else: dd = d; col = fl
        for c in s_:
            dd.text((x, pad + asc - f.getmetrics()[0]), c, font=f, fill=col); x += f.getlength(c) + tracking * size
    if masks:
        g0 = pad + fonts[0].getbbox("H")[1]; g1 = pad + asc + int(desc * 0.35)
        for name, m in masks.items():
            grad = np.zeros((im.height, im.width, 4), np.uint8); col = gold_fill(name, g1 - g0)
            full = np.concatenate([np.repeat(col[:1], g0, 0), col, np.repeat(col[-1:], im.height - g1, 0)])[:im.height]
            grad[..., :3] = full[:, None, :].astype(np.uint8); grad[..., 3] = np.asarray(m)
            im.alpha_composite(Image.fromarray(grad, "RGBA"))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").point(lambda v: int(v * sh_alpha)))
        sh = sh.filter(ImageFilter.GaussianBlur(14)); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        out.alpha_composite(sh, (0, 5)); out.alpha_composite(im); im = out
    bb = im.getbbox(); im = im.crop((max(0, bb[0] - (20 if shadow else 0)), 0, min(im.width, bb[2] + (20 if shadow else 0)), im.height))
    _tc[key] = im; return im

def fit_size(t, fname, size, maxw, **kw):
    while size > 30 and text(t, fname, size, INK, **kw).width > maxw: size -= 4
    return size

def fit_text(t, fname, size, fill, maxw, **kw):
    while size > 30:
        im = text(t, fname, size, fill, **kw)
        if im.width <= maxw: return im
        size -= 4
    return im

def place(cv, im, x, y, k, dur=21, rise=24, exit_k=None, exit_dur=12, anchor="l"):
    """Mask-reveal entrance (rise from behind its own baseline, blur 8->0, fade) and a soft fade exit.
    x,y = left (or centre) and vertical centre. k = frames since entrance."""
    if k < 0: return
    t = k / dur; e = expo_out(t); a = min(1.0, t / 0.6)
    if exit_k is not None and exit_k >= 0:
        a *= max(0.0, 1 - exit_k / exit_dur)
        if a <= 0: return
    dy = int(rise * (1 - e)); layer = Image.new("RGBA", im.size, (0, 0, 0, 0)); layer.alpha_composite(im, (0, dy)) if dy < im.height else None
    if t < 1:
        bl = 8 * (1 - e)
        if bl > 0.5: layer = layer.filter(ImageFilter.GaussianBlur(bl))
    if a < 1: layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    px = int(x - (im.width / 2 if anchor == "c" else 0)); cv.alpha_composite(layer, (px, int(y - im.height / 2)))

def hairline(cv, x, y, k, length=120, dur=15, alpha=1.0):
    if k < 0: return
    L = int(length * expo_out(k / dur))
    if L > 1: ImageDraw.Draw(cv).rectangle((x, y, x + L, y + 1), fill=GOLD + (int(255 * alpha),))

# paper texture
rng = np.random.default_rng(3)
fib = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
fib = np.asarray(Image.fromarray(np.clip(fib * 40 + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).resize((W, H), Image.BICUBIC)).astype(np.float32) - 128
PAPER_ARR = np.clip(np.array(PAPER, np.float32)[None, None, :] + fib[..., None] * 0.05 - 3 * (1 - VIG[..., :1] / VIG.max()) * 4, 0, 255).astype(np.uint8)
PAPER_IMG = Image.fromarray(PAPER_ARR).convert("RGBA")
def paper(): return PAPER_IMG.copy()

GRAIN = [rng.standard_normal((H, W)).astype(np.float32) * 4.2 for _ in range(6)]

# light leak: warm blooms, Screen-blended
def leak_img(seed):
    r = np.random.default_rng(seed); im = np.zeros((480, 270, 3), np.float32); y, x = np.mgrid[0:480, 0:270]
    for _ in range(3):
        cx, cy = r.uniform(-40, 310), r.uniform(-60, 200); rad = r.uniform(110, 220)
        col = np.array(r.choice([[255, 168, 92], [255, 205, 160], [255, 140, 80]]), np.float32)
        im += np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / rad ** 2))[..., None] * col
    im = np.clip(im, 0, 255).astype(np.uint8)
    return np.asarray(Image.fromarray(im).filter(ImageFilter.GaussianBlur(18)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
LEAKS = [leak_img(s) for s in (11, 23, 37, 51)]
def screen(arr, leak, amt):
    if amt <= 0.005: return arr
    a = arr.astype(np.float32) / 255; out = 1 - (1 - a) * (1 - leak * amt)
    return (out * 255).astype(np.uint8)

# ---------------- plate (covers the burned-in labels, carries N-degree label + traits) ----------------
PLATE_Y0, PLATE_Y1 = 1380, 1650
GX0, GX1, GY0, GY1, GR = 16, W - 16, 1330, 1680, 30
_gm = Image.new("L", (GX1 - GX0, GY1 - GY0), 0); ImageDraw.Draw(_gm).rounded_rectangle((0, 0, _gm.width - 1, _gm.height - 1), GR, fill=255)
GLASS_MASK = _gm
_ge = Image.new("RGBA", _gm.size, (0, 0, 0, 0)); ImageDraw.Draw(_ge).rounded_rectangle((1, 1, _gm.width - 2, _gm.height - 2), GR, outline=(255, 255, 255, 120), width=2)
GLASS_EDGE = _ge
_gs = Image.new("RGBA", (W, GY1 - GY0 + 120), (0, 0, 0, 0)); ImageDraw.Draw(_gs).rounded_rectangle((GX0 + 6, 70, GX1 - 6, 60 + GY1 - GY0), GR, fill=(30, 18, 10, 70))
GLASS_SHADOW = _gs.filter(ImageFilter.GaussianBlur(22))
_gy = np.linspace(0, 1, GY1 - GY0)[:, None, None].astype(np.float32)
GLASS_SHEEN = (np.clip(1 - _gy / 0.35, 0, 1) ** 2 * 26).astype(np.float32)   # soft light along the top of the glass
def glass(cv, arr):
    """Frosted-glass card. The frost is built from the scene just above the card (mirrored), never from
    what is behind it, so the reel's burned-in labels can't show through."""
    h = GY1 - GY0; src = arr[GY0 - h:GY0][::-1]
    small = Image.fromarray(np.ascontiguousarray(src)).resize((W // 6, h // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    fr = np.asarray(small.resize((W, h), Image.BICUBIC)).astype(np.float32)[:, GX0:GX1]
    fr = fr * 0.36 + np.array(PAPER, np.float32) * 0.64 + GLASS_SHEEN
    card = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).convert("RGBA"); card.putalpha(GLASS_MASK)
    cv.alpha_composite(GLASS_SHADOW, (0, GY0 - 60)); cv.alpha_composite(card, (GX0, GY0)); cv.alpha_composite(GLASS_EDGE, (GX0, GY0))
def plate(cv, alpha=1.0):
    p = PAPER_IMG.crop((0, PLATE_Y0, W, PLATE_Y1))
    sh = Image.new("RGBA", (W, 14), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle((0, 7, W, 14), fill=(0, 0, 0, 40))
    cv.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)), (0, PLATE_Y0 - 10)); cv.alpha_composite(p, (0, PLATE_Y0))

# ---------------- segments ----------------
SEGS = []   # (start_b, end_b, fn(fr) -> RGB uint8)
def seg(b0, b1):
    def deco(fn): SEGS.append((b0, b1, fn)); return fn
    return deco

# --- 1. Hook (option B) + title, b0-12 ---
cut0 = Image.fromarray(read_frames(SRC, 0.5, 0.04)[0]); cut1 = Image.fromarray(read_frames(SRC, 1.5, 0.04)[0])
def feather_crop(im, box, feather=60):
    c = im.crop(box); a = np.asarray(c).astype(np.float32)
    border = np.concatenate([a[:12].reshape(-1, 3), a[-12:].reshape(-1, 3), a[:, :12].reshape(-1, 3), a[:, -12:].reshape(-1, 3)])
    gain = np.array(PAPER, np.float32) / np.median(border, 0)
    c = Image.fromarray(np.clip(a * gain, 0, 255).astype(np.uint8)).convert("RGBA"); m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rectangle((feather, feather, c.width - feather, c.height - feather), fill=255)
    c.putalpha(m.filter(ImageFilter.GaussianBlur(feather / 2))); return c
chairA = feather_crop(cut0, (0, 330, 1080, 1230), 110); chairB = feather_crop(cut1, (150, 1225, 930, 1840), 70)
chairB = chairB.resize((int(chairB.width * 1.12), int(chairB.height * 1.12)), Image.LANCZOS)
def persp(im, ang):
    """Soft 3D turn about the vertical axis (ang in degrees)."""
    if abs(ang) < 0.05: return im
    w, h = im.size; s = math.sin(math.radians(ang)) * 0.35; cw = math.cos(math.radians(ang))
    nw = int(w * cw); dl = h * s / 2
    dst = [(0, -dl), (nw, dl), (nw, h - dl), (0, h + dl)] if s > 0 else [(0, dl), (nw, -dl), (nw, h + dl), (0, h - dl)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B += [u, v]
    coeffs = np.linalg.solve(np.array(A, float), np.array(B, float))
    off = int(abs(dl)) + 2
    big = Image.new("RGBA", (nw, h + 2 * off), (0, 0, 0, 0))
    dst2 = [(x, y + off) for x, y in dst]; A = []; B = []
    for (x, y), (u, v) in zip(dst2, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B += [u, v]
    coeffs = np.linalg.solve(np.array(A, float), np.array(B, float))
    return im.transform(big.size, Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC)

L1 = text((("Tell me where you ", F_M, INK), ("sit\u2026", F_B, "gold")), None, 66, None, tracking=TIGHT)
L2 = fit_text((("\u2026and I'll tell you ", F_M, INK), ("who you are.", F_B, "gold")), None, 66, None, 940, tracking=TIGHT)
T_WHAT = text("WHAT YOUR", F_SB, 38, INK, tracking=0.28)
_tsz = fit_size("collection.", F_XB, 220, 910, tracking=-0.035)
T_COLL = text("collection.", F_XB, _tsz, INK, tracking=-0.035); T_LOUNGE = text("lounge", F_XB, _tsz, "gold", tracking=-0.035)
T_SAYS = text((("SAYS ABOUT ", F_SB, INK), ("YOU", F_SB, "gold")), None, 38, None, tracking=0.28)

@seg(0, 12)
def hook(fr):
    cv = paper(); t = fr / BEAT
    # chair A: slow 3D settle, then dissolve to chair B centred on beat 3
    xA = min(1, max(0, (fr - (F(3) - 6)) / 12)); xA = sine_io(xA)
    ghost = 1.0 if t < 6 else 1 - sine_io((fr - F(6)) / 14)
    lift = 0 if t < 6 else -70 * sine_io((fr - F(6)) / 60)
    if xA < 1:
        a = persp(chairA, 4 * (1 - sine_io(fr / F(3.5)))).resize((int(chairA.width * LAY["chair_s"]), int(chairA.height * LAY["chair_s"])), Image.LANCZOS)
        a.putalpha(a.getchannel("A").point(lambda v: int(v * (1 - xA) * ghost)))
        cv.alpha_composite(a, (int(W / 2 - a.width / 2), int(LAY["chair_y"] + lift - a.height / 2)))
    if xA > 0:
        b = persp(chairB, -3 * (1 - sine_io((fr - F(3)) / F(4)))).resize((int(chairB.width * LAY["chair_s"]), int(chairB.height * LAY["chair_s"])), Image.LANCZOS)
        b.putalpha(b.getchannel("A").point(lambda v: int(v * xA * ghost)))
        cv.alpha_composite(b, (int(W / 2 - b.width / 2), int(LAY["chair_y"] + 10 + lift - b.height / 2)))
    place(cv, L1, W / 2, LAY["line_y"], fr - 4, anchor="c", exit_k=fr - (F(3) - 6), exit_dur=8)
    place(cv, L2, W / 2, LAY["line_y"], fr - (F(3) + 2), anchor="c", exit_k=fr - (F(6) - 8), exit_dur=8)
    # title, left-aligned editorial
    dy = LAY["dy"]
    place(cv, T_WHAT, 96, 640 + dy, fr - F(6))
    place(cv, T_LOUNGE, 84, 775 + dy, fr - F(6.6), rise=36)
    place(cv, T_COLL, 84, 958 + dy, fr - F(7.6), rise=36)
    place(cv, T_SAYS, 96, 1100 + dy, fr - F(8.2))
    hairline(cv, 98, 1150 + dy, fr - F(8.6), 140)
    return np.asarray(cv.convert("RGB"))

# --- chapter cards ---
def chapter(b0, b1, src_t, num, name):
    bgf = zoom(frame_win(read_frames(SRC, src_t, 0.04)[0], "_bg"), 1.5, 0.5, 0.12)
    bg = Image.fromarray(grade(bgf)).filter(ImageFilter.GaussianBlur(26)).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (W, H), PAPER + (200,)))
    tn = text(num, F_SB, 32, "gold", tracking=0.3); csz = fit_size(name, F_B, 104, 900, tracking=TIGHT)
    tc = text(name, F_B, csz, INK, tracking=TIGHT); tsub = text("Collection", F_B, csz, "gold", tracking=TIGHT)
    @seg(b0, b1)
    def card(fr):
        cv = bg.copy(); k = fr - F(b0)
        z = 1 + 0.03 * (k / (F(b1) - F(b0)))
        cv = Image.fromarray(zoom(np.asarray(cv.convert("RGB")), z)).convert("RGBA")
        cy = H / 2 - 15
        place(cv, tc, W / 2, cy - 65, k - 7, anchor="c", rise=30)
        place(cv, tsub, W / 2, cy + 65, k - 12, anchor="c", rise=30)
        hairline(cv, W // 2 - 60, int(cy + 165), k - 16, 120)
        return np.asarray(cv.convert("RGB"))

# --- personality shots ---
PRE = 12  # frames rendered before/after a segment for transitions
def piece(b0, b1, clipname, num, coll, kind, name, traits, move, sheen=False):
    nm = fit_text(name, F_B, 104, "gold_lt", LAY["maxw"], tracking=TIGHT, shadow=True, sh_alpha=0.6)
    tr = [text(t, F_M, 44, (255, 252, 246), tracking=-0.01, shadow=True, sh_alpha=0.6) for t in traits]
    s0, s1 = F(b0) - PRE, F(b1) + PRE
    exit_at = F(b0 + 6.3)   # caption reads for ~3 s, then is fully gone before the transition
    @seg(b0, b1)
    def shot(fr):
        fr_ = min(max(fr, s0), s1); u = (fr_ - s0) / (s1 - s0)
        raw = clip(clipname); arr = framed(sample(raw, u * (len(raw) - 1)), clipname)
        z, cx, cy = move(sine_io(u)); arr = grade(zoom(arr, z, cx, cy))
        if sheen: arr = gold_sheen(arr, (fr - F(b0 + 3)) / 24)
        cv = Image.fromarray(arr).convert("RGBA")
        k = fr - F(b0); ex = fr - exit_at
        place(cv, nm, 52, LAY["name_y"], k - F(0.5), rise=24, exit_k=ex, exit_dur=14)
        place(cv, tr[0], 72, LAY["tr"][0], k - F(1.0), rise=12, exit_k=ex, exit_dur=14)
        if len(tr) > 1: place(cv, tr[1], 72, LAY["tr"][1], k - F(1.5), rise=12, exit_k=ex, exit_dur=14)
        return np.asarray(cv.convert("RGB"))

def hero(b0, b1, clipname, top, line, move, leak=None):
    tt = text(top, F_SB, 32, (255, 252, 246), tracking=0.3, shadow=True, sh_alpha=0.6)
    tl = fit_text(line, F_B, 120, "gold_lt", LAY["maxw"], tracking=TIGHT, shadow=True, sh_alpha=0.6)
    lab = text((("THE LOUNGE COLLECTIVE", F_B, INK + (190,)), ("  \u00b7  ELEVATED EVENT RENTALS", F_SB, "gold")), None, 24, None, tracking=0.14)
    s0, s1 = F(b0) - PRE, F(b1) + PRE
    @seg(b0, b1)
    def shot(fr):
        fr_ = min(max(fr, s0), s1); u = (fr_ - s0) / (s1 - s0)
        raw = clip(clipname); z, cx, cy = move(sine_io(u))
        arr = grade(zoom(framed(sample(raw, u * (len(raw) - 1)), clipname), z, cx, cy)); cv = Image.fromarray(arr).convert("RGBA")
        k = fr - F(b0); ex = fr - (F(b1) - 7 - 10)
        place(cv, tt, 72, LAY["tt_y"], k - 3, rise=10, exit_k=ex, exit_dur=10)
        place(cv, tl, 52, LAY["tl_y"], k - F(0.6), rise=24, exit_k=ex, exit_dur=10)
        return np.asarray(cv.convert("RGB"))

chapter(12, 16, 15.6, "N\u00b001 \u2013 03", "The Oak & Cane")
piece(16, 24, "oak_sofa", "01", "Oak & Cane", "Sofa", "The Soft Life", ["Sunday brunch. Linen shirt.", "No rush. Ever."], lambda u: (1.0 + 0.06 * u, 0.5, 0.45))
piece(24, 32, "oak_arm", "02", "Oak & Cane", "Armchair", "The Planner", ["Arrives early.", "Reads the terms & conditions."], lambda u: (1.05, 0.2 + 0.6 * u, 0.45))
piece(32, 40, "oak_table", "03", "Oak & Cane", "Coffee table", "The Grounded One", ["Calm. Hydrated.", "Holds the whole room together."], lambda u: (1.05, 0.5, 0.15 + 0.7 * u))
chapter(40, 44, 17.6, "N\u00b004 \u2013 06", "The Brushed Gold")
piece(44, 52, "gold_sofa", "04", "Brushed Gold", "Sofa", "The Main Character", ["Arrives late.", "Everyone looks."], lambda u: (1.0 + 0.10 * u, 0.5, 0.45), sheen=True)
piece(52, 60, "gold_arm", "05", "Brushed Gold", "Armchair", "The Icon", ["Never off duty.", "Always photo-ready."], lambda u: (1.05, 0.8 - 0.6 * u, 0.45), sheen=True)
piece(60, 68, "gold_table", "06", "Brushed Gold", "Coffee table", "The Dreamer", ["Reflects the sky\u2026", "and your ambitions."], lambda u: (1.08 - 0.08 * u, 0.5, 0.45), sheen=True)
hero(68, 72, "hero_tree", "EVERY PIECE", "has a personality.", lambda u: (1.0 + 0.05 * u, 0.5, 0.45))
hero(72, 76, "hero_gold", "YOUR EVENT", "should too.", lambda u: (1.05 + 0.05 * u, 0.5, 0.45))

# --- recap: six polaroids with a soft 3D float, then the sign-off ---
NAMES = ["The Soft Life", "The Planner", "The Grounded One", "The Main Character", "The Icon", "The Dreamer"]
CL = ["oak_sofa", "oak_arm", "oak_table", "gold_sofa", "gold_arm", "gold_table"]
def polaroid(photo, w, cap):
    ph = photo.resize((w, w), Image.LANCZOS).convert("RGBA"); bd, bt = 18, 78
    card = Image.new("RGBA", (w + 2 * bd, w + bd + bt), (252, 250, 246, 255)); card.alpha_composite(ph, (bd, bd))
    ImageDraw.Draw(card).text((card.width / 2, bd + w + bt / 2), cap, font=font(F_SB, max(22, int(w * 0.104))), fill=INK, anchor="mm")
    pad = 40; out = Image.new("RGBA", (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 90)); out.alpha_composite(sh, (pad, pad + 12))
    out = out.filter(ImageFilter.GaussianBlur(14)); out.alpha_composite(card, (pad, pad)); return out
POLS = []
for n, c in zip(NAMES, CL):
    _y0 = int(min(max(900 - H / 2, 0), SH - H)); f = grade(clip(c)[40][_y0:_y0 + H])
    POLS.append(polaroid(Image.fromarray(f).crop((60, 420 - _y0, 1020, 1380 - _y0)), LAY["pol_w"], n))
_r0, _r1 = LAY["rows"]; _dx = LAY["pol_w"] * 1.145
SLOTS = [(540 - _dx, _r0, -4), (540, _r0 - 20, 2), (540 + _dx, _r0 + 5, -3), (540 - _dx, _r1, 3), (540, _r1 - 20, -2), (540 + _dx, _r1 + 5, 3)]
CURATE = text((("Let's curate ", F_B, INK), ("yours.", F_B, "gold")), None, 92, None, tracking=TIGHT)
@seg(76, 84)
def recap(fr):
    cv = paper(); k0 = fr - F(76)
    for i, (x, y, rot) in enumerate(SLOTS):
        k = fr - F(76.4 + i * 0.75)
        if k < 0: continue
        e = expo_out(k / 22); a = min(1, k / 10)
        ang = (1 - e) * (9 if i % 2 else -9) + 3 * math.sin((fr + i * 11) / 22)
        p = persp(POLS[i], ang).rotate(rot + 1.2 * math.sin((fr + i * 7) / 26), resample=Image.BICUBIC, expand=True)
        if a < 1: p.putalpha(p.getchannel("A").point(lambda v: int(v * a)))
        fy = y + 40 * (1 - e) + 4 * math.sin((fr + i * 13) / 19)
        cv.alpha_composite(p, (int(x - p.width / 2), int(fy - p.height / 2)))
    place(cv, CURATE, W / 2, LAY["curate_y"], fr - F(81), anchor="c", rise=30)
    hairline(cv, W // 2 - 60, LAY["curate_y"] + 80, fr - F(81.8), 120)
    return np.asarray(cv.convert("RGB"))

# --- end card: the brand's own card (already staged), plus an enquiry line ---
END = None
ENQ = text("ENQUIRE ON WHATSAPP", F_SB, 26, "gold", tracking=0.3)
@seg(84, int(os.environ.get("END_BEAT", "92")))
def endcard(fr):
    global END
    if END is None: END = read_frames(SRC, 25.0, 4.2)
    k = max(0, fr - F(84)); src = END[min(k, len(END) - 1)]
    if H == SH:
        cv = Image.fromarray(src).convert("RGBA"); ey = 1640
    else:   # shorter formats: the card's content block (logo to handle), scaled and centred on its own paper colour
        s_ = LAY["end_s"]; blk = Image.fromarray(src[330:1600]); bw, bh = int(SW * s_), int(1270 * s_)
        blk = blk.resize((bw, bh), Image.LANCZOS); top = int((H - bh - 70 * s_) / 2)
        cv = Image.new("RGBA", (W, H), (241, 236, 229, 255)); cv.alpha_composite(blk.convert("RGBA"), ((W - bw) // 2, top))
        ey = top + int((1640 - 330) * s_)
    place(cv, ENQ, W / 2, ey, fr - F(87), anchor="c", rise=10)
    return np.asarray(cv.convert("RGB"))

# ---------------- transitions (centred on the beat) ----------------
CREAM_ARR = np.array(PAPER, np.float32)
def tx_dissolve(A, B, t): t = sine_io(t); return (A * (1 - t) + B * t)
def tx_dip(A, B, t):
    if t < 0.45: return A + (CREAM_ARR - A) * sine_io(t / 0.45)
    if t < 0.55: return np.broadcast_to(CREAM_ARR, A.shape).copy()
    return CREAM_ARR + (B - CREAM_ARR) * sine_io((t - 0.55) / 0.45)
def tx_wipe(axis):
    def f(A, B, t):
        e = sine_io(t); fe = 0.4; coord = (yy / H if axis == "v" else xx / W)
        m = np.clip((e * (1 + fe) - coord) / fe, 0, 1)[..., None]
        return A * (1 - m) + B * m
    return f
def tx_luma(A, B, t):
    Lb = (B @ np.array([0.299, 0.587, 0.114], np.float32)) / 255
    th = 1.15 - 1.5 * sine_io(t); m = np.clip((Lb - th) / 0.3, 0, 1)[..., None]
    return A * (1 - m) + B * m
def tx_leak(idx):
    def f(A, B, t):
        out = tx_dissolve(A, B, t)
        return screen(np.clip(out, 0, 255).astype(np.uint8), LEAKS[idx], 0.55 * math.sin(math.pi * t)).astype(np.float32)
    return f
def tx_zoomthrough(A, B, t):
    za = 1 + 0.04 * sine_io(t); zb = 1.04 - 0.04 * sine_io(t)
    A2 = zoom(A.astype(np.uint8), za).astype(np.float32); B2 = zoom(B.astype(np.uint8), zb).astype(np.float32)
    return tx_dissolve(A2, B2, t)
def tx_reflect(A, B, t):
    LA = (A @ np.array([0.299, 0.587, 0.114], np.float32))[..., None] / 255
    bloom = np.clip(LA - 0.6, 0, 1) / 0.4 * 120 * math.sin(math.pi * min(1, t * 1.4))
    return tx_dissolve(A + bloom, B, t)

TRANS = {  # boundary beat: (fn, frames)
    12: (tx_wipe("v"), 14), 16: (tx_dip, 12), 24: (tx_dissolve, 12), 32: (tx_luma, 14), 40: (tx_leak(1), 18),
    44: (tx_wipe("h"), 12), 52: (tx_zoomthrough, 12), 60: (tx_reflect, 14), 68: (tx_leak(2), 20), 72: (tx_zoomthrough, 10),
    76: (tx_dip, 12), 84: (tx_dissolve, 20),
}
# ambient light leaks (beat, leak idx, peak amount, length in frames)
AMBIENT = [(0.0, 0, 0.22, 30), (84.5, 3, 0.18, 34)]

# ---------------- render ----------------
if os.environ.get("STILLS"):   # STILLS="frame,frame,..." writes just those frames as PNGs, for checking
    SEGS.sort(key=lambda s: s[0])
    for fr in map(int, os.environ["STILLS"].split(",")):
        sg = [s for s in SEGS if F(s[0]) <= fr < F(s[1])][0]
        Image.fromarray(sg[2](fr)).save(os.path.join(PREVIEW or ".", f"still_{fr:04d}.png"))
    sys.exit(0)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
SEGS.sort(key=lambda s: s[0]); TOTAL = F(SEGS[-1][1])
def seg_at(fr):
    for s in SEGS:
        if F(s[0]) <= fr < F(s[1]): return s
    return SEGS[-1]
for fr in range(TOTAL):
    out = None
    for bb, (fn, n) in TRANS.items():
        c = F(bb); h = n // 2
        if c - h <= fr < c - h + n:
            A = [s for s in SEGS if s[1] == bb][0][2](fr).astype(np.float32)
            B = [s for s in SEGS if s[0] == bb][0][2](fr).astype(np.float32)
            out = np.clip(fn(A, B, (fr - (c - h) + 0.5) / n), 0, 255).astype(np.uint8); break
    if out is None: out = seg_at(fr)[2](fr)
    for b0, idx, amt, n in AMBIENT:
        k = fr - F(b0)
        if 0 <= k < n: out = screen(out, LEAKS[idx], amt * math.sin(math.pi * k / n))
    out = np.clip(out.astype(np.float32) + GRAIN[fr % 6][..., None], 0, 255).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
    if PREVIEW and fr % 15 == 0: Image.fromarray(out).resize((W // 4, H // 4)).save(os.path.join(PREVIEW, f"p_{fr:04d}.jpg"), quality=82)
    if fr % 100 == 0: print("frame", fr, "/", TOTAL, flush=True)
enc.stdin.close(); enc.wait(); print("done", TOTAL, TOTAL / FPS)
