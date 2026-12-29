#!/usr/bin/env python3
"""«جلدكم طبقات... وكل تقنية بتشتغل بطبقة» - flat skin cross-section motion reel (Palderma, 2026-12-29).
One kf graph -> MP4 (this file) + After Effects project (ae.py).
Usage: python3 scene.py --t=3.5 [--t=...]          -> stills in work/
       python3 scene.py --frames=a:b --out=x.mp4   -> chunk render"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import kf
from kf import K, text, rect, ellipse, image, precomp, Comp, text_width
import icons
import assets as AS

os.environ.setdefault("ICE_ICONS", HERE + "/assets/icons")
icons.OUT = HERE + "/assets/icons"
WORK = HERE + "/work"
A = "/mnt/project-files/style-guide/assets/"
BG = A + "templates/خلفية-عنابي-9x16.png"
WINE, PINK, WHITE = (108, 13, 43), (243, 165, 189), (255, 255, 255)
BLUE = (189, 220, 224)
FPS = 30
P = AS.paths()

# ------------------------------------------------------------------ timing (VO line starts, seconds)
VO = {1: 0.35, 2: 4.70, 3: 8.45, 4: 12.85, 5: 17.05, 6: 21.20, 7: 26.75}
VO_LEN = {1: 3.50, 2: 2.64, 3: 3.53, 4: 3.11, 5: 3.03, 6: 4.28, 7: 0.73}
SC = {"intro": 0.0, "l1": 4.45, "l2": 8.25, "l3": 12.65, "l4": 16.85, "plan": 20.95, "save": 26.30, "logo": 28.75}
TOTAL = 32.2
FOCUS = [SC["l1"], SC["l2"], SC["l3"], SC["l4"]]      # when band i becomes the lit one
FOCUS_END = SC["plan"]

# ------------------------------------------------------------------ helpers
def sm(*pairs, ease=(85, 35)):
    """keys from (t, v) pairs with the calm 'smooth' ease"""
    return [K(t, v, ease[0], ease[1]) for t, v in pairs]

def fade(a, b, fin=0.45, fout=0.35, peak=100):
    return [K(a, 0, 85, 35), K(a + fin, peak, 85, 35), K(b - fout, peak, 85, 35), K(b, 0, 85, 35)]

def line(c, name, words, size, y, a, b, weight="Bold", rise=28, fin=0.55, fout=0.35, peak=100):
    """a whole line (RTL words, each its own layer so key words can be pink) fading + rising together"""
    ws = [text_width(w, size, weight) for w, _ in words]
    sp = size * 0.28; tot = sum(ws) + sp * (len(ws) - 1)
    x = 540 + tot / 2; Ls = []
    for (w, col), wd in zip(words, ws):
        cx = x - wd / 2
        Ls.append(c.add(text("%s - %s" % (name, w), w, size, weight, col, inp=a, outp=b,
                             pos=[K(a, [cx, y + rise], 85, 35), K(a + fin + 0.1, [cx, y], 85, 35), K(b - fout, [cx, y], 85, 35), K(b, [cx, y - 12], 85, 35)],
                             op=fade(a, b, fin, fout, peak))))
        x -= wd + sp
    return Ls

def pills(c, name, labels, y, a, b, size=42, h=76, gap=26, step=0.14):
    """glass pills, centred as a group, right-to-left; each rises in a little after the previous"""
    ws = [text_width(t, size, "Medium") + 64 for t in labels]
    tot = sum(ws) + gap * (len(ws) - 1); x = 540 + tot / 2
    for j, (t, w) in enumerate(zip(labels, ws)):
        cx = x - w / 2; a0 = a + j * step
        op = fade(a0, b, 0.5, 0.35)
        pos = [K(a0, [cx, y + 24], 85, 35), K(a0 + 0.6, [cx, y], 85, 35), K(b - 0.35, [cx, y], 85, 35), K(b, [cx, y - 10], 85, 35)]
        c.add(rect("%s - كبسولة %d" % (name, j + 1), w, h, h / 2, fill=WHITE, fill_op=10, stroke=PINK, stroke_w=2.5, stroke_op=80,
                   inp=a0, outp=b, pos=pos, op=op))
        c.add(text("%s - %s" % (name, t), t, size, "Medium", WHITE, inp=a0, outp=b,
                   pos=[K(k.t, [k.v[0], k.v[1] + size * 0.36], k.i, k.o) for k in pos], op=op))
        x -= w + gap

def states(ts, vals, dur=0.55):
    """step function of values at times ts -> smooth keyframes (each change takes `dur`)"""
    ks = [K(0, vals[0], 85, 35)]
    for t, v, pv in zip(ts[1:], vals[1:], vals[:-1]):
        ks += [K(t - 0.001, pv, 85, 35), K(t + dur, v, 85, 35)]
    return ks

# ------------------------------------------------------------------ the cross-section precomp
def build_section():
    S = Comp("المقطع العرضي للجلد", 1080, 1920, TOTAL, FPS, bg=(0, 0, 0))
    bc = [AS.BX + AS.BW / 2, AS.BY + AS.BH / 2]        # block centre (540, 805)
    # glow behind the block: the lit band, blurred, spills around the edges
    for i in range(4):
        S.add(image("توهج خلفي - %s" % AS.BANDS[i][1], P[(i, "lit")], pos=bc, blur=55, scale=104,
                    op=states([0] + FOCUS + [FOCUS_END], [0] + [70 if j == i else 0 for j in range(4)] + [0])))
    S.add(image("ظل المقطع", P["sil"], pos=bc, op=[K(0, 0), K(0.2, 100)], shadow=dict(color=(30, 2, 12), op=150, dist=18, soft=60, dir=180),
                comment="قاعدة فاضية بس عشان الظل"))
    # bands: dim (always) -> normal (when unfocused or active) -> lit (active)
    build_t = [0.0, 0.30, 0.62, 0.94]                    # bands drop in one after another (hook)
    for i in range(4):
        nm = AS.BANDS[i][1]; t0 = build_t[i]
        drop = [K(t0, [bc[0], bc[1] + 70], 80, 30), K(t0 + 0.65, bc, 85, 35)] if i else bc
        ent = [K(t0, 0, 85, 35), K(t0 + 0.4, 100, 85, 35)] if i else 100
        S.add(image("طبقة %d - %s (معتمة)" % (i + 1, nm), P[(i, "dim")], pos=drop, op=ent))
        nv = [100] + [100 if j == i else 0 for j in range(4)] + [100]
        nop = states([0] + FOCUS + [FOCUS_END], nv)
        if i:   # entrance on top of the state keys
            nop = [K(t0, 0, 85, 35), K(t0 + 0.4, 100, 85, 35)] + [k for k in nop if k.t > t0 + 0.4]
        S.add(image("طبقة %d - %s" % (i + 1, nm), P[(i, "normal")], pos=drop, op=nop))
        # lit: intro ripple (top -> bottom) then the focused stretch
        rp = 2.15 + i * 0.22
        lop = [K(0, 0), K(rp, 0, 85, 35), K(rp + 0.25, 85, 85, 35), K(rp + 0.75, 0, 85, 35)]
        f0 = FOCUS[i]; f1 = FOCUS[i + 1] if i < 3 else FOCUS_END
        lop += [K(f0 + 0.05, 0, 85, 35), K(f0 + 0.6, 100, 85, 35), K(f1 - 0.001, 100, 85, 35), K(f1 + 0.55, 0, 85, 35)]
        S.add(image("طبقة %d - %s (مضيئة)" % (i + 1, nm), P[(i, "lit")], pos=bc, op=lop))
    # labels inside the bands (right side, RTL): wine on a normal/lit band, soft pink when the band is dimmed
    for i in range(4):
        nm = AS.BANDS[i][1]; y = AS.band_mid(i, 880) + 11; t0 = build_t[i] + 0.25
        w = text_width(nm, 30, "Bold"); x = AS.BX + AS.BW - 34 - w / 2
        on = [100] + [100 if j == i else 0 for j in range(4)] + [100]
        op = [K(t0, 0, 85, 35), K(t0 + 0.45, 100, 85, 35)] + [k for k in states([0] + FOCUS + [FOCUS_END], on) if k.t > t0 + 0.45]
        S.add(text("تسمية - %s" % nm, nm, 30, "Bold", WINE, pos=[x, y], op=op))
        off = [0] + [0 if j == i else 70 for j in range(4)] + [0]
        S.add(text("تسمية - %s (معتمة)" % nm, nm, 30, "Bold", PINK, pos=[x, y], op=states([0] + FOCUS + [FOCUS_END], off)))

    # selection bracket on the left edge, travels down with the focus
    tops = [AS.band_top(i, 0) + 8 for i in range(4)]; bots = [AS.band_bot(i, 0) - 8 for i in range(4)]
    ys = [(a + b) / 2 for a, b in zip(tops, bots)]; hs = [b - a for a, b in zip(tops, bots)]
    bx = AS.BX - 26
    bt = FOCUS; tr = 0.7
    pos_k = [K(bt[0], [bx, ys[0]], 85, 35)]; size_k = [K(bt[0], [7, hs[0]], 85, 35)]
    for j in range(1, 4):
        pos_k += [K(bt[j], [bx, ys[j - 1]], 85, 35), K(bt[j] + tr, [bx, ys[j]], 85, 35)]
        size_k += [K(bt[j], [7, hs[j - 1]], 85, 35), K(bt[j] + tr, [7, hs[j]], 85, 35)]
    bop = [K(bt[0], 0), K(bt[0] + 0.5, 100), K(FOCUS_END, 100), K(FOCUS_END + 0.4, 0)]
    S.add(rect("مؤشر الطبقة - توهج", 7, 10, 3.5, fill=PINK, size=[K(k.t, [24, k.v[1] + 18], k.i, k.o) for k in size_k],
               pos=pos_k, op=[K(k.t, k.v * 0.45) for k in bop], blur=18, inp=bt[0], outp=FOCUS_END + 0.5))
    S.add(rect("مؤشر الطبقة", 7, 10, 3.5, fill=PINK, size=size_k, pos=pos_k, op=bop, inp=bt[0], outp=FOCUS_END + 0.5))

    fx_surface(S); fx_hydration(S); fx_collagen(S); fx_support(S)
    return S

# ------------------------------------------------------------------ per-layer abstract effects (no needles, no real procedures)
def fx_surface(S):
    """01 surface: dull flakes are swept off by a band of light, bubbles rise, glints stay"""
    r = np.random.default_rng(3); a, b = SC["l1"], SC["l2"]
    sw0, sw1 = a + 0.75, a + 2.15
    S.add(rect("السطح - موجة الضوء", 150, 120, 60, fill=WHITE, fill_op=100, blur=34, inp=a, outp=b,
               pos=[K(sw0, [40, AS.BY + 42], 33, 33, lin=True), K(sw1, [1040, AS.BY + 42], 33, 33, lin=True)],
               op=[K(sw0, 0), K(sw0 + 0.25, 55), K(sw1 - 0.25, 55), K(sw1, 0)]))
    for k, x in enumerate(np.linspace(150, 760, 15)):
        x += r.uniform(-14, 14); y = AS.BY + AS.y_top(x - AS.BX) + 1
        w, h = r.uniform(22, 36), r.uniform(7, 10); rot = r.uniform(-18, 18)
        tp = sw0 + (x - 40) / 1000 * (sw1 - sw0)
        S.add(rect("السطح - قشرة ميتة %d" % (k + 1), w, h, h / 2, fill=(196, 168, 160), fill_op=95, inp=0.9, outp=tp + 0.6,
                   pos=[K(tp - 0.05, [x, y], 60, 30), K(tp + 0.55, [x + 30, y - 46], 85, 35)], rot=[K(tp, rot), K(tp + 0.55, rot + r.uniform(-60, 60))],
                   op=[K(0.9, 0), K(1.3, 100), K(tp, 100), K(tp + 0.5, 0)]))
    for k in range(12):
        x = r.uniform(160, 820); t0 = a + 1.1 + r.uniform(0, 1.9); d = r.uniform(10, 22)
        y0 = AS.BY + AS.y_top(x - AS.BX) + 4
        S.add(ellipse("السطح - فقاعة %d" % (k + 1), d, stroke=WHITE, stroke_w=2.2, stroke_op=90, inp=t0, outp=t0 + 1.4,
                      pos=[K(t0, [x, y0], 50, 50), K(t0 + 1.4, [x + r.uniform(-14, 14), y0 - r.uniform(70, 110)], 50, 50)],
                      op=[K(t0, 0), K(t0 + 0.2, 90), K(t0 + 1.0, 70), K(t0 + 1.4, 0)]))
    for k, x in enumerate((230, 420, 610, 790)):
        t0 = sw1 - 0.2 + k * 0.18; y = AS.BY + AS.y_top(x - AS.BX) + 20
        S.add(image("السطح - لمعة %d" % (k + 1), icons.icon("sparkles", WHITE, 58, sw=1.8), pos=[x, y], inp=t0, outp=b,
                    scale=[K(t0, 0, 70, 30), K(t0 + 0.45, 100, 85, 35), K(t0 + 1.3, 85, 50, 50)], op=fade(t0, b, 0.3, 0.4)))

def fx_hydration(S):
    """02 upper dermis: drops sink in, ripple, and the band fills with shimmering moisture points"""
    r = np.random.default_rng(4); a, b = SC["l2"], SC["l3"]
    for k, x in enumerate((250, 420, 560, 700, 840)):
        t0 = a + 0.55 + k * 0.2; y1 = AS.band_mid(1, x - AS.BX) - 10
        S.add(ellipse("الترطيب - قطرة %d" % (k + 1), 24, fill=BLUE, size=[30, 38], inp=t0, outp=t0 + 0.8,
                      pos=[K(t0, [x, AS.BY - 90], 80, 20), K(t0 + 0.55, [x, y1], 30, 60)], op=[K(t0, 0), K(t0 + 0.15, 100), K(t0 + 0.5, 100), K(t0 + 0.7, 0)]))
        S.add(ellipse("الترطيب - تموّج %d" % (k + 1), 20, stroke=WHITE, stroke_w=3, inp=t0 + 0.5, outp=t0 + 1.5,
                      size=[K(t0 + 0.5, [16, 8], 20, 70), K(t0 + 1.5, [150, 54], 20, 70)], pos=[x, y1], op=[K(t0 + 0.5, 90), K(t0 + 1.5, 0)]))
    for k in range(38):
        x = r.uniform(150, 940); y = r.uniform(AS.band_top(1, x - AS.BX) + 22, AS.band_bot(1, x - AS.BX) - 14)
        t0 = a + 1.1 + r.uniform(0, 1.6); d = r.uniform(6, 11); tw = r.uniform(0.7, 1.3)
        op = [K(t0, 0), K(t0 + 0.3, 100)]
        tt = t0 + 0.3
        while tt + tw < b - 0.3:
            op += [K(tt + tw / 2, 45, 50, 50), K(tt + tw, 100, 50, 50)]; tt += tw
        op += [K(b - 0.3, 100), K(b + 0.3, 0)]
        S.add(ellipse("الترطيب - نقطة %d" % (k + 1), d, fill=(236, 248, 250), inp=t0, outp=b + 0.3, pos=[x, y], op=op,
                      scale=[K(t0, 30, 70, 30), K(t0 + 0.4, 100, 85, 35)]))

def fx_collagen(S):
    """03 deep dermis: focused energy rings converge into the deep layer, then new collagen strands draw in and thicken"""
    a, b = SC["l3"], SC["l4"]; fy = AS.band_mid(2) + 6
    for k, x in enumerate((250, 430, 610)):
        for w in range(3):
            t0 = a + 0.45 + w * 0.38 + k * 0.08
            S.add(ellipse("التحفيز - موجة %d.%d" % (k + 1, w + 1), 20, stroke=WHITE, stroke_w=3, stroke_op=100, inp=t0, outp=t0 + 0.95,
                          size=[K(t0, [250, 90], 40, 60), K(t0 + 0.95, [20, 8], 40, 60)],
                          pos=[K(t0, [x, AS.BY + 10], 40, 60), K(t0 + 0.95, [x, fy], 40, 60)], op=[K(t0, 0), K(t0 + 0.25, 85), K(t0 + 0.8, 85), K(t0 + 0.95, 0)]))
        tf = a + 1.45 + k * 0.08
        S.add(ellipse("التحفيز - نقطة تركيز %d" % (k + 1), 34, fill=WHITE, blur=16, inp=tf, outp=b, pos=[x, fy],
                      scale=[K(tf, 20, 70, 30), K(tf + 0.35, 140, 60, 60), K(tf + 0.9, 90, 60, 60)], op=fade(tf, b, 0.25, 0.45, 90)))
    # collagen strands revealed by a wipe (track matte) from the focus points outwards
    wipe = rect("ماسك ظهور الكولاجين", 10, 260, 0, fill=WHITE, pos=[430, AS.band_mid(2)],
                size=[K(a + 1.7, [10, 260], 70, 30), K(a + 3.0, [700, 260], 85, 35)])
    S.add(image("الكولاجين - ألياف", P["fib"], pos=[540, 805], inp=a + 1.6, outp=b + 0.6, op=fade(a + 1.6, b + 0.6, 0.3, 0.6),
                matte=wipe, matte_mode="alpha"))
    S.add(image("الكولاجين - ألياف أكثف", P["fib2"], pos=[540, 805], inp=a + 2.8, outp=b + 0.6, op=fade(a + 2.8, b + 0.6, 0.9, 0.6, 85)))

def fx_support(S):
    """04 under the skin: fat lobules plump up one after another, soft chevrons lift the layers above"""
    a, b = SC["l4"], SC["plan"]
    for k, (x, y, rr) in enumerate(sorted(AS.LOBULES, key=lambda q: abs(q[0] - 430))):
        t0 = a + 0.55 + k * 0.05; cx, cy = AS.BX + x, AS.BY + y
        S.add(ellipse("الدعم - فص %d" % (k + 1), 2 * rr, fill=(255, 247, 222), stroke=(222, 184, 110), stroke_w=3, inp=t0, outp=b + 0.6,
                      pos=[cx, cy], scale=[K(t0, 100, 70, 30), K(t0 + 0.45, 112, 60, 60), K(t0 + 0.9, 106, 60, 60)], op=fade(t0, b + 0.6, 0.3, 0.6)))
    for k, x in enumerate((250, 430, 610)):
        for w in range(2):
            t0 = a + 1.6 + w * 0.9 + k * 0.12
            S.add(image("الدعم - سهم %d.%d" % (k + 1, w + 1), icons.icon("chevrons-down", WHITE, 70, sw=2.2), rot=180, inp=t0, outp=t0 + 1.2,
                        pos=[K(t0, [x, AS.band_mid(3) + 30], 50, 50), K(t0 + 1.2, [x, AS.band_top(3) - 40], 50, 50)],
                        op=[K(t0, 0), K(t0 + 0.3, 95), K(t0 + 0.8, 95), K(t0 + 1.2, 0)]))

# ------------------------------------------------------------------ main comp
def mini_stack(C, name, x, y, lit, t_in, t_lit, b):
    """a small plan column: head + 4 bands, some of them lit (= this person's plan)"""
    hs = [40, 74, 92, 104]; w = 230; tot = sum(hs); y0 = y - tot / 2
    cols = [AS.BANDS[i][2] for i in range(4)]
    op = fade(t_in, b, 0.55, 0.4)
    rise = lambda yy: [K(t_in, [x, yy + 50], 85, 35), K(t_in + 0.7, [x, yy], 85, 35)]
    C.add(ellipse(name + " - رأس", 66, stroke=PINK, stroke_w=5, pos=rise(y0 - 158), op=op, inp=t_in, outp=b))
    C.add(rect(name + " - كتفين", 136, 68, 34, stroke=PINK, stroke_w=5, pos=rise(y0 - 68), op=op, inp=t_in, outp=b))
    yy = y0
    for i, h in enumerate(hs):
        dimc = AS.mix(cols[i], (70, 6, 26), 0.64)
        r_ = 18 if i in (0, 3) else 0
        C.add(rect("%s - طبقة %d" % (name, i + 1), w, h, 6 if i in (1, 2) else 12, fill=dimc, pos=rise(yy + h / 2), op=op, inp=t_in, outp=b))
        if i in lit:
            tl = t_lit + lit.index(i) * 0.25
            C.add(rect("%s - طبقة %d مضيئة - توهج" % (name, i + 1), w + 20, h + 16, 12, fill=PINK, blur=26, pos=rise(yy + h / 2), inp=tl, outp=b,
                       op=fade(tl, b, 0.5, 0.4, 70)))
            C.add(rect("%s - طبقة %d مضيئة" % (name, i + 1), w, h, 6 if i in (1, 2) else 12, fill=AS.mix(cols[i], WHITE, 0.2), pos=rise(yy + h / 2),
                       inp=tl, outp=b, op=fade(tl, b, 0.5, 0.4)))
        yy += h + 4

def build():
    C = Comp("طبقات الجلد - المحتوى", 1080, 1920, TOTAL, FPS, bg=WINE)
    C.add(image("خلفية عنابي", BG, pos=[540, 960], scale=[K(0, 100, 33, 33, lin=True), K(TOTAL, 107, 33, 33, lin=True)]))
    # slow soft light blobs (depth, no clutter)
    for k, (x0, y0, x1, y1, d) in enumerate(((180, 420, 260, 520, 520), (900, 1500, 820, 1380, 620), (860, 300, 940, 380, 360))):
        C.add(ellipse("ضوء ناعم %d" % (k + 1), d, fill=PINK, fill_op=100, blur=150, op=13,
                      pos=[K(0, [x0, y0], 50, 50), K(TOTAL, [x1, y1], 50, 50)]))
    S = build_section()
    bcy = AS.BY + AS.BH / 2
    sec_scale = [K(0, 106, 85, 35), K(1.6, 100, 85, 35)]
    for f in FOCUS: sec_scale += [K(f, 100, 60, 60), K(f + 0.5, 101.5, 60, 60), K(f + 1.6, 100, 60, 60)]
    sec_scale += [K(SC["plan"], 100, 85, 35), K(SC["plan"] + 0.7, 62, 85, 35)]
    C.add(precomp("المقطع العرضي (افتح الكومب للتعديل)", S, anchor=[0, bcy - 960], pos=[540, bcy], scale=sec_scale,
                  op=[K(0, 100), K(SC["plan"] + 0.1, 100, 85, 35), K(SC["plan"] + 0.6, 0, 85, 35)], outp=SC["plan"] + 0.7))

    # ---- intro text (frame 1)
    line(C, "عنوان سطر 1", [("جلدكم", WHITE), ("طبقات...", PINK)], 92, 1255, -0.45, SC["l1"] + 0.05, fin=0.35, rise=18)
    line(C, "عنوان سطر 2", [("وكل", WHITE), ("تقنية", WHITE), ("بتشتغل", WHITE), ("بطبقة", PINK)], 66, 1365, VO[1] + 1.70, SC["l1"] + 0.05)

    # ---- the four layers
    L = [("l1", "السطح", "تنظيف وتجديد", ["تقشير", "هيدروفيشيال"], VO[2] + 1.15),
         ("l2", "الأدمة السطحية", "ترطيب ونضارة", ["حقن النضارة"], VO[3] + 1.90),
         ("l3", "الأعمق", "تحفيز الكولاجين", ["هايفو", "مورفيوس"], VO[4] + 0.85),
         ("l4", "تحت الجلد", "حجم ودعم", ["فيلر", "خيوط"], VO[5] + 1.30)]
    nxt = {"l1": "l2", "l2": "l3", "l3": "l4", "l4": "plan"}
    for k, (sc, name, ben, tech, tb) in enumerate(L):
        a = SC[sc] + 0.12; b = SC[nxt[sc]] + 0.05
        line(C, "طبقة %d - اسم" % (k + 1), [(name + ":", WHITE)], 84, 1220, a, b)
        line(C, "طبقة %d - الفائدة" % (k + 1), [(w, PINK) for w in ben.split()], 66, 1322, tb - 0.1, b)
        pills(C, "طبقة %d - التقنيات" % (k + 1), tech, 1425, tb + 0.55, b)

    # ---- plan: every person has a different plan; assessment first
    a = SC["plan"]; b = SC["save"] + 0.05
    for j, (x, lit) in enumerate(((820, [0, 2]), (540, [1]), (260, [2, 3]))):
        mini_stack(C, "خطة %d" % (j + 1), x, 880, lit, a + 0.35 + j * 0.14, a + 1.15 + j * 0.3, b)
    line(C, "خطة - سطر 1", [("كل", WHITE), ("شخص", WHITE), ("إله", WHITE), ("خطة.", PINK)], 82, 1250, VO[6] - 0.05, b)
    t2 = VO[6] + 2.50
    line(C, "خطة - سطر 2", [("التقييم", PINK), ("أول", WHITE), ("خطوة.", WHITE)], 82, 1370, t2, b)
    # a soft scan passes over the three columns when «التقييم» is said
    C.add(rect("خطة - خط التقييم", 860, 6, 3, fill=PINK, blur=2, inp=t2, outp=t2 + 1.5,
               pos=[K(t2, [540, 540], 50, 50), K(t2 + 1.4, [540, 1060], 50, 50)], op=[K(t2, 0), K(t2 + 0.2, 100), K(t2 + 1.2, 100), K(t2 + 1.4, 0)]))
    C.add(rect("خطة - خط التقييم - توهج", 900, 40, 20, fill=PINK, blur=30, inp=t2, outp=t2 + 1.5,
               pos=[K(t2, [540, 540], 50, 50), K(t2 + 1.4, [540, 1060], 50, 50)], op=[K(t2, 0), K(t2 + 0.2, 45), K(t2 + 1.2, 45), K(t2 + 1.4, 0)]))
    for j, x in enumerate((820, 540, 260)):
        tc = t2 + 1.45 + j * 0.12
        C.add(ellipse("خطة %d - علامة" % (j + 1), 58, fill=PINK, pos=[x + 92, 590], inp=tc, outp=b,
                      scale=[K(tc, 0, 70, 30), K(tc + 0.35, 112, 60, 60), K(tc + 0.6, 100, 60, 60)], op=fade(tc, b, 0.2, 0.4)))
        C.add(image("خطة %d - علامة صح" % (j + 1), icons.icon("check", WINE, 50, sw=3), pos=[x + 92, 590], inp=tc, outp=b,
                    scale=[K(tc, 0, 70, 30), K(tc + 0.35, 112, 60, 60), K(tc + 0.6, 100, 60, 60)], op=fade(tc, b, 0.2, 0.4)))

    # ---- save
    a = SC["save"]; b = SC["logo"] + 0.75
    tf = VO[7] + 0.05
    C.add(ellipse("حفظ - توهج", 340, fill=PINK, fill_op=100, blur=70, pos=[540, 850], inp=a, outp=b, op=fade(a + 0.2, b, 0.6, 0.4, 16)))
    C.add(ellipse("حفظ - دائرة زجاج", 300, fill=WHITE, fill_op=7, stroke=PINK, stroke_w=3, stroke_op=60, pos=[540, 850], inp=a, outp=b,
                  op=fade(a + 0.1, b, 0.5, 0.4), scale=[K(a + 0.1, 92, 85, 35), K(a + 0.7, 100, 85, 35)]))
    C.add(image("حفظ - أيقونة", icons.icon("bookmark", WHITE, 170), pos=[540, 850], inp=a, outp=b, op=fade(a + 0.15, b, 0.5, 0.4)))
    C.add(image("حفظ - أيقونة معبّاة", icons.icon("bookmark", PINK, 170, fill=PINK), pos=[540, 850], inp=tf, outp=b,
                op=fade(tf, b, 0.25, 0.4), scale=[K(tf, 70, 70, 30), K(tf + 0.35, 112, 60, 60), K(tf + 0.65, 100, 60, 60)]))
    line(C, "احفظوه", [("احفظوه", PINK)], 150, 1260, VO[7] - 0.1, b, fin=0.5)

    # ---- logo end (no booking, no website, no contact)
    a = SC["logo"]
    C.add(ellipse("الختام - دائرة وردية", 40, fill=PINK, pos=[540, 960], inp=a, outp=TOTAL,
                  size=[K(a, [40, 40], 70, 30), K(a + 0.75, [2400, 2400], 85, 35)]))
    tr = a + 0.45
    C.add(image("الختام - شعار الوردة", P["ros"], pos=[K(tr, [540, 860], 85, 35), K(tr + 1.1, [540, 820], 85, 35)], inp=tr, outp=TOTAL,
                scale=[K(tr, 30, 85, 35), K(tr + 1.1, 48, 85, 35)], rot=[K(tr, -110, 85, 35), K(tr + 1.3, 0, 85, 35)],
                op=[K(tr, 0), K(tr + 0.45, 100)]))
    tw = tr + 0.75
    C.add(image("الختام - الاسم", P["wm"], pos=[K(tw, [540, 1190], 85, 35), K(tw + 0.8, [540, 1160], 85, 35)], scale=31, inp=tw, outp=TOTAL,
                op=[K(tw, 0, 85, 35), K(tw + 0.7, 100, 85, 35)], blur=[K(tw, 8), K(tw + 0.6, 0)]))

    C.markers = [(0, "هوك: جلدكم طبقات + الطبقات بتنزل"), (2.15, "الطبقات بتضوي من فوق لتحت"), (SC["l1"], "01 السطح"),
                 (SC["l2"], "02 الأدمة السطحية"), (SC["l3"], "03 الأعمق"), (SC["l4"], "04 تحت الجلد"), (SC["plan"], "كل شخص إله خطة"),
                 (VO[6] + 2.5, "التقييم أول خطوة"), (SC["save"], "احفظوه"), (SC["logo"], "الختام: الشعار")]
    return C

def frame_at(C, t):
    return kf.render_comp(C, t)

if __name__ == "__main__":
    from PIL import Image
    os.makedirs(WORK, exist_ok=True)
    C = build()
    ts = [float(a[4:]) for a in sys.argv[1:] if a.startswith("--t=")]
    fr = [a for a in sys.argv[1:] if a.startswith("--frames=")]
    for t in ts:
        Image.fromarray(np.clip(frame_at(C, t), 0, 255).astype(np.uint8)).save(os.path.join(WORK, "s_%05.2f.png" % t))
    if fr:
        import subprocess
        a, b = map(int, fr[0].split("=")[1].split(":"))
        out = [x for x in sys.argv[1:] if x.startswith("--out=")][0].split("=", 1)[1]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30", "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for i in range(a, b):
            f = frame_at(C, i / FPS)
            p.stdin.write(np.clip(f + np.random.default_rng(i).uniform(-0.5, 0.5, f.shape), 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()
