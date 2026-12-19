"""Alternative soundtrack: an original vidIQ-generated instrumental (120 BPM), arranged on its bar grid.
Track beats (first beat 0.271 s, 119.95 BPM; bars start on beats 31, 35, 39...):
  reel 0-12  <- track 19-31  (soft intro tail under hook + title)
  reel 12-44 <- track 31-63  (groove arrives on "The Oak & Cane Collection")
  reel 44-76 <- track 31-63  (groove again for Brushed Gold + closing lines)
  reel 76-96 <- track 75-95  (lighter section and the track's own ending under recap + end card)
Usage: python3 audio4.py track.mp3 OUT.wav"""
import sys, subprocess, numpy as np, wave
SRC, OUT = sys.argv[1:3]; SR = 48000; BPM = 119.95; OFF = 0.271; BEAT = 60 / BPM
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
src = np.frombuffer(raw, np.float32).reshape(-1, 2)
def S(b, off=OFF): return int(round((off + b * BEAT) * SR))
def seg(b0, b1):
    s = src[S(b0):S(b1)].copy(); n = S(b1) - S(b0)
    return np.pad(s, ((0, max(0, n - len(s))), (0, 0)))[:n]
parts = [seg(19, 31), seg(31, 63), seg(31, 63), seg(75, 95)]
fade = int(0.012 * SR); out = parts[0]
for p in parts[1:]:
    r = np.linspace(0, 1, fade)[:, None]
    out = np.concatenate([out[:-fade], out[-fade:] * (1 - r) + p[:fade] * r, p[fade:]])
n = int(round(96 * BEAT * SR)); out = np.pad(out, ((0, max(0, n - len(out))), (0, 0)))[:n]
out[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))[:, None]
out[-int(1.0 * SR):] *= np.linspace(1, 0, int(1.0 * SR))[:, None]
pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio seconds", len(pcm) / SR)
