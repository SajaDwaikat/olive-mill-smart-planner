# تجربة أدوات الخادم من الطرفية (قائمة تفاعلية) - لا تغيّر أي بيانات
import sys, json, inspect
sys.stdout.reconfigure(encoding="utf-8")
try: sys.stdin.reconfigure(encoding="utf-8")
except Exception: pass
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import olive_mcp_server as s

tools = [(n, f) for n, f in inspect.getmembers(s, inspect.isfunction)
         if f.__module__ == "olive_mcp_server" and n not in ("q", "gov_of", "fc")]
while True:
    print("\n=== أدوات الخادم ===")
    for i, (n, f) in enumerate(tools, 1):
        print(f"{i:2}. {n}{inspect.signature(f)}")
        print("     ", (f.__doc__ or "").strip().split("\n")[0])
    c = input("\nرقم الأداة (أو q للخروج): ").strip()
    if c.lower() == "q": break
    try:
        name, f = tools[int(c) - 1]
    except Exception:
        print("رقم غير صحيح"); continue
    args = {}
    for p in inspect.signature(f).parameters.values():
        v = input(f"  {p.name} [{'' if p.default is p.empty else p.default}]: ").strip()
        if v == "":
            if p.default is p.empty: print("  مطلوب"); break
            continue
        t = p.annotation
        args[p.name] = float(v) if "float" in str(t) else int(v) if "int" in str(t) and "float" not in str(t) else v
    else:
        try:
            r = f(**args)
            out = json.dumps(r, ensure_ascii=False, indent=1, default=str)
            print(out[:4000] + ("\n... (مقتطع)" if len(out) > 4000 else ""))
        except Exception as e:
            print("خطأ:", e)
