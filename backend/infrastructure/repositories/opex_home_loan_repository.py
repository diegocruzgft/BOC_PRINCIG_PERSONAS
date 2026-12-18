"""OpexHomeLoanRepository: acceso a datos SQL Server (pyodbc) del parametro OPEX Vivienda. SOLO accede a datos: no valida
negocio (eso es del caso de uso) y no conoce HTTP ni casos de uso. Devuelve entidades de dominio.
ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno de construccion.
Conexion solo por variables de entorno (SQL_SERVER, SQL_DATABASE, SQL_USER, SQL_PASSWORD); sin secretos en el codigo.
Consultas parametrizadas; mapeo EXPLICITO columna fisica -> atributo (ver _COLUMNS y _AUDIT_COLUMNS).
Metodos: get_all (paginado en la base, MPP_002, heredado de GenericBulkRepository), get_catalogs, get_last_load, get_audit, replace_all (llama SP_MERGE_VIV_TASAS_OPEX), log_rejection.
El doble de pruebas en memoria (in_memory_opex_home_loan_repository.py) implementa esta misma interfaz."""
import json
from typing import List, Optional, Tuple

import config
from domain.entities.page_request import PageRequest
from domain.entities.parameters_home_loan.home_loan_catalogs import HomeLoanCatalogs
from domain.entities.parameters_home_loan.opex_home_loan import OpexHomeLoan
from domain.entities.parameters_home_loan.opex_home_loan_audit import OpexHomeLoanAudit
from domain.exceptions import RepositoryError
from infrastructure.repositories.generic_bulk_repository import GenericBulkRepository

AUDIT_TABLE = "ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX"
# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"),
            ("NUM_RANGO_PLAZO_INFERIOR", "rango_plazo_inferior"), ("NUM_RANGO_MONTO_INFERIOR", "rango_monto_inferior"),
            ("NUM_OPEX_EA", "opex_ea"), ("DTM_FECHA_CARGUE", "fecha_cargue"), ("STR_USUARIO_CARGUE", "usuario_cargue"))
_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                  ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                  ("STR_DETALLE", "detalle"))
DEFAULT_ORDER = ("segmento", "linea", "rango_plazo_inferior", "rango_monto_inferior")  # orden de la HU VIV_018


class OpexHomeLoanRepository(GenericBulkRepository):
    def __init__(self, connect=None):
        super().__init__(source=config.VIEWS_BY_PARAM_TYPE[config.PARAM_TYPE], entity=OpexHomeLoan, columns=_COLUMNS,
                         default_order=DEFAULT_ORDER, connect=connect)
    def get_catalogs(self, producto: str) -> HomeLoanCatalogs:
        seg = [r[0] for r in self._all("SELECT STR_NOMBRE FROM ADMMPP.TBL_SEGMENTOS WHERE BLN_ACTIVO = 1")]
        lin = [r[0] for r in self._all("SELECT STR_NOMBRE FROM ADMMPP.TBL_VIV_LINEAS_CREDITO WHERE BLN_ACTIVO = 1")]
        plz = {r[0] for r in self._all("SELECT NUM_PLAZO FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS WHERE STR_PRODUCTO = ? AND BLN_ACTIVO = 1", (producto,))}
        return HomeLoanCatalogs(seg, lin, plz)

    def replace_all(self, records: List[OpexHomeLoan], user: str, file_name: str) -> OpexHomeLoanAudit:
        """Reemplazo TOTAL en una sola transaccion (SP). Lanza RepositoryError sin dejar cambios."""
        payload = json.dumps([{"STR_SEGMENTO": r.segmento, "STR_LINEA": r.linea,
                               "NUM_RANGO_PLAZO_INFERIOR": r.rango_plazo_inferior,
                               "NUM_RANGO_MONTO_INFERIOR": r.rango_monto_inferior,
                               "NUM_OPEX_EA": float(r.opex_ea)} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(
                    "EXEC ADMMPP_PR.SP_MERGE_VIV_TASAS_OPEX @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?, @PRODUCTO=?",
                    (payload, user, file_name, config.producto_vivienda())).fetchone()
            return OpexHomeLoanAudit(fecha_hora=row[2], usuario=user, resultado="EXITOSO", nombre_archivo=file_name,
                                     registros_nuevos=row[0], registros_anteriores=row[1])
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def log_rejection(self, user: str, file_name: str, detail: str) -> None:
        with self._connect() as cn:
            cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_VIV_RECHAZ_TASAS_OPEX @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?",
                                (user, file_name, detail))

    def get_last_load(self) -> Optional[OpexHomeLoanAudit]:
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA FROM %s "
                         "WHERE STR_RESULTADO = 'EXITOSO' ORDER BY NUM_ID_AUDITORIA DESC" % AUDIT_TABLE)
        return OpexHomeLoanAudit(usuario=rows[0][0], fecha_hora=rows[0][1], resultado="EXITOSO") if rows else None

    def get_audit(self, page: int, page_size: int) -> Tuple[List[OpexHomeLoanAudit], int]:
        """Mas reciente primero. -> (entidades, total)."""
        total = self._all("SELECT COUNT(*) FROM %s" % AUDIT_TABLE)[0][0]
        cols = ", ".join(col for col, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT %s FROM %s ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (cols, AUDIT_TABLE), ((page - 1) * page_size, page_size))
        return [OpexHomeLoanAudit(**{attr: r[i] for i, (_, attr) in enumerate(_AUDIT_COLUMNS)}) for r in rows], total
