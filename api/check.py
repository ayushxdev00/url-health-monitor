import ipaddress
import json
import socket
import time
from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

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
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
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
    def do_POST(self):
        if self.path != "/api/check":
            return self.respond(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 4096:
                raise ValueError("Invalid request body")
            payload = json.loads(self.rfile.read(length))
            url = payload.get("url", "")
            if not isinstance(url, str) or len(url) > 2048:
                raise ValueError("Invalid URL")
            result = check_url(url)
            return self.respond(200, result)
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
