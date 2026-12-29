#!/usr/bin/env python3
"""Self-contained After Effects package for «طبقات الجلد» (kf export + footage + audio + fonts + preflight).
python3 ae.py <dir>"""
import os, sys, shutil, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kf
from kf import Comp, precomp, audio
import scene as S

def walk(c, seen=None):
    seen = seen if seen is not None else set()
    if id(c) in seen: return []
    seen.add(id(c)); out = []
    for L in c.layers:
        out.append(L)
        if L.kw.get("matte") is not None: out.append(L.kw["matte"])
        if L.kind == "precomp": out += walk(L.kw["comp"], seen)
    return out

def pack(d):
    for sub in ("footage", "audio", "fonts"): os.makedirs(os.path.join(d, sub), exist_ok=True)
    C = S.build()
    fm = {}
    def reg(p, sub):
        if p in fm: return
        base = os.path.basename(p); rel = sub + "/" + base
        k = 1
        while rel in fm.values(): rel = "%s/%d_%s" % (sub, k, base); k += 1
        shutil.copy(p, os.path.join(d, rel)); fm[p] = rel
    for L in walk(C):
        if L.kind in ("image", "footage"): reg(L.kw["path"], "footage")
    au = os.path.join(HERE, "work", "audio.wav"); reg(au, "audio")
    for k in sorted(S.VO): reg(os.path.join(HERE, "vo", "%02d.mp3" % k), "audio")
    for f in os.listdir(kf.FONT_DIR): shutil.copy(os.path.join(kf.FONT_DIR, f), os.path.join(d, "fonts"))
    M = Comp("طبقات الجلد - ريلز 9x16 (MAIN)", 1080, 1920, S.TOTAL, 30, bg=S.WINE)
    M.add(precomp("المحتوى (كل الطبقات والنصوص)", C, comment="افتح الكومب: كل نص وشكل وأيقونة طبقة لحالها مع كيفريماتها"))
    M.add(audio("الصوت النهائي (تعليق + موسيقى + مؤثرات)", au))
    for k, t in sorted(S.VO.items()):
        M.add(audio("تعليق %02d (مكتوم - للتعديل)" % k, os.path.join(HERE, "vo", "%02d.mp3" % k), start=t, audio_off=True))
    M.markers = C.markers
    jsx = os.path.join(d, "build_project.jsx")
    kf.export_jsx(M, jsx, "طبقات الجلد والتقنيات", fm)
    # preflight: one alert listing every missing file, then stop
    src = open(jsx, encoding="utf-8").read()
    need = json.dumps(sorted(set(fm.values())), ensure_ascii=False)
    pre = ("var need = %s, miss = [];\nfor (var i = 0; i < need.length; i++) if (!new File(root.fsName + '/' + need[i]).exists) miss.push(need[i]);\n"
           "if (miss.length) { alert('ملفات ناقصة (فكّ الضغط كامل وخلّي build_project.jsx جنب المجلدات):\\n' + miss.join('\\n')); return; }\n") % need
    anchor = "var root = new File($.fileName).parent;\n"
    assert anchor in src
    src = src.replace(anchor, anchor + pre, 1)
    open(jsx, "w", encoding="utf-8").write(src)
    open(os.path.join(d, "اقرأني.txt"), "w", encoding="utf-8").write(
        "طبقات الجلد والتقنيات - موشن بالديرما (v1)\n\n"
        "1) ثبّت خطوط ثمانية من مجلد fonts.\n"
        "2) افتح After Effects ثم File > Scripts > Run Script File... واختار build_project.jsx (خليه جنب مجلدات footage و audio و fonts).\n"
        "3) بعد ما يخلص احفظ المشروع .aep.\n\n"
        "التركيب:\n"
        "- «المقطع العرضي للجلد» = كومب الرسمة: كل طبقة جلد إلها 3 نسخ (معتمة / عادية / مضيئة) والإضاءة مجرد Opacity كيفريمات.\n"
        "  مؤثرات كل طبقة (القشور والفقاعات، القطرات، موجات التحفيز والكولاجين، الفصوص والأسهم) طبقات منفصلة بأسماء واضحة.\n"
        "- «طبقات الجلد - المحتوى» = الخلفية والنصوص والكبسولات ومشهد الخطة واحفظوه والشعار.\n"
        "- كل كلمة طبقة نص لحالها عشان الكلمات الوردية؛ السطر كله بيتحرك مع بعض.\n"
        "- الماركرات على التايملاين بتبيّن بداية كل مشهد.\n"
        "- جمل التعليق موجودة كطبقات صوت منفصلة (مكتومة) لو بدك تغيّر توقيت جملة؛ الصوت النهائي الممزوج طبقة لحاله.\n")
    return fm

if __name__ == "__main__":
    fm = pack(sys.argv[1]); print(len(fm), "files")
