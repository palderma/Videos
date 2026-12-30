#!/usr/bin/env python3
"""Sound for «طبقات الجلد»: Moov VO (آلاء) + music-05 bed ducked under the voice + synthesised SFX
whose times are read straight from the kf scene graph (layer names), so picture and sound never drift.
python3 audio.py [out.wav]"""
import sys, os, subprocess, numpy as np
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene as S

SR = 48000
TOT = S.TOTAL
N = int(TOT * SR)
rng = np.random.default_rng(9)
L = np.zeros(N); R = np.zeros(N)

def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def hp(x, f): return sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def put(sig, t, g=1.0, pan=0.0, buf=None):
    i = int(t * SR); n = min(len(sig), N - i)
    if n <= 0 or i < 0: return
    a, b = (L, R) if buf is None else buf
    a[i:i + n] += sig[:n] * g * (1 - max(pan, 0)); b[i:i + n] += sig[:n] * g * (1 + min(pan, 0))
def q(d): return np.arange(int(d * SR)) / SR
def load(path, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    return x.reshape(-1, ch) if ch > 1 else x

# ------------------------------------------------------------------ SFX palette (soft, glassy, never loud)
def thud(f=70):
    t = q(0.5); return np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t / 0.12) * np.minimum(1, t / 0.004) + lp(rng.normal(0, 1, len(t)), 400) * np.exp(-t / 0.03) * 0.3
def chime(f, d=1.2):
    t = q(d); s = sum(np.sin(2 * np.pi * f * m * t) * a * np.exp(-t / (d / (1 + m))) for m, a in ((1, 1), (2.01, .35), (3.02, .15)))
    return s * np.minimum(1, t / 0.006)
def pop(f=900):
    t = q(0.18); return np.sin(2 * np.pi * f * t * (1 + 2.5 * t)) * np.exp(-t / 0.035) * np.minimum(1, t / 0.002)
def bubble():
    t = q(0.09); f0 = rng.uniform(900, 1600); return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 3 * t / 0.09)) / SR) * np.exp(-t / 0.025)
def drip():
    t = q(0.12); f0 = rng.uniform(650, 900); return np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.6 * t / 0.12)) / SR) * np.exp(-t / 0.03)
def air(d, lo=1500, hi=9000, shape=1.5):
    t = q(d); return bp(rng.normal(0, 1, len(t)), lo, hi) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** shape
def wub(f=110, d=0.9):
    t = q(d); return np.sin(2 * np.pi * f * t * (1 + 0.6 * t)) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
def riser(d, f0=300, f1=1400):
    t = q(d); f = f0 + (f1 - f0) * (t / d) ** 2
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + bp(rng.normal(0, 1, len(t)), 2000, 8000) * 0.6) * (t / d) ** 2
WH = load("/mnt/project-files/style-guide/assets/sfx/whoosh-dig_whoosh_06.wav"); WH = lp(WH, 6000) / np.abs(WH).max()

def norm(x): return x / (np.abs(x).max() + 1e-9)

# ------------------------------------------------------------------ events from the scene graph
C = S.build()
def layers(comp, key):
    out = []
    for Ly in comp.layers:
        if key in Ly.name: out.append(Ly)
        if Ly.kind == "precomp": out += layers(Ly.kw["comp"], key)
    return out
def first_key_t(p, default):
    return p[0].t if isinstance(p, list) and p and hasattr(p[0], "t") else default

# hook: layers drop in, then the top->bottom light ripple
for t0 in (0.30, 0.62, 0.94): put(norm(thud(64)), t0 + 0.45, 0.30)
put(norm(air(0.9, 600, 5000)), 0.0, 0.10)
for i in range(4): put(norm(chime(1046 * 2 ** (-i * 2 / 12) * 1.0, 1.0)), 2.15 + i * 0.22 + 0.1, 0.08, pan=0.0)
# scene changes: soft whoosh
for t in (S.SC["l1"], S.SC["l2"], S.SC["l3"], S.SC["l4"], S.SC["plan"], S.SC["save"]):
    put(WH, t - 0.12, 0.16)
# 01 surface: light sweep air + bubbles + glints
put(norm(air(1.5, 2500, 11000, 1.2)), S.SC["l1"] + 0.75, 0.14)
for Ly in layers(C, "السطح - فقاعة"): put(norm(bubble()), Ly.inp + 0.15, 0.07, pan=(Ly.pos[0].v[0] - 540) / 900)
for j, Ly in enumerate(layers(C, "السطح - لمعة")): put(norm(chime(2093 + j * 300, 0.8)), Ly.inp + 0.1, 0.05)
# 02 hydration: drops land + ripples, shimmer of moisture points
for Ly in layers(C, "الترطيب - قطرة"): put(norm(drip()), Ly.inp + 0.55, 0.16, pan=(Ly.pos[0].v[0] - 540) / 900)
put(norm(air(2.2, 5000, 12000, 2)), S.SC["l2"] + 1.2, 0.06)
# 03 collagen: converging energy waves, focus chimes, strands
for Ly in layers(C, "التحفيز - موجة"):
    if Ly.name.endswith(".1") or Ly.name.endswith(".2") or Ly.name.endswith(".3"):
        if "موجة 2." in Ly.name: put(norm(wub(100, 0.95)), Ly.inp, 0.12)
for j, Ly in enumerate(layers(C, "التحفيز - نقطة تركيز")): put(norm(chime(784 * (1, 1.26, 1.5)[j], 1.4)), Ly.inp + 0.1, 0.07)
put(norm(air(1.4, 1200, 6000, 1.0)), S.SC["l3"] + 1.7, 0.07)
# 04 support: lobules plump (soft low pops), chevrons rise
for j, Ly in enumerate(layers(C, "الدعم - فص")):
    if j % 3 == 0: put(norm(pop(300 + j * 6)), Ly.inp + 0.1, 0.07)
for Ly in layers(C, "الدعم - سهم 2."): put(norm(riser(0.9, 250, 700)), Ly.inp, 0.05)
# pills: tiny glass ticks
for Ly in layers(C, "كبسولة"): put(norm(pop(1400)), Ly.inp + 0.1, 0.05)
# plan: columns light up, scan, checks
for Ly in layers(C, "مضيئة - توهج"): put(norm(chime(1318, 0.9)), Ly.inp + 0.1, 0.045)
put(WH, S.VO[6] + 2.45, 0.10)
for Ly in layers(C, "علامة صح"): put(norm(pop(1100)), Ly.inp + 0.1, 0.09)
# save: bookmark fills
put(norm(pop(880)), S.VO[7] + 0.1, 0.16); put(norm(chime(1568, 1.2)), S.VO[7] + 0.15, 0.06)
# logo: circle wipe + rosette shimmer
put(WH, S.SC["logo"] - 0.1, 0.22)
OS = S.SC["logo"] + 0.55                      # outro clip start: rosette spins in, wordmark at ~1 s
put(norm(air(1.2, 4000, 12000, 1.0)), OS, 0.08)
for j, f in enumerate((523, 659, 784, 1046)): put(norm(chime(f, 2.4)), OS + 0.55 + j * 0.09, 0.05)
put(norm(air(1.0, 5000, 12000, 1.5)), OS + 0.9, 0.05)

sfx = np.stack([L, R], 1)

# ------------------------------------------------------------------ voice
VL = np.zeros(N)
for k, t in S.VO.items():
    v = load(os.path.join(HERE, "vo", "%02d.mp3" % k))
    v = hp(v, 85)
    n = min(len(v), N - int(t * SR)); VL[int(t * SR): int(t * SR) + n] += v[:n]
# gentle compression (soft knee on a slow envelope)
env = np.sqrt(np.maximum(lp(VL ** 2, 12), 0) + 1e-9)
thr = np.percentile(env[env > 1e-3], 70)
gain = np.where(env > thr, (thr / env) ** 0.35, 1.0)
VL = VL * gain
voice = np.stack([VL, VL], 1)

# ------------------------------------------------------------------ music: music-05 bed, ducked under the voice
M = load("/mnt/project-files/style-guide/assets/music/music-05.mp3", 2)[:N]
if len(M) < N: M = np.vstack([M, np.zeros((N - len(M), 2))])
act = (np.abs(VL) > 0.01).astype(float)
act = np.convolve(act, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same") > 0.02
duck = lp(np.where(act, 0.42, 1.0), 3.0)            # ~-7.5 dB under speech, smooth
t = np.arange(N) / SR
fade = np.minimum(1, t / 0.8) * np.clip((TOT - t) / 3.2, 0, 1) ** 1.3
lift = 1 + 0.25 * np.clip((t - S.SC["logo"]) / 0.8, 0, 1) * (t < TOT)   # bloom on the logo
M = M * (duck * fade * lift)[:, None]

def lufs_scale(x, target):
    return x  # placeholder: final loudnorm handles the master
mix_dir = os.path.join(HERE, "work"); os.makedirs(mix_dir, exist_ok=True)
for nm, x in (("voice", voice), ("music", M), ("sfx", sfx)):
    open(os.path.join(mix_dir, nm + ".f32"), "wb").write(x.astype(np.float32).tobytes())
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(mix_dir, "audio.wav")
fc = ("[0:a]loudnorm=I=-16:TP=-2:LRA=7,volume=1.0[v];[1:a]loudnorm=I=-25.5:TP=-6:LRA=11[m];[2:a]volume=0.9[s];"
      "[v][m][s]amix=inputs=3:normalize=0,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[o]")
args = ["ffmpeg", "-v", "error", "-y"]
for nm in ("voice", "music", "sfx"):
    args += ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", os.path.join(mix_dir, nm + ".f32")]
subprocess.run(args + ["-filter_complex", fc, "-map", "[o]", "-ar", "48000", "-t", "%.3f" % TOT, out], check=True)
print("ok", out)
