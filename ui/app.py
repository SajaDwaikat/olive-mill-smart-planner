"""Arabic chat + map UI backend (Starlette). Reuses the same read-only tools as the MCP server.
Run:  see ui/README_AR.md
"""
import os, sys, json, re
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mcp_server"))
envf = HERE.parent / "mcp_server" / ".env"
if envf.exists():
    for l in envf.read_text(encoding="utf8").splitlines():
        l = l.strip()
        if "=" in l and not l.startswith("#"):
            k, v = l.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))
import olive_mcp_server as T
from starlette.applications import Starlette
from starlette.responses import JSONResponse, FileResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles

GOV = {"جنين": "Jenin", "طوباس": "Tubas", "الاغوار": "Tubas", "الأغوار": "Tubas", "نابلس": "Nablus"}
HAZ = [("نبع", "springs"), ("ينابيع", "springs"), ("عيون", "springs"), ("محمي", "protected_areas"),
       ("وادي", "waterways"), ("مجرى", "waterways"), ("ابار", "water_infra"), ("آبار", "water_infra"), ("بئر", "water_infra")]

def norm(s):
    return re.sub(r"[\u064b-\u0652]", "", s).replace("ـ", "")

def gov_of(q):
    for k, v in GOV.items():
        if k in q:
            return v
    return None

def route(q):
    """Rule-based router (no LLM): picks the right read-only tool from Arabic keywords."""
    qn = norm(q)
    g = gov_of(qn)
    if any(w in qn for w in ("قانون", "تعليمات", "ترخيص", "شروط", "مادة", "المادة", "عقوب", "غرام", "نظام", "استراتيج", "مسافة", "مخالف")):
        return "docs"
    if any(w in qn for w in ("فجوة", "فجوات", "بعيد", "بدون معصرة", "بلا معصرة", "تخدم", "خدمة")):
        return "gaps"
    if any(w in qn for w in ("موقع جديد", "مواقع جديدة", "افضل موقع", "أفضل موقع", "اقترح", "انشاء معصرة", "إنشاء معصرة", "معصرة جديدة")):
        return "sites"
    if any(w in qn for w in ("تغطية", "اكتمال", "كم معصرة", "عدد المعاصر", "ناقص")):
        return "coverage"
    if any(w in qn for w in ("زيبار", "بيئي", "خطر", "تلوث", "قريبة من", "قريبه من")) or any(k in qn for k, _ in HAZ):
        return "hazard"
    if "سكان" in qn:
        return "pop"
    if "قرب" in qn or "بالقرب" in qn or "حول" in qn:
        return "near"
    if any(w in qn for w in ("معصر", "معاصر", "مواقع", "اين", "أين")):
        return "mills"
    return "docs"

def run(q):
    r = route(q)
    g = gov_of(norm(q))
    if r == "docs":
        a = T.answer_with_sources(q, 5)
        return {"kind": "docs", "tool": "answer_with_sources", "data": a}
    if r == "gaps":
        return {"kind": "table", "tool": "service_gaps", "data": T.service_gaps(g, "gap_over_10km", 20),
                "note": "قرى لا توجد معصرة ضمن 10 كم منها (حسب قاعدة البيانات الحالية، وهي عينة ناقصة)."}
    if r == "sites":
        return {"kind": "table", "tool": "best_new_mill_sites", "data": T.best_new_mill_sites(g, 10),
                "note": "مواقع مرشّحة فقط وليست مسحاً ميدانياً؛ الأوزان مفترضة وتحتاج مراجعة الدكتور."}
    if r == "coverage":
        return {"kind": "table", "tool": "mill_data_coverage", "data": T.mill_data_coverage()}
    if r == "hazard":
        kind = "springs"
        for k, v in HAZ:
            if k in norm(q):
                kind = v
                break
        return {"kind": "table", "tool": "mills_near_hazard", "data": T.mills_near_hazard(kind, 500),
                "note": "معاصر على مسافة أقل من 500 م من: %s" % kind}
    if r == "pop":
        return {"kind": "table", "tool": "pcbs_population", "data": T.pcbs_population(g, 2021, 15)}
    if r == "near":
        m = re.search(r"(?:قرب|بالقرب من|حول)\s+(?:قرية|بلدة|مدينة)?\s*([\u0600-\u06FF\- ]+)", norm(q))
        if m:
            c = m.group(1).strip()
            d = T.mills_near_community(c, 5)
            return {"kind": "table", "tool": "mills_near_community", "data": d, "note": "المعاصر ضمن 5 كم من: " + c}
    fc = T.mills_in_governorate(g) if g else T.map_layer("olive_mills", None, 500)
    return {"kind": "map", "tool": "mills_in_governorate" if g else "map_layer", "data": fc}

async def ask(request):
    body = await request.json()
    q = (body.get("q") or "").strip()
    if not q:
        return JSONResponse({"error": "empty"}, status_code=400)
    try:
        return JSONResponse(json.loads(json.dumps(run(q), default=str, ensure_ascii=False)))
    except Exception as e:
        return JSONResponse({"kind": "error", "error": str(e)[:300]}, status_code=500)

async def layer(request):
    name = request.path_params["name"]
    gov = request.query_params.get("gov")
    try:
        return JSONResponse(json.loads(json.dumps(T.map_layer(name, gov, 2000), default=str)))
    except Exception as e:
        return JSONResponse({"error": str(e)[:300]}, status_code=400)

async def layers(request):
    return JSONResponse(sorted(T.LAYERS))

async def index(request):
    return FileResponse(HERE / "static" / "index.html")

app = Starlette(routes=[
    Route("/", index), Route("/api/ask", ask, methods=["POST"]),
    Route("/api/layers", layers), Route("/api/layer/{name}", layer),
    Mount("/static", StaticFiles(directory=str(HERE / "static"))),
])
