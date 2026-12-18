"""HomeLoanParamRepository: acceso a datos SQL Server (pyodbc) COMUN a los parametros de Vivienda. SOLO accede a datos: no valida
negocio (eso es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio.
Cada parametro lo concreta en su <Entidad>HomeLoanRepository declarando solo datos: entidad, tipo, SP (SP_SPEC: el contrato del
SP que llama), tabla, auditoria, mapeo EXPLICITO columna fisica de la vista -> atributo (_COLUMNS), orden. Las sentencias son las
mismas para todos porque los parametros comparten el patron SP_MERGE_VIV_<PARAM> (@items_json, @truncate; salida ok/message/
insertados/actualizados/afectados); no es una capa nueva.
Metodos: get_all, get_last_load, get_audit, merge (llama el SP, interpreta ok/message y audita desde la aplicacion: el SP no audita),
log_rejection (inserta la fila de auditoria RECHAZADO) y, solo VIV_014, update_record (llama SP_CRUD_VIV_FACTOR_AJUSTE_FTP, PROPUESTA
de SP nuevo: la BD real solo tiene el SP_MERGE de VIV_014).
VIV_018 (OPEX) conserva el flujo anterior (get_catalogs, replace_all y SP de rechazo) hasta que se integre su alineacion (SP_SPEC=None).
ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Consultas parametrizadas. El doble de pruebas en memoria (in_memory_home_loan_param_repository.py) implementa esta misma interfaz."""
import dataclasses
import json
import logging
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Tuple

try:  # import protegido: el sandbox funciona sin pyodbc
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None

import config
from domain.entities.parameters_home_loan.home_loan_catalogs import HomeLoanCatalogs
from domain.entities.parameters_home_loan.home_loan_param_audit import HomeLoanParamAudit
from domain.entities.parameters_home_loan.sp_load_result import SpLoadResult
from domain.exceptions import RecordNotFound, RepositoryError

log = logging.getLogger(__name__)

# Mapeo explicito del audit (columna fisica -> atributo), en el orden del SELECT. Estructura PROPUESTA, igual en todos.
_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                  ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                  ("STR_DETALLE", "detalle"))
# Catalogos de apoyo: nombre -> tabla (columnas STR_NOMBRE y BLN_ACTIVO). Generales (TO_*): sin modulo; Vivienda: TBL_VIV_*.
CATALOG_TABLES = {"segmentos": "ADMMPP.TBL_SEGMENTOS", "lineas": "ADMMPP.TBL_VIV_LINEAS_CREDITO",
                  "destinos": "ADMMPP.TBL_VIV_DESTINOS", "tipos_tasa": "ADMMPP.TBL_VIV_TIPOS_TASA",
                  "clusters": "ADMMPP.TBL_CLUSTERS", "rangos_cluster": "ADMMPP.TBL_RANGOS_CLUSTER",
                  "estados_garantia": "ADMMPP.TBL_VIV_ESTADOS_GARANTIA", "productos": "ADMMPP.TBL_PRODUCTOS"}
PRODUCT_TERMS_TABLE = "ADMMPP.TBL_VIV_PRODUCTO_PLAZOS"
STAMP_ATTRS = ("fecha_cargue", "usuario_cargue")  # los asigna el repositorio al cargar; no viajan en el JSON de entrada


def _like(text):
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("[", "\\[") + "%"


class HomeLoanParamRepository:
    # --- lo que declara cada parametro (solo datos) ---
    PARAM_TYPE = None          # ?paramType=; la vista sale de config.VIEWS_BY_PARAM_TYPE
    ENTITY = None              # clase de dominio de la fila
    AUDIT_TABLE = None
    SP_MERGE = None
    SP_REJECT = None
    SP_UPDATE = None           # solo VIV_014 (PROPUESTA de SP nuevo)
    SP_SPEC = None             # contrato del SP de cargue (sp_spec.SpSpec): flujo alineado al SP real; None = flujo anterior (VIV_018)
    TABLE = None               # tabla de datos (la cuenta el repositorio para la auditoria)
    AUDIT_PARAM = None         # valor de STR_PARAMETRO si la auditoria es la tabla compartida del sandbox (VIV_014/015/016); None = una tabla por parametro
    CATALOGS = ()              # catalogos extra que lee (ademas de segmentos y lineas); 'plazos_por_producto' para VIV_014
    USES_PRODUCT = False       # el SP recibe @PRODUCTO (plazo contra los plazos del producto fijo)
    _COLUMNS = ()              # ((columna fisica, atributo), ...) en el orden del SELECT; incluye las de cargue
    ORDER = ()                 # atributos, ascendente de la HU (los de DESC_ATTRS, descendente: Si antes que No)
    DESC_ATTRS = ()

    def __init__(self, connect=None):
        self._connect = connect or self._default_connect

    @staticmethod
    def _default_connect():
        if pyodbc is None:
            raise RepositoryError("pyodbc no esta instalado")
        cs = ("DRIVER={%s};SERVER=%s;DATABASE=%s;UID=%s;PWD=%s;TrustServerCertificate=yes"
              % (config.env("SQL_DRIVER", "ODBC Driver 18 for SQL Server"), config.env("SQL_SERVER"),
                 config.env("SQL_DATABASE"), config.env("SQL_USER"), config.env("SQL_PASSWORD")))
        return pyodbc.connect(cs, autocommit=True)  # el SP maneja su propia transaccion

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    # --- conversion de tipos segun la entidad (bool, Decimal) ---
    @classmethod
    def _physical(cls, attr):
        return next(col for col, a in cls._COLUMNS if a == attr)

    @classmethod
    def _field_type(cls, attr):
        t = next(f.type for f in dataclasses.fields(cls.ENTITY) if f.name == attr)
        return getattr(t, "__args__", (t,))[0]  # Optional[X] -> X

    @classmethod
    def _to_sql(cls, attr, v):
        t = cls._field_type(attr)
        if t is bool:
            return 1 if v else 0
        if isinstance(v, Decimal):
            return float(v)
        return v

    @classmethod
    def _from_sql(cls, attr, v):
        t = cls._field_type(attr)
        if v is None:
            return None
        if t is bool:
            return bool(v)
        if t is Decimal:
            return Decimal(str(v)).normalize()
        if t is int and isinstance(v, Decimal) and v == v.to_integral_value():
            return int(v)  # p. ej. NUM_RANGO_MONTO_INFERIOR decimal(18,2) de la tabla real
        return v

    # --- lectura ---
    def get_catalogs(self, producto: str) -> HomeLoanCatalogs:
        names = ("segmentos", "lineas") + tuple(n for n in self.CATALOGS if n != "plazos_por_producto")
        values = {n: [r[0] for r in self._all("SELECT STR_NOMBRE FROM %s WHERE BLN_ACTIVO = 1" % CATALOG_TABLES[n])] for n in names}
        plz = {r[0] for r in self._all("SELECT NUM_PLAZO FROM %s WHERE STR_PRODUCTO = ? AND BLN_ACTIVO = 1" % PRODUCT_TERMS_TABLE, (producto,))}
        extra = {n: v for n, v in values.items() if n not in ("segmentos", "lineas")}
        if "plazos_por_producto" in self.CATALOGS:
            by_prod = {}
            for p, z in self._all("SELECT STR_PRODUCTO, NUM_PLAZO FROM %s WHERE BLN_ACTIVO = 1" % PRODUCT_TERMS_TABLE):
                by_prod.setdefault(p, []).append(z)
            extra["plazos_por_producto"] = by_prod
        return HomeLoanCatalogs(values["segmentos"], values["lineas"], plz, extra)

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[list, int]:
        """filters: dict atributo -> valor (None = sin filtro). Texto: contiene; el resto, igualdad. Orden ascendente de la HU
        (se aplica aqui: la vista no lo garantiza). Paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[self.PARAM_TYPE]
        where, params = [], []
        for attr, v in filters.items():
            if v is None:
                continue
            if isinstance(v, str):
                where.append("%s LIKE ? ESCAPE '\\'" % self._physical(attr))
                params.append(_like(v))
            else:
                where.append("%s = ?" % self._physical(attr))
                params.append(self._to_sql(attr, v))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        order = "ORDER BY " + ", ".join("%s %s" % (self._physical(a), "DESC" if a in self.DESC_ATTRS else "ASC") for a in self.ORDER)
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in self._COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, order),
                         params + [(page - 1) * page_size, page_size])
        return [self.ENTITY(**{attr: self._from_sql(attr, r[i]) for i, (_, attr) in enumerate(self._COLUMNS)}) for r in rows], total

    def _audit_filter(self):
        """Fragmento WHERE (sin la palabra WHERE) y parametros para la tabla de auditoria compartida del sandbox."""
        return (" AND STR_PARAMETRO = ?", [self.AUDIT_PARAM]) if self.AUDIT_PARAM else ("", [])

    def get_last_load(self) -> Optional[HomeLoanParamAudit]:
        extra, args = self._audit_filter()
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA, STR_RESULTADO FROM %s "
                         "WHERE STR_RESULTADO IN ('EXITOSO', 'EDICION')%s ORDER BY NUM_ID_AUDITORIA DESC" % (self.AUDIT_TABLE, extra), args)
        return HomeLoanParamAudit(usuario=rows[0][0], fecha_hora=rows[0][1], resultado=rows[0][2]) if rows else None

    def get_audit(self, page: int, page_size: int) -> Tuple[List[HomeLoanParamAudit], int]:
        """Mas reciente primero. -> (entidades, total)."""
        extra, args = self._audit_filter()
        where = (" WHERE 1 = 1" + extra) if extra else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (self.AUDIT_TABLE, where), args)[0][0]
        cols = ", ".join(col for col, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT %s FROM %s%s ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (cols, self.AUDIT_TABLE, where), args + [(page - 1) * page_size, page_size])
        return [HomeLoanParamAudit(**{attr: r[i] for i, (_, attr) in enumerate(_AUDIT_COLUMNS)}) for r in rows], total

    # --- escritura ---
    def replace_all(self, records: list, user: str, file_name: str) -> HomeLoanParamAudit:
        """Reemplazo TOTAL en una sola transaccion (SP). Lanza RepositoryError sin dejar cambios."""
        payload = json.dumps([{col: self._to_sql(attr, getattr(r, attr)) for col, attr in self._COLUMNS if attr not in STAMP_ATTRS}
                              for r in records])
        sql, args = "EXEC %s @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?" % self.SP_MERGE, [payload, user, file_name]
        if self.USES_PRODUCT:
            sql, args = sql + ", @PRODUCTO=?", args + [config.producto_vivienda()]
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(sql, args).fetchone()
            return HomeLoanParamAudit(fecha_hora=row[2], usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                                      registros_nuevos=row[0], registros_anteriores=row[1])
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def merge(self, items_json: str, truncate: bool, user: str, file_name: str, processed_at: datetime) -> SpLoadResult:
        """Llama SP_MERGE_VIV_<PARAM> con @items_json y @truncate, interpreta la fila de salida (ok, message, insertados, actualizados,
        afectados) y audita (EXITOSO o RECHAZADO con el mensaje del SP) desde la aplicacion. NO valida negocio: lo hace el SP.
        Lanza RepositoryError si la llamada falla (el SP hizo ROLLBACK)."""
        before = self._all("SELECT COUNT(*) FROM %s" % config.VIEWS_BY_PARAM_TYPE[self.PARAM_TYPE])[0][0]
        try:
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC %s @items_json=?, @truncate=?" % self.SP_MERGE, (items_json, 1 if truncate else 0)).fetchone()
        except Exception as exc:
            raise RepositoryError(str(exc))
        result = SpLoadResult(bool(row.ok), row.message, row.insertados, row.actualizados, row.afectados,
                              registros_anteriores=before, fecha_hora=processed_at)
        self._audit(user, file_name, "EXITOSO" if result.ok else "RECHAZADO", processed_at,
                    nuevos=result.insertados if result.ok else None, anteriores=before if result.ok else None,
                    detalle=None if result.ok else result.message)
        return result

    def _audit(self, user, file_name, resultado, when, nuevos=None, anteriores=None, detalle=None):
        """Fila de auditoria escrita por la aplicacion (el SP de cargue no audita). Un fallo de auditoria solo se registra en el log."""
        cols = ["DTM_FECHA_HORA", "STR_USUARIO", "STR_RESULTADO", "STR_NOMBRE_ARCHIVO", "NUM_REGISTROS_NUEVOS", "NUM_REGISTROS_ANTERIORES", "STR_DETALLE"]
        args = [when, user, resultado, file_name, nuevos, anteriores, detalle[:2000] if detalle else None]
        if self.AUDIT_PARAM:
            cols.append("STR_PARAMETRO")
            args.append(self.AUDIT_PARAM)
        try:
            with self._connect() as cn:
                cn.cursor().execute("INSERT INTO %s (%s) VALUES (%s)" % (self.AUDIT_TABLE, ", ".join(cols), ", ".join("?" * len(cols))), args)
        except Exception:
            log.exception("No se pudo escribir la auditoria de %s", self.PARAM_TYPE)

    def log_rejection(self, user: str, file_name: str, detail: str) -> None:
        if self.SP_REJECT:  # flujo anterior (VIV_018)
            with self._connect() as cn:
                cn.cursor().execute("EXEC %s @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?" % self.SP_REJECT, (user, file_name, detail))
            return
        self._audit(user, file_name, "RECHAZADO", datetime.utcnow().replace(microsecond=0), detalle=detail)

    def update_record(self, key: dict, changes: dict, user: str):
        """Edicion manual de UN registro existente (solo VIV_014). `key` + `changes` cubren todos los atributos de la entidad.
        Lanza RecordNotFound si la llave no existe (error 50020 del SP) y RepositoryError sin dejar cambios."""
        if not self.SP_UPDATE:
            raise NotImplementedError("este repositorio no soporta edicion manual")
        names = {f.attr: f.json for f in self.SP_SPEC.fields}  # mismas propiedades PascalCase del SP de cargue
        payload = json.dumps({"CLAVE": {names[a]: self._to_sql(a, v) for a, v in key.items()},
                              "CAMBIOS": {names[a]: self._to_sql(a, v) for a, v in changes.items()}})
        try:
            with self._connect() as cn:
                row = cn.cursor().execute("EXEC %s @JSON=?, @USUARIO=?" % self.SP_UPDATE, (payload, user)).fetchone()
        except Exception as exc:  # el SP hizo ROLLBACK; 50020 = registro inexistente
            if "50020" in str(exc):
                raise RecordNotFound(str(exc))
            raise RepositoryError(str(exc))
        return self.ENTITY(**dict(key, **changes), fecha_cargue=row[0], usuario_cargue=user)
