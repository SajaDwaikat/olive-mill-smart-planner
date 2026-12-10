"""Local LLM (Ollama) tool-calling layer. No external API: everything runs on this computer.
The model decides which read-only tool to call; the tools are the same ones the MCP server exposes.
"""
import json, os, inspect, time, urllib.request, urllib.error
import olive_mcp_server as T

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLIVE_LLM", "qwen3:4b")
TOOLS = ["mills_in_governorate", "mills_near_community", "mills_near_point", "pcbs_population", "pcbs_olive_press_stats",
         "mill_data_coverage", "mills_near_hazard", "service_gaps", "mill_service_area", "mill_environment_screening",
         "best_new_mill_sites", "answer_with_sources", "terrain_at_point", "mill_terrain"]

SYSTEM = """أنت مساعد لمشروع المعاصر وسلسلة إمداد الزيتون في محافظات جنين وطوباس (والأغوار الشمالية) ونابلس في فلسطين.
قواعد صارمة:
1) اعتمد فقط على نتائج الأدوات. لا تخترع أسماء معاصر أو أرقاماً أو مواد قانونية.
2) للأسئلة عن القوانين والتعليمات والشروط استخدم الأداة answer_with_sources وابحث أيضاً بصيغة إنجليزية إذا لزم، واذكر المصدر (اسم الوثيقة والمادة والصفحة) لكل معلومة.
3) أجب بالعربية البسيطة وبإيجاز. إذا لم تجد جواباً في الأدوات فقل ذلك بوضوح.
4) نبّه عند الحاجة: قاعدة المعاصر عينة جزئية (30 معصرة مقابل 116 في إحصاء PCBS 2019)، والمواقع المقترحة مرشّحة وليست مسحاً ميدانياً.
5) أسماء المحافظات للأدوات بالإنجليزية: Jenin و Tubas و Nablus."""

def _schema(fn):
    props, req = {}, []
    for n, p in inspect.signature(fn).parameters.items():
        a = str(p.annotation)
        t = "number" if "float" in a else "integer" if "int" in a else "string"
        props[n] = {"type": t}
        if p.default is inspect.Parameter.empty:
            req.append(n)
    doc = (inspect.getdoc(fn) or "").strip().split("\n\n")[0].replace("\n", " ")[:400]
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
            "options": {"temperature": 0.2, "num_ctx": 6144}}
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode("utf8"),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read().decode("utf8"))["message"]

def _compact(res):
    """What the model sees: no geometries, capped size."""
    if isinstance(res, dict) and "features" in res:
        rows = [f["properties"] for f in res["features"]]
        res = {"count": len(rows), "items": rows[:15]}
    elif isinstance(res, list):
        res = {"count": len(res), "items": res[:15]}
    s = json.dumps(res, ensure_ascii=False, default=str)
    return s[:3500] + (" …(مقتطع)" if len(s) > 3500 else "")

def run(question):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    tools = tool_specs()
    used, mapfc, sources = [], None, []
    for _ in range(4):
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
                out = _compact(res)
            except Exception as e:
                out = "خطأ في الأداة: " + str(e)[:200]
            msgs.append({"role": "tool", "tool_name": name, "content": out})
    return {"kind": "llm", "text": "لم أستطع إكمال الجواب ضمن عدد المحاولات المسموح.", "tools": used, "map": mapfc, "sources": sources, "model": MODEL}
