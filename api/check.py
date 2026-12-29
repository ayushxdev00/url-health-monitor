import ipaddress
import json
import mimetypes
import socket
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def check_url(raw_url):
    parsed = urlparse(raw_url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a valid HTTP or HTTPS URL")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not supported")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError:
        raise ValueError("Hostname could not be resolved")
    if not addresses:
        raise ValueError("Hostname could not be resolved")
    for address in addresses:
        if not ipaddress.ip_address(address[4][0]).is_global:
            raise ValueError("Only publicly routable URLs can be checked")
    request = Request(raw_url, headers={"User-Agent": "PulseCheck/1.0"}, method="GET")
    started = time.monotonic()
    status = None
    error = None
    try:
        with build_opener(NoRedirect).open(request, timeout=7) as response:
            status = response.status
    except HTTPError as exc:
        status = exc.code
    except (URLError, TimeoutError, OSError) as exc:
        error = str(getattr(exc, "reason", exc))[:180]
    latency = round((time.monotonic() - started) * 1000)
    return {"status": "up" if status is not None and 200 <= status < 400 else "down",
            "status_code": status, "latency_ms": latency, "error": error}

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            return self.respond(200, {"ok": True})
        name = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
        if name not in {"index.html", "style.css", "app.js"}:
            return self.respond(404, {"error": "Not found"})
        file_path = STATIC / name
        try:
            body = file_path.read_bytes()
        except OSError:
            return self.respond(404, {"error": "File not found"})
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=300")
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        path = urlsplit(self.path).path
        name = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
        if name not in {"index.html", "style.css", "app.js"}:
            return self.respond(404, {"error": "Not found"})
        file_path = STATIC / name
        try:
            body = file_path.read_bytes()
        except OSError:
            return self.respond(404, {"error": "File not found"})
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/check":
            return self.respond(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                raise ValueError("Invalid request body")
            payload = json.loads(self.rfile.read(length))
            url = payload.get("url", "")
            if not isinstance(url, str) or len(url) > 2048:
                raise ValueError("Invalid URL")
            return self.respond(200, check_url(url))
        except (ValueError, json.JSONDecodeError) as exc:
            return self.respond(400, {"error": str(exc)})
        except Exception:
            return self.respond(500, {"error": "Internal server error"})

    def respond(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass
