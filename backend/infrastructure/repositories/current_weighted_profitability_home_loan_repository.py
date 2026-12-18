"""CurrentWeightedProfitabilityHomeLoanRepository: acceso a datos SQL Server (pyodbc) del parametro RP Actual Vivienda.
SOLO accede a datos: NO valida negocio (escala, ponderacion, rangos y catalogos son del caso de uso) y no conoce HTTP ni
casos de uso. Devuelve entidades de dominio. ESCRITO Y NO EJECUTADO: no hay SQL Server ni pyodbc en el entorno.
Reutiliza por nombre la conexion y _like de opex_home_loan_repository.py (misma conexion por variables de entorno).
Metodos: get_all, get_catalogs, get_last_load, get_audit, replace_all (llama SP_MERGE_VIV_TASAS_RNTB_PND_CT), log_rejection.
El doble de pruebas en memoria (in_memory_current_weighted_profitability_home_loan_repository.py) implementa esta interfaz."""
import json
from typing import List, Optional, Tuple

import config
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan import CurrentWeightedProfitabilityHomeLoan
from domain.entities.parameters_home_loan.current_weighted_profitability_home_loan_audit import CurrentWeightedProfitabilityHomeLoanAudit
from domain.entities.parameters_home_loan.home_loan_catalogs import CurrentWeightedProfitabilityCatalogs
from domain.exceptions import RepositoryError
from infrastructure.repositories.opex_home_loan_repository import OpexHomeLoanRepository, _like

AUDIT_TABLE = "ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT"
# Mapeo explicito (columna fisica -> atributo del dominio), en el orden del SELECT
_COLUMNS = (("STR_SEGMENTO", "segmento"), ("STR_LINEA", "linea"), ("NUM_RANGO_INFERIOR_RP_ACTUAL", "rango_inferior"),
            ("STR_CLUSTER", "cluster"), ("STR_RANGO_CLUSTER", "rango_cluster"), ("NUM_PISO_RP_ACTUAL", "piso"),
            ("NUM_TECHO_RP_ACTUAL", "techo"), ("NUM_POND_PORTAFOLIO_ACTUAL", "pond_actual"),
            ("NUM_POND_PORTAFOLIO_NUEVO", "pond_nuevo"), ("DTM_FECHA_CARGUE", "fecha_cargue"),
            ("STR_USUARIO_CARGUE", "usuario_cargue"))
_AUDIT_COLUMNS = (("NUM_ID_AUDITORIA", "id"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                  ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                  ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                  ("STR_DETALLE", "detalle"))
_PHYSICAL = dict((attr, col) for col, attr in _COLUMNS)
ORDER = ("ORDER BY STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_INFERIOR_RP_ACTUAL ASC, STR_CLUSTER ASC, STR_RANGO_CLUSTER ASC")


class CurrentWeightedProfitabilityHomeLoanRepository:
    def __init__(self, connect=None):
        self._connect = connect or OpexHomeLoanRepository._default_connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def get_catalogs(self) -> CurrentWeightedProfitabilityCatalogs:
        names = lambda t: [r[0] for r in self._all("SELECT STR_NOMBRE FROM ADMMPP.%s WHERE BLN_ACTIVO = 1" % t)]  # noqa: E731
        return CurrentWeightedProfitabilityCatalogs(names("TBL_SEGMENTOS"), names("TBL_VIV_LINEAS_CREDITO"),
                                                    names("TBL_CLUSTERS"), names("TBL_RANGOS_CLUSTER"))

    def replace_all(self, records: List[CurrentWeightedProfitabilityHomeLoan], user: str,
                    file_name: str) -> CurrentWeightedProfitabilityHomeLoanAudit:
        """Reemplazo TOTAL en una sola transaccion (SP). Lanza RepositoryError sin dejar cambios."""
        payload = json.dumps([{"STR_SEGMENTO": r.segmento, "STR_LINEA": r.linea,
                               "NUM_RANGO_INFERIOR_RP_ACTUAL": float(r.rango_inferior), "STR_CLUSTER": r.cluster,
                               "STR_RANGO_CLUSTER": r.rango_cluster, "NUM_PISO_RP_ACTUAL": float(r.piso),
                               "NUM_TECHO_RP_ACTUAL": float(r.techo), "NUM_POND_PORTAFOLIO_ACTUAL": float(r.pond_actual),
                               "NUM_POND_PORTAFOLIO_NUEVO": float(r.pond_nuevo)} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(
                    "EXEC ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?",
                    (payload, user, file_name)).fetchone()
            return CurrentWeightedProfitabilityHomeLoanAudit(fecha_hora=row[2], usuario=user, resultado="EXITOSO",
                                                             nombre_archivo=file_name, registros_nuevos=row[0],
                                                             registros_anteriores=row[1])
        except Exception as exc:  # el SP hizo ROLLBACK
            raise RepositoryError(str(exc))

    def log_rejection(self, user: str, file_name: str, detail: str) -> None:
        with self._connect() as cn:
            cn.cursor().execute("EXEC ADMMPP_PR.SP_MERGE_VIV_RECHAZ_TRPA @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?",
                                (user, file_name, detail))

    def get_all(self, filters: dict, page: int, page_size: int) -> Tuple[List[CurrentWeightedProfitabilityHomeLoan], int]:
        """filters: segmento, linea, cluster, rango_cluster (None = sin filtro; contiene, sin distinguir mayusculas).
        Orden ascendente de la HU (se aplica aqui: la vista no lleva ORDER BY). Paginado. -> (entidades, total)."""
        view = config.VIEWS_BY_PARAM_TYPE[config.CWP_PARAM_TYPE]
        where, params = [], []
        for f in config.CWP_TEXT_FIELDS:
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % _PHYSICAL[f])
                params.append(_like(filters[f]))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        cols = ", ".join(col for col, _ in _COLUMNS)
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (cols, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [CurrentWeightedProfitabilityHomeLoan(**{attr: r[i] for i, (_, attr) in enumerate(_COLUMNS)}) for r in rows], total

    def get_last_load(self) -> Optional[CurrentWeightedProfitabilityHomeLoanAudit]:
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA FROM %s "
                         "WHERE STR_RESULTADO = 'EXITOSO' ORDER BY NUM_ID_AUDITORIA DESC" % AUDIT_TABLE)
        return (CurrentWeightedProfitabilityHomeLoanAudit(usuario=rows[0][0], fecha_hora=rows[0][1], resultado="EXITOSO")
                if rows else None)

    def get_audit(self, page: int, page_size: int) -> Tuple[List[CurrentWeightedProfitabilityHomeLoanAudit], int]:
        """Mas reciente primero. -> (entidades, total)."""
        total = self._all("SELECT COUNT(*) FROM %s" % AUDIT_TABLE)[0][0]
        cols = ", ".join(col for col, _ in _AUDIT_COLUMNS)
        rows = self._all("SELECT %s FROM %s ORDER BY NUM_ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
                         % (cols, AUDIT_TABLE), ((page - 1) * page_size, page_size))
        return [CurrentWeightedProfitabilityHomeLoanAudit(**{attr: r[i] for i, (_, attr) in enumerate(_AUDIT_COLUMNS)})
                for r in rows], total
