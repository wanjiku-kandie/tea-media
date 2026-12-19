"""Tempo, first-beat offset and per-beat energy of a track. Usage: python3 beat.py track.mp3"""
import sys, subprocess, numpy as np
SR = 22050
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32)
hop = 256; win = 1024; n = (len(x) - win) // hop
frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop][:n] * np.hanning(win)
S = np.abs(np.fft.rfft(frames, axis=1))
freqs = np.fft.rfftfreq(win, 1 / SR)
def flux(lo, hi):
    b = S[:, (freqs >= lo) & (freqs < hi)]; b = np.log1p(b * 10)
    d = np.maximum(0, np.diff(b, axis=0)).sum(1); d = np.concatenate([[0], d])
    return (d - d.mean()) / (d.std() + 1e-9)
on = flux(30, 200) + 0.5 * flux(2000, 10000)
fps = SR / hop
best = None
for bpm in np.arange(95, 140, 0.05):
    period = fps * 60 / bpm
    for ph in np.linspace(0, period, 48, endpoint=False):
        idx = (ph + period * np.arange(int((len(on) - ph) / period))).astype(int)
        sc = on[idx].mean()
        if best is None or sc > best[0]: best = (sc, bpm, ph / fps)
sc, bpm, off = best
print(f"tempo {bpm:.2f} BPM, first beat at {off:.3f} s, score {sc:.2f}")
beat = 60 / bpm
rms = []
lo = S[:, (freqs >= 30) & (freqs < 150)].sum(1)
for k in range(int((len(x) / SR - off) / beat)):
    a = int((off + k * beat) * fps); b = int((off + (k + 1) * beat) * fps)
    rms.append(lo[a:b].mean())
rms = np.array(rms); rms /= rms.max()
print("beats", len(rms)); print(" ".join(f"{k}:{v:.2f}" for k, v in enumerate(rms)))
