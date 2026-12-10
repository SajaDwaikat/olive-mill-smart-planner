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
    a = SVG(1500, 1000, "System Architecture: Olive Mill & Supply-Chain Smart Planner")
    a.box(C, 120, 620, 80, "User (web browser)\nArabic chat + map (Leaflet) + map-point picker", "#e3f2fd", "#1565c0")
    a.box(C, 290, 680, 130, "Web app  ui/app.py  (Starlette + uvicorn)\nRouter: keywords + place resolution + follow-up context\nMap point, radius in km/m, out-of-coverage handling", "#e8f5e9", "#2e7d32")
    a.box(1290, 290, 360, 130, "Local LLM: Ollama\nqwen3.5:4b (runs on the laptop)\nclassifies the question, explains results", "#f3e5f5", "#8e24aa")
    a.box(C, 450, 600, 70, "MCP bridge  ui/mcp_bridge.py\nMCP protocol client over stdio", "#fff3e0", "#ef6c00")
    a.box(C, 625, 760, 200, "MCP server  mcp_server/olive_mcp_server.py\nread-only: 21 tools\nMills & communities  |  Site analysis (siting)\nSprings, protected areas, waterways  |  RAG with citations\nPCBS indicators + geography crosswalk", "#fffde7", "#f9a825")
    a.box(C, 870, 720, 130, "Database  PostgreSQL 14 + PostGIS  (olive_gis)\nraw: source data  |  clean: mills, communities, groves, OSM\nanalysis: site suitability, service areas, community access\nrag: document index  |  roles: olive_ro (read), olive_rag_w (index)", "#e0f7fa", "#00838f", 15)
    a.box(1290, 570, 360, 190, "Data sources\nOSM: roads, springs, waterways\nUser-digitised mills (gpkg)\nPCBS: 2017 census, 2021 projection, mill survey\nDEM + rainfall: slope and rain\nGeoMOLG: unavailable (HTTP 403)", "#fafafa", "#757575", 14)
    a.box(1290, 745, 360, 80, "Import & cleaning scripts\n+ PCBS geography crosswalk", "#fafafa", "#757575", 15)
    a.box(1290, 870, 360, 90, "Laws & instructions (PDF)\nsplit by article, then RAG index", "#fafafa", "#757575", 15)
    a.box(110, 870, 190, 90, "QGIS 3.44\nreference for verification", "#ede7f6", "#5e35b1", 14)
    a.box(110, 625, 190, 90, "GeoServer (optional)\nWMS + SLD styles", "#fafafa", "#9e9e9e", 14, True)
    a.line([(C, 160), (C, 225)]); a.text(C + 60, 198, "HTTP + NDJSON streaming", 14, anchor="start")
    a.line([(960, 270), (1110, 270)]); a.line([(1110, 310), (960, 310)]); a.text(1035, 250, "classify / explain", 14)
    a.line([(C, 355), (C, 415)]); a.text(C + 60, 392, "tool call", 14, anchor="start")
    a.line([(C, 485), (C, 525)]); a.text(C + 60, 512, "MCP tools/call", 14, anchor="start")
    a.line([(C, 725), (C, 805)]); a.text(C + 60, 770, "read-only SQL", 14, anchor="start")
    a.line([(1110, 570), (980, 840)], dash=True); a.line([(1110, 745), (980, 860)]); a.line([(1110, 870), (980, 880)])
    a.line([(205, 870), (260, 870)]); a.line([(205, 625), (240, 625)], dash=True, arrow=False)
    a.save("architecture")

def sequence():
    cols = [("User", 1700), ("Browser UI", 1440), ("Web app\napp.py", 1180), ("Local LLM\nOllama", 920), ("MCP bridge\nmcp_bridge", 660), ("MCP server\n(21 tools)", 400), ("Database\nPostGIS", 140)]
    X = {i: c[1] for i, c in enumerate(cols)}
    H = 1370
    a = SVG(1840, H, "Sequence Diagram: from question to answer")
    for n, x in cols:
        a.box(x, 105, 200, 70, n, "#e8eaf6", "#3949ab", 16)
        a.line([(x, 140), (x, H - 30)], arrow=False, dash=True, color="#9e9e9e")
    y = [190]
    def msg(f, t, text, dashed=False):
        yy = y[0]; xf, xt = X[f], X[t]
        if f == t:
            a.line([(xf, yy), (xf - 70, yy), (xf - 70, yy + 36), (xf - 4, yy + 36)], dash=dashed)
            a.text(xf - 80, yy - 8, text, 14, anchor="end")
            y[0] += 70; return
        a.line([(xf, yy), (xt + (8 if xt < xf else -8), yy)], dash=dashed)
        a.text((xf + xt) / 2, yy - 8, text, 14)
        y[0] += 56
    def note(text, h=44, color="#fff8e1", stroke="#f9a825"):
        yy = y[0]
        a.p.append('<rect x="60" y="%s" width="1720" height="%s" rx="8" fill="%s" stroke="%s" stroke-width="1.5" stroke-dasharray="6,4"/>' % (yy - 8, h, color, stroke))
        a.text(920, yy + 16, text, 14, "#5d4037"); y[0] += h + 18
    msg(0, 1, "types a question, or clicks a point on the map")
    msg(1, 2, "POST /api/ask_stream  {q, ctx, point}")
    msg(2, 2, "out-of-coverage check, place resolution, keyword routing")
    note("If keywords do not identify the tool and the local LLM is available")
    msg(2, 3, "classify(q)")
    msg(3, 2, "tool code 1-9", True)
    msg(2, 4, "call(tool, args)")
    msg(4, 5, "MCP tools/call over stdio")
    msg(5, 6, "read-only SQL (role olive_ro)")
    msg(6, 5, "rows / geometries", True)
    note("Legal questions: RAG search over the document index, returns passages with citations (article, page) and a confidence level")
    msg(5, 4, "JSON result", True)
    msg(4, 2, "result", True)
    msg(2, 1, "event 'data': table / map / text + ctx + note", True)
    msg(1, 0, "shows the table and map immediately", True)
    msg(2, 3, "explain(q, result)")
    msg(3, 2, "explanation tokens (streamed)", True)
    msg(2, 1, "'token' events, then 'done'", True)
    msg(1, 0, "explanation appears with sources", True)
    note("Follow-ups: the UI sends the saved ctx (place + radius), e.g. 'make it 800 m', and the analysis is re-run on the same site", 44, "#e8f5e9", "#2e7d32")
    a.save("sequence")

def activity():
    W, H, C, TR = 1500, 1900, 560, 1250
    a = SVG(W, H, "Activity Diagram: how a question is processed")
    ys = [320, 480, 650, 820, 1000, 1170]
    a.circle(C, 90, 16, "#37474f")
    a.box(C, 175, 520, 70, "Receive question\n(+ map point + follow-up context)", "#e3f2fd", "#1565c0")
    a.line([(C, 106), (C, 140)]); a.line([(C, 210), (C, ys[0] - 60)])
    a.diamond(C, ys[0], 440, 120, "Place outside the study area?\n(Jerusalem, Hebron, Ramallah...)")
    a.diamond(C, ys[1], 440, 120, "'How many mills?' question?")
    a.diamond(C, ys[2], 460, 130, "Map point, or follow-up\nwith a new radius?")
    a.diamond(C, ys[3], 440, 120, "Village / town identified?")
    a.diamond(C, ys[4], 440, 120, "Keywords identify\nthe tool?")
    a.diamond(C, ys[5], 440, 120, "Local LLM available?")
    hs = [60, 60, 65, 60, 60, 60]
    for i in range(5):
        a.line([(C, ys[i] + hs[i]), (C, ys[i + 1] - hs[i + 1])]); a.text(C + 14, ys[i] + hs[i] + 28, "No", 15, "#c62828", anchor="start")
    yes = [(ys[0], "Message: outside the study area\n(Jenin, Tubas, Nablus only)", "#ffebee", "#c62828"),
           (ys[1], "Mills in database vs PCBS\ncount, with a gap warning", "#e8f5e9", "#2e7d32"),
           (ys[2], "Analyse around the point / saved centre:\nnearby mills or 'are mills sufficient?'", "#e8f5e9", "#2e7d32"),
           (ys[3], "Nearby mills, site analysis, or place info\n(population 2017 + 2021 with source)", "#e8f5e9", "#2e7d32"),
           (ys[4], "Call the identified tool", "#e8f5e9", "#2e7d32")]
    for yy, t, f, s2 in yes:
        a.line([(C + 230, yy), (TR - 220, yy)]); a.text(C + 262, yy - 8, "Yes", 15, "#2e7d32")
        a.box(TR, yy, 440, 80, t, f, s2, 15)
    a.box(C, 1340, 460, 70, "LLM classifies the question into a tool", "#f3e5f5", "#8e24aa")
    a.line([(C, ys[5] + 60), (C, 1305)]); a.text(C + 14, ys[5] + 88, "Yes", 15, "#2e7d32", anchor="start")
    a.box(TR, ys[5], 440, 70, "No: treat as a document question\n(RAG keyword search)", "#fff3e0", "#ef6c00", 15)
    a.line([(C + 220, ys[5]), (TR - 220, ys[5])]); a.text(C + 262, ys[5] - 8, "No", 15, "#c62828")
    a.box(C, 1460, 600, 80, "Run the tool through MCP (read-only)\nor RAG search with article + page citation", "#fffde7", "#f9a825")
    a.line([(C, 1375), (C, 1420)])
    a.box(C, 1580, 520, 70, "Notes: low confidence, no explicit text,\npopulation shown with year and source", "#e8f5e9", "#2e7d32", 15)
    a.line([(C, 1500), (C, 1545)])
    a.diamond(C, 1700, 440, 100, "Local LLM available?")
    a.line([(C, 1615), (C, 1650)])
    a.box(TR, 1700, 440, 70, "Explain the result in Arabic (streamed)", "#f3e5f5", "#8e24aa", 15)
    a.line([(C + 220, 1700), (TR - 220, 1700)]); a.text(C + 262, 1692, "Yes", 15, "#2e7d32")
    a.box(C, 1810, 520, 70, "Show table / map + note + sources\nand save ctx for follow-ups", "#e3f2fd", "#1565c0", 15)
    a.line([(C, 1750), (C, 1775)]); a.text(C + 14, 1768, "No", 15, "#c62828", anchor="start")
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
