"""Paint out the burned-in "1 Oak & Cane" / "2 Brushed Gold" labels from a clip.
Fill = OpenCV Telea inpaint (smooth structure) + high-frequency texture borrowed from the strip
just below the label (mirrored), so carpet and fabric grain continue through the fill.
Usage: python3 delabel.py IN.mp4 OUT.mp4 [preview.png]"""
import sys, subprocess, numpy as np, cv2
IN, OUT = sys.argv[1:3]; PREV = sys.argv[3] if len(sys.argv) > 3 else None
W, H = 1080, 1920
X0, X1, Y0, Y1 = 0, 860, 1250, 1720                     # working crop around the label
LX0, LX1, LY0, LY1 = 64 - 8, 717 + 8, 1400 - 8, 1553 + 8  # label box (+margin), frame coords
m = np.zeros((Y1 - Y0, X1 - X0), np.uint8); m[LY0 - Y0:LY1 - Y0, LX0 - X0:LX1 - X0] = 255
feather = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 3)[..., None]
feather = np.maximum(feather, m[..., None] / 255.0)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", IN, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
h = LY1 - LY0
prev_fill = None
for i, f in enumerate(fr):
    crop = f[Y0:Y1, X0:X1]
    smooth = cv2.inpaint(crop, m, 11, cv2.INPAINT_TELEA).astype(np.float32)
    # texture: mirrored strip below the label, high-pass only
    below = f[LY1:LY1 + h, LX0:LX1][::-1].astype(np.float32)
    hp = below - cv2.GaussianBlur(below, (0, 0), 4)
    tex = np.zeros_like(smooth); tex[LY0 - Y0:LY1 - Y0, LX0 - X0:LX1 - X0] = hp * 0.85
    fill = smooth + tex
    if prev_fill is not None: fill = fill * 0.7 + prev_fill * 0.3   # damp frame-to-frame shimmer
    prev_fill = fill
    out = crop.astype(np.float32) * (1 - feather) + fill * feather
    f[Y0:Y1, X0:X1] = np.clip(out, 0, 255).astype(np.uint8)
    enc.stdin.write(f.tobytes())
    if PREV and i == 30: cv2.imwrite(PREV, f)
enc.stdin.close(); enc.wait(); print("ok", IN, len(fr))
