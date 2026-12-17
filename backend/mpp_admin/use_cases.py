"""Casos de uso genericos de una tabla administrable (crear, editar, eliminar, listar, catalogo, auditoria)."""
from . import config
from .domain import AdminError, parse_id, parse_page, validate_payload


def _paged(items, total, page, size):
    return {"items": items, "page": page, "page_size": size, "total": total, "total_pages": max(1, -(-total // size))}


class AdminTableUseCases:
    def __init__(self, spec, repository):
        self.spec, self.repo = spec, repository

    def list(self, query):
        page = parse_page(query.get("page"))
        filters = {"descripcion": (query.get("descripcion") or "").strip() or None, "estado": None}
        if self.spec.has_estado and (query.get("estado") or "").strip():
            filters["estado"] = validate_payload(self.spec, {"descripcion": "x", "estado": query["estado"]})["estado"]
        rows, total = self.repo.list(filters, page, config.PAGE_SIZE)
        return _paged(rows, total, page, config.PAGE_SIZE)

    def create(self, payload, user):
        return self.repo.create(validate_payload(self.spec, payload), user)

    def update(self, id_, payload, user):
        return self.repo.update(parse_id(id_), validate_payload(self.spec, payload), user)

    def delete(self, id_, user):
        if not self.spec.deletable:
            raise AdminError(405, "SIN_BORRADO", "Esta tabla no permite borrado: use el Estado Inactivo")
        return self.repo.delete(parse_id(id_), user)

    def catalog(self):
        return {"items": self.repo.catalog()}

    def audit(self, query):
        page = parse_page(query.get("page"))
        rows, total = self.repo.audit(page, config.PAGE_SIZE)
        return _paged(rows, total, page, config.PAGE_SIZE)
