"""Runner local (http.server, solo libreria estandar) que expone los mismos 3 endpoints sobre los mismos controladores y casos de uso,
para usar el sandbox sin Azure Functions Core Tools. Sirve tambien la pantalla front/sandbox.
Uso: python3 backend/local_runner.py   (puerto RUNNER_PORT, 8077 por defecto; solo 127.0.0.1)
Extra solo del sandbox: POST /sandbox/reset borra datos y auditoria (solo con repositorio en memoria)."""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from api.opex_home_loan_controller import get_audit, get_params, load_params  # noqa: E402
from dependencies import build_repository  # noqa: E402
from mpp_admin import handlers as admin  # noqa: E402  (tablas administrables: TO_100, VIV_023)
from mpp_admin.registry import build_repositories as build_admin_repositories  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "front", "sandbox")


def make_handler(repo, admin_repos=None):
    admin_repos = build_admin_repositories() if admin_repos is None else admin_repos

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or "json" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _admin(self, method):
            """Rutas /api/admin/* de las tablas administrables. -> True si la ruta era de administracion."""
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            out = admin.dispatch(admin_repos, method, u.path, dict(parse_qsl(u.query)),
                                 {k.lower(): v for k, v in self.headers.items()}, body)
            if out is None:
                return False
            self._send(*out)
            return True

        def do_PUT(self):
            if not self._admin("PUT"):
                self._send(501, {"error": "metodo no implementado"})  # como antes: solo consulta fuera de /api/admin

        def do_DELETE(self):
            if not self._admin("DELETE"):
                self._send(501, {"error": "metodo no implementado"})  # como antes: solo consulta fuera de /api/admin

        def do_GET(self):
            if self.path.startswith(admin.PREFIX):
                return self._admin("GET")
            u = urlparse(self.path)
            q = dict(parse_qsl(u.query))
            if u.path == "/api/get-params":
                return self._send(*get_params(repo, q))
            if u.path == "/api/get-audit":
                return self._send(*get_audit(repo, q))
            name = "index.html" if u.path == "/" else os.path.basename(u.path)
            path = os.path.join(STATIC, name)
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    return self._send(200, fh.read(), mimetypes.guess_type(path)[0] or "application/octet-stream")
            self._send(404, {"error": "no encontrado"})

        def do_POST(self):
            if self.path.startswith(admin.PREFIX):
                return self._admin("POST")
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if u.path == "/api/load-params":
                headers = {k.lower(): v for k, v in self.headers.items()}
                return self._send(*load_params(repo, dict(parse_qsl(u.query)), headers, body))
            if u.path == "/sandbox/reset" and hasattr(repo, "reset"):
                repo.reset()
                for r in admin_repos.values():
                    r.reset()
                return self._send(200, {"ok": True})
            self._send(404, {"error": "no encontrado"})

        def log_message(self, fmt, *args):
            if not os.environ.get("RUNNER_QUIET"):
                sys.stderr.write("[runner] " + fmt % args + "\n")

    return Handler


def serve(repo=None, port=None, admin_repos=None):
    port = int(config.env("RUNNER_PORT", "8077")) if port is None else port
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(repo or build_repository(), admin_repos))


if __name__ == "__main__":
    srv = serve()
    print("Sandbox OPEX Vivienda en http://127.0.0.1:%d  (Ctrl+C para detener)" % srv.server_address[1])
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
