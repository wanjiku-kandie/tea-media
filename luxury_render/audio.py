"""Music-only soundtrack: the source reel's own track re-sequenced on its beat grid (no SFX).
our beats 0-8 <- src 0-8 | 8-36 <- src 8-36 | 36-64 <- src 8-36 (repeat) | 64-68 <- src 36-40 (fill + bass drop-out) | 68-92 <- src 40-64 (groove returns on the closing line)
Usage: python3 -I audio.py SRC.mp4 OUT.wav
"""
import sys, subprocess, numpy as np, wave
SRC, OUT = sys.argv[1:3]; SR = 48000; BEAT = 29 / 60
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
src = np.frombuffer(raw, np.float32).reshape(-1, 2)
def S(b): return int(round(b * BEAT * SR))
def seg(b0, b1):
    s = src[S(b0):S(b1)].copy()
    return np.pad(s, ((0, S(b1) - S(b0) - len(s)), (0, 0)))
parts = [seg(0, 36), seg(8, 36), seg(36, 40), seg(40, 64)]
fade = int(0.010 * SR); out = parts[0]
for p in parts[1:]:
    r = np.linspace(0, 1, fade)[:, None]
    out = np.concatenate([out[:-fade], out[-fade:] * (1 - r) + p[:fade] * r, p[fade:]])
n = S(92); out = np.pad(out, ((0, max(0, n - len(out))), (0, 0)))[:n]
out[-S(2.0):] *= np.linspace(1, 0, S(2.0))[:, None]
pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio seconds", len(pcm) / SR)
