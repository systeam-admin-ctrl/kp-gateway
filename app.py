import json, os, random, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SERVICE_KEY = os.environ.get("SERVICE_KEY", "")
_d = os.path.dirname(__file__)
if os.path.exists(os.path.join(_d, "keys.json")):
    _raw = json.load(open(os.path.join(_d, "keys.json")))
else:
    import base64
    _raw = json.loads(base64.b64decode(open(os.path.join(_d, "keys.b64")).read()))
KEYS = {("modelscope" if k.startswith("modelscope") else k): v for k, v in _raw.items()}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# provider -> (base, model, kind, min_interval_seconds)
PROV = {
    "nvidia": ("https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-lightning-30b-a3b", "chat", 0.15),
    "groq": ("https://api.groq.com/openai/v1", "openai/gpt-oss-20b", "chat", 0.30),
    "modelscope": ("https://api-inference.modelscope.cn/v1", "Qwen/Qwen3.8-Flash-Next", "chat", 0.20),
    "sarvam": ("https://api.sarvam.ai", "sarvam-105b", "chat", 0.50),
    "typesafe": ("https://api.typesafe.ai/v1", "jev-latest", "noul", 0.50),
    "cohere-embed": ("https://api.cohere.com", "embed-v4.0", "embed", 0.06),
    "cohere-chat": ("https://api.cohere.com", "command-a-03-2025", "coherechat", 0.06),
}
ALIAS = {
    "nvidia": "nvidia", "groq": "groq", "qwen": "modelscope", "modelscope": "modelscope",
    "sarvam": "sarvam", "jev": "typesafe", "typesafe": "typesafe",
    "embed": "cohere-embed", "cohere-embed": "cohere-embed",
}
STATE = {}
_lock = threading.Lock()


def st(p):
    with _lock:
        s = STATE.setdefault(p, {"i": 0, "cool": {}, "last": 0.0})
        return s


def pick(p):
    s = st(p)
    pool = KEYS.get("cohere" if p.startswith("cohere") else p, [])
    if not pool:
        return None
    now = time.time()
    for _ in range(len(pool)):
        k = pool[s["i"] % len(pool)]
        s["i"] = (s["i"] + 1) % len(pool)
        if s["cool"].get(k, 0) < now:
            return k
    # all cooling: take soonest
    return min(pool, key=lambda x: s["cool"].get(x, 0))


def pace(p):
    s = st(p)
    gap = PROV[p][3]
    with _lock:
        wait = s["last"] + gap - time.time()
        s["last"] = time.time() + max(0.0, wait)
    if wait > 0:
        time.sleep(wait)


def call(p, key, body):
    base, model, kind, _ = PROV[p]
    if kind == "chat":
        url = (base + "/v1/chat/completions") if p == "sarvam" else (base + "/chat/completions")
        m = body.get("model") or ""
        body["model"] = m if "/" in m else model
        if p == "sarvam":
            hdr = {"content-type": "application/json", "authorization": "Bearer " + key, "api-subscription-key": key}
        else:
            hdr = {"content-type": "application/json", "authorization": "Bearer " + key}
    elif kind == "embed":
        url = base + "/v2/embed"
        body = {"texts": body.get("input") or ["hi"], "model": body.get("model") or model,
                "input_type": body.get("input_type", "search_document")}
        hdr = {"content-type": "application/json", "authorization": "Bearer " + key}
    elif kind == "coherechat":
        url = base + "/v2/chat"
        m = body.get("model") or ""
        body["model"] = m if "/" in m or "-" in m else model
        msgs = body.pop("messages", [])
        body["messages"] = [{"role": x.get("role", "user"), "content": x.get("content", "")} for x in msgs]
        hdr = {"content-type": "application/json", "authorization": "Bearer " + key}
    else:
        url = base + "/systemone"
        body = {"state": body.get("input") or body.get("state") or "hi", "model": model,
                "questions": body.get("questions") or {"q": {"type": "noul", "instructions": "positive?"}}}
        hdr = {"content-type": "application/json", "authorization": "Bearer " + key}
    hdr["user-agent"] = UA
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=hdr)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read()


def serve(p, body, tries=4):
    last = (502, b'{"error":"no upstream"}')
    for _ in range(tries):
        k = pick(p)
        if not k:
            return 503, b'{"error":"no keys for provider"}'
        pace(p)
        try:
            return call(p, k, body)
        except urllib.error.HTTPError as e:
            raw = e.read()
            last = (e.code, raw)
            if e.code in (401, 403, 402, 429):
                st(p)["cool"][k] = time.time() + (30 if e.code == 429 else 300)
                continue
            return e.code, raw
        except Exception as e:
            st(p)["cool"][k] = time.time() + 30
            last = (504, json.dumps({"error": str(e)[:120]}).encode())
    return last


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, data, ctype="application/json"):
        if isinstance(data, str):
            data = data.encode()
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _auth(self):
        got = (self.headers.get("authorization") or "").replace("Bearer ", "").strip()
        if SERVICE_KEY and got != SERVICE_KEY:
            self._send(401, '{"error":"bad service key"}')
            return False
        return True

    def do_GET(self):
        if self.path == "/healthz":
            return self._send(200, '{"ok":true}')
        if not self._auth():
            return
        if self.path.startswith("/v1/models"):
            ms = [{"id": "nvidia", "provider": "nvidia"}, {"id": "groq", "provider": "groq"},
                  {"id": "qwen", "provider": "modelscope"}, {"id": "sarvam", "provider": "sarvam"},
                  {"id": "jev", "provider": "typesafe"}, {"id": "cohere-embed", "provider": "cohere"},
                  {"id": "cohere-chat", "provider": "cohere"}]
            return self._send(200, json.dumps({"object": "list", "data": ms}))
        self._send(404, '{"error":"not found"}')

    def do_POST(self):
        if not self._auth():
            return
        n = int(self.headers.get("content-length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, '{"error":"bad json"}')
        if self.path.startswith("/v1/embeddings"):
            return self._send(*serve("cohere-embed", body))
        if not self.path.startswith("/v1/chat/completions"):
            return self._send(404, '{"error":"not found"}')
        name = (body.get("model") or "nvidia").split("/")[0].lower()
        p = ALIAS.get(name)
        if p is None:
            if name in ("cohere",):
                p = "cohere-chat"
            else:
                return self._send(400, json.dumps({"error": "unknown model, see /v1/models"}))
        self._send(*serve(p, body))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), H).serve_forever()
