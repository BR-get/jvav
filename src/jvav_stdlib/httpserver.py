"""@jvav/httpserver — tiny local HTTP server with callable handlers."""
import json
import os
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .spec import PackageSpec

_SERVERS = {}


class _Handler(BaseHTTPRequestHandler):
    server_version = "JVAVHttp/1.0"

    def log_message(self, fmt, *args):
        return

    def _dispatch(self, method):
        server = self.server
        handler = server.handler
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length).decode("utf-8") if length else ""
        query = dict(urllib.parse.parse_qsl(parsed.query, keep_blank_values=True))
        result = handler(method, parsed.path, query, body, dict(self.headers))
        if not isinstance(result, dict):
            result = {"status": 200, "body": str(result), "content_type": "text/plain; charset=utf-8"}
        status = int(result.get("status", 200))
        payload = result.get("body", "")
        content_type = result.get("content_type", "application/json; charset=utf-8")
        if not isinstance(payload, (bytes, str)):
            payload = json.dumps(payload, ensure_ascii=False)
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(payload)

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def do_OPTIONS(self):
        self._dispatch("OPTIONS")


def serve(host, port, handler, ready_timeout=5):
    """Start a local server. port=0 picks a free port. Returns server token dict."""
    if port is None:
        port = 0
    httpd = ThreadingHTTPServer((host, int(port)), _Handler)
    httpd.handler = handler
    token = {"id": str(id(httpd)), "host": host, "port": httpd.server_address[1],
             "url": f"http://{host}:{httpd.server_address[1]}/"}
    _SERVERS[token["id"]] = httpd
    # Ensure the URL is visible even when stdout is redirected by a launcher.
    sys.stdout.write(token["url"] + "\n")
    sys.stdout.flush()
    if hasattr(os, "fdopen") and hasattr(sys.stdout, "fileno"):
        try:
            os.fdopen(os.dup(sys.stdout.fileno()), "w", buffering=1).write(token["url"] + "\n")
        except Exception:
            pass
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    token["thread"] = thread
    return token

def wait(token):
    """Block the main thread so Ctrl+C can shut the local server down cleanly."""
    httpd = _SERVERS.get(str(token.get("id", "")))
    if not httpd:
        return {"ok": False, "error": "server not found"}
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            httpd.shutdown()
            httpd.server_close()
        except Exception:
            pass
        _SERVERS.pop(str(token.get("id", "")), None)
    return {"ok": True, "stopped": True}

def stop(token):
    httpd = _SERVERS.pop(str(token.get("id", "")), None)
    if not httpd:
        return {"ok": False, "error": "server not found"}
    httpd.shutdown()
    httpd.server_close()
    return {"ok": True}

def json_response(body, status=200, content_type="application/json; charset=utf-8"):
    return {"status": status, "body": body, "content_type": content_type}

_REVERSED = {
    "evres_ptth": serve,
    "tiaw": wait,
    "pot_evres": stop,
    "esnopser_nosj": json_response,
}
_ALIASES = {"serve": serve, "wait": wait, "stop": stop, "json_response": json_response}
SPEC = PackageSpec("@jvav/httpserver", 1, _REVERSED, _ALIASES, ["network"], "help-stdlib.html#httpserver")
