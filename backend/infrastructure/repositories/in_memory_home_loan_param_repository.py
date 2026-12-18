"""Doble de pruebas de los repositorios de parametros de Vivienda: base simulada en memoria del sandbox local y de las pruebas.
Implementa los mismos metodos que home_loan_param_repository.py (no es una capa nueva: es la misma clase de repositorio con
almacenamiento en memoria); cada parametro lo concreta en su InMemory<Entidad>HomeLoanRepository, que solo une esta clase con
el <Entidad>HomeLoanRepository de su parametro. Datos de apoyo FICTICIOS (iguales a los de db/sql/*_tablas_apoyo*.sql).
El reemplazo es atomico: se arma la lista nueva y se intercambia de una vez.
merge() reproduce el SP de cargue (in_memory_sp_merge.py, dirigido por SP_SPEC) con su mismo contrato ok/message; el doble escribe la
auditoria como lo hace el repositorio SQL. replace_all() es el flujo anterior (VIV_018)."""
import threading
from dataclasses import replace
from datetime import datetime, timezone

from domain.entities.parameters_home_loan.home_loan_catalogs import HomeLoanCatalogs
from domain.entities.parameters_home_loan.home_loan_param_audit import HomeLoanParamAudit
from domain.exceptions import RecordNotFound, RepositoryError
from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult  # noqa: F401
from infrastructure.repositories import in_memory_sp_merge
from infrastructure.repositories.home_loan_param_repository import HomeLoanParamRepository

# Catalogos FICTICIOS del sandbox (los reales no se usan). Mismos valores que db/sql/01_tablas_apoyo.sql y 10_tablas_apoyo_ola2.sql
SEED_SEGMENTOS = ["SEG_FICTICIO_A", "SEG_FICTICIO_B", "SEG_FICTICIO_C"]                       # TO_094
SEED_LINEAS = ["LINEA_FICTICIA_1", "LINEA_FICTICIA_2"]                                         # VIV_002
SEED_PLAZOS = {"VIVIENDA": [60, 120, 180, 240], "PRODUCTO_FICTICIO_A": [60, 120], "PRODUCTO_FICTICIO_B": [120, 240]}  # VIV_012
SEED_CATALOGS = {
    "destinos": ["DESTINO_FICTICIO_1", "DESTINO_FICTICIO_2"],                                  # VIV_006
    "tipos_tasa": ["TASA_FICTICIA_FIJA", "TASA_FICTICIA_VARIABLE"],                            # VIV_003
    "clusters": ["CLUSTER_FICTICIO_A", "CLUSTER_FICTICIO_B"],                                  # TO_098
    "rangos_cluster": ["RANGO_FICTICIO_1", "RANGO_FICTICIO_2"],                                # TO_099
    "estados_garantia": ["Nuevo", "Usada"],                                                    # VIV_005
    "productos": ["VIVIENDA", "PRODUCTO_FICTICIO_A", "PRODUCTO_FICTICIO_B"],                   # TO_096
}


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)  # UTC sin zona, como DATETIME2


class InMemoryHomeLoanParamRepository(HomeLoanParamRepository):
    def __init__(self, segmentos=None, lineas=None, plazos=None, clock=_now, **catalogs):
        self.segmentos = list(SEED_SEGMENTOS if segmentos is None else segmentos)
        self.lineas = list(SEED_LINEAS if lineas is None else lineas)
        self.plazos = {k: list(v) for k, v in (SEED_PLAZOS if plazos is None else plazos).items()}
        self.catalogs = {k: list(v) for k, v in SEED_CATALOGS.items()}
        self.catalogs.update({k: list(v) for k, v in catalogs.items()})
        self.clock = clock
        self._data, self._audit = [], []
        self._lock = threading.Lock()
        self.fail_on_replace = False  # solo para pruebas: simula una caida a mitad del cargue

    def reset(self):
        with self._lock:
            self._data, self._audit = [], []

    def get_catalogs(self, producto):
        extra = {n: list(self.catalogs[n]) for n in self.CATALOGS if n != "plazos_por_producto"}
        if "plazos_por_producto" in self.CATALOGS:
            extra["plazos_por_producto"] = {k: list(v) for k, v in self.plazos.items()}
        return HomeLoanCatalogs(list(self.segmentos), list(self.lineas), set(self.plazos.get(producto, [])), extra)

    def replace_all(self, records, user, file_name):
        with self._lock:
            now = self.clock()
            new = [replace(r, fecha_cargue=now, usuario_cargue=user) for r in records]
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            replaced = len(self._data)
            self._data = new
            audit = HomeLoanParamAudit(fecha_hora=now, usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                                       registros_nuevos=len(new), registros_anteriores=replaced)
            self._audit.append(audit)
            return audit

    def merge(self, items_json, truncate, user, file_name, processed_at):
        """Doble del SP de cargue + auditoria del repositorio. Atomico: la tabla solo cambia si el SP devuelve ok."""
        spec = self.SP_SPEC
        with self._lock:
            if self.fail_on_replace:
                raise RepositoryError("fallo simulado")  # antes de tocar _data: todo o nada
            before = len(self._data)
            table = [self._record(r) for r in self._data]
            catalogs = dict(self.catalogs, segmentos=self.segmentos, lineas=self.lineas)
            result, new = in_memory_sp_merge.run(spec, items_json, truncate, catalogs=catalogs, plazos=self.plazos, table=table, now=processed_at)
            result.registros_anteriores, result.fecha_hora = before, processed_at
            if not result.ok:
                self._audit.append(HomeLoanParamAudit(fecha_hora=processed_at, usuario=user, resultado="RECHAZADO", nombre_archivo=file_name,
                                                      detalle=(result.message or "")[:2000]))
                return result
            self._data = [self.ENTITY(**{f.attr: rec[f.attr] for f in spec.fields}, fecha_cargue=rec["fecha"], usuario_cargue=rec["usuario"]) for rec in new]
            self._audit.append(HomeLoanParamAudit(fecha_hora=processed_at, usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                                                  registros_nuevos=result.insertados, registros_anteriores=before))
            return result

    def _record(self, entity):
        rec = {f.attr: getattr(entity, f.attr) for f in self.SP_SPEC.fields}
        rec.update(usuario=entity.usuario_cargue, fecha=entity.fecha_cargue)
        return rec

    def log_rejection(self, user, file_name, detail):
        with self._lock:
            self._audit.append(HomeLoanParamAudit(fecha_hora=self.clock(), usuario=user, resultado="RECHAZADO",
                                                  nombre_archivo=file_name, detalle=(detail or "")[:2000]))

    @classmethod
    def _sort_key(cls, r):
        out = []
        for a in cls.ORDER:
            v = getattr(r, a)
            out.append((0 if v else 1) if a in cls.DESC_ATTRS else v.casefold() if isinstance(v, str) else v)
        return tuple(out)

    def get_all(self, filters, page, page_size):
        with self._lock:
            rows = list(self._data)
        for attr, v in filters.items():
            if v is None:
                continue
            if isinstance(v, str):
                rows = [r for r in rows if v.casefold() in getattr(r, attr).casefold()]
            else:
                rows = [r for r in rows if getattr(r, attr) == v]
        rows.sort(key=self._sort_key)
        start = (page - 1) * page_size
        return [replace(r) for r in rows[start:start + page_size]], len(rows)

    def get_last_load(self):
        with self._lock:
            ok = [a for a in self._audit if a.resultado in ("EXITOSO", "EDICION")]
            return HomeLoanParamAudit(usuario=ok[-1].usuario, fecha_hora=ok[-1].fecha_hora, resultado=ok[-1].resultado) if ok else None

    def get_audit(self, page, page_size):
        with self._lock:
            rows = [replace(a, id=i + 1) for i, a in enumerate(self._audit)][::-1]
        start = (page - 1) * page_size
        return rows[start:start + page_size], len(rows)

    def update_record(self, key, changes, user):
        if not self.SP_UPDATE:
            raise NotImplementedError("este repositorio no soporta edicion manual")
        with self._lock:
            target = next((r for r in self._data
                           if all((getattr(r, a).casefold() == v.casefold()) if isinstance(v, str) else getattr(r, a) == v
                                  for a, v in key.items())), None)
            if target is None:
                raise RecordNotFound("El registro no existe")
            now = self.clock()
            detail = "; ".join("%s: %s -> %s" % (a, getattr(target, a), v) for a, v in changes.items())
            for a, v in changes.items():
                setattr(target, a, v)
            target.fecha_cargue, target.usuario_cargue = now, user
            self._audit.append(HomeLoanParamAudit(fecha_hora=now, usuario=user, resultado="EDICION", detalle=detail))
            return replace(target)
