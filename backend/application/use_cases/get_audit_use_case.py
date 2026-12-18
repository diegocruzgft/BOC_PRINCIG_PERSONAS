"""Caso de uso del endpoint get-audit EXISTENTE, extendido por HU TO_117: historico de valores de los 5 parametros de valor unico
para un rango de fechas, como Excel (patron: getPersonalAudit(param, fechaInicio, fechaFin) del real; codigo no disponible).
Aqui vive la logica funcional: rol (S117-3), tipo de parametro, rango de fechas obligatorio / fin >= inicio / maximo de meses (S117-5),
fechas en hora de Colombia inclusivas (S117-2), mensaje sin datos (S117-4) y armado del Excel. La consulta es del repositorio
(FileLoadControlRepository.get_audit). Sin SQL. NO hay capa de auditoria nueva."""
import calendar
from datetime import date, datetime, timedelta, timezone

import config
from domain.exceptions import Forbidden, InvalidRequest
from infrastructure.repositories.file_load_control_repository import FileLoadControlRepository
from utils.xlsx_writer import build_xlsx

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def parse_date(value, label):
    if value is None or str(value).strip() == "":
        raise InvalidRequest("La %s es obligatoria" % label)
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise InvalidRequest("La %s no es una fecha valida (formato AAAA-MM-DD)" % label)


def add_months(d, months):
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def validate_range(inicio, fin):
    """Criterio 2: obligatorias; fin >= inicio (puede ser hoy); S117-5 (por confirmar): maximo 12 meses.
    El maximo se cuenta por meses calendario inclusivos: desde 01-01 se permite hasta 31-12 (no hasta 01-01 del ano siguiente)."""
    if fin < inicio:
        raise InvalidRequest("La fecha fin debe ser mayor o igual a la fecha inicial")
    months = config.s117_max_range_months()
    if months > 0 and fin >= add_months(inicio, months):
        raise InvalidRequest("El rango maximo permitido es de %d meses" % months)


class GetAuditUseCase:
    def __init__(self, file_load_control: FileLoadControlRepository):
        self.repo = file_load_control

    def execute(self, query, role):
        """-> {'sin_datos': True, 'mensaje'} o {'filename', 'content', 'content_type', 'registros'}.
        Lanza Forbidden (403) o InvalidRequest (400)."""
        if config.s117_enforce_role() and (role or "").strip() != config.s117_allowed_role():  # S117-3
            raise Forbidden("Solo el rol %s puede descargar el historico" % config.s117_allowed_role())
        pt = query.get("paramType")
        if pt not in config.HISTORY_PARAMS:
            raise InvalidRequest("paramType no soportado para descarga: %r (soportados: %s)" % (pt, ", ".join(config.HISTORY_PARAMS)))
        inicio = parse_date(query.get("fechaInicio"), "fecha inicial")
        fin = parse_date(query.get("fechaFin"), "fecha fin")
        validate_range(inicio, fin)
        # S117-2: fecha de creacion = fecha de cargue en hora de Colombia (UTC-5); rango inclusivo en ambas fechas
        tz = timezone(timedelta(hours=config.s117_tz_offset_hours()))
        desde = datetime(inicio.year, inicio.month, inicio.day, tzinfo=tz).astimezone(timezone.utc).replace(tzinfo=None)
        hasta = (datetime(fin.year, fin.month, fin.day, tzinfo=tz).astimezone(timezone.utc) + timedelta(days=1)).replace(tzinfo=None)
        rows = self.repo.get_audit(pt, desde, hasta)
        if not rows:  # S117-4: sin archivo
            return {"sin_datos": True, "mensaje": config.NO_DATA_MESSAGE}
        data = [list(config.HISTORY_COLUMNS)] + [
            [r.producto, r.usuario, r.fecha_cargue.replace(tzinfo=timezone.utc).astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"), r.valor]
            for r in rows]
        return {"filename": "historico_%s_%s_%s.xlsx" % (pt, inicio.isoformat(), fin.isoformat()),
                "content": build_xlsx(data), "content_type": XLSX_TYPE, "registros": len(rows)}
