"""Generates docs/diagrams/*.svg (architecture, sequence, activity)."""
import pathlib
from xml.sax.saxutils import escape
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams"
F = "Tahoma, Arial"

class SVG:
    def __init__(s, w, h, title):
        s.w, s.h, s.p = w, h, ['<rect width="%d" height="%d" fill="#ffffff"/>' % (w, h)]
        s.text(w / 2, 40, title, 26, "#1b3a2a", True)
    def text(s, x, y, t, size=16, fill="#222", bold=False, anchor="middle"):
        for i, l in enumerate(str(t).split("\n")):
            s.p.append('<text x="%s" y="%s" font-family="%s" font-size="%s" fill="%s" text-anchor="%s"%s>%s</text>' % (x, y + i * size * 1.4, F, size, fill, anchor, ' font-weight="bold"' if bold else "", escape(l)))
    def box(s, cx, cy, w, h, t, fill="#e8f5e9", stroke="#2e7d32", size=16, dash=False):
        s.p.append('<rect x="%s" y="%s" width="%s" height="%s" rx="10" fill="%s" stroke="%s" stroke-width="2"%s/>' % (cx - w / 2, cy - h / 2, w, h, fill, stroke, ' stroke-dasharray="7,5"' if dash else ""))
        n = len(str(t).split("\n")); s.text(cx, cy - (n - 1) * size * 0.7 + size * 0.35, t, size)
    def diamond(s, cx, cy, w, h, t, size=15):
        s.p.append('<polygon points="%s,%s %s,%s %s,%s %s,%s" fill="#fff8e1" stroke="#f9a825" stroke-width="2"/>' % (cx, cy - h / 2, cx + w / 2, cy, cx, cy + h / 2, cx - w / 2, cy))
        n = len(t.split("\n")); s.text(cx, cy - (n - 1) * size * 0.7 + size * 0.35, t, size)
    def circle(s, cx, cy, r, fill):
        s.p.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="#222" stroke-width="2"/>' % (cx, cy, r, fill))
    def line(s, pts, arrow=True, dash=False, color="#37474f"):
        s.p.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"%s/>' % (" ".join("%s,%s" % q for q in pts), color, ' stroke-dasharray="7,5"' if dash else ""))
        if arrow:
            import math
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            ang = math.atan2(y2 - y1, x2 - x1); L, W = 12, 6
            bx, by = x2 - L * math.cos(ang), y2 - L * math.sin(ang)
            s.p.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>' % (x2, y2, bx + W * math.sin(ang), by - W * math.cos(ang), bx - W * math.sin(ang), by + W * math.cos(ang), color))
    def save(s, name):
        OUT.mkdir(parents=True, exist_ok=True)
        x = '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n%s\n</svg>' % (s.w, s.h, s.w, s.h, "\n".join(s.p))
        (OUT / (name + ".svg")).write_text(x, encoding="utf8")

def architecture():
    C = 620
    a = SVG(1500, 1000, "معمارية النظام: المخطط الذكي لسلاسل إمداد الزيتون والمعاصر")
    a.box(C, 120, 620, 80, "المستخدم عبر المتصفح\nواجهة عربية: شات + خريطة (Leaflet) + زر اختيار موقع", "#e3f2fd", "#1565c0")
    a.box(C, 290, 680, 130, "تطبيق الويب  ui/app.py  (Starlette + uvicorn)\nالموجّه: كلمات مفتاحية + تحديد المكان + سياق المتابعة\nنقطة الخريطة، النطاق بالكم أو المتر، حالات خارج التغطية", "#e8f5e9", "#2e7d32")
    a.box(1290, 290, 360, 130, "النموذج المحلي Ollama\nqwen3.5:4b على جهازك\nيصنّف السؤال ويشرح النتيجة", "#f3e5f5", "#8e24aa")
    a.box(C, 450, 600, 70, "جسر MCP  ui/mcp_bridge.py\nعميل بروتوكول MCP عبر stdio", "#fff3e0", "#ef6c00")
    a.box(C, 625, 760, 200, "خادم MCP  mcp_server/olive_mcp_server.py\nقراءة فقط: 21 أداة\nالمعاصر والتجمعات  |  تحليل المواقع (siting)\nالينابيع والمحميات والأودية  |  الوثائق RAG مع استشهاد\nمؤشرات PCBS والربط الجغرافي", "#fffde7", "#f9a825")
    a.box(C, 870, 720, 130, "قاعدة البيانات  PostgreSQL 14 + PostGIS  (olive_gis)\nraw: خام  |  clean: معاصر، تجمعات، بساتين، OSM\nanalysis: ملاءمة المواقع، نطاق الخدمة، وصول التجمعات\nrag: فهرس الوثائق  |  أدوار: olive_ro قراءة، olive_rag_w فهرسة", "#e0f7fa", "#00838f", 15)
    a.box(1290, 570, 360, 190, "مصادر البيانات\nOSM: طرق، ينابيع، أودية\nمعاصر مدخلة يدوياً (gpkg)\nPCBS: سكان 2017 وإسقاط 2021 ومسح المعاصر\nDEM والمطر: انحدار وأمطار\nGeoMOLG: غير متاح (403)", "#fafafa", "#757575", 14)
    a.box(1290, 745, 360, 80, "سكربتات الاستيراد والتنظيف\nوالربط الجغرافي PCBS", "#fafafa", "#757575", 15)
    a.box(1290, 870, 360, 90, "وثائق القوانين والتعليمات (PDF)\nتقسيم بالمواد ثم فهرس RAG", "#fafafa", "#757575", 15)
    a.box(110, 870, 190, 90, "QGIS 3.44\nمرجع التحقق", "#ede7f6", "#5e35b1", 15)
    a.box(110, 625, 190, 90, "GeoServer\nاختياري: WMS + SLD", "#fafafa", "#9e9e9e", 14, True)
    a.line([(C, 160), (C, 225)]); a.text(C + 60, 198, "HTTP + بث NDJSON", 14, anchor="start")
    a.line([(960, 270), (1110, 270)]); a.line([(1110, 310), (960, 310)]); a.text(1035, 250, "تصنيف / شرح", 14)
    a.line([(C, 355), (C, 415)]); a.text(C + 60, 392, "استدعاء أداة", 14, anchor="start")
    a.line([(C, 485), (C, 525)]); a.text(C + 60, 512, "MCP tools/call", 14, anchor="start")
    a.line([(C, 725), (C, 805)]); a.text(C + 60, 770, "SQL قراءة فقط", 14, anchor="start")
    a.line([(1110, 570), (980, 840)], dash=True); a.line([(1110, 745), (980, 860)]); a.line([(1110, 870), (980, 880)])
    a.line([(205, 870), (260, 870)]); a.line([(205, 625), (240, 625)], dash=True, arrow=False)
    a.save("architecture")

def sequence():
    cols = [("المستخدم", 1700), ("الواجهة (المتصفح)", 1440), ("تطبيق الويب\napp.py", 1180), ("النموذج المحلي\nOllama", 920), ("جسر MCP\nmcp_bridge", 660), ("خادم MCP\n(21 أداة)", 400), ("قاعدة البيانات\nPostGIS", 140)]
    X = {i: c[1] for i, c in enumerate(cols)}
    H = 1370
    a = SVG(1840, H, "مخطط التسلسل (Sequence): من السؤال إلى الجواب")
    for n, x in cols:
        a.box(x, 105, 200, 70, n, "#e8eaf6", "#3949ab", 16)
        a.line([(x, 140), (x, H - 30)], arrow=False, dash=True, color="#9e9e9e")
    y = [190]
    def msg(f, t, text, dashed=False):
        yy = y[0]; xf, xt = X[f], X[t]
        if f == t:
            a.line([(xf, yy), (xf + 70, yy), (xf + 70, yy + 36), (xf + 4, yy + 36)], dash=dashed)
            a.text(xf - 20, yy - 8, text, 14, anchor="end")
            y[0] += 70; return
        a.line([(xf, yy), (xt + (8 if xt < xf else -8), yy)], dash=dashed)
        a.text((xf + xt) / 2, yy - 8, text, 14)
        y[0] += 56
    def note(text, h=44, color="#fff8e1", stroke="#f9a825"):
        yy = y[0]
        a.p.append('<rect x="60" y="%s" width="1720" height="%s" rx="8" fill="%s" stroke="%s" stroke-width="1.5" stroke-dasharray="6,4"/>' % (yy - 8, h, color, stroke))
        a.text(920, yy + 16, text, 14, "#5d4037"); y[0] += h + 18
    msg(0, 1, "يكتب سؤالاً، أو يضغط نقطة على الخريطة")
    msg(1, 2, "POST /api/ask_stream  {q, ctx, point}")
    msg(2, 2, "فحص خارج التغطية وتحديد المكان والتوجيه بالكلمات المفتاحية")
    note("إذا لم تحدد الكلمات المفتاحية الأداة، والنموذج المحلي متاح")
    msg(2, 3, "classify(q)  تصنيف السؤال")
    msg(3, 2, "رقم الأداة 1-9", True)
    msg(2, 4, "call(tool, args)")
    msg(4, 5, "طلب tools/call عبر MCP (stdio)")
    msg(5, 6, "SQL للقراءة فقط (دور olive_ro)")
    msg(6, 5, "صفوف / جيومتري", True)
    note("للأسئلة القانونية: بحث RAG في فهرس الوثائق، ثم مقاطع مع استشهاد (المادة والصفحة) وتقدير الثقة")
    msg(5, 4, "نتيجة JSON", True)
    msg(4, 2, "النتيجة", True)
    msg(2, 1, "حدث data: جدول أو خريطة أو نص + ctx + ملاحظة", True)
    msg(1, 0, "يعرض الجدول والخريطة فوراً", True)
    msg(2, 3, "explain(q, النتيجة)  شرح بالعربية")
    msg(3, 2, "نص الشرح تدريجياً (tokens)", True)
    msg(2, 1, "أحداث token ثم done (بث)", True)
    msg(1, 0, "يظهر الشرح مع المصادر", True)
    note("متابعة السؤال: الواجهة ترسل ctx المحفوظ (المكان والنطاق) مثل «خليها 800 متر»، فيُعاد التحليل بنفس الموقع", 44, "#e8f5e9", "#2e7d32")
    a.save("sequence")

def activity():
    W, H, C, TR = 1500, 1900, 560, 1250
    a = SVG(W, H, "مخطط النشاط (Activity): معالجة السؤال")
    ys = [320, 480, 650, 820, 1000, 1170]
    a.circle(C, 90, 16, "#37474f")
    a.box(C, 175, 520, 70, "استقبال السؤال\n(+ نقطة من الخريطة + سياق المتابعة)", "#e3f2fd", "#1565c0")
    a.line([(C, 106), (C, 140)]); a.line([(C, 210), (C, ys[0] - 60)])
    a.diamond(C, ys[0], 440, 120, "المكان خارج منطقة الدراسة؟\n(القدس، الخليل، رام الله...)")
    a.diamond(C, ys[1], 440, 120, "سؤال «كم عدد المعاصر»؟")
    a.diamond(C, ys[2], 460, 130, "نقطة من الخريطة،\nأو متابعة بنطاق جديد؟")
    a.diamond(C, ys[3], 440, 120, "حُدِّدت قرية أو بلدة؟")
    a.diamond(C, ys[4], 440, 120, "الكلمات المفتاحية\nحددت الأداة؟")
    a.diamond(C, ys[5], 440, 120, "النموذج المحلي متاح؟")
    hs = [60, 60, 65, 60, 60, 60]
    for i in range(5):
        a.line([(C, ys[i] + hs[i]), (C, ys[i + 1] - hs[i + 1])]); a.text(C + 14, ys[i] + hs[i] + 28, "لا", 15, "#c62828", anchor="start")
    yes = [(ys[0], "رسالة: هذا المكان خارج\nمنطقة الدراسة (جنين، طوباس، نابلس)", "#ffebee", "#c62828"),
           (ys[1], "عدد المعاصر في القاعدة\nمقابل إحصاء PCBS مع تنبيه النقص", "#e8f5e9", "#2e7d32"),
           (ys[2], "تحليل حول النقطة أو المركز المحفوظ:\nمعاصر قريبة، أو هل المعاصر كافية", "#e8f5e9", "#2e7d32"),
           (ys[3], "معاصر قريبة، تحليل الموقع،\nأو معلومات المكان (سكان 2017 و2021)", "#e8f5e9", "#2e7d32"),
           (ys[4], "استدعاء الأداة المحددة", "#e8f5e9", "#2e7d32")]
    for yy, t, f, s in yes:
        a.line([(C + 230, yy), (TR - 220, yy)]); a.text(C + 262, yy - 8, "نعم", 15, "#2e7d32")
        a.box(TR, yy, 440, 80, t, f, s, 15)
    a.box(C, 1340, 460, 70, "تصنيف السؤال إلى أداة بالنموذج المحلي", "#f3e5f5", "#8e24aa")
    a.line([(C, ys[5] + 60), (C, 1305)]); a.text(C + 14, ys[5] + 88, "نعم", 15, "#2e7d32", anchor="start")
    a.box(TR, ys[5], 440, 70, "لا: يُعتبر السؤال عن الوثائق\n(بحث RAG بالكلمات)", "#fff3e0", "#ef6c00", 15)
    a.line([(C + 220, ys[5]), (TR - 220, ys[5])]); a.text(C + 262, ys[5] - 8, "لا", 15, "#c62828")
    a.box(C, 1460, 600, 80, "تنفيذ الأداة عبر MCP (قراءة فقط)\nأو بحث RAG مع استشهاد المادة والصفحة", "#fffde7", "#f9a825")
    a.line([(C, 1375), (C, 1420)])
    a.box(C, 1580, 520, 70, "ملاحظات: ثقة منخفضة، لا نص صريح،\nأرقام السكان بسنة ومصدر", "#e8f5e9", "#2e7d32", 15)
    a.line([(C, 1500), (C, 1545)])
    a.diamond(C, 1700, 440, 100, "النموذج المحلي متاح؟")
    a.line([(C, 1615), (C, 1650)])
    a.box(TR, 1700, 440, 70, "شرح النتيجة بالعربية (بث تدريجي)", "#f3e5f5", "#8e24aa", 15)
    a.line([(C + 220, 1700), (TR - 220, 1700)]); a.text(C + 262, 1692, "نعم", 15, "#2e7d32")
    a.box(C, 1810, 520, 70, "عرض الجدول والخريطة والملاحظة والمصادر\nوحفظ ctx للمتابعة", "#e3f2fd", "#1565c0", 15)
    a.line([(C, 1750), (C, 1775)]); a.text(C + 14, 1768, "لا", 15, "#c62828", anchor="start")
    a.line([(TR, 1735), (TR, 1810), (C + 260, 1810)])
    a.circle(C, 1880, 14, "#37474f"); a.line([(C, 1845), (C, 1866)])
    trunk = 1470
    for yy in (ys[0], ys[1], ys[2], ys[3], ys[4]):
        a.line([(TR + 220, yy), (trunk, yy)], arrow=False, color="#9e9e9e", dash=True)
    a.line([(trunk, ys[0]), (trunk, 1580), (C + 260, 1580)], color="#9e9e9e", dash=True)
    a.line([(TR, ys[5] + 35), (TR, 1460), (C + 300, 1460)], color="#9e9e9e", dash=True)
    a.save("activity")

if __name__ == "__main__":
    architecture(); sequence(); activity(); print("done", OUT)
