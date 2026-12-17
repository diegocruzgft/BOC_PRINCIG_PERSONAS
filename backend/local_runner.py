"""Runner local (http.server, solo libreria estandar) que expone los mismos 3 endpoints sobre los mismos casos de uso,
para usar el sandbox sin Azure Functions Core Tools. Sirve tambien la pantalla front/sandbox.
Uso: python3 backend/local_runner.py   (puerto RUNNER_PORT, 8077 por defecto; solo 127.0.0.1)
Endpoints: get-params, load-params, get-audit y save-param (TO_113, valor unico).
Extra solo del sandbox: POST /sandbox/reset borra datos y auditoria (solo con repositorio en memoria)."""
import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mpp_opex import config  # noqa: E402
from mpp_opex.handlers import get_audit, get_params, load_params, save_param  # noqa: E402
from mpp_opex.registry import build_repositories  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "front", "sandbox")


def make_handler(repo):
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
            u = urlparse(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if u.path == "/api/load-params":
                headers = {k.lower(): v for k, v in self.headers.items()}
                return self._send(*load_params(repo, dict(parse_qsl(u.query)), headers, body))
            if u.path == "/api/save-param":
                headers = {k.lower(): v for k, v in self.headers.items()}
                return self._send(*save_param(repo, dict(parse_qsl(u.query)), headers, body))
            if u.path == "/sandbox/reset":
                resets = {id(r): r for r in (repo.values() if isinstance(repo, dict) else [repo]) if hasattr(r, "reset")}
                for r in resets.values():
                    r.reset()
                if resets:
                    return self._send(200, {"ok": True})
            self._send(404, {"error": "no encontrado"})

        def log_message(self, fmt, *args):
            if not os.environ.get("RUNNER_QUIET"):
                sys.stderr.write("[runner] " + fmt % args + "\n")

    return Handler


def serve(repo=None, port=None):
    port = int(config.env("RUNNER_PORT", "8077")) if port is None else port
    if repo is None:
        repo = build_repositories()
    elif not isinstance(repo, dict):  # compatibilidad con el piloto: un solo repositorio de OPEX Vivienda
        from mpp_opex.adapters.deposits import InMemoryDepositsRepository
        from mpp_opex.adapters.special_segments import InMemorySpecialSegmentsRepository
        special = InMemorySpecialSegmentsRepository()
        repo = {config.PARAM_TYPE: repo, config.DEPOSITS_PARAM_TYPE: InMemoryDepositsRepository(),
                config.SPECIAL_SEGMENTS_PARAM_TYPE: special, config.SPECIAL_SEGMENTS_CATALOG_TYPE: special}
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(repo))


if __name__ == "__main__":
    srv = serve()
    print("Sandbox Pricing Personas en http://127.0.0.1:%d  (Ctrl+C para detener)" % srv.server_address[1])
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
