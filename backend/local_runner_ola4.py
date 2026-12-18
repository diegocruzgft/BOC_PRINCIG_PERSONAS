"""Runner local de la Ola 4 (http.server, solo libreria estandar, 127.0.0.1). Expone get-params, load-params y get-audit con rango de fechas (TO_117) y sirve front/sandbox_ola4. Uso: python3 backend/local_runner_ola4.py (RUNNER_PORT, 8078 por defecto).
Extra del sandbox: POST /sandbox/reset borra datos y control de cargues (y restaura el historico ficticio)."""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from api.parameters_administration_controller import get_audit, get_params, load_params  # noqa: E402
from dependencies import build_parameters_administration_repositories  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "front", "sandbox_ola4")


def make_handler(repos):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, ctype="application/json", extra=None):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or "json" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            q = dict(parse_qsl(u.query))
            if u.path == "/api/get-params":
                return self._send(*get_params(repos, q))
            if u.path == "/api/get-audit":
                status, out = get_audit(repos, q, {k.lower(): v for k, v in self.headers.items()})
                if status == 200 and "content" in out:
                    return self._send(200, out["content"], out["content_type"],
                                      {"Content-Disposition": 'attachment; filename="%s"' % out["filename"]})
                return self._send(status, out)
            name = "index.html" if u.path == "/" else os.path.basename(u.path)
            path = os.path.join(STATIC, name)
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    return self._send(200, fh.read(), mimetypes.guess_type(path)[0] or "application/octet-stream")
            self._send(404, {"error": "no encontrado"})

        def do_POST(self):
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if u.path == "/api/load-params":
                headers = {k.lower(): v for k, v in self.headers.items()}
                return self._send(*load_params(repos, dict(parse_qsl(u.query)), headers, body))
            if u.path == "/sandbox/reset":
                for repo in repos.values():
                    if hasattr(repo, "reset"):
                        repo.reset()
                return self._send(200, {"ok": True})
            self._send(404, {"error": "no encontrado"})

        def log_message(self, fmt, *args):
            if not os.environ.get("RUNNER_QUIET"):
                sys.stderr.write("[runner-ola4] " + fmt % args + "\n")

    return Handler


def serve(repos=None, port=None):
    port = int(config.env("RUNNER_PORT", "8078")) if port is None else port
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(repos or build_parameters_administration_repositories()))


if __name__ == "__main__":
    srv = serve()
    print("Sandbox Ola 4 en http://127.0.0.1:%d  (Ctrl+C para detener)" % srv.server_address[1])
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
