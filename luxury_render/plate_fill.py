"""Remove the burned-in label using real footage from the source's split-screen shots ("clean plates").
For each frame: SIFT-match the plate to the frame around the label, fit a RANSAC homography,
warp the plate in, colour-match it and feather it over the label box. Telea inpaint only where the plate can't reach.
Usage: python3 plate_fill.py SRC.mp4 IN_CLIP.mp4 OUT.mp4 half(top|bottom) t0 t1 [preview.png] [--probe]"""
import sys, subprocess, numpy as np, cv2
SRC, IN, OUT, HALF = sys.argv[1:5]; T0, T1 = float(sys.argv[5]), float(sys.argv[6])
PREV = sys.argv[7] if len(sys.argv) > 7 and not sys.argv[7].startswith("--") else None
PROBE = "--probe" in sys.argv
W, H = 1080, 1920
LX0, LX1, LY0, LY1 = 56, 725, 1392, 1561
def frames(path, ss=None, t=None, fps=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", path] + (["-t", str(t)] if t else [])
    cmd += (["-vf", f"fps={fps}"] if fps else []) + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.uint8).reshape(-1, H, W, 3).copy()
# plate candidates and their valid-pixel masks (the product half, minus its own small label, the logo and the centre bar)
plates = frames(SRC, T0, T1 - T0, fps=6)
pm = np.zeros((H, W), np.uint8)
if HALF == "top": pm[0:895] = 255; pm[150:300, 0:480] = 0; pm[100:280, 660:1080] = 0
else: pm[1030:1920] = 255; pm[1050:1180, 0:480] = 0
sift = cv2.SIFT_create(4000)
g = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
pk = [sift.detectAndCompute(g(p), cv2.erode(pm, np.ones((9, 9), np.uint8))) for p in plates]
hole = np.zeros((H, W), np.uint8); hole[LY0 - 6:LY1 + 6, LX0 - 6:LX1 + 6] = 255
fm = np.zeros((H, W), np.uint8); fm[int(__import__("os").environ.get("FM_Y0", "900")):1920] = 255; fm[LY0 - 30:LY1 + 30, LX0 - 30:LX1 + 30] = 0   # where to look for matches in the clip frame
ring = cv2.dilate(hole, np.ones((61, 61), np.uint8)) & ~cv2.dilate(hole, np.ones((9, 9), np.uint8))
feather = cv2.GaussianBlur(cv2.dilate(hole, np.ones((15, 15), np.uint8)).astype(np.float32) / 255, (0, 0), 6)[..., None]
bf = cv2.BFMatcher()
def fill(f):
    """Fill the label box from up to three aligned plates (best first), Telea only for what none of them covers."""
    k, d = sift.detectAndCompute(g(f), fm)
    cands = []
    for i, (pkp, pd) in enumerate(pk):
        if pd is None or d is None: continue
        ms = [m for m, n in bf.knnMatch(pd, d, k=2) if m.distance < 0.72 * n.distance]
        if len(ms) < 12: continue
        a = np.float32([pkp[m.queryIdx].pt for m in ms]); b = np.float32([k[m.trainIdx].pt for m in ms])
        Hm, inl = cv2.findHomography(a, b, cv2.RANSAC, 3.0)
        if Hm is None: continue
        n = int(inl.sum())
        if n >= 25: cands.append((n, i, Hm))
    tel = cv2.inpaint(f, hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
    ff = f.astype(np.float32); acc = np.zeros(f.shape, np.float32); cov = np.zeros((H, W), np.float32)
    best_n = max([c[0] for c in cands], default=0)
    for n, i, Hm in sorted(cands, key=lambda c: -c[0])[:3]:
        warped = cv2.warpPerspective(plates[i], Hm, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
        valid = cv2.erode(cv2.warpPerspective(pm, Hm, (W, H), flags=cv2.INTER_NEAREST), np.ones((7, 7), np.uint8))
        r = (ring > 0) & (valid > 0)
        if r.sum() > 500:
            for c in range(3):
                ms_, ss = warped[..., c][r].mean(), warped[..., c][r].std() + 1e-3; mt, st = ff[..., c][r].mean(), ff[..., c][r].std() + 1e-3
                warped[..., c] = (warped[..., c] - ms_) * (st / ss) + mt
        v = cv2.GaussianBlur((valid > 0).astype(np.float32), (0, 0), 4)
        take = v * (1 - cov)
        acc += warped * take[..., None]; cov += take
    srcimg = acc + tel * (1 - cov)[..., None]
    out = ff * (1 - feather) + srcimg * feather
    return np.clip(out, 0, 255).astype(np.uint8), best_n, float((cov[hole > 0] > 0.5).mean())
clip = frames(IN)
if PROBE:
    o, n, cov = fill(clip[len(clip) // 2]); print(IN, "inliers", n, "coverage", round(cov, 2))
    if PREV: cv2.imwrite(PREV, np.hstack([clip[len(clip) // 2][1150:1800], o[1150:1800]])); sys.exit(0)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
stats = []
for i, f in enumerate(clip):
    o, n, cov = fill(f); stats.append((n, cov)); enc.stdin.write(o.tobytes())
    if PREV and i == 30: cv2.imwrite(PREV, o)
enc.stdin.close(); enc.wait()
print(IN, "frames", len(clip), "min inliers", min(s[0] for s in stats), "mean coverage", round(float(np.mean([s[1] for s in stats])), 2))
