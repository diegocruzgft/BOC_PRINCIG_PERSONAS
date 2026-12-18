"""Caso de uso BASE de cargue masivo de los parametros de Vivienda (patron de load_*_params_use_case.py; el codigo real no esta
disponible, este es codigo propio del sandbox). Cada parametro lo concreta en su Load<Entidad>HomeLoanParamsUseCase declarando
la entidad y sus columnas (COLUMNS): encabezados, llave, filtros y reglas para la grilla y la edicion.
Flujo comun (repositorio con SP_SPEC, alineado al SP real SP_MERGE_VIV_FACTOR_AJUSTE_FTP): el caso de uso solo valida la ESTRUCTURA
del Excel (ilegible, vacio, columnas faltantes o duplicadas, sin registros), arma el arreglo JSON (@items_json) y llama a
repo.merge(..., truncate=True): los tipos, rangos, catalogos, plazos y duplicados (pasos 1 a 11 del SP) los valida el SP y NO se
repiten aqui; el mensaje del SP (ok/message) se devuelve tal cual. Reemplazo total solo si el SP valida todo.
Flujo anterior (repositorio sin SP_SPEC: VIV_018 hasta integrar su alineacion): validate_file + replace_all. Sin SQL, sin Azure Functions."""
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional

import config
from application.use_cases.home_loan_param_column import HomeLoanParamColumn  # noqa: F401  (se reexporta para los casos de uso concretos)
from domain.exceptions import RepositoryError
from utils.value_parsers import (err, is_blank, norm, parse_bool, parse_int_col, parse_pct, parse_pct_points,
                                 format_pct, format_pct_points)
from utils.xlsx_reader import XlsxError, read_rows

log = logging.getLogger(__name__)

DUP_MESSAGE = "El registro que intenta cargar ya existe para la llave {key}"  # flujo anterior (VIV_018): S0 asumido
# Mensajes de duplicado del SP (flujo alineado): S0 v2 de los SP nuevos y de VIV_015; los textos propios de los SP reales de VIV_014 y VIV_016.
# Solo sirven para poner el codigo LLAVE_DUPLICADA a la respuesta; el texto es el del SP, sin cambios.
DUP_PREFIXES = ("El registro que intenta cargar ya existe para la llave ", "El registro que intenta cargar ya existe para el producto ",
                "El archivo contiene registros duplicados por ", "Uno o más registros ya existen para la llave funcional")
# Etiqueta de cada catalogo en los mensajes de error (nombre de la tabla de la HU origen)
CATALOG_LABELS = {"segmentos": "SEGMENTOS", "lineas": "LINEAS_CREDITO", "destinos": "DESTINOS", "tipos_tasa": "TIPO TASA",
                  "clusters": "CLUSTER", "rangos_cluster": "RANGO_CLUSTER", "estados_garantia": "ESTADO_GARANTIA",
                  "productos": "PRODUCTOS"}


@dataclass
class LoadResult:
    ok: bool
    loaded: int = 0
    replaced: int = 0
    errors: list = field(default_factory=list)
    fecha_hora: Optional[str] = None

    def to_dict(self):
        return {"ok": self.ok, "registros_cargados": self.loaded, "registros_reemplazados": self.replaced,
                "errores": self.errors, "fecha_hora": self.fecha_hora}


def iso(dt: Optional[datetime]) -> Optional[str]:
    """Formato de fecha del contrato de la API (UTC, AAAA-MM-DDThh:mm:ssZ)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def format_value(col, v):
    """Texto de un valor para mensajes, llave y respuesta de la grilla."""
    if col.kind == "bool":
        return "Sí" if v else "No"
    if col.kind == "pct":
        return format_pct(v)
    if col.kind == "pct_points":
        return format_pct_points(v)
    return str(v)


class LoadHomeLoanParamsUseCase:
    PARAM_TYPE = None   # ?paramType=
    HU = None
    TITLE = None
    ENTITY = None       # clase de dominio de la fila
    COLUMNS = ()        # tuple de HomeLoanParamColumn, en el orden del Excel de la HU

    def __init__(self, repository):
        self.repo = repository

    @classmethod
    def key_attrs(cls):
        return tuple(c.attr for c in cls.COLUMNS if c.key)

    @classmethod
    def column(cls, attr):
        return next(c for c in cls.COLUMNS if c.attr == attr)

    @classmethod
    def key_text(cls, rec):
        return " - ".join(format_value(cls.column(a), rec[a]) for a in cls.key_attrs())

    def execute(self, file_bytes, file_name, user):
        if getattr(self.repo, "SP_SPEC", None) is not None:
            return self._execute_sp(file_bytes, file_name, user)
        catalogs = self.repo.get_catalogs(config.producto_vivienda())
        records, errors = self.validate_file(file_bytes, catalogs)
        if errors:
            return self._reject(user, file_name, errors)
        try:
            audit = self.repo.replace_all(records, user, file_name)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        return LoadResult(True, audit.registros_nuevos, audit.registros_anteriores, [], iso(audit.fecha_hora))

    # ---- flujo alineado al SP: estructura del Excel + @items_json + repo.merge
    def _execute_sp(self, file_bytes, file_name, user):
        cls = type(self)
        structure = self._read_structure(file_bytes)
        if structure["errors"]:
            return self._reject(user, file_name, structure["errors"])
        spec = self.repo.SP_SPEC
        json_names = {f.attr: f.json for f in spec.fields}
        processed_at = datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)
        items = []
        for _, row in structure["rows"]:
            cells = {a: (row[i] if i < len(row) else None) for a, i in structure["idx"].items()}
            if all(is_blank(c) for c in cells.values()):
                continue
            item = {json_names[c.attr]: self.cell_value(c, cells[c.attr]) for c, _ in structure["named"]}
            if spec.uses_product:  # el Excel no trae producto: el plazo se valida contra el producto fijo de la HU
                item["Producto"] = config.producto_vivienda()
            item["UserName"] = user
            item["ProcessedDate"] = processed_at.strftime("%Y-%m-%dT%H:%M:%S")
            items.append(item)
        if not items:
            return self._reject(user, file_name, [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")])
        try:
            res = self.repo.merge(json.dumps(items, ensure_ascii=False), True, user, file_name, processed_at)
        except RepositoryError as exc:
            log.error("Fallo de repositorio en cargue: %s", exc)
            return self._reject(user, file_name, [err("ERROR_REPOSITORIO", "No se pudo guardar el cargue; no se modifico la informacion")])
        if not res.ok:  # mensaje del SP tal cual; el repositorio ya audito el rechazo
            code = "LLAVE_DUPLICADA" if (res.message or "").startswith(DUP_PREFIXES) else "VALIDACION_SP"
            return LoadResult(False, errors=[err(code, res.message)])
        return LoadResult(True, res.insertados, res.registros_anteriores or 0, [], iso(res.fecha_hora))

    @staticmethod
    def cell_value(col, v):
        """Celda de Excel -> valor del JSON del SP. Solo da FORMATO (no valida): el SP convierte y rechaza.
        Porcentaje: el SP quita %, cambia , por . y divide entre 100; por eso la fraccion de Excel (0.125) viaja como '12.5%'.
        Entero: los decimales enteros de Excel (12.0) viajan como 12; el resto como texto para que el SP lo rechace."""
        if is_blank(v):
            return None
        if col.kind == "bool":
            return v if isinstance(v, bool) else norm(v)
        if col.kind == "pct":
            if isinstance(v, bool):
                return v
            s = norm(v).replace(",", ".")
            if s.endswith("%"):
                return s
            try:
                d = Decimal(repr(v)) if isinstance(v, (int, float)) else Decimal(s)
            except InvalidOperation:
                return norm(v)
            return format((d * 100).normalize(), "f") + "%" if d.is_finite() else norm(v)
        if col.kind == "int":
            if isinstance(v, bool):
                return v
            if isinstance(v, float) and v.is_integer():
                return int(v)
            return v if isinstance(v, int) else norm(v)
        return norm(v)

    def _read_structure(self, data):
        """Estructura del Excel (lo unico que el SP no puede ver): -> dict(errors, rows=[(fila Excel, celdas)], named, idx)."""
        cls = type(self)
        out = {"errors": [], "rows": [], "named": [], "idx": {}}
        try:
            rows = read_rows(data)
        except XlsxError as exc:
            out["errors"] = [err("ESTRUCTURA_INVALIDA", str(exc))]
            return out
        start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
        if start is None:
            out["errors"] = [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
            return out
        header_row = start + 1  # numero de fila Excel del encabezado
        header = [None if is_blank(c) else norm(c) for c in rows[start]]
        seen, dups = {}, []
        for i, name in enumerate(header):
            if name is None:
                continue
            if name in seen and name not in dups:
                dups.append(name)
            seen.setdefault(name, i)
        errors = [err("COLUMNA_DUPLICADA", "La columna '%s' esta duplicada en el archivo" % n, fila=header_row, columna=n) for n in dups]
        valid = config.valid_columns(cls.PARAM_TYPE, [c.header for c in cls.COLUMNS])
        errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c) for c in valid if norm(c) not in seen]
        if errors:
            out["errors"] = errors
            return out
        if len(rows) == start + 1:
            out["errors"] = [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
            return out
        out["named"] = list(zip(cls.COLUMNS, valid))  # (columna declarada, encabezado vigente)
        out["idx"] = {c.attr: seen[norm(h)] for c, h in out["named"]}  # columnas adicionales: se ignoran
        out["rows"] = list(enumerate(rows[start + 1:], start=header_row + 1))
        return out

    # ---- flujo anterior (VIV_018)
    def _reject(self, user, file_name, errors):
        try:
            self.repo.log_rejection(user, file_name, "; ".join(e["mensaje"] for e in errors[:5]))
        except Exception:  # la auditoria del rechazo no debe tapar el error de validacion
            log.exception("No se pudo auditar el cargue rechazado")
        return LoadResult(False, errors=errors)

    def validate_file(self, data, catalogs):
        """bytes xlsx + catalogos -> (registros: lista de entidades, errores). Si errores no esta vacia NO se debe cargar nada."""
        cls = type(self)
        try:
            rows = read_rows(data)
        except XlsxError as exc:
            return [], [err("ESTRUCTURA_INVALIDA", str(exc))]
        start = next((i for i, r in enumerate(rows) if any(not is_blank(c) for c in r)), None)
        if start is None:
            return [], [err("ESTRUCTURA_INVALIDA", "El archivo esta vacio")]
        header_row = start + 1  # numero de fila Excel del encabezado
        header = [None if is_blank(c) else norm(c) for c in rows[start]]
        seen, dups = {}, []
        for i, name in enumerate(header):
            if name is None:
                continue
            if name in seen and name not in dups:
                dups.append(name)
            seen.setdefault(name, i)
        errors = [err("COLUMNA_DUPLICADA", "La columna '%s' esta duplicada en el archivo" % n, fila=header_row, columna=n)
                  for n in dups]
        valid = config.valid_columns(cls.PARAM_TYPE, [c.header for c in cls.COLUMNS])
        errors += [err("COLUMNA_FALTANTE", "Falta la columna obligatoria '%s'" % c, fila=header_row, columna=c)
                   for c in valid if norm(c) not in seen]
        if errors:
            return [], errors
        if len(rows) == start + 1:
            return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
        named = list(zip(cls.COLUMNS, valid))  # (columna declarada, encabezado vigente)
        idx = {c.attr: seen[norm(h)] for c, h in named}  # columnas adicionales: se ignoran
        cats = {c.attr: {norm(s).casefold(): s for s in catalogs.get(c.catalog)} for c, _ in named if c.kind == "catalog"}
        plazos_pp = catalogs.extra.get("plazos_por_producto", {})
        records, keys = [], {}
        limit = config.max_errors()
        key_attrs = cls.key_attrs()
        for n, row in enumerate(rows[start + 1:], start=header_row + 1):  # n = fila Excel
            cells = {a: (row[i] if i < len(row) else None) for a, i in idx.items()}
            if all(is_blank(c) for c in cells.values()):
                continue
            rec, row_errors = {}, []
            for c, h in named:
                if is_blank(cells[c.attr]):
                    row_errors.append(err("VALOR_AUSENTE", "El campo '%s' es obligatorio" % h, columna=h))
            for c, h in named:
                v = cells[c.attr]
                if is_blank(v):
                    continue
                if c.kind == "catalog":
                    text = norm(v)
                    rec[c.attr] = cats[c.attr].get(text.casefold())
                    if rec[c.attr] is None:
                        rec[c.attr] = text
                        row_errors.append(err("FUERA_DE_CATALOGO", "El valor '%s' de '%s' no existe en %s" % (text, h, CATALOG_LABELS[c.catalog]), columna=h))
                    continue
                if c.kind == "int":
                    val, e = parse_int_col(v, c)
                elif c.kind == "pct":
                    val, e = parse_pct(v, c.lo, c.hi, c.round4)
                elif c.kind == "pct_points":
                    val, e = parse_pct_points(v)
                else:
                    val, e = parse_bool(v)
                if e:
                    row_errors.append(err("VALOR_INVALIDO", "'%s' %s" % (h, e), columna=h))
                else:
                    rec[c.attr] = val
            for c, h in named:
                if c.plazo_de_producto and c.attr in rec and rec[c.attr] not in catalogs.plazos:
                    row_errors.append(err("FUERA_DE_CATALOGO", "El plazo %s de '%s' no existe en PRODUCTO_PLAZOS" % (rec[c.attr], h), columna=h))
                if (c.plazo_con and c.attr in rec and c.plazo_con in rec
                        and cats[c.plazo_con].get(rec[c.plazo_con].casefold()) is not None  # producto valido
                        and rec[c.attr] not in set(plazos_pp.get(rec[c.plazo_con], []))):
                    row_errors.append(err("FUERA_DE_CATALOGO", "El plazo %s de '%s' no existe en PRODUCTO_PLAZOS para el producto '%s'" % (rec[c.attr], h, rec[c.plazo_con]), columna=h))
            if all(k in rec for k in key_attrs):
                k = tuple(rec[x].casefold() if isinstance(rec[x], str) else rec[x] for x in key_attrs)
                if k in keys:
                    row_errors.append(err("LLAVE_DUPLICADA", DUP_MESSAGE.format(key=cls.key_text(rec))))
                else:
                    keys[k] = n
            for e in row_errors:
                e["fila"] = n
            errors += row_errors
            records.append(rec)
            if len(errors) >= limit:
                errors = errors[:limit]
                errors.append(err("DEMASIADOS_ERRORES", "Se muestran los primeros %d errores" % limit))
                break
        if not errors and not records:
            return [], [err("ESTRUCTURA_INVALIDA", "El archivo no tiene registros")]
        if errors:
            return [], errors
        return [cls.ENTITY(**r) for r in records], []
