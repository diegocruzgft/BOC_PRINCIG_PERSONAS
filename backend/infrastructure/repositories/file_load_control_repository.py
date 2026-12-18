"""FileLoadControlRepository: control de cargues de archivo y consulta de la auditoria (get-audit). SOLO accede a datos.
Nombre de archivo y clase reutilizados del real (file_load_control_repository.py): aqui es un reemplazo de sandbox con la parte que
necesita la Ola 4 (ver docs/CAMBIOS_POR_CAPA.md para el cambio a aplicar en el archivo real; NO se crea una capa de auditoria nueva).
Metodos: log_load (TO_114/TO_116), get_last_load, get_audit (TO_117: historico de valores por rango de fechas, mas reciente primero).
ESCRITO Y NO EJECUTADO. Consultas parametrizadas; mapeo explicito columna fisica -> atributo. El doble en memoria
(in_memory_file_load_control_repository.py) implementa esta misma interfaz."""
from datetime import datetime
from typing import List, Optional

import config
from domain.entities.parameters_administration.file_load_control import FileLoadControl
from domain.entities.parameters_administration.parameter_value_audit import ParameterValueAudit
from infrastructure import database

CONTROL_TABLE = "ADMMPP.TBL_CONTROL_CARGUES"
_CONTROL_COLUMNS = (("STR_PARAM_TYPE", "param_type"), ("DTM_FECHA_HORA", "fecha_hora"), ("STR_USUARIO", "usuario"),
                    ("STR_RESULTADO", "resultado"), ("STR_NOMBRE_ARCHIVO", "nombre_archivo"),
                    ("NUM_REGISTROS_NUEVOS", "registros_nuevos"), ("NUM_REGISTROS_ANTERIORES", "registros_anteriores"),
                    ("STR_DETALLE", "detalle"))
_VALUE_COLUMNS = (("STR_PRODUCTO", "producto"), ("STR_USUARIO", "usuario"), ("DTM_FECHA_CARGUE", "fecha_cargue"), ("NUM_VALOR", "valor"))


class FileLoadControlRepository:
    def __init__(self, connect=None):
        self._connect = connect or database.connect

    def _all(self, sql, params=()):
        with self._connect() as cn:
            return cn.cursor().execute(sql, params).fetchall()

    def log_load(self, control: FileLoadControl) -> None:
        """Registra un cargue (EXITOSO o RECHAZADO). Si no trae fecha_hora la pone la base (UTC)."""
        with self._connect() as cn:
            cn.cursor().execute(
                "INSERT INTO %s (STR_PARAM_TYPE, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, NUM_REGISTROS_NUEVOS, "
                "NUM_REGISTROS_ANTERIORES, STR_DETALLE) VALUES (?, ?, ?, ?, ?, ?, ?)" % CONTROL_TABLE,
                (control.param_type, control.usuario, control.resultado, control.nombre_archivo, control.registros_nuevos,
                 control.registros_anteriores, control.detalle))

    def get_last_load(self, param_type: str) -> Optional[FileLoadControl]:
        rows = self._all("SELECT TOP (1) STR_USUARIO, DTM_FECHA_HORA FROM %s WHERE STR_PARAM_TYPE = ? AND STR_RESULTADO = 'EXITOSO' "
                         "ORDER BY NUM_ID_CONTROL_CARGUE DESC" % CONTROL_TABLE, (param_type,))
        return FileLoadControl(param_type=param_type, usuario=rows[0][0], fecha_hora=rows[0][1], resultado="EXITOSO") if rows else None

    def get_audit(self, param_type: str, desde_utc: datetime, hasta_utc: datetime) -> List[ParameterValueAudit]:
        """TO_117: valores cargados del parametro con desde_utc <= fecha de cargue < hasta_utc (UTC sin zona), del mas reciente al
        mas antiguo. Los limites ya vienen resueltos desde las fechas en hora de Colombia (lo hace el caso de uso)."""
        cols = ", ".join(col for col, _ in _VALUE_COLUMNS)
        rows = self._all("SELECT %s FROM %s WHERE STR_PARAM_TYPE = ? AND DTM_FECHA_CARGUE >= ? AND DTM_FECHA_CARGUE < ? "
                         "ORDER BY DTM_FECHA_CARGUE DESC, NUM_ID_HIST_VALOR_UNICO DESC" % (cols, config.HISTORY_VIEW),
                         (param_type, desde_utc, hasta_utc))
        return [ParameterValueAudit(**{attr: r[i] for i, (_, attr) in enumerate(_VALUE_COLUMNS)}) for r in rows]
