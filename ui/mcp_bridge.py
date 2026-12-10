"""Bridge: calls the olive MCP server through the real MCP protocol (stdio subprocess), exposing sync functions."""
import asyncio, json, os, sys, threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "mcp_server" / "olive_mcp_server.py"

_loop = None
_client = None
_ready = threading.Event()
_err = None
_lock = threading.Lock()


async def _main():
    global _client, _err
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    params = StdioServerParameters(command=sys.executable, args=["-X", "utf8", str(SERVER)],
                                   env={**os.environ, "PYTHONUTF8": "1"}, cwd=str(SERVER.parent))
    try:
        async with Client(params) as c:
            _client = c
            _ready.set()
            await asyncio.Event().wait()
    except BaseException as e:  # noqa
        _err = e
        _ready.set()


def _start():
    global _loop
    with _lock:
        if _loop is not None:
            return
        _loop = asyncio.new_event_loop()
        def run():
            asyncio.set_event_loop(_loop)
            _loop.run_until_complete(_main())
        threading.Thread(target=run, daemon=True, name="mcp-client").start()
    if not _ready.wait(60) or _err:
        raise RuntimeError("MCP server did not start: %r" % (_err,))


def _is_list_tool(name):
    try:
        import inspect, olive_mcp_server as S
        return inspect.signature(getattr(S, name)).return_annotation in (list, "list")
    except Exception:
        return False


def _parse(t):
    try:
        return json.loads(t)
    except Exception:
        return t


def _unwrap(res, name=""):
    if getattr(res, "is_error", False) or getattr(res, "isError", False):
        txt = "".join(getattr(c, "text", "") for c in res.content)
        raise RuntimeError(txt or "MCP tool error")
    sc = getattr(res, "structured_content", None) or getattr(res, "structuredContent", None)
    if sc is not None:
        return sc["result"] if isinstance(sc, dict) and list(sc) == ["result"] else sc
    texts = [getattr(c, "text", "") for c in res.content]
    if _is_list_tool(name):          # list results arrive as one text block per item
        return [_parse(t) for t in texts]
    return _parse("".join(texts))


def call(_tool, /, **args):
    _start()
    args = {k: v for k, v in args.items() if v is not None}
    fut = asyncio.run_coroutine_threadsafe(_client.call_tool(_tool, args), _loop)
    return _unwrap(fut.result(120), _tool)


def list_tools():
    _start()
    fut = asyncio.run_coroutine_threadsafe(_client.list_tools(), _loop)
    r = fut.result(30)
    return [t.name for t in r.tools]


class _Proxy:
    """T.some_tool(a, b=1) -> MCP tools/call. Positional args are mapped by the tool's parameter order."""
    def __getattr__(self, name):
        def f(*a, **kw):
            if a:
                import inspect, olive_mcp_server as S  # signature only, used to name positional args
                names = list(inspect.signature(getattr(S, name)).parameters)
                kw.update(dict(zip(names, a)))
            return call(name, **kw)
        return f

T = _Proxy()
