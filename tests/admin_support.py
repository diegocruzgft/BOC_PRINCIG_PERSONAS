"""Apoyo de las pruebas de tablas administrables (TO_100, VIV_023): ruta de imports, repositorio y llamadas a handlers."""
import os
import sys

os.environ.setdefault("RUNNER_QUIET", "1")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from mpp_admin import config, handlers  # noqa: E402
from mpp_admin.adapters.in_memory import InMemoryAdminRepository  # noqa: E402


def make_repo(key, **kw):
    return InMemoryAdminRepository(config.TABLES[key], **kw)


class Api:
    """Llama a los handlers como lo haria el servidor: (status, json)."""

    def __init__(self, key, repo=None, user="ana.ficticia"):
        self.key, self.repo, self.user = key, repo or make_repo(key), user

    def call(self, method, route, body=None, **query):
        import json
        q = {"table": self.key}
        q.update({k: str(v) for k, v in query.items()})
        raw = json.dumps(body).encode() if body is not None else b""
        return handlers.handle({self.key: self.repo}, method, route, q, {"x-usuario": self.user}, raw)

    def create(self, **body):
        return self.call("POST", "save-record", body)

    def update(self, id_, **body):
        return self.call("PUT", "save-record", body, id=id_)

    def delete(self, id_):
        return self.call("DELETE", "delete-record", id=id_)

    def grid(self, **q):
        return self.call("GET", "get-table", **q)

    def audit(self, **q):
        return self.call("GET", "get-audit", **q)
