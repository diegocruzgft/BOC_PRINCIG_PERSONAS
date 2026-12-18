"""Caso de uso generico del catalogo de un parametro para otros parametros (get-catalog, catalog_father de VIV_024).
Regla (S023-3, por confirmar): en tablas con Estado solo se ofrecen los Activos (config.FLAGS SEGURO_CATALOG_ONLY_ACTIVE).
Los registros ya creados de un seguro Inactivo se conservan: la grilla (get-table) sigue mostrandolos."""
import config


class GetEntityParamCatalogUseCase:
    def __init__(self, repository, spec):
        self.repo, self.spec = repository, spec

    def execute(self):
        rows = self.repo.get_catalog(self.spec.has_estado and config.FLAGS["SEGURO_CATALOG_ONLY_ACTIVE"])
        return {"items": [{"id": r.id, "descripcion": r.descripcion} for r in rows]}
