"""'What your lounge collection says about you' personality reel (existing footage only).
Usage: python3 -I render2.py SRC.mp4 CLIPDIR FONTDIR EMOJI.png OUT_VIDEO.mp4 [preview_dir]
All cuts and transitions sit on the source track's 124 BPM grid: 1 beat = 14.5 frames at 30 fps.
"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, CLIPS, FONTS, EMOJI, OUT = sys.argv[1:6]
PREVIEW = sys.argv[6] if len(sys.argv) > 6 else None
W, H, FPS = 1080, 1920, 30
BEAT = 14.5
def F(b): return int(round(b * BEAT))

CREAM = (240, 236, 230); SAND = (229, 221, 207); INK = (20, 19, 18); GOLD = (201, 161, 91)
def font(name, size): return ImageFont.truetype(os.path.join(FONTS, name), size)
BLACK = "Poppins-Black.ttf"; SEMI = "Poppins-SemiBold.ttf"; SERIF = "InstrumentSerif-Italic.ttf"

# ---------- IO ----------
def read_frames(path, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None: cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None: cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
def src_frames(t0, t1): return read_frames(SRC, t0, t1 - t0)
def clip(name): return read_frames(os.path.join(CLIPS, name + ".mp4"))
def fit_frames(frames, n):
    """Resample a clip to exactly n frames (linear blend when stretching)."""
    if len(frames) >= n: return [frames[i] for i in range(n)]
    out = []
    for i in range(n):
        x = i * (len(frames) - 1) / (n - 1); a = int(x); t = x - a; b = min(a + 1, len(frames) - 1)
        out.append(frames[a] if t < 0.05 else ((1 - t) * frames[a] + t * frames[b]).astype(np.uint8))
    return out

# ---------- graphics ----------
_cache = {}
def text_img(text, fname, size, fill=(255, 255, 255), stroke=0, stroke_fill=INK):
    key = (text, fname, size, fill, stroke, stroke_fill)
    if key in _cache: return _cache[key]
    f = font(fname, size); asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(f.getlength(text)) + 2 * stroke + 10, asc + desc + 2 * stroke + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((stroke + 5, stroke + 5), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    im = im.crop(im.getbbox()); _cache[key] = im; return im

def kin(text, size=140, gold=False, maxw=980):
    while size > 40:
        im = text_img(text, BLACK, size, fill=GOLD if gold else (255, 255, 255), stroke=max(6, size // 18))
        if im.width <= maxw: return im
        size -= 6
    return im

def ease_back(x):
    x = min(max(x, 0.0), 1.0); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop_scale(k, frames=7, start=0.55):
    return None if k < 0 else start + (1 - start) * ease_back(k / frames)

def paste(cv, im, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    if scale is None or scale <= 0.01 or alpha <= 0: return
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if angle: im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    cv.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def rays(bg, ray, n=28, size=3400):
    im = Image.new("RGB", (size, size), bg); d = ImageDraw.Draw(im); c = size / 2
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = a0 + math.pi / n
        d.polygon([(c, c), (c + size * math.cos(a0), c + size * math.sin(a0)), (c + size * math.cos(a1), c + size * math.sin(a1))], fill=ray)
    return im
def sunburst(base, fr, speed=0.12, cy=760):
    im = base.rotate(fr * speed, resample=Image.BILINEAR, fillcolor=base.getpixel((0, 0))); s = base.width
    x0 = int(s / 2 - W / 2); y0 = int(s / 2 - cy)
    return im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")

def shadowed(im, blur=18, off=(0, 14), op=110):
    pad = blur * 3; out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, op)); sh.putalpha(im.getchannel("A").point(lambda v: op if v else 0))
    out.alpha_composite(sh, (pad + off[0], pad + off[1])); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad)); return out

def polaroid(photo, w, border=20, bottom=74, caption=None):
    ph = photo.resize((w, int(photo.height * w / photo.width)), Image.LANCZOS).convert("RGBA")
    card = Image.new("RGBA", (w + 2 * border, ph.height + border + bottom), (252, 250, 246, 255))
    card.alpha_composite(ph, (border, border))
    if caption:
        ImageDraw.Draw(card).text((card.width / 2, border + ph.height + bottom / 2 + 2), caption, font=font(SERIF, int(bottom * 0.55)), fill=INK, anchor="mm")
    return shadowed(card)

def serif_box(lines, size=64, pad=(34, 20), lh=1.12):
    f = font(SERIF, size); tw = max(int(f.getlength(l)) for l in lines); th = int(size * lh) * len(lines)
    im = Image.new("RGBA", (tw + 2 * pad[0], th + 2 * pad[1] + 8), CREAM + (255,)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((pad[0], pad[1] + i * int(size * lh)), l, font=f, fill=INK)
    return shadowed(im, blur=14, off=(0, 8), op=70)

def collection_label(collection, piece):
    """Covers the source's baked '1 Oak & Cane' / '2 Brushed Gold' chip (x64-717, y1400-1553)."""
    h = 154; sq = h
    f_l = font(SERIF, 70); f_p = font(SEMI, 30)
    lw = max(660 - sq, int(f_l.getlength(collection)) + 70)
    im = Image.new("RGBA", (sq + lw, h), CREAM + (255,)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, sq, h), fill=INK)
    c = sq / 2; r = 26  # gold diamond mark
    d.polygon([(c, c - r), (c + r * 0.62, c), (c, c + r), (c - r * 0.62, c)], fill=GOLD)
    d.text((sq + 36, 58), collection, font=f_l, fill=INK, anchor="lm")
    d.text((sq + 38, 118), piece.upper(), font=f_p, fill=(110, 104, 96), anchor="lm")
    return im

def zoom_np(frame, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-3: return frame
    w2, h2 = W / z, H / z; x0 = (W - w2) * cx; y0 = (H - h2) * cy
    return np.asarray(Image.fromarray(frame).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w2, y0 + h2)))

def hblur(arr, amt):
    if amt < 1: return arr
    acc = np.zeros(arr.shape, np.float32); n = 0; k = int(amt)
    for s in range(-k, k + 1, max(1, k // 8)): acc += np.roll(arr, s, axis=1); n += 1
    return (acc / n).astype(np.uint8)

def whip(arr, fr, b_cut, before=2, after=3):
    """Whip-pan blur centred exactly on the beat b_cut."""
    k = fr - F(b_cut)
    prof = {-2: 28, -1: 70, 0: 90, 1: 55, 2: 22}
    return hblur(arr, prof.get(k, 0)) if -before <= k <= after - 1 else arr

# ---------- encoder ----------
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
frame_no = 0
def emit(img):
    global frame_no
    arr = np.asarray(img.convert("RGB")) if isinstance(img, Image.Image) else img
    enc.stdin.write(np.ascontiguousarray(arr).tobytes())
    if PREVIEW and frame_no % 15 == 0: Image.fromarray(arr).resize((270, 480)).save(os.path.join(PREVIEW, f"p_{frame_no:04d}.jpg"), quality=80)
    frame_no += 1
def rgba(a): return Image.fromarray(a).convert("RGBA")

base_cream = rays(CREAM, SAND)
wink = Image.open(EMOJI).convert("RGBA").resize((190, 190), Image.LANCZOS)

# ============ PIECES (defined first: the hook's wipe reveals piece 1) ============
PIECES = [  # clip, collection, piece, title words, traits
    ("oak_sofa",   "Oak & Cane",   "Sofa",         ("THE", "SOFT LIFE"),      ["Sunday brunch. Linen shirt.", "No rush. Ever."]),
    ("oak_arm",    "Oak & Cane",   "Armchair",     ("THE", "PLANNER"),        ["Arrives early.", "Reads the terms & conditions."]),
    ("oak_table",  "Oak & Cane",   "Coffee table", ("THE", "GROUNDED ONE"),   ["Calm. Hydrated.", "Holds the whole room together."]),
    ("gold_sofa",  "Brushed Gold", "Sofa",         ("THE", "MAIN CHARACTER"), ["Arrives late.", "Everyone looks."]),
    ("gold_arm",   "Brushed Gold", "Armchair",     ("THE", "ICON"),           ["Never off duty.", "Always photo-ready."]),
    ("gold_table", "Brushed Gold", "Coffee table", ("THE", "DREAMER"),        ["Reflects the sky…", "and your ambitions."]),
]
PIECE_START = [10, 16, 22, 30, 36, 42]   # beats; collection intro cards at b8 and b28
first_piece = clip("oak_sofa")

# ============ 1. HOOK  b0-8 ============
cut0 = Image.fromarray(src_frames(0.5, 0.54)[0]); cut1 = Image.fromarray(src_frames(1.5, 1.54)[0])
pol_a = polaroid(cut0.crop((60, 380, 1020, 1180)), 380); pol_b = polaroid(cut1.crop((190, 1215, 890, 1815)), 340)
HOOK = [("WHAT", 0, 128, False, 0), ("YOUR", 1, 128, False, 0), ("LOUNGE", 2, 205, True, 1), ("COLLECTION", 3, 150, False, 2),
        ("SAYS", 4, 118, False, 3), ("ABOUT YOU", 5, 118, False, 4)]
ROWS = [420, 600, 780, 930, 1070]
pos = {}
for r in range(5):
    items = [(t, s, g) for t, b, s, g, rr in HOOK if rr == r]
    imgs = [kin(t, s, g) for t, s, g in items]; extra = 0
    if r == 4: extra = 30 + wink.width
    tot = sum(i.width for i in imgs) + 36 * (len(imgs) - 1) + extra; x = (W - tot) / 2
    for (t, s, g), im in zip(items, imgs): pos[t] = (x + im.width / 2, ROWS[r]); x += im.width + 36
    if r == 4: pos["wink"] = (x - 36 + 30 + wink.width / 2, ROWS[r])
for fr in range(F(0), F(8)):
    cv = sunburst(base_cream, fr)
    for t, b, s, g, r in HOOK:
        sc = pop_scale(fr - F(b))
        if sc: paste(cv, kin(t, s, g), *pos[t], scale=sc)
    k = fr - F(6)
    if k >= 0: paste(cv, wink, *pos["wink"], scale=pop_scale(k, 8, 0.2), angle=12 * math.sin(k / 3.0) * math.exp(-k / 18))
    for pol, b, x, ang in ((pol_a, 2.5, 330, -7), (pol_b, 3.5, 760, 6)):
        k = fr - F(b)
        if k >= 0: paste(cv, pol, x, 1460 - (260 * (1 - ease_back(k / 8)) if k < 8 else 0), angle=ang)
    emit(cv)

# ============ collection intro card ============
def collection_card(b0, name, preview_frame):
    bg = Image.fromarray(zoom_np(preview_frame, 1.5, 0.5, 0.12)).filter(ImageFilter.GaussianBlur(22)).convert("RGBA")  # frame top only: excludes the baked chip
    veil = Image.new("RGBA", (W, H), CREAM + (205,)); bg.alpha_composite(veil)
    meet = text_img("Meet the", SERIF, 96, fill=INK); col = text_img("collection", SERIF, 96, fill=INK)
    size = 150
    while True:
        nm = text_img(name.upper(), BLACK, size, fill=INK)
        if nm.width <= 960: break
        size -= 6
    for fr in range(F(b0), F(b0 + 2)):
        cv = bg.copy(); k = fr - F(b0)
        paste(cv, meet, W / 2, 760, alpha=min(1, (k + 1) / 3))
        paste(cv, nm, W / 2, 900, scale=pop_scale(k - 2, 6, 0.6))
        paste(cv, col, W / 2, 1040, alpha=min(1, max(0, (k - 5) / 3)))
        emit(whip(np.asarray(cv.convert("RGB")), fr, b0 + 2, 2, 0))

collection_card(8, "Oak & Cane", first_piece[0])

# ============ PIECE renderer ============
def render_piece(i, frames):
    clipname, coll, piece, (t1, t2), traits = PIECES[i]; b0 = PIECE_START[i]; n = F(b0 + 6) - F(b0)
    frs = fit_frames(frames, n); label = collection_label(coll, piece); box = serif_box(traits)
    im1 = kin(t1, 110); im2 = kin(t2, 150, gold=True, maxw=960)
    for j in range(n):
        fr = F(b0) + j
        cv = rgba(frs[j]); cv.alpha_composite(label, (64, 1400))           # label covers baked chip
        arr = zoom_np(np.asarray(cv.convert("RGB")), 1.0 + 0.07 * j / n, 0.5, 0.42)
        cv = rgba(arr)
        paste(cv, im1, W / 2, 380, scale=pop_scale(fr - F(b0), 6, 0.6))
        paste(cv, im2, W / 2, 520, scale=pop_scale(fr - F(b0 + 1), 7, 0.4))
        k = fr - F(b0 + 2.5)
        if k >= 0: paste(cv, box, 64 + box.width / 2 - 42, 1230 + 40 * (1 - ease_back(min(k / 7, 1))), alpha=min(k / 4, 1))
        arr = np.asarray(cv.convert("RGB"))
        if j < 3 and i not in (0, 3): arr = whip(arr, fr, b0)                 # incoming half of the whip
        if j >= n - 2 and i not in (2, 5): arr = whip(arr, fr, b0 + 6, 2, 0)  # outgoing half
        emit(arr)

render_piece(0, first_piece)
for i in (1, 2): render_piece(i, clip(PIECES[i][0]))
collection_card(28, "Brushed Gold", clip("gold_sofa")[0])
for i in (3, 4, 5): render_piece(i, clip(PIECES[i][0]))

# ============ CTA: hero shots b48-56 ============
def hero(b0, name, lines, label):
    frs = fit_frames(clip(name), F(b0 + 4) - F(b0)); n = len(frs)
    imgs = [(kin(t, sz, g, maxw=1000), bo, y) for t, sz, g, bo, y in lines]
    for j in range(n):
        fr = F(b0) + j; cv = rgba(frs[j]); cv.alpha_composite(label, (64, 1400))
        cv = rgba(zoom_np(np.asarray(cv.convert("RGB")), 1.0 + 0.05 * j / n, 0.5, 0.4))
        for im, bo, y in imgs: paste(cv, im, W / 2, y, scale=pop_scale(fr - F(b0 + bo), 6, 0.45))
        arr = np.asarray(cv.convert("RGB"))
        if j < 3 and b0 != 48: arr = whip(arr, fr, b0)
        if j >= n - 2 and b0 == 48: arr = whip(arr, fr, b0 + 4, 2, 0)
        emit(arr)
hero(48, "hero_tree", [("EVERY PIECE", 130, False, 0, 380), ("HAS A", 130, False, 1, 530), ("PERSONALITY.", 150, True, 2, 690)], collection_label("The Lounge Collective", "Oak & Cane collection"))
hero(52, "hero_gold", [("YOUR EVENT", 140, False, 0, 420), ("SHOULD TOO.", 160, True, 1, 590)], collection_label("The Lounge Collective", "Brushed Gold collection"))

# ============ Recap card b56-62: six personalities + "Let's curate yours." ============
thumbs = []
for (name, coll, piece, (t1, t2), traits) in PIECES:
    f0 = Image.fromarray(clip(name)[20]); sq = f0.crop((60, 420, 1020, 1380))
    thumbs.append(polaroid(sq, 270, 16, 62, caption=f"The {t2.title()}"))
slots = [(250, 640, -6), (540, 620, 3), (830, 645, -3), (250, 1020, 4), (540, 1000, -4), (830, 1025, 5)]
curate = text_img("Let's curate yours.", SERIF, 108, fill=INK)
wink_s = wink.resize((104, 104), Image.LANCZOS)
cur_x = (W - (curate.width + 24 + wink_s.width)) / 2 + curate.width / 2
wink_x = cur_x + curate.width / 2 + 24 + wink_s.width / 2
for fr in range(F(56), F(62)):
    cv = sunburst(base_cream, fr)
    for i, (x, y, ang) in enumerate(slots):
        k = fr - F(56 + i * 0.5)
        if k >= 0: paste(cv, thumbs[i], x, y - (200 * (1 - ease_back(k / 7)) if k < 7 else 0), angle=ang)
    k = fr - F(59.5)
    if k >= 0:
        paste(cv, curate, cur_x, 1360, scale=pop_scale(k, 7, 0.7))
        ws = pop_scale(k - 4, 7, 0.2)
        if ws: paste(cv, wink_s, wink_x, 1352, scale=ws, angle=10 * math.sin(k / 3.0) * math.exp(-k / 15))
    emit(cv)

# ============ End card b62-72 (existing brand card: logo, Curate your lounge., URL, WhatsApp, IG) ============
frs = src_frames(25.0, 25.0 + 4.9)
for j in range(F(72) - F(62)): emit(frs[min(j, len(frs) - 1)])

enc.stdin.close(); enc.wait()
print("frames", frame_no, "dur", frame_no / FPS)
