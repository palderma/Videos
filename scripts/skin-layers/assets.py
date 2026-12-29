#!/usr/bin/env python3
"""Flat skin cross-section assets for «طبقات الجلد» (Palderma). Every band is its own PNG, the size of the
whole block, so all of them sit on the same position in AE. 3 looks per band: dim / normal / lit.
Block: 860 x 490, top-left at comp (110, 560)."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.environ.get("SL_ASSETS", "/home/user/sl/assets")
BW, BH = 860, 490
BX, BY = 110, 560          # comp position of the block's top-left
SS = 3                     # supersampling
WINE = (108, 13, 43)

def y_top(x):   return 16 + 6 * math.sin(2 * math.pi * x / 230 + 0.3) + 2 * math.sin(2 * math.pi * x / 61)
def y_epi(x):   return 80 + 11 * math.sin(2 * math.pi * x / 86 + 0.8)          # rete ridges
def y_pap(x):   return 192 + 6 * math.sin(2 * math.pi * x / 310 + 1.0)
def y_ret(x):   return 332 + 9 * math.sin(2 * math.pi * x / 190 + 2.0)
LABX = BW - 250            # details stop here so the right-side labels stay clean
BOUND = [y_top, y_epi, y_pap, y_ret, lambda x: BH + 40]

BANDS = [  # key, label, colour
    ("epi", "السطح", (252, 224, 216)),
    ("pap", "الأدمة السطحية", (246, 180, 197)),
    ("ret", "الأعمق", (233, 140, 166)),
    ("sub", "تحت الجلد", (247, 229, 176)),
]
# band centre lines (comp y) for labels, brackets, effects
def band_mid(i, x=430):
    return BY + (BOUND[i](x) + min(BOUND[i + 1](x), BH)) / 2
def band_top(i, x=430): return BY + BOUND[i](x)
def band_bot(i, x=430): return BY + min(BOUND[i + 1](x), BH)

rng = np.random.default_rng(11)
# fat lobules (block coords): packed loosely in the bottom band
LOBULES = []
for _ in range(4000):
    r = rng.uniform(24, 33); x = rng.uniform(40, BW - 40); y = rng.uniform(372, BH - 34)
    if y - r < y_ret(x) + 10 or y + r > BH - 8: continue
    if x + r > BW - 270 and abs(y - 410) < r + 26: continue      # keep the label clear
    if all(math.hypot(x - a, y - b) > r + c + 7 for a, b, c in LOBULES): LOBULES.append((x, y, r))
    if len(LOBULES) >= 24: break

def mix(c, d, k): return tuple(int(round(a * (1 - k) + b * k)) for a, b in zip(c, d))

def block_mask():
    m = Image.new("L", (BW * SS, BH * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, BW * SS - 1, BH * SS - 1], radius=40 * SS, fill=255)
    return m

def band_poly(i):
    xs = np.linspace(0, BW, 400)
    top = [(x * SS, BOUND[i](x) * SS) for x in xs]
    bot = [(x * SS, BOUND[i + 1](x) * SS) for x in xs[::-1]]
    return top + bot

def draw_details(d, key, col, look):
    """little flat details inside a band (on the supersampled canvas)"""
    s = SS
    if key == "epi":
        c = mix(col, (255, 255, 255), 0.45)
        for x in range(40, LABX, 46):        # cell-like dots in the surface layer
            y = (y_top(x) + y_epi(x)) / 2 + rng.uniform(-6, 6)
            d.ellipse([(x - 5) * s, (y - 3.5) * s, (x + 5) * s, (y + 3.5) * s], fill=c)
    if key == "pap":
        c = mix(col, (255, 255, 255), 0.38)
        for k, y0 in enumerate((128, 162)):      # two soft micro-vessel lines
            pts = [(x * s, (y0 + 7 * math.sin(2 * math.pi * x / (170 + 40 * k) + k * 2.1)) * s) for x in np.linspace(30, LABX, 160)]
            d.line(pts, fill=c, width=3 * s, joint="curve")
        for x in range(70, LABX, 64):         # scattered dermal cells
            y = 115 + (x * 37 % 60)
            d.ellipse([(x - 4) * s, (y - 4) * s, (x + 4) * s, (y + 4) * s], fill=c)
    if key == "ret":
        c = mix(col, WINE, 0.18)
        for k in range(5):                       # faint resting fibres
            y0 = 222 + k * 22
            pts = [(x * s, (y0 + 6 * math.sin(2 * math.pi * x / 120 + k * 1.3)) * s) for x in np.linspace(30, LABX, 120)]
            d.line(pts, fill=c, width=2 * s, joint="curve")
    if key == "sub":
        fill = mix(col, (255, 255, 255), 0.45); edge = mix(col, (160, 110, 40), 0.35)
        for x, y, r in LOBULES:
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=fill, outline=edge, width=3 * s)

def band_png(i, look):
    key, _, col = BANDS[i]
    base = col
    if look == "dim": col = mix(col, (70, 6, 26), 0.64)
    if look == "lit": col = mix(col, (255, 255, 255), 0.22)
    im = Image.new("RGBA", (BW * SS, BH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon(band_poly(i), fill=col + (255,))
    st = rng.bit_generator.state
    rng.bit_generator.state = np.random.default_rng(100 + i).bit_generator.state
    draw_details(d, key, col, look)
    rng.bit_generator.state = st
    if look == "lit":                            # thin light rim on the band's top edge
        xs = np.linspace(0, BW, 400)
        d.line([(x * SS, (BOUND[i](x) + 1.5) * SS) for x in xs], fill=(255, 255, 255, 230), width=3 * SS, joint="curve")
    a = np.array(im); m = np.array(block_mask())
    a[..., 3] = (a[..., 3].astype(np.float32) * m / 255).astype(np.uint8)
    im = Image.fromarray(a).resize((BW, BH), Image.LANCZOS)
    p = os.path.join(OUT, "band_%d_%s_%s.png" % (i + 1, key, look)); im.save(p); return p

def silhouette_png():
    im = Image.new("RGBA", (BW * SS, BH * SS), (0, 0, 0, 0))
    xs = np.linspace(0, BW, 400)
    poly = [(x * SS, y_top(x) * SS) for x in xs] + [(BW * SS, BH * SS), (0, BH * SS)]
    ImageDraw.Draw(im).polygon(poly, fill=(84, 9, 33, 255))
    a = np.array(im); m = np.array(block_mask()); a[..., 3] = (a[..., 3].astype(np.float32) * m / 255).astype(np.uint8)
    p = os.path.join(OUT, "block_silhouette.png"); Image.fromarray(a).resize((BW, BH), Image.LANCZOS).save(p); return p

def fibres_png(boost=False):
    """collagen strands in the deep band (drawn bright on transparent)"""
    im = Image.new("RGBA", (BW * SS, BH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(7)
    n = 9 if not boost else 14
    for k in range(n):
        y0 = 214 + k * (104 / n) + r.uniform(-4, 4)
        amp, per, ph = r.uniform(4, 9), r.uniform(90, 150), r.uniform(0, 6)
        w = (3.2 if not boost else 4.6) * SS
        c = (255, 240, 245, 235) if not boost else (255, 250, 252, 255)
        pts = [(x * SS, (y0 + amp * math.sin(2 * math.pi * x / per + ph)) * SS) for x in np.linspace(24, LABX, 200)]
        d.line(pts, fill=c, width=int(w), joint="curve")
    a = np.array(im); m = np.array(block_mask()); a[..., 3] = (a[..., 3].astype(np.float32) * m / 255).astype(np.uint8)
    p = os.path.join(OUT, "collagen_%s.png" % ("boost" if boost else "base"))
    Image.fromarray(a).resize((BW, BH), Image.LANCZOS).save(p); return p

def logo_parts():
    """rosette + wordmark split from the official arabic-english burgundy logo"""
    src = Image.open("/home/user/Videos/brand/logo/arabic-english/png/burgundy.png").convert("RGBA")
    a = np.array(src)[..., 3]
    rows = np.nonzero(a.max(1) > 10)[0]
    # find the empty gap between rosette and wordmark
    occ = a.max(1) > 10; gaps = []; y = rows.min()
    while y < rows.max():
        if not occ[y]:
            y1 = y
            while y1 < rows.max() and not occ[y1]: y1 += 1
            gaps.append((y1 - y, y, y1)); y = y1
        y += 1
    g = max(gaps)
    ros = src.crop((0, rows.min(), src.width, g[1])); wm = src.crop((0, g[2], src.width, rows.max() + 1))
    def trim(im):
        al = np.array(im)[..., 3]; ys, xs = np.nonzero(al > 10)
        return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    ros, wm = trim(ros), trim(wm)
    p1, p2 = os.path.join(OUT, "logo_rosette_burgundy.png"), os.path.join(OUT, "logo_wordmark_burgundy.png")
    ros.save(p1); wm.save(p2); return p1, p2

def build_all():
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for i in range(4):
        for look in ("dim", "normal", "lit"):
            out[(i, look)] = band_png(i, look)
    out["sil"] = silhouette_png(); out["fib"] = fibres_png(False); out["fib2"] = fibres_png(True)
    out["ros"], out["wm"] = logo_parts()
    return out

def paths():
    P = {}
    for i in range(4):
        for look in ("dim", "normal", "lit"):
            P[(i, look)] = os.path.join(OUT, "band_%d_%s_%s.png" % (i + 1, BANDS[i][0], look))
    P["sil"] = os.path.join(OUT, "block_silhouette.png")
    P["fib"] = os.path.join(OUT, "collagen_base.png"); P["fib2"] = os.path.join(OUT, "collagen_boost.png")
    P["ros"] = os.path.join(OUT, "logo_rosette_burgundy.png"); P["wm"] = os.path.join(OUT, "logo_wordmark_burgundy.png")
    return P

if __name__ == "__main__":
    o = build_all()
    # preview sheet
    bg = Image.new("RGBA", (BW * 3 + 80, BH + 40), WINE + (255,))
    for j, look in enumerate(("dim", "normal", "lit")):
        for i in range(4): bg.alpha_composite(Image.open(o[(i, look)]), (20 + j * (BW + 20), 20))
    bg.alpha_composite(Image.open(o["fib"]), (20 + BW + 20, 20))
    bg.save(os.path.join(OUT, "_preview.png")); print(len(LOBULES), "lobules")
