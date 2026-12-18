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
import olive_mcp_server  # noqa: F401 (db helpers/signatures)
from mcp_bridge import T   # every tool call goes through the real MCP protocol


class _SitingMCP:
    """Same interface as ui/siting.py, but every call goes through the MCP server (tools/call)."""
    def site_advisor(self, c=None, place=None, gov=None, radius_km=5.0, top=5, center=None):
        kw = {"gov": gov, "place": place, "radius_km": radius_km}
        if center:
            kw.update(x=center["x"], y=center["y"], lon=center.get("lon"), lat=center.get("lat"), place=center.get("name") or place)
        return T.site_advisor(**kw)

    def mills_near(self, c, center, radius_km=5.0):
        return T.mills_near_place(x=center["x"], y=center["y"], radius_km=radius_km)


siting = _SitingMCP()
from starlette.applications import Starlette
from starlette.responses import JSONResponse, FileResponse, StreamingResponse
from starlette.routing import Route, Mount
import psycopg
import re as _re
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
    if any(w in qn for w in ("قانون", "تعليمات", "ترخيص", "رخصة", "رخصه", "شروط", "مادة", "المادة", "عقوب", "غرام", "نظام", "استراتيج", "مسافة", "مخالف")):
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
    return "unknown"

_NAMES = []
def nz(s):
    return norm(s).replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")

def find_comm(qn):
    """Longest community name (from clean.communities) that appears in the question, else None."""
    if not _NAMES:
        with conn() as c:
            for (n,) in c.execute("select distinct communityname_arabic from clean.communities where communityname_arabic is not null"):
                n = n.strip()
                if len(n) >= 3:
                    _NAMES.append((nz(n), n))
    q = nz(qn)
    hits = [(len(k), orig) for k, orig in _NAMES if k in q]
    return max(hits)[1] if hits else None

_PL = []
_STOP = set("""القري قري البعيده بعيده البعيدة اي افضل مكان موقع لبناء بناء معصره معاصر جديد جديده انسب في من على هل ما هو اين اقترح لي مناسب مناسبه مواقع الزيتون زيتون انشاء لانشاء
محافظه قريه بلده منطقه الافضل الانسب اي وين اريد بدي ابني ابنيها ممكن لو سمحت اعطيني ابحث عن حول قرب بالقرب عند داخل مع الى او و""".split())

def _load_places():
    if _PL:
        return
    with conn() as c:
        rows = c.execute("""select communityname_arabic, ST_X(geom), ST_Y(geom), ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326)),
                 governoratename_arabic, 'تجمع' from clean.communities where communityname_arabic is not null""").fetchall()
        rows += c.execute("""select name, ST_X(geom), ST_Y(geom), ST_X(ST_Transform(geom,4326)), ST_Y(ST_Transform(geom,4326)), gov, 'OSM'
                 from clean.osm_places where name ~ '[ء-ي]' and place in ('village','hamlet','town','suburb','neighbourhood','locality','city')""").fetchall()
    seen = set()
    for n, x, y, lo, la, g, src in rows:
        n = (n or "").replace("\u200e", "").strip()
        k = nz(n)
        if len(k) < 3 or k in seen:
            continue
        seen.add(k)
        _PL.append({"name": n, "key": k, "x": float(x), "y": float(y), "lon": float(lo), "lat": float(la),
                    "gov_ar": {"Jenin": "جنين", "Tubas": "طوباس", "Nablus": "نابلس"}.get(g, g), "src": src})

def resolve_place(qn):
    """Longest place name (community or OSM place/neighbourhood) that appears as a whole word (optionally with a
    one-letter prefix like ب/ل/و/في/ال) in the question. Never matches inside another word (e.g. صرة inside معصرة)."""
    _load_places()
    q = nz(qn)
    best = None
    for p in _PL:
        for k in {p["key"], p["key"][2:] if p["key"].startswith("ال") else p["key"]}:
            if len(k) < 3:
                continue
            if _re.search(r"(?<![ء-ي])(?:بال|وال|لل|ال|[بلوفك])?" + _re.escape(k) + r"(?![ء-ي])", q):
                if not best or len(k) > best[0]:
                    best = (len(k), p)
    return best[1] if best else None

def leftover_words(qn, extra=()):
    toks = _re.findall(r"[ء-ي]+", nz(qn))
    govs = {nz(k) for k in GOV}
    return [t for t in toks if len(t) >= 3 and t not in _STOP and t not in govs and t not in extra]

CAPS = ("أقدر أجاوب عن: معاصر أي محافظة أو قرية، القرى البعيدة عن المعاصر، أفضل مكان لبناء معصرة (ومدى كفاية المعاصر الحالية)، "
        "معاصر قرب الينابيع أو المحميات أو الأودية، السكان، تغطية بيانات المعاصر، ومعلومات عن أي قرية، وقوانين وتعليمات المعاصر مع المصدر.")

def place_info(pl):
    pass
    ctr = {"x": pl["x"], "y": pl["y"]}
    a = T.community_access(name=pl["name"])
    rows = siting.mills_near(None, ctr, 5.0)
    d = {"name_ar": pl["name"], "gov": pl["gov_ar"], "lon": pl["lon"], "lat": pl["lat"]}
    if a:
        d.update({"pop_2017": a["pop_2017"], "pop_2021": a["pop_2021"], "nearest_mill_name": a["nearest_mill_name"], "nearest_mill_km": a["nearest_mill_km"],
                  "mills_5km": a["mills_5km"], "mills_10km": a["mills_10km"], "access_class": a["access_class"]})
    else:
        d["mills_5km"] = len(rows)
    note = "معاصر ضمن 5 كم: " + ("، ".join("%s (%s كم)" % (r["name_ar"], r["dist_km"]) for r in rows) if rows else "لا يوجد في قاعدة البيانات")
    note = "السكان: تعداد 2017 (PCBS)، وتقدير 2021 من إسقاطات PCBS. " + note
    return {"kind": "table", "tool": "place_info", "data": [d], "note": note}

HAZ_AR = {"springs": "الينابيع", "protected_areas": "المحميات", "waterways": "الأودية والمجاري", "water_infra": "الآبار ومنشآت المياه"}


def hazard_answer(kind):
    ar = HAZ_AR.get(kind, kind)
    rows = T.mills_near_hazard(kind, 500)
    if rows:
        return {"kind": "table", "tool": "mills_near_hazard", "data": rows, "note": "معاصر أقرب من 500 م من %s" % ar}
    rows = T.mills_near_hazard(kind, 2000)
    if rows:
        return {"kind": "table", "tool": "mills_near_hazard", "data": rows,
                "note": "لا توجد معصرة ضمن 500 م من %s في بيانات المشروع؛ هذه المعاصر ضمن 2 كم." % ar}
    return {"kind": "info", "tool": "mills_near_hazard",
            "data": {"text": "لا توجد معصرة ضمن 2 كم من %s في بيانات المشروع." % ar}}


def by_tool(spec, q):
    """Dispatch a tool chosen by the local LLM classifier."""
    pass
    t = (spec or {}).get("tool")
    gov = spec.get("gov") if spec.get("gov") in ("Jenin", "Tubas", "Nablus") else gov_of(norm(q))
    pl = resolve_place(spec["place"]) if spec.get("place") else None
    if pl and gov and nz(pl["name"]) in {nz(k) for k in GOV}:
        pl = None
    if t == "mills_gov":
        return {"kind": "map", "tool": "mills_in_governorate" if gov else "map_layer", "data": T.mills_in_governorate(gov) if gov else T.map_layer("olive_mills", None, 500)}
    if t == "mills_near_place" and pl:
        with conn() as c:
            rows = siting.mills_near(c, pl, 5.0)
        return {"kind": "table", "tool": "mills_near_place", "data": rows, "note": "المعاصر ضمن 5 كم من: %s" % pl["name"]}
    if t == "site_advice":
        with conn() as c:
            d = siting.site_advisor(c, place=pl["name"], center=pl) if pl else siting.site_advisor(c, gov=gov)
        return {"kind": "siting", "tool": "site_advisor", "data": d}
    if t == "service_gaps":
        return {"kind": "table", "tool": "service_gaps", "data": T.service_gaps(gov, "gap_over_10km", 20), "note": "قرى لا توجد معصرة ضمن 10 كم منها."}
    if t == "hazard":
        k = next((v for w, v in HAZ if w in norm(q)), "springs")
        return hazard_answer(k)
    if t == "population":
        return {"kind": "table", "tool": "pcbs_population", "data": T.pcbs_population(gov, 2021, 15)}
    if t == "coverage":
        return {"kind": "table", "tool": "mill_data_coverage", "data": T.mill_data_coverage()}
    if t == "place_info" and pl:
        return place_info(pl)
    if t == "docs":
        return _docs(spec.get("query") or q, 5)
    return {"kind": "info", "tool": "none", "data": {"text": "ما عندي بيانات تجيب عن هذا السؤال. " + CAPS}}

_AR_DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

def _radius(qn):
    """Distance asked in the question (km or m) -> km, else None."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(كم|كيلومتر|كيلو|متر|م)(?![ء-ي])", qn.translate(_AR_DIG))
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    km = v if m.group(2) in ("كم", "كيلومتر", "كيلو") else v / 1000
    return min(max(km, 0.3), 15.0)


def _point_center(lon, lat):
    with conn() as c:
        x, y = c.execute("select ST_X(g), ST_Y(g) from (select ST_Transform(ST_SetSRID(ST_MakePoint(%s,%s),4326),28191) g) t", (lon, lat)).fetchone()
    return {"name": "الموقع المحدد على الخريطة", "gov_ar": None, "x": float(x), "y": float(y), "lon": lon, "lat": lat}


def _ctx_of(ctr, mode, radius):
    return {"name": ctr["name"], "gov_ar": ctr.get("gov_ar"), "x": ctr["x"], "y": ctr["y"], "lon": ctr["lon"], "lat": ctr["lat"], "mode": mode, "radius": radius}


OUTSIDE = ("القدس", "رام الله", "رامالله", "البيره", "الخليل", "بيت لحم", "اريحا", "قلقيليه", "طولكرم", "سلفيت", "غزه", "رفح", "خان يونس", "دير البلح", "بيت جالا", "يطا", "دورا", "حلحول")
PEN_W = ("غرام", "عقوب", "جزاء", "مخالف")
HELP_Q = ["أين معاصر جنين؟", "المعاصر قرب عرابة", "أفضل مكان لبناء معصرة في طوباس", "القرى البعيدة عن المعاصر في نابلس", "ما شروط ترخيص معصرة الزيتون؟"]


def _docs(q, n=5):
    qz = nz(norm(q))
    qq = q
    pen = any(w in qz for w in PEN_W)
    if pen:
        qq = q + " غرامة عقوبة مخالفة معصرة قانون الزراعة"
    a = T.answer_with_sources(qq, n)
    r = {"kind": "docs", "tool": "answer_with_sources", "data": a}
    if pen:
        r["note"] = ("العقوبات منصوص عليها بقانون الزراعة رقم 2 لسنة 2003 (المواد 78 – 80: حبس وغرامة بحسب الفصل المخالَف) "
                     "وبتعليمات المعاصر. النصوص تربط العقوبة بفصول معينة، فلا أستطيع الجزم بالمبلغ المحدد لمخالفة معصرة بدون ترخيص دون مطابقة الفصل؛ راجعي نص المادة المرفق.")
    elif a.get("confidence") in ("low", "none"):
        r["note"] = "لم أجد في الوثائق المفهرسة نصًا صريحًا يجيب عن هذا السؤال؛ المقاطع المرفقة هي الأقرب فقط."
    elif any(w in qz for w in ("ارتفاع", "طوابق")):
        r["note"] = "الارتفاع وعدد الطوابق في نظام الأبنية (قرار 1/2016) يعتمد على فئة الأرض ومساحة القطعة، وليس رقمًا واحدًا؛ راجعي الجدول في المادة المرفقة."
    return r


def run(q, ctx=None, point=None):
    qz = nz(norm(q))
    if not point and any(nz(o) in qz for o in OUTSIDE) and not any(nz(k) in qz for k in ("جنين", "طوباس", "نابلس")):
        return {"kind": "info", "tool": "none", "data": {"suggest": ["أين معاصر جنين؟", "أين معاصر نابلس؟", "أين معاصر طوباس؟"], "text": "هذا المكان خارج منطقة الدراسة. بيانات المشروع تغطي محافظات جنين وطوباس (مع الأغوار الشمالية) ونابلس فقط، فما عندي معاصر أو تحليل له."}}
    if any(w in qz for w in ("كم عدد", "كم معصر", "عدد المعاصر")) and ("معصر" in qz or "معاصر" in qz) and not any(w in qz for w in ("قرب", "ضمن", "حول", "سكان")):
        cov = T.mill_data_coverage()
        t = "، ".join("%s: %s معصرة في قاعدة البيانات من أصل %s حسب PCBS" % ({"Jenin+Tubas": "جنين وطوباس", "Nablus": "نابلس"}.get(c["area"], c["area"]), c["in_db"], c["pcbs_total"]) for c in cov)
        return {"kind": "info", "tool": "mill_data_coverage", "data": {"text": "عدد المعاصر — " + t + ". العدد في القاعدة أقل من الإحصاء الرسمي لأن البيانات المكانية غير مكتملة؛ لذلك قد يبالغ التحليل بالنقص."}, "table": cov}
    if "تخزين" in qz and any(w in qz for w in ("احسن", "افضل", "اين", "قريه", "مكان")) and not any(w in qz for w in ("كيف", "شروط", "يجب")):
        return {"kind": "info", "tool": "none", "data": {"text": "ما عندي بيانات عن مواقع تخزين الزيت أو سعات المخازن، فما بقدر أرشّح قرية للتخزين. المتوفر: مواقع المعاصر، التجمعات، ملاءمة المواقع، وتعليمات المعاصر (مثل شروط التخزين: اسأليني «كيف يجب تخزين الزيت؟»)."}}
    return _run(q, ctx, point)


def _run(q, ctx=None, point=None):
    qn0 = norm(q)
    qz = nz(qn0)
    rad = _radius(qn0)
    R = rad or 5.0
    SITE_W = ("افضل موقع", "افضل مكان", "انسب موقع", "انسب مكان", "موقع جديد", "مواقع جديده", "مكان جديد", "بناء معصر", "انشاء معصر", "معصره جديده", "اقترح", "مواقع مقترحه", "مواقع مناسبه", "بناء معاصر", "تكفي", "كافيه", "كفايه", "تحتاج معصر", "نقص معاصر", "كافي ", "ناقصه", "ناقص", "فجوه", "فجوات", "شح ", "حلل", "تحليل", "مناطق محتاجه", "غير مخدومه", "بعيده عن")
    g0 = gov_of(qn0)
    is_site = any(w in qz for w in SITE_W)
    near_kw = any(w in qz for w in ("قرب", "بالقرب", "حول", "قريه", "بلده", "حي "))
    is_near = any(w in qz for w in ("معصر", "معاصر", "قرب", "حول", "اين"))
    ctr0, follow = None, False
    if point and point.get("lon") is not None:
        ctr0 = _point_center(float(point["lon"]), float(point["lat"]))
    elif ctx and ctx.get("x") is not None and rad and any(w in qz for w in ("غير", "بدل", "خلي", "وسع", "صغر", "قلل", "زيد", "نفس", "المسافه", "النطاق", "الدائره", "ونفس")) and not resolve_place(qn0):
        ctr0 = {k: ctx.get(k) for k in ("name", "gov_ar", "x", "y", "lon", "lat")}
        follow = True
    if ctr0 is not None:
        near_mode = (follow and ctx.get("mode") == "near" and not is_site) or (not follow and is_near and not is_site and ("معصر" in qz or "معاصر" in qz) and ("قرب" in qz or "قريب" in qz or "حول" in qz))
        if near_mode:
            rows = siting.mills_near(None, ctr0, R)
            return {"kind": "table", "tool": "mills_near_place", "data": rows, "ctx": _ctx_of(ctr0, "near", R),
                    "note": "المعاصر ضمن %g كم من: %s. %s" % (R, ctr0["name"], "" if rows else "لا توجد معاصر في قاعدة البيانات ضمن هذا النطاق.")}
        d0 = siting.site_advisor(None, place=ctr0["name"], radius_km=R, center=ctr0)
        return {"kind": "siting", "tool": "site_advisor", "data": d0, "ctx": _ctx_of(ctr0, "site", R)}
    if is_site or (is_near and (not g0 or near_kw)):
        pass
        pl = resolve_place(qn0)
        if pl and is_site and nz(pl["name"]) in {nz(k) for k in GOV}:
            pl = None
        if pl:
            ctr = {"name": pl["name"], "gov_ar": pl["gov_ar"], "x": pl["x"], "y": pl["y"], "lon": pl["lon"], "lat": pl["lat"]}
            if is_site:
                return {"kind": "siting", "tool": "site_advisor", "ctx": _ctx_of(ctr, "site", R),
                        "data": siting.site_advisor(None, place=pl["name"], radius_km=R, center=ctr)}
            rows = siting.mills_near(None, ctr, R)
            return {"kind": "table", "tool": "mills_near_place", "data": rows, "ctx": _ctx_of(ctr, "near", R),
                    "note": "المعاصر ضمن %g كم من: %s (%s). %s" % (R, pl["name"], pl["gov_ar"] or "", "لا توجد معاصر في قاعدة البيانات ضمن هذا النطاق." if not rows else "")}
        if is_site:
            lw = leftover_words(qn0)
            if lw and not g0:
                return {"kind": "info", "tool": "site_advisor", "data": {"text": "لم أتعرف على المكان «%s» في قاعدة البيانات (التجمعات السكانية + أسماء الأحياء والقرى من OSM). جرّبي كتابة اسم البلدة أو القرية، أو ابحثي عنه من خانة البحث أعلى الخريطة." % " ".join(lw)}}
            return {"kind": "siting", "tool": "site_advisor", "data": siting.site_advisor(None, gov=g0)}
    pl1 = resolve_place(qn0)
    if pl1 and not (g0 and nz(pl1["name"]) in {nz(k) for k in GOV}) and any(w in qz for w in ("سكان", "معلومات", "عن قريه", "عن بلده", "عن حي")):
        return place_info(pl1)
    r = route(q)
    g = gov_of(norm(q))
    _fb = False
    if r == "unknown":
        pl0 = resolve_place(qn0)
        if pl0 and not (g and nz(pl0["name"]) in {nz(k) for k in GOV}):
            return place_info(pl0)
        import llm
        st = llm.status()
        if st["ollama"] and st["model_ready"]:
            try:
                spec = llm.classify(q)
                return by_tool(spec, q)
            except Exception:
                pass
        r = "docs"
        _fb = True
    if r == "docs":
        d = _docs(q, 5)
        if _fb and d["data"].get("confidence") in ("low", "none"):
            return {"kind": "info", "tool": "none", "data": {"text": "ما قدرت أفهم سؤالك بالضبط. جرّبي سؤالاً من هالنوع:", "suggest": HELP_Q}}
        return d
    if r == "gaps":
        return {"kind": "table", "tool": "service_gaps", "data": T.service_gaps(g, "gap_over_10km", 20),
                "note": "قرى لا توجد معصرة ضمن 10 كم منها (حسب بيانات المشروع)."}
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
        return hazard_answer(kind)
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


# ------------------------------------------------------------------ layer registry
# id -> (schema, Arabic name, group, geometry kind, min_zoom (None = load whole layer))
G_MILL, G_POP, G_AGR, G_WAT, G_ENV, G_INF, G_HER = ("المعاصر والتحليل", "السكان والحدود", "الزراعة والأرض",
                                                   "المياه", "البيئة والمحميات", "البنية التحتية", "التراث والقيود")
REG = {
 "olive_mills": ("clean", "المعاصر (قاعدة المشروع)", G_MILL, "pt", None),
 "mill_service_area": ("analysis", "مناطق خدمة المعاصر (3/5/10 كم)", G_MILL, "poly", None),
 "mill_env_screening": ("analysis", "الفحص البيئي للمعاصر (الزيبار)", G_MILL, "pt", None),
 "community_mill_access": ("analysis", "وصول القرى لأقرب معصرة", G_MILL, "pt", None),
 "site_suitability": ("analysis", "ملاءمة مواقع معصرة جديدة (شبكة 500 م)", G_MILL, "poly", None),
 "aoi": ("clean", "حدود المحافظات", G_POP, "poly", None),
 "communities": ("clean", "التجمعات السكانية", G_POP, "pt", None),
 "lgu_boundaries": ("clean", "حدود الهيئات المحلية", G_POP, "poly", None),
 "built_up_2016": ("clean", "المناطق المبنية 2016", G_POP, "poly", None),
 "areas_abc": ("clean", "تصنيف المناطق (A/B/C)", G_POP, "poly", None),
 "olive_groves": ("clean", "بساتين الزيتون", G_AGR, "poly", None),
 "agri_land_class": ("clean", "تصنيف الأراضي الزراعية", G_AGR, "poly", None),
 "land_cover": ("clean", "الغطاء الأرضي", G_AGR, "poly", 10),
 "soil": ("clean", "التربة", G_AGR, "poly", None),
 "geology": ("clean", "الجيولوجيا", G_AGR, "poly", 9),
 "rocks": ("clean", "الصخور", G_AGR, "poly", None),
 "osm_agriculture": ("clean", "زراعة (OSM)", G_AGR, "poly", 11),
 "osm_forest_scrub": ("clean", "أحراش وغابات (OSM)", G_AGR, "poly", 10),
 "osm_landuse": ("clean", "استخدامات الأراضي (OSM)", G_AGR, "poly", 11),
 "osm_parks": ("clean", "حدائق ومتنزهات (OSM)", G_AGR, "poly", 11),
 "wells": ("clean", "الآبار", G_WAT, "pt", None),
 "osm_springs": ("clean", "الينابيع (OSM)", G_WAT, "pt", None),
 "osm_water_infra": ("clean", "منشآت المياه (OSM)", G_WAT, "pt", None),
 "streams": ("clean", "الأودية والمجاري", G_WAT, "line", None),
 "osm_waterways": ("clean", "المجاري المائية (OSM)", G_WAT, "line", 10),
 "streams_dem": ("clean", "مجاري مشتقة من DEM", G_WAT, "line", 11),
 "protected_areas_wdpca": ("clean", "المحميات (UNEP-WDPCA)", G_ENV, "poly", None),
 "osm_protected_areas": ("clean", "محميات (OSM)", G_ENV, "poly", None),
 "dumping_sites": ("clean", "مكبّات النفايات", G_ENV, "pt", None),
 "construction_waste_sites": ("clean", "مكبّات مخلفات البناء", G_ENV, "pt", None),
 "osm_waste_sites": ("clean", "مواقع نفايات (OSM)", G_ENV, "poly", None),
 "roads_pcbs": ("clean", "الطرق (PCBS)", G_INF, "line", 12),
 "paved_roads": ("clean", "الطرق المعبّدة", G_INF, "line", 12),
 "osm_roads": ("clean", "الطرق (OSM)", G_INF, "line", 12),
 "buildings": ("clean", "المباني (صور جوية)", G_INF, "poly", 14),
 "osm_buildings": ("clean", "المباني (OSM)", G_INF, "poly", 14),
 "health_facilities": ("clean", "المنشآت الصحية", G_INF, "pt", None),
 "schools": ("clean", "المدارس", G_INF, "pt", None),
 "facilities_osm": ("clean", "مرافق (OSM)", G_INF, "pt", 11),
 "osm_power_lines": ("clean", "خطوط الكهرباء", G_INF, "line", 10),
 "industrial_areas": ("clean", "المناطق الصناعية", G_INF, "poly", None),
 "industrial_cities": ("clean", "المدن الصناعية", G_INF, "poly", None),
 "archaeological_sites": ("clean", "المواقع الأثرية", G_HER, "pt", None),
 "checkpoints": ("clean", "الحواجز", G_HER, "pt", None),
 "osm_separation_barrier": ("clean", "جدار الفصل", G_HER, "line", None),
 "military_bases": ("clean", "القواعد العسكرية", G_HER, "poly", None),
 "colonies": ("clean", "المستعمرات", G_HER, "poly", None),
}
DROP = {"gid", "fid", "objectid", "objectid_1", "geom", "layername_arabic", "layername_english", "created_user",
        "created_date", "last_edited_user", "last_edited_date", "pk", "shape_area", "shape_length", "shape__length",
        "n_dbo_landcover_area", "n_dbo_rocks_area", "z_order", "osm_way_id", "link", "ready", "communitycount"}
MAXF = 8000

def conn():
    return psycopg.connect(host=os.environ["PGHOST"], port=os.environ.get("PGPORT", "5432"), dbname=os.environ["PGDATABASE"],
                           user=os.environ["PGUSER"], password=os.environ["PGPASSWORD"], connect_timeout=8)

def clean_props(p):
    out = {}
    for k, v in p.items():
        if k in DROP or k.startswith("shape_") or v in (None, "", "null"):
            continue
        if isinstance(v, float):
            v = round(v, 2)
        out[k] = v
    return out

_counts = {}
def counts():
    if not _counts:
        with conn() as c:
            for i, (sch, *_r) in REG.items():
                try:
                    _counts[i] = c.execute(f'select count(*) from "{sch}"."{i}"').fetchone()[0]
                except Exception:
                    c.rollback(); _counts[i] = None
    return _counts

async def catalog(request):
    cn = counts()
    return JSONResponse([{"id": i, "name": v[1], "group": v[2], "kind": v[3], "min_zoom": v[4], "count": cn.get(i)}
                         for i, v in REG.items() if cn.get(i)])

async def layer(request):
    i = request.path_params["name"]
    if i not in REG:
        return JSONResponse({"error": "unknown layer"}, status_code=404)
    sch, _n, _g, kind, minz = REG[i]
    qp = request.query_params
    z = float(qp.get("z", 9))
    where, params = "true", []
    if qp.get("bbox"):
        w, s, e, n = [float(x) for x in qp["bbox"].split(",")]
        where = "geom && ST_Transform(ST_MakeEnvelope(%s,%s,%s,%s,4326),28191)"
        params = [w, s, e, n]
    elif minz:
        return JSONResponse({"error": "bbox required"}, status_code=400)
    geomexpr = "geom" if kind == "pt" else "ST_SimplifyPreserveTopology(geom, %s)"
    sql = (f'select ST_AsGeoJSON(ST_Transform({geomexpr},4326),5), to_jsonb(t) - \'geom\' from "{sch}"."{i}" t '
           f'where {where} limit {MAXF + 1}')
    args = ([100000 / 2 ** z] if kind != "pt" else []) + params
    with conn() as c:
        rows = c.execute(sql, args).fetchall()
    trunc = len(rows) > MAXF
    feats = [{"type": "Feature", "geometry": json.loads(g), "properties": clean_props(p)} for g, p in rows[:MAXF] if g]
    return JSONResponse({"type": "FeatureCollection", "features": feats, "truncated": trunc})

async def mills(request):
    with conn() as c:
        rows = c.execute("""select m.gid,m.name_ar,m.name_en,m.mill_type,m.gov,m.confidence,
            ST_X(ST_Transform(m.geom,4326)),ST_Y(ST_Transform(m.geom,4326)),e.flag
            from clean.olive_mills m left join analysis.mill_env_screening e on e.mill_gid=m.gid order by m.gov,m.gid""").fetchall()
    k = ("gid", "name_ar", "name_en", "mill_type", "gov", "confidence", "lon", "lat", "flag")
    return JSONResponse([dict(zip(k, r)) for r in rows])

async def mill(request):
    gid = int(request.path_params["gid"])
    with conn() as c:
        cur = c.cursor()
        cur.execute("select to_jsonb(m)-'geom'-'osm_id' from clean.olive_mills m where gid=%s", (gid,))
        r = cur.fetchone()
        if not r:
            return JSONResponse({"error": "not found"}, status_code=404)
        cur.execute("select to_jsonb(e)-'geom' from analysis.mill_env_screening e where mill_gid=%s", (gid,))
        e = cur.fetchone()
        cur.execute("select km,communities,population,round(grove_km2::numeric,2) from analysis.mill_service_area where mill_gid=%s order by km", (gid,))
        sa = [dict(zip(("km", "communities", "population", "grove_km2"), x)) for x in cur.fetchall()]
        cur.execute("select name_ar,gov,pop,nearest_mill_km from analysis.community_mill_access where nearest_mill_gid=%s order by nearest_mill_km limit 15", (gid,))
        cm = [dict(zip(("name_ar", "gov", "pop", "km"), x)) for x in cur.fetchall()]
    try:
        terrain = T.mill_terrain(gid)
    except Exception:
        terrain = None
    return JSONResponse(json.loads(json.dumps({"mill": clean_props(r[0]), "env": clean_props(e[0]) if e else None,
                                               "service": sa, "communities": cm, "terrain": terrain}, default=str)))

async def stats(request):
    with conn() as c:
        q = lambda s: c.execute(s).fetchone()[0]
        d = {"mills": q("select count(*) from clean.olive_mills"),
             "communities": q("select count(*) from analysis.community_mill_access"),
             "gap": q("select count(*) from analysis.community_mill_access where access_class='gap_over_10km'"),
             "sites": q("select count(*) from analysis.site_suitability where suit_class='high'"),
             "flagged": q("select count(*) from analysis.mill_env_screening where flag<>''"),
             "groves_km2": float(q("select round(sum(area_km2)::numeric,1) from clean.olive_groves"))}
    return JSONResponse(d)

async def docs(request):
    return JSONResponse(json.loads(json.dumps(T.list_documents(), default=str)))

async def llm_status(request):
    import llm
    return JSONResponse(llm.status())

async def ask(request):
    from starlette.concurrency import run_in_threadpool
    import llm
    body = await request.json()
    q = (body.get("q") or "").strip()
    if not q:
        return JSONResponse({"error": "empty"}, status_code=400)
    st = llm.status()
    try:
        if st["ollama"] and st["model_ready"] and body.get("mode", "llm") == "llm":
            try:
                r = await run_in_threadpool(llm.run, q)
                return JSONResponse(json.loads(json.dumps(r, default=str, ensure_ascii=False)))
            except Exception as e:
                r = run(q)
                r["fallback"] = "تعذر استخدام النموذج المحلي (%s)؛ أجبت بالطريقة البسيطة." % str(e)[:80]
                return JSONResponse(json.loads(json.dumps(r, default=str, ensure_ascii=False)))
        r = run(q)
        r["fallback"] = "النموذج المحلي غير مفعّل؛ أجبت بالطريقة البسيطة (كلمات مفتاحية)."
        return JSONResponse(json.loads(json.dumps(r, default=str, ensure_ascii=False)))
    except Exception as e:
        return JSONResponse({"kind": "error", "error": str(e)[:300]}, status_code=500)

async def places(request):
    q = (request.query_params.get("q") or "").strip()
    if len(q) < 2:
        return JSONResponse([])
    pat = "%" + q.replace("%", "") + "%"
    with conn() as c:
        rows = c.execute("""select c.gid, c.communityname_arabic, c.communityname_english, c.governoratename_arabic,
              ST_X(ST_Transform(c.geom,4326)), ST_Y(ST_Transform(c.geom,4326)),
              a.pop, a.nearest_mill_name, a.nearest_mill_km, a.mills_5km, a.mills_10km, a.access_class
            from clean.communities c left join analysis.community_mill_access a on a.community_gid = c.gid
            where c.communityname_arabic ilike %s or c.communityname_english ilike %s
            order by (c.communityname_arabic ilike %s) desc, c.communityname_arabic limit 12""", (pat, pat, q + "%")).fetchall()
    k = ("gid", "name_ar", "name_en", "gov_ar", "lon", "lat", "pop", "nearest_mill", "nearest_km", "mills_5km", "mills_10km", "access")
    return JSONResponse(json.loads(json.dumps([dict(zip(k, r)) for r in rows], default=str)))

async def ask_stream(request):
    import llm
    body = await request.json()
    q = (body.get("q") or "").strip()
    if not q:
        return JSONResponse({"error": "empty"}, status_code=400)
    def gen():
        try:
            r = run(q, body.get("ctx"), body.get("point"))
        except Exception as e:
            yield json.dumps({"type": "data", "kind": "error", "error": str(e)[:300]}, ensure_ascii=False) + "\n"
            return
        st = llm.status()
        ready = st["ollama"] and st["model_ready"]
        if not ready:
            r["fallback"] = "النموذج المحلي غير مفعّل؛ هذا جواب بالكلمات المفتاحية."
        yield json.dumps({"type": "data", **json.loads(json.dumps(r, default=str, ensure_ascii=False))}, ensure_ascii=False) + "\n"
        if ready and r.get("kind") not in ("error", "info"):
            try:
                for t in llm.explain(q, r):
                    yield json.dumps({"type": "token", "t": t}, ensure_ascii=False) + "\n"
            except Exception as e:
                yield json.dumps({"type": "token", "t": "\n(تعذر إكمال شرح النموذج المحلي)"}, ensure_ascii=False) + "\n"
        yield json.dumps({"type": "done"}) + "\n"
    return StreamingResponse(gen(), media_type="application/x-ndjson")

async def index(request):
    return FileResponse(HERE / "static" / "index.html")

app = Starlette(routes=[
    Route("/", index), Route("/api/ask", ask, methods=["POST"]), Route("/api/ask_stream", ask_stream, methods=["POST"]), Route("/api/catalog", catalog),
    Route("/api/layer/{name}", layer), Route("/api/mills", mills), Route("/api/mill/{gid:int}", mill),
    Route("/api/stats", stats), Route("/api/places", places), Route("/api/llm", llm_status), Route("/api/docs", docs),
    Mount("/static", StaticFiles(directory=str(HERE / "static"))),
])
