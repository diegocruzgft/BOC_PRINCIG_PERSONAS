"""Runner local (http.server, solo libreria estandar) que expone los mismos endpoints sobre los mismos controladores y casos de uso,
para usar el sandbox sin Azure Functions Core Tools. Sirve tambien la pantalla front/sandbox.
Uso: python3 backend/local_runner.py   (puerto RUNNER_PORT, 8077 por defecto; solo 127.0.0.1)
Extra solo del sandbox: GET /sandbox/meta (descripcion de los parametros), POST /sandbox/reset borra datos y auditoria (solo con repositorio en memoria)."""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from api.home_loan_params_controller import get_audit, get_meta, get_params, load_params, update_param  # noqa: E402
from dependencies import build_repositories  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "front", "sandbox")


def make_handler(repos):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or "json" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            q = dict(parse_qsl(u.query))
            if u.path == "/api/get-params":
                return self._send(*get_params(repos, q))
            if u.path == "/api/get-audit":
                return self._send(*get_audit(repos, q))
            if u.path == "/sandbox/meta":
                return self._send(*get_meta())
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
            if u.path == "/sandbox/reset" and all(hasattr(r, "reset") for r in repos.values()):
                for r in repos.values():
                    r.reset()
                return self._send(200, {"ok": True})
            self._send(404, {"error": "no encontrado"})

        def do_PUT(self):
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if u.path == "/api/update-param":
                headers = {k.lower(): v for k, v in self.headers.items()}
                return self._send(*update_param(repos, dict(parse_qsl(u.query)), headers, body))
            self._send(404, {"error": "no encontrado"})

        def log_message(self, fmt, *args):
            if not os.environ.get("RUNNER_QUIET"):
                sys.stderr.write("[runner] " + fmt % args + "\n")

    return Handler


def serve(repos=None, port=None):
    port = int(config.env("RUNNER_PORT", "8077")) if port is None else port
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(repos or build_repositories()))


if __name__ == "__main__":
    srv = serve()
    print("Sandbox de parametros Pricing Personas Vivienda en http://127.0.0.1:%d  (Ctrl+C para detener)" % srv.server_address[1])
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
