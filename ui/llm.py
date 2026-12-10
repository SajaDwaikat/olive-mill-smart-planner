"""Local LLM (Ollama) tool-calling layer. No external API: everything runs on this computer.
The model decides which read-only tool to call; the tools are the same ones the MCP server exposes.
"""
import json, os, inspect, time, urllib.request, urllib.error
import olive_mcp_server as T

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLIVE_LLM", "qwen3.5:4b")
TOOLS = ["mills_in_governorate", "mills_near_community", "pcbs_population", "mill_data_coverage", "mills_near_hazard",
         "service_gaps", "best_new_mill_sites", "answer_with_sources", "mill_environment_screening"]

SYSTEM = """مساعد لمشروع معاصر الزيتون في جنين وطوباس ونابلس (فلسطين).
- استخدم الأدوات دائماً، واعتمد على نتائجها فقط ولا تخترع أرقاماً أو أسماء.
- للقوانين والشروط استخدم answer_with_sources واذكر المادة والوثيقة.
- أجب بالعربية البسيطة في 5 جمل كحد أقصى. أسماء المحافظات للأدوات: Jenin, Tubas, Nablus.
- تنبيه عند الحاجة: قاعدة المعاصر عينة جزئية (30 من 116)."""

def _schema(fn):
    props, req = {}, []
    for n, p in inspect.signature(fn).parameters.items():
        a = str(p.annotation)
        t = "number" if "float" in a else "integer" if "int" in a else "string"
        props[n] = {"type": t}
        if p.default is inspect.Parameter.empty:
            req.append(n)
    doc = (inspect.getdoc(fn) or "").strip().split("\n\n")[0].replace("\n", " ")[:130]
    return {"type": "function", "function": {"name": fn.__name__, "description": doc,
            "parameters": {"type": "object", "properties": props, "required": req}}}

def tool_specs():
    return [_schema(getattr(T, n)) for n in TOOLS if hasattr(T, n)]

_st = {"t": 0, "v": None}
def status():
    if time.time() - _st["t"] < 8 and _st["v"] is not None:
        return _st["v"]
    v = {"ollama": False, "model": MODEL, "model_ready": False}
    try:
        d = json.loads(urllib.request.urlopen(OLLAMA + "/api/tags", timeout=2).read())
        v["ollama"] = True
        names = [m["name"] for m in d.get("models", [])]
        v["installed"] = names
        v["model_ready"] = any(n == MODEL or n == MODEL + ":latest" for n in names)
    except Exception:
        pass
    _st.update(t=time.time(), v=v)
    return v

def _chat(messages, tools):
    body = {"model": MODEL, "messages": messages, "tools": tools, "stream": False, "think": False,
            "keep_alive": "30m", "options": {"temperature": 0.2, "num_ctx": 4096, "num_predict": 380}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode("utf8"),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read().decode("utf8"))["message"]

def _compact(res):
    """What the model sees: no geometries, capped size."""
    if isinstance(res, dict) and "features" in res:
        rows = [f["properties"] for f in res["features"]]
        res = {"count": len(rows), "items": rows[:8]}
    elif isinstance(res, list):
        res = {"count": len(res), "items": res[:8]}
    s = json.dumps(res, ensure_ascii=False, default=str)
    return s[:1800] + (" …(مقتطع)" if len(s) > 1800 else "")

def run(question):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    tools = tool_specs()
    used, mapfc, sources = [], None, []
    for _ in range(3):
        m = _chat(msgs, tools)
        calls = m.get("tool_calls") or []
        if not calls:
            return {"kind": "llm", "text": m.get("content", "").strip(), "tools": used, "map": mapfc, "sources": sources, "model": MODEL}
        msgs.append(m)
        for c in calls:
            name = c["function"]["name"]
            args = c["function"].get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args or "{}")
            try:
                if name not in TOOLS:
                    raise ValueError("unknown tool")
                res = getattr(T, name)(**args)
                used.append(name)
                if isinstance(res, dict) and "features" in res and not mapfc:
                    mapfc = res
                if name == "answer_with_sources":
                    sources += [{"n": s["n"], "citation": s["citation"], "superseded": s.get("superseded")} for s in res.get("sources", [])]
                if name == "answer_with_sources":
                    out = "\n".join("[%s] %s\n%s" % (x["n"], x["citation"], x["text"][:380]) for x in res.get("sources", [])[:3]) or "لا نتائج"
                else:
                    out = _compact(res)
            except Exception as e:
                out = "خطأ في الأداة: " + str(e)[:200]
            msgs.append({"role": "tool", "tool_name": name, "content": out})
    return {"kind": "llm", "text": "لم أستطع إكمال الجواب ضمن عدد المحاولات المسموح.", "tools": used, "map": mapfc, "sources": sources, "model": MODEL}


EXPLAIN_SYS = """أنت مساعد لمشروع معاصر الزيتون في جنين وطوباس ونابلس. اكتب جواباً قصيراً بالعربية البسيطة (حتى 5 جمل)
اعتماداً على النتائج المعطاة فقط، دون اختراع أرقام أو أسماء. للنصوص القانونية اذكر رقم المصدر [1] والمادة. إذا لم تكفِ النتائج فقل ذلك."""

def _facts(r):
    d = r.get("data")
    if r.get("kind") == "siting":
        sm = d["summary"]
        c = [{k: x[k] for k in ("rank", "score", "d_mill_km", "underserved_5km", "underserved_pop", "dist_from_place_km") if k in x} for x in sm["candidates"][:4]]
        return json.dumps({"النطاق": sm["scope"], "الحكم": sm["verdict"], "ملخص": sm["text"], "قرى_بعيدة": sm["underserved_top"][:5], "مواقع_مقترحة": c}, ensure_ascii=False)
    if r.get("kind") == "docs":
        return "\n".join("[%s] %s\n%s" % (x["n"], x["citation"], x["text"][:380]) for x in (d or {}).get("sources", [])[:3]) or "لا نتائج"
    return _compact(d)

def explain(question, r):
    """Streams the local model's Arabic explanation of an already-computed tool result (token by token)."""
    user = "السؤال: %s\nالأداة: %s\nالنتائج:\n%s" % (question, r.get("tool"), _facts(r))
    body = {"model": MODEL, "stream": True, "think": False, "keep_alive": "30m",
            "messages": [{"role": "system", "content": EXPLAIN_SYS}, {"role": "user", "content": user}],
            "options": {"temperature": 0.2, "num_ctx": 3072, "num_predict": 260}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode("utf8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        for line in resp:
            if not line.strip():
                continue
            j = json.loads(line)
            t = (j.get("message") or {}).get("content", "")
            if t:
                yield t
            if j.get("done"):
                break


ROUTER_SYS = """أنت مصنّف أسئلة لنظام معاصر الزيتون في جنين وطوباس ونابلس. أخرج JSON فقط بالشكل {"tool":...,"place":...,"gov":...,"kind":...,"query":...}.
الأدوات:
mills_gov = معاصر محافظة (gov)
mills_near_place = معاصر قرب مكان (place)
site_advice = أفضل مكان لبناء معصرة أو هل المعاصر كافية (place أو gov)
service_gaps = قرى بعيدة عن المعاصر (gov)
hazard = معاصر قرب ينابيع أو محميات أو أودية أو آبار (kind: springs|protected_areas|waterways|water_infra)
population = سكان (gov)
coverage = تغطية بيانات المعاصر وعددها
place_info = معلومات عن قرية أو مكان (place)
docs = قوانين وتعليمات وشروط وعقوبات وتراخيص (query)
none = سؤال لا علاقة له بالمعاصر والزيتون في المنطقة أو لا بيانات له
gov أحد: Jenin أو Tubas أو Nablus أو null.
أمثلة:
س: كم عدد سكان طمون؟ ج: {"tool":"place_info","place":"طمون"}
س: هل توجد معاصر قريبة من المحميات؟ ج: {"tool":"hazard","kind":"protected_areas"}
س: كم سعر كيلو الزيت اليوم؟ ج: {"tool":"none"}
س: ما عقوبة تشغيل معصرة بدون ترخيص؟ ج: {"tool":"docs","query":"عقوبة تشغيل معصرة بدون ترخيص"}
س: هل تكفي المعاصر في عرابة؟ ج: {"tool":"site_advice","place":"عرابة"}"""

def classify(question):
    body = {"model": MODEL, "stream": False, "think": False, "format": "json", "keep_alive": "30m",
            "messages": [{"role": "system", "content": ROUTER_SYS}, {"role": "user", "content": "س: " + question + " ج:"}],
            "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 70}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode("utf8"), headers={"Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(req, timeout=180).read().decode("utf8"))["message"]["content"]
    return json.loads(out)
