"""Label removal for the Planner armchair: two-region membrane fill.
The cushion's left edge is found just above and just below the label in every frame (smoothed over time);
inside the label the cushion side is filled only from cushion pixels and the carpet/wood side only from those,
with a soft edge between them, plus faint real fabric grain. Nothing foreign is pasted in, so no rectangle or ghost.
Usage: python3 seg_fill.py IN_CLIP.mp4 OUT(.mp4 | prefix) [--frames=0,15]"""
import sys, subprocess, numpy as np, cv2
IN, OUT = sys.argv[1:3]
FR = next((a.split("=")[1] for a in sys.argv if a.startswith("--frames=")), None)
FR = [int(x) for x in FR.split(",")] if FR else None
W, H = 1080, 1920
X0, X1, Y0, Y1 = 50, 721, 1396, 1557
BX0, BX1, BY0, BY1 = 0, 800, 1330, 1640
THR = 125
def frames(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, H, W, 3)
def membrane(vals, known, levels=((8, 500), (4, 250), (2, 120), (1, 80))):
    h, w = known.shape; x = None
    for s, it in levels:
        hs, ws = h // s, w // s
        kv = cv2.resize(vals * known[..., None], (ws, hs), interpolation=cv2.INTER_AREA).reshape(hs, ws, -1)
        kk = cv2.resize(known.astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA)
        k = kk > 0.99 if s > 1 else known; xk = kv / np.maximum(kk, 1e-3)[..., None]
        x = (np.broadcast_to(xk[k].mean(0), xk.shape).copy() if x is None
             else cv2.resize(x, (ws, hs), interpolation=cv2.INTER_LINEAR).reshape(hs, ws, -1))
        x[k] = xk[k]
        for _ in range(it):
            x = 0.25 * (np.roll(x, 1, 0) + np.roll(x, -1, 0) + np.roll(x, 1, 1) + np.roll(x, -1, 1))
            x[0], x[-1], x[:, 0], x[:, -1] = x[1], x[-2], x[:, 1], x[:, -2]
            x[k] = xk[k]
    return x
def first_bright(row):
    b = row > THR
    run = np.convolve(b.astype(int), np.ones(20, int), "valid") == 20
    i = np.argmax(run) if run.any() else len(row)
    return X0 + i
clip = frames(IN); N = len(clip)
gray = lambda f: cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
def cushion_start_top(row):
    # the white arm can sit above the label's left end, so the cushion starts after the LAST dark (carpet) pixel in the left part
    d = np.nonzero(row[:400 - X0] <= THR)[0]
    return X0 + (d[-1] + 1 if len(d) else 0)
xa = np.array([cushion_start_top(gray(f)[Y0 - 7:Y0 - 2, X0:X1].mean(0)) for f in clip], float)
xb = np.array([first_bright(gray(f)[Y1 + 2:Y1 + 7, X0:X1].mean(0)) for f in clip], float)
k = np.ones(7) / 7; pad = lambda a: np.pad(a, 3, mode="edge")
xa = np.convolve(pad(xa), k, "valid"); xb = np.convolve(pad(xb), k, "valid")
hb = np.zeros((BY1 - BY0, BX1 - BX0), bool); hb[Y0 - BY0:Y1 - BY0, X0 - BX0:X1 - BX0] = True
yy, xx = np.mgrid[BY0:BY1, BX0:BX1].astype(np.float32)
mfull = cv2.GaussianBlur(hb.astype(np.float32), (0, 0), 1.0)[..., None]
prev_grain = None
def fill(t):
    global prev_grain
    f = clip[t].astype(np.float32); b = f[BY0:BY1, BX0:BX1]
    gb = gray(clip[t])[BY0:BY1, BX0:BX1]
    # cushion side of the edge line (from (xa, Y0) to (xb, Y1)); outside the label rows the line is clamped
    u = np.clip((yy - Y0) / (Y1 - Y0), 0, 1)
    ex = xa[t] + (xb[t] - xa[t]) * u
    cush = np.clip((xx - ex) / 3 + 0.5, 0, 1)                        # soft 3 px edge
    known = ~hb
    kc = known & (gb > THR); ko = known & (gb <= THR)
    fc = membrane(b, kc) if kc.any() else b
    fo = membrane(b, ko) if ko.any() else fc
    base = fo * (1 - cush[..., None]) + fc * cush[..., None]
    diff = np.where(known[..., None], b - base, 0)                    # match every border pixel exactly, spread smoothly inward
    base = base + membrane(diff, known)
    hh = Y1 - Y0; src = f[Y1 + 4:Y1 + 4 + hh, X0:X1][::-1]
    grain = np.clip(src - cv2.GaussianBlur(src, (0, 0), 3), -10, 10) * 0.7
    if prev_grain is not None: grain = 0.6 * grain + 0.4 * prev_grain
    prev_grain = grain
    g = np.zeros_like(b); g[Y0 - BY0:Y1 - BY0, X0 - BX0:X1 - BX0] = grain
    edge = cv2.GaussianBlur(hb.astype(np.float32), (0, 0), 6)[..., None]
    patch = base + g * edge * cush[..., None]
    out = f.copy(); out[BY0:BY1, BX0:BX1] = b * (1 - mfull) + patch * mfull
    return np.clip(out, 0, 255).astype(np.uint8)
if FR:
    print("edge top", xa[FR].round().tolist(), "bottom", xb[FR].round().tolist())
    for t in range(max(FR) + 1):
        o = fill(t)
        if t in FR: cv2.imwrite(f"{OUT}_{t}.png", o)
    sys.exit(0)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for t in range(N): enc.stdin.write(fill(t).tobytes())
enc.stdin.close(); enc.wait(); print("done", N)
