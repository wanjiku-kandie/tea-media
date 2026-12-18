"""Build the Plan B soundtrack: re-sequenced source music + synthesized SFX on the beat grid.
Usage: python3 -I audio.py SRC.mp4 OUT.wav
"""
import sys, subprocess, numpy as np, wave
SRC, OUT = sys.argv[1:3]
SR = 48000
BEAT = 29 / 60  # seconds per beat (0.48333 s)
TOTAL_B = 72

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
src = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def S(b): return int(round(b * BEAT * SR))
def seg(b0, b1): return src[S(b0):S(b1)].copy()

def lowpass(x, fc, passes=3):
    a = np.exp(-2 * np.pi * fc / SR); y = x.copy()
    for _ in range(passes):
        out = np.empty_like(y); prev = np.zeros(2, np.float32)
        for i in range(len(y)):  # simple one-pole (short segment only)
            prev = (1 - a) * y[i] + a * prev; out[i] = prev
        y = out
    return y

def xfade_concat(parts, fade=int(0.012 * SR)):
    out = parts[0]
    for p in parts[1:]:
        r = np.linspace(0, 1, fade)[:, None]
        mid = out[-fade:] * (1 - r) + p[:fade] * r
        out = np.concatenate([out[:-fade], mid, p[fade:]])
    return out

# --- music map (our beats <- source beats) ---
p1 = seg(0, 36)                       # hook + 3 categories (as original)
p2 = lowpass(seg(24, 28), 650) * 0.55  # pattern break: filtered, dipped
p3 = seg(28, 40)                       # build + callback (source breakdown lands under callback)
p4 = seg(40, 60)                       # source return = our drop on 'Rent both'
music = xfade_concat([p1, p2, p3, p4])
n_total = S(TOTAL_B)
music = np.pad(music, ((0, max(0, n_total - len(music))), (0, 0)))[:n_total]
# swell on drop (+2 dB) then dip under CTA (-6 dB), fade at end
g = np.ones(n_total, np.float32)
def ramp(b0, b1, v0, v1):
    i0, i1 = S(b0), S(b1); g[i0:i1] = np.linspace(v0, v1, i1 - i0)
ramp(52, 52.2, 1.0, 1.26); g[S(52.2):S(55.5)] = 1.26; ramp(55.5, 56.5, 1.26, 0.5); g[S(56.5):S(62)] = 0.5
ramp(62, 63, 0.5, 0.75); g[S(63):S(69)] = 0.75; ramp(69, 72, 0.75, 0.0)
music *= g[:, None]

# --- SFX synthesis ---
rng = np.random.default_rng(7)
def t_(d): return np.arange(int(d * SR)) / SR
def env(d, att=0.003, dec=0.1):
    t = t_(d); return np.minimum(t / att, 1) * np.exp(-t / dec)
def pop():
    t = t_(0.12); f = 950 * np.exp(-t * 25) + 260
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(0.12, 0.002, 0.035) * 0.9
def tick():
    return np.sin(2 * np.pi * 2300 * t_(0.03)) * env(0.03, 0.001, 0.006) * 0.5
def flick():
    n = rng.standard_normal(int(0.06 * SR)); n = np.diff(n, prepend=0)
    return n * env(0.06, 0.001, 0.012) * 0.25
def boing():
    t = t_(0.5); f = 170 + 90 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 5) + 60 * np.exp(-t * 8)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(0.5, 0.005, 0.18) * 0.8
def whoosh(d=0.38, peak=0.6):
    n = rng.standard_normal(int(d * SR)); t = t_(d)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    y = np.empty_like(n); p = 0.0
    for i in range(len(n)):
        a = 0.97 - 0.6 * shape[i]; p = (1 - a) * n[i] + a * p; y[i] = p
    return y * shape * peak
def scratch():
    t = t_(0.32); f = np.interp(t, [0, 0.09, 0.18, 0.32], [700, 140, 520, 160])
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + rng.standard_normal(len(t)) * 0.35
    return np.tanh(s * 2) * np.minimum(t / 0.01, 1) * np.exp(-t * 4) * 0.5
def dun():
    t = t_(0.7); y = sum(np.sin(2 * np.pi * 73.4 * k * t) / k for k in range(1, 6))
    return np.tanh(y * 1.5) * env(0.7, 0.004, 0.22) * 0.5
def ding():
    t = t_(0.9); return (np.sin(2 * np.pi * 1568 * t) + 0.4 * np.sin(2 * np.pi * 3136 * t)) * env(0.9, 0.002, 0.25) * 0.35
def click():
    n = rng.standard_normal(int(0.012 * SR)); return n * env(0.012, 0.0005, 0.003) * 0.35
def impact():
    t = t_(0.8); f = 110 * np.exp(-t * 6) + 42
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(0.8, 0.002, 0.3)
    n = rng.standard_normal(len(t)) * env(0.8, 0.001, 0.05) * 0.4
    return np.tanh((y + n) * 1.6) * 0.75
def shimmer():
    t = t_(1.2); y = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * (2 + k)) for k, f in enumerate([2093, 2637, 3136, 3951, 4699]))
    return y * np.minimum(t / 0.05, 1) * 0.12
def riser(d):
    t = t_(d); n = rng.standard_normal(len(t)); y = np.empty_like(n); p = 0.0
    for i in range(len(n)):
        a = 0.985 - 0.5 * (t[i] / d); p = (1 - a) * n[i] + a * p; y[i] = p
    return y * (t / d) ** 2 * 0.5

fx = np.zeros(n_total, np.float32)
def put(sound, b, gain=1.0):
    i = S(b); s = sound[: max(0, n_total - i)]; fx[i:i + len(s)] += s * gain

# hook
for b in (0, 1, 3, 3.5, 4): put(tick(), b)
put(pop(), 2, 1.1); put(flick(), 2.5); put(flick(), 3.5); put(boing(), 5, 0.8); put(whoosh(), 5.55)
# categories
for b0 in (6, 16, 26):
    put(pop(), b0 + 0.5, 0.8); put(pop(), b0 + 4.5, 0.8); put(whoosh(0.25, 0.4), b0 + 7.8); put(pop(), b0 + 9, 1.0)
put(shimmer(), 30.5)
# pattern break
put(scratch(), 35.75, 1.1); put(dun(), 37); put(dun(), 38, 1.1)
# build
for j in range(1, 8): put(whoosh(0.2, 0.35), 40 + j - 0.15)
typed = "oak or gold??"
for k in range(len(typed)):
    put(click(), 40.5 + 3.0 * k / len(typed))
put(ding(), 44.3)
put(riser(S(48) / SR - S(45) / SR), 45, 0.6)
# callback
put(scratch(), 47.8, 1.1); put(pop(), 49, 0.8); put(pop(), 50, 0.8); put(pop(), 50.9, 1.2)
# drop
put(impact(), 52, 1.0)
# cta / end
put(pop(), 57, 0.7); put(shimmer(), 62, 1.3)

mix = music + fx[:, None] * 0.55
peak = np.abs(mix).max(); mix = np.tanh(mix / max(peak, 1e-6) * 1.1) * 0.89
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio seconds", len(pcm) / SR)
