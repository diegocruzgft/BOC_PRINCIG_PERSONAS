"""Adaptador SQL Server (pyodbc) de RP Actual Vivienda. ESCRITO Y NO EJECUTADO (no hay SQL Server ni pyodbc aqui).
Reutiliza conexion y utilidades del adaptador del piloto. Las banderas de validacion se pasan al SP para que la base
aplique las mismas que Python (una sola configuracion: rp_actual_config.flags())."""
import json

from .. import rp_actual_config as cfg
from ..ports import RepositoryError
from ..rp_actual_domain import RpCatalogs
from ..rp_actual_ports import RpActualRepository
from .sql_server import SqlServerOpexViviendaRepository, _iso, _like

COLS = ("SEGMENTO, LINEA, RANGO_INFERIOR_RP_ACTUAL, CLUSTER_NOMBRE, RANGO_CLUSTER, PISO_RP_ACTUAL, TECHO_RP_ACTUAL, "
        "POND_ACTUAL, POND_NUEVO, FECHA_CARGUE, USUARIO_CARGUE")
ORDER = "ORDER BY SEGMENTO ASC, LINEA ASC, RANGO_INFERIOR_RP_ACTUAL ASC, CLUSTER_NOMBRE ASC, RANGO_CLUSTER ASC"
AUD = "ADMMPP.TBL_AUDITORIA_RP_ACTUAL_VIVIENDA"


class SqlServerRpActualRepository(SqlServerOpexViviendaRepository, RpActualRepository):
    def get_catalogs(self, producto):
        names = lambda t: [r[0] for r in self._all("SELECT NOMBRE FROM ADMMPP.%s WHERE ACTIVO = 1" % t)]  # noqa: E731
        return RpCatalogs(names("SEGMENTOS"), names("LINEAS_CREDITO"), names("CLUSTERS"), names("RANGOS_CLUSTER"))

    def replace_all(self, records, user, file_name):
        fl = cfg.flags()
        payload = json.dumps([{"SEGMENTO": r["segmento"], "LINEA": r["linea"], "RANGO_INFERIOR_RP_ACTUAL": float(r["rango_inferior"]),
                               "CLUSTER_NOMBRE": r["cluster"], "RANGO_CLUSTER": r["rango_cluster"],
                               "PISO_RP_ACTUAL": float(r["piso"]), "TECHO_RP_ACTUAL": float(r["techo"]),
                               "POND_ACTUAL": float(r["pond_actual"]), "POND_NUEVO": float(r["pond_nuevo"])} for r in records])
        try:
            with self._connect() as cn:
                row = cn.cursor().execute(
                    "EXEC ADMMPP_PR.SP_MERGE_RP_ACTUAL_VIVIENDA @JSON=?, @USUARIO=?, @NOMBRE_ARCHIVO=?, @ESCALA_ESTRICTA=?, "
                    "@VALIDAR_PISO_TECHO=?, @TOLERANCIA_PONDERACION=?",
                    (payload, user, file_name, 1 if fl["escala_estricta"] else 0, 1 if fl["validar_piso_le_techo"] else 0,
                     float(fl["ponderacion_tolerancia"]))).fetchone()
            return {"loaded": row[0], "replaced": row[1], "fecha_hora": _iso(row[2])}
        except Exception as exc:
            raise RepositoryError(str(exc))

    def log_rejection(self, user, file_name, detail):
        with self._connect() as cn:
            cn.cursor().execute("EXEC ADMMPP_PR.SP_AUDITAR_RECHAZO_RP_ACTUAL_VIVIENDA @USUARIO=?, @NOMBRE_ARCHIVO=?, @DETALLE=?",
                                (user, file_name, detail))

    def query(self, filters, page, page_size):
        view = cfg.VIEWS_BY_PARAM_TYPE[cfg.PARAM_TYPE]
        where, params = [], []
        for f, col in (("segmento", "SEGMENTO"), ("linea", "LINEA"), ("cluster", "CLUSTER_NOMBRE"), ("rango_cluster", "RANGO_CLUSTER")):
            if filters.get(f):
                where.append("%s LIKE ? ESCAPE '\\'" % col)
                params.append(_like(filters[f]))
        w = (" WHERE " + " AND ".join(where)) if where else ""
        total = self._all("SELECT COUNT(*) FROM %s%s" % (view, w), params)[0][0]
        rows = self._all("SELECT %s FROM %s%s %s OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % (COLS, view, w, ORDER),
                         params + [(page - 1) * page_size, page_size])
        return [{"segmento": r[0], "linea": r[1], "rango_inferior": r[2], "cluster": r[3], "rango_cluster": r[4],
                 "piso": r[5], "techo": r[6], "pond_actual": r[7], "pond_nuevo": r[8],
                 "fecha_cargue": _iso(r[9]), "usuario_cargue": r[10]} for r in rows], total

    def get_last_load(self):
        rows = self._all("SELECT TOP (1) USUARIO, FECHA_HORA FROM %s WHERE RESULTADO = 'EXITOSO' ORDER BY ID_AUDITORIA DESC" % AUD)
        return {"usuario": rows[0][0], "fecha_hora": _iso(rows[0][1])} if rows else None

    def get_audit(self, page, page_size):
        total = self._all("SELECT COUNT(*) FROM %s" % AUD)[0][0]
        rows = self._all("SELECT ID_AUDITORIA, FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, REGISTROS_NUEVOS, REGISTROS_ANTERIORES, "
                         "DETALLE FROM %s ORDER BY ID_AUDITORIA DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" % AUD,
                         ((page - 1) * page_size, page_size))
        return [{"id": r[0], "fecha_hora": _iso(r[1]), "usuario": r[2], "resultado": r[3], "nombre_archivo": r[4],
                 "registros_nuevos": r[5], "registros_anteriores": r[6], "detalle": r[7]} for r in rows], total
