"""Plan B renderer: The Lounge Collective 'Pick a Side' meme re-cut (existing footage only).
Usage: python3 -I render.py SRC.mp4 CLIPDIR FONTDIR OUT_VIDEO.mp4 [preview_frames_dir]
Builds every frame in PIL/numpy on a 124 BPM grid (1 beat = 14.5 frames) and pipes to ffmpeg.
"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, CLIPS, FONTS, OUT = sys.argv[1:5]
PREVIEW = sys.argv[5] if len(sys.argv) > 5 else None
W, H, FPS = 1080, 1920, 30
BEAT = 14.5  # frames per beat (2 beats = 29 frames = original reel's cut grid)

def F(b): return int(round(b * BEAT))

CREAM = (240, 236, 230)
SAND = (229, 221, 207)
INK = (20, 19, 18)
GOLD = (201, 161, 91)
CHAR = (30, 28, 26)

def font(name, size): return ImageFont.truetype(os.path.join(FONTS, name), size)
BLACK = "Poppins-Black.ttf"; XB = "Poppins-ExtraBold.ttf"; SEMI = "Poppins-SemiBold.ttf"; MED = "Poppins-Medium.ttf"
SERIF = "InstrumentSerif-Italic.ttf"

# ---------- video IO ----------
def read_frames(path, start=None, dur=None, n=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None: cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None: cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return arr[:n] if n else arr

def src_frames(t0, t1): return read_frames(SRC, t0, t1 - t0)
def clip(name): return read_frames(os.path.join(CLIPS, name + ".mp4"))

# ---------- graphics helpers ----------
_cache = {}
def text_img(text, fname, size, fill=(255, 255, 255), stroke=0, stroke_fill=INK, tracking=0):
    key = (text, fname, size, fill, stroke, stroke_fill, tracking)
    if key in _cache: return _cache[key]
    f = font(fname, size)
    if tracking:
        widths = [f.getlength(c) + tracking for c in text]
        wtot = int(sum(widths)) + 2 * stroke + 10
    else:
        wtot = int(f.getlength(text)) + 2 * stroke + 10
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (wtot, asc + desc + 2 * stroke + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tracking:
        x = stroke + 5
        for c, wc in zip(text, widths):
            d.text((x, stroke + 5), c, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill); x += wc
    else:
        d.text((stroke + 5, stroke + 5), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    im = im.crop(im.getbbox())
    _cache[key] = im
    return im

def ease_back(x):  # overshoot pop 0..1
    x = min(max(x, 0.0), 1.0); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def pop_scale(fr_since, frames=7, start=0.55):
    if fr_since < 0: return None
    return start + (1 - start) * ease_back(fr_since / frames)

def paste(canvas, im, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    if scale is None or scale <= 0.01 or alpha <= 0: return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if angle: im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def rays(color_bg, color_ray, n=24, size=2400):
    im = Image.new("RGB", (size, size), color_bg); d = ImageDraw.Draw(im); c = size / 2
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = a0 + math.pi / n
        d.polygon([(c, c), (c + size * math.cos(a0), c + size * math.sin(a0)), (c + size * math.cos(a1), c + size * math.sin(a1))], fill=color_ray)
    return im

def sunburst_frame(base, fr, speed=0.12, cy=760):
    im = base.rotate(fr * speed, resample=Image.BILINEAR)
    s = base.width; x0 = int(s / 2 - W / 2); y0 = int(s / 2 - cy)
    return im.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")

def rounded_box(w, h, r, fill, outline=None, ow=0):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=ow)
    return im

def shadowed(im, blur=18, off=(0, 14), op=110):
    pad = blur * 3
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, op)); sh.putalpha(im.getchannel("A").point(lambda v: op if v else 0))
    out.alpha_composite(sh, (pad + off[0], pad + off[1])); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad)); return out

def polaroid(photo, w, border=22, bottom=80):
    ph = photo.resize((w, int(photo.height * w / photo.width)), Image.LANCZOS).convert("RGBA")
    card = Image.new("RGBA", (w + 2 * border, ph.height + border + bottom), (252, 250, 246, 255))
    card.alpha_composite(ph, (border, border)); return shadowed(card)

def serif_box(lines, size=66, pad=(34, 22), lh=1.12):
    f = font(SERIF, size); asc, desc = f.getmetrics()
    tw = max(int(f.getlength(l)) for l in lines); th = int(size * lh) * len(lines)
    im = Image.new("RGBA", (tw + 2 * pad[0], th + 2 * pad[1] + 8), CREAM + (255,))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((pad[0], pad[1] + i * int(size * lh)), l, font=f, fill=INK)
    return shadowed(im, blur=14, off=(0, 8), op=70)

def chip(num, label, h=96):
    f_n = font(SEMI, int(h * 0.62)); f_l = font(SERIF, int(h * 0.62))
    sq = h; lw = int(f_l.getlength(label)) + int(h * 0.7)
    im = Image.new("RGBA", (sq + lw, h), CREAM + (255,)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, sq, h), fill=INK)
    d.text((sq / 2, h / 2 + 2), num, font=f_n, fill=CREAM, anchor="mm")
    d.text((sq + h * 0.35, h / 2 + 4), label, font=f_l, fill=INK, anchor="lm")
    return im

def pill(text):
    f = font(SEMI, 34); w = int(f.getlength(text)) + 64
    im = rounded_box(w, 70, 35, CREAM + (240,)); ImageDraw.Draw(im).text((w / 2, 37), text, font=f, fill=INK, anchor="mm")
    return shadowed(im, blur=10, off=(0, 5), op=60)
PILL = None

def barcode_band(w, h, label_img):
    im = Image.new("RGBA", (w, h), CREAM + (255,)); d = ImageDraw.Draw(im)
    gap = label_img.width + 80; x0 = (w - gap) // 2
    for x in list(range(40, x0, 9)) + list(range(x0 + gap, w - 40, 9)):
        d.rectangle((x, h * 0.3, x + 3, h * 0.7), fill=INK)
    im.alpha_composite(label_img, ((w - label_img.width) // 2, (h - label_img.height) // 2))
    return im

def search_bar(typed, cursor_on):
    w, h = 900, 112; im = rounded_box(w, h, 56, (255, 255, 255, 255), outline=GOLD + (255,), ow=5)
    d = ImageDraw.Draw(im); cx, cy = 62, 54
    d.ellipse((cx - 20, cy - 20, cx + 14, cy + 14), outline=INK, width=6); d.line((cx + 10, cy + 10, cx + 26, cy + 26), fill=INK, width=7)
    f = font(MED, 48); d.text((110, cy + 2), typed, font=f, fill=INK, anchor="lm")
    if cursor_on:
        x = 112 + f.getlength(typed); d.rectangle((x + 4, cy - 26, x + 8, cy + 26), fill=INK)
    return shadowed(im, blur=12, off=(0, 6), op=70)

def result_pill(text):
    f = font(SEMI, 38); w = int(f.getlength(text)) + 60
    im = rounded_box(w, 72, 14, INK + (255,)); ImageDraw.Draw(im).text((w / 2, 37), text, font=f, fill=(255, 255, 255), anchor="mm")
    return im

def kin(text, size=150, gold=False):
    return text_img(text, BLACK, size, fill=GOLD if gold else (255, 255, 255), stroke=max(6, size // 18))

def zoom_np(frame, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-3: return frame
    im = Image.fromarray(frame); w2, h2 = W / z, H / z
    x0 = (W - w2) * cx; y0 = (H - h2) * cy
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w2, y0 + h2)))

def hblur(frame, amt):
    if amt < 1: return frame
    acc = np.zeros(frame.shape, np.float32); k = int(amt); n = 0
    for s in range(-k, k + 1, max(1, k // 8)):
        acc += np.roll(frame, s, axis=1); n += 1
    return (acc / n).astype(np.uint8)

# ---------- output ----------
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
frame_no = 0
def emit(img):
    global frame_no
    if isinstance(img, Image.Image): img = np.asarray(img.convert("RGB"))
    enc.stdin.write(np.ascontiguousarray(img).tobytes())
    if PREVIEW and frame_no % 15 == 0:
        Image.fromarray(img).resize((270, 480)).save(os.path.join(PREVIEW, f"p_{frame_no:04d}.jpg"), quality=80)
    frame_no += 1

def rgba(arr): return Image.fromarray(arr).convert("RGBA")

PILL = pill("Oak & Cane or Brushed Gold?")
def add_pill(cv): cv.alpha_composite(PILL, ((W - PILL.width) // 2, 286))

# ================= SCENE 1: HOOK (b0-6) =================
cut0 = Image.fromarray(src_frames(0.5, 0.54)[0]); cut1 = Image.fromarray(src_frames(1.5, 1.54)[0])
arm_photo = cut0.crop((60, 380, 1020, 1180)); swiv_photo = cut1.crop((190, 1215, 890, 1815))
pol_arm = polaroid(arm_photo, 400); pol_swi = polaroid(swiv_photo, 360)
base_cream = rays(CREAM, SAND)
oak0 = clip("oak_sofa")
words = [("WHAT", 0, 128, False, 0), ("YOUR", 1, 128, False, 0), ("LOUNGE", 2, 210, True, 1),
         ("PICK", 3, 128, False, 2), ("SAYS", 3.5, 128, False, 2), ("ABOUT YOU", 4, 118, False, 3), ("?", 5, 200, True, 3)]
rows_y = [450, 640, 830, 1000]
def row_layout():
    pos = {}
    rows = {}
    for t, b, s, g, r in words: rows.setdefault(r, []).append((t, s, g))
    for r, items in rows.items():
        imgs = [kin(t, s, g) for t, s, g in items]; gap = 36
        tot = sum(i.width for i in imgs) + gap * (len(imgs) - 1); x = (W - tot) / 2
        for (t, s, g), im in zip(items, imgs): pos[t] = (x + im.width / 2, rows_y[r]); x += im.width + gap
    return pos
POS = row_layout()
q_img = kin("?", 230, True)
for fr in range(F(0), F(6)):
    cv = sunburst_frame(base_cream, fr)
    for t, b, s, g, r in words:
        if t == "?":
            sc = pop_scale(fr - F(b), 8, 0.2)
            if sc: paste(cv, kin(t, s, g), POS[t][0], POS[t][1] - 10, scale=sc, angle=10 * math.sin((fr - F(b)) / 2.5))
            continue
        sc = pop_scale(fr - F(b))
        if sc: paste(cv, kin(t, s, g), *POS[t], scale=sc)
    for pol, b, x, ang in ((pol_arm, 2.5, 330, -7), (pol_swi, 3.5, 760, 6)):
        k = fr - F(b)
        if k >= 0:
            yy = 1450 - 260 * (1 - ease_back(k / 8)) if k < 8 else 1450
            paste(cv, pol, x, yy, angle=ang)
    # circle-wipe into scene 2 over last ~6 frames
    k = fr - F(5.6)
    if k >= 0:
        rad = int(40 + (k / (F(6) - F(5.6))) ** 2 * 1150)
        nxt = rgba(oak0[0]); mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((W / 2 - rad, 960 - rad, W / 2 + rad, 960 + rad), fill=255)
        cv.paste(nxt, (0, 0), mask)
    emit(cv)

# ================= SCENES 2-4: CATEGORIES =================
cats = [("oak_sofa", "gold_sofa", "Sofa", ["Sunday brunch.", "Linen shirt. No rush."], ["Arrives late.", "Everyone looks."], 6),
        ("oak_arm", "gold_arm", "Armchair", ["Reads the terms", "& conditions."], ["Main character.", "No notes."], 16),
        ("oak_table", "gold_table", "Coffee table", ["Grounded. Calm.", "Hydrated."], ["Reflects the sky AND", "your ambitions."], 26)]
chip1 = chip("1", "Oak & Cane", 84); chip2 = chip("2", "Brushed Gold", 84)
for oak_name, gold_name, label, l1, l2, b0 in cats:
    oak = oak0 if oak_name == "oak_sofa" else clip(oak_name); gold = clip(gold_name)
    for frames, lines, bs in ((oak, l1, b0), (gold, l2, b0 + 4)):
        box = serif_box(lines); n = F(bs + 4) - F(bs)
        for i in range(n):
            fr = F(bs) + i; z = 1.0 + 0.06 * i / n
            cv = rgba(zoom_np(frames[min(i, len(frames) - 1)], z, 0.5, 0.45))
            add_pill(cv)
            k = fr - F(bs + 0.5)
            if k >= 0:
                e = ease_back(min(k / 7, 1)); a = min(k / 4, 1)
                paste(cv, box, 64 + box.width / 2 - 40, 1250 + 50 * (1 - e) - 20, alpha=a)
            emit(cv)
    # split (2 beats): own split, band label -> "1 or 2?"
    lab_img = text_img(label, SEMI, 64, fill=INK); q12 = text_img("1 or 2?", BLACK, 76, fill=INK)
    band_a = barcode_band(W, 150, lab_img)
    off_o = len(oak) // 3; off_g = len(gold) // 3
    for i in range(F(b0 + 10) - F(b0 + 8)):
        fr = F(b0 + 8) + i
        top = oak[min(off_o + i, len(oak) - 1)][330:330 + 885]; bot = gold[min(off_g + i, len(gold) - 1)][380:380 + 885]
        arr = np.concatenate([top, np.zeros((150, W, 3), np.uint8), bot], 0)
        cv = rgba(arr)
        k = fr - F(b0 + 9)
        if k < 0: cv.alpha_composite(band_a, (0, 885))
        else:
            band_b = barcode_band(W, 150, Image.new("RGBA", (q12.width, q12.height)))
            cv.alpha_composite(band_b, (0, 885)); paste(cv, q12, W / 2, 885 + 75, scale=pop_scale(k, 6, 0.5))
        cv.alpha_composite(chip1, (48, 400)); cv.alpha_composite(chip2, (48, 885 + 150 + 40))
        add_pill(cv)
        emit(cv)

# ================= SCENE 5: PATTERN BREAK (b36-40) =================
base_dark = rays(CHAR, (44, 39, 33))
gold_ph = Image.fromarray(src_frames(18.75, 18.79)[0]).crop((300, 620, 1080, 1400))
def break_card(fr, photo, z, shake, word_imgs):
    cv = sunburst_frame(base_dark, fr, 0.08, 800)
    w2 = photo.width / z; x0 = (photo.width - w2) / 2
    ph = photo.resize((760, 760), Image.BICUBIC, box=(x0, x0 * photo.height / photo.width, x0 + w2, (x0 + w2) * photo.height / photo.width))
    paste(cv, polaroid(ph, 760, 26, 90), W / 2 + shake, 800 + shake * 0.6, angle=-2.5)
    for im, sc, y in word_imgs: paste(cv, im, W / 2, y, scale=sc)
    return cv
for fr in range(F(36), F(40)):
    z = 1.0 if fr < F(37) else (1.3 if fr < F(38) else 1.75)
    shake = 0
    for bb in (37, 38):
        if 0 <= fr - F(bb) < 4: shake = [14, -10, 6, -3][fr - F(bb)]
    wi = [(kin("WAIT…", 150), pop_scale(fr - F(36.3)), 1400)]
    if fr >= F(38): wi.append((kin("WHAT?", 170, True), pop_scale(fr - F(38)), 1570))
    emit(break_card(fr, gold_ph, z, shake, wi))

# ================= SCENE 6: BUILD (b40-48) =================
build_src = [15.6, 17.55, 16.6, 18.6, 7.95, 12.8, 4.05, 5.1]
typed_full = "oak or gold??"
for j, t0 in enumerate(build_src):
    frs = src_frames(t0, t0 + 0.6); bs = 40 + j; n = F(bs + 1) - F(bs)
    for i in range(n):
        fr = F(bs) + i; f = frs[min(i, len(frs) - 1)]
        if j > 0 and i < 3: f = hblur(f, [70, 40, 16][i])
        if j < 7 and i >= n - 2: f = hblur(f, [30, 70][i - (n - 2)])
        if j >= 6: f = zoom_np(f, 1.0 + 0.04 * i / n)
        cv = rgba(f); add_pill(cv)
        tp = (fr - F(40.5)) / (F(43.5) - F(40.5)); nch = int(max(0, min(1, tp)) * len(typed_full)) if tp >= 0 else 0
        paste(cv, search_bar(typed_full[:nch], (fr // 8) % 2 == 0 or nch < len(typed_full)), W / 2, 1180)
        k = fr - F(44.3)
        if k >= 0: paste(cv, result_pill("1 result found"), W / 2, 1300, scale=pop_scale(k, 6, 0.6))
        emit(cv)

# ================= SCENE 7: CALLBACK (b48-52) =================
oak_ph = Image.fromarray(src_frames(8.2, 8.24)[0]).crop((150, 560, 930, 1340))
seq = [("WAIT…", 48, False, 160), ("YOU CAN", 49, False, 160), ("RENT", 50, False, 190), ("BOTH?", 50.9, True, 240)]
for fr in range(F(48), F(52)):
    z = 1.0 if fr < F(49) else (1.3 if fr < F(50) else 1.75)
    shake = 0
    for bb in (49, 50, 50.9):
        if 0 <= fr - F(bb) < 4: shake = [14, -10, 6, -3][fr - F(bb)]
    cur = [s for s in seq if fr >= F(s[1])][-1]
    wi = [(kin(cur[0], cur[3], cur[2]), pop_scale(fr - F(cur[1]), 6, 0.4), 1460)]
    emit(break_card(fr, oak_ph, z, shake, wi))

# ================= SCENE 8: DROP (b52-56) =================
frs = src_frames(19.37, 19.37 + 2.1); n = F(56) - F(52)
for i in range(n):
    emit(zoom_np(frs[min(i, len(frs) - 1)], 1.0 + 0.04 * i / n))

# ================= SCENE 9: CTA (b56-62) =================
frs = src_frames(21.3, 21.3 + 3.0); tag = serif_box(["Tag the friend who'd", "pick the other one."], size=56)
for i in range(F(62) - F(56)):
    fr = F(56) + i; cv = rgba(frs[min(i, len(frs) - 1)])
    k = fr - F(57)
    if k >= 0: paste(cv, tag, W / 2, 1480 + 40 * (1 - ease_back(min(k / 7, 1))), alpha=min(k / 4, 1))
    emit(cv)

# ================= SCENE 10: END CARD (b62-72) =================
frs = src_frames(25.0, 25.0 + 4.9)
for i in range(F(72) - F(62)):
    emit(frs[min(i, len(frs) - 1)])

enc.stdin.close(); enc.wait()
print("frames", frame_no, "dur", frame_no / FPS)
