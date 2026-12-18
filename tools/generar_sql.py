"""Genera el SQL (SQL Server) de los parametros de cargue Excel de la Ola 2 (VIV_022, 016, 015, 019, 021, 014) desde las
clases del backend: columnas, tipos y rangos de cada caso de uso de cargue (COLUMNS) y objetos, mapeo fisico y orden de cada
repositorio. Asi tabla, vista, procedimientos y codigo Python no se desalinean. Salida en db/sql/ (se versiona). Sin ejecutar:
no hay SQL Server. Uso: python3 tools/generar_sql.py
Estandar MPP: datos en ADMMPP, programas (vistas y SP) en ADMMPP_PR; TBL_VIV_<PARAM>; columnas STR_ NUM_ DTM_ BLN_; nombres <= 30
(tools/nombres_mpp.py); vistas sin TOP ni ORDER BY. SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (VIV_014, cuyo script
real no esta disponible: el SP de VIV_014 es la referencia de la Ola y los demas siguen su mismo patron).
Estructura PROPUESTA: los DDL reales (TBL_/VW_/SP_MERGE_ del banco) no estan en Kora ni en este repositorio."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from api.home_loan_params_controller import PARAM_USE_CASES  # noqa: E402
from application.use_cases.home_loan_param_column import INT32_MAX, INT64_MAX  # noqa: E402
from dependencies import REPOSITORIES  # noqa: E402
from infrastructure.repositories.home_loan_param_repository import CATALOG_TABLES, STAMP_ATTRS  # noqa: E402
from infrastructure.repositories.in_memory_home_loan_param_repository import SEED_CATALOGS, SEED_PLAZOS  # noqa: E402
from nombres_mpp import constraint  # noqa: E402

OUT = os.path.join(ROOT, "db", "sql")
PILOT_TYPES = ("opex_vivienda",)  # VIV_018: SQL escrito a mano en el piloto, no se regenera
FILE_NUMBER = {"VIV_022": 21, "VIV_016": 22, "VIV_015": 23, "VIV_019": 24, "VIV_021": 25, "VIV_014": 26}
HEADER_ALIGN = ("-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script real NO esta disponible; solo se sigue el patron\n"
                "-- SP_MERGE_<...>: JSON/OPENJSON, XACT_ABORT, transaccion, THROW). El SP de VIV_014 es la referencia de la Ola 2.")
CATALOG_ID = {"destinos": "DESTINO", "tipos_tasa": "TIPO_TASA", "clusters": "CLUSTER", "rangos_cluster": "RANGO_CLUSTER",
              "estados_garantia": "ESTADO_GARANTIA", "productos": "PRODUCTO"}
GENERAL = ("productos", "clusters", "rangos_cluster")  # TO_096 / TO_098 / TO_099: tablas generales (sin modulo)
SUPPORT_HUS = {"destinos": "VIV_006", "tipos_tasa": "VIV_003", "clusters": "TO_098", "rangos_cluster": "TO_099",
               "estados_garantia": "VIV_005", "productos": "TO_096"}


class Spec:
    def __init__(self, load, repo, update):
        self.load, self.repo, self.update = load, repo, update
        self.hu, self.title = load.HU, load.TITLE
        self.param = repo.SP_MERGE.split("SP_MERGE_VIV_")[1]
        self.table = "ADMMPP.TBL_VIV_" + self.param
        self.view = config.VIEWS_BY_PARAM_TYPE[repo.PARAM_TYPE]
        self.audit, self.sp_merge, self.sp_reject, self.sp_update = repo.AUDIT_TABLE, repo.SP_MERGE, repo.SP_REJECT, repo.SP_UPDATE
        self.columns = [(c, repo._physical(c.attr)) for c in load.COLUMNS]
        self.keys = [(c, p) for c, p in self.columns if c.key]
        self.editable = list(update.EDITABLE) if update else []

    def phys(self, attr):
        return self.repo._physical(attr)

    @property
    def uses_product(self):
        return self.repo.USES_PRODUCT


def sql_type(c):
    if c.kind == "catalog":
        return "VARCHAR(100)"
    if c.kind == "bool":
        return "BIT"
    if c.kind in ("pct", "pct_points"):
        return "DECIMAL(9,4)"
    return "BIGINT" if c.hi >= INT64_MAX else "INT"


def specs():
    repos = {r.PARAM_TYPE: r for r, _ in REPOSITORIES}
    return [Spec(load, repos[load.PARAM_TYPE], upd) for load, _, upd in PARAM_USE_CASES if load.PARAM_TYPE not in PILOT_TYPES]


def key_expr(c, p):
    if c.kind == "bool":
        return "IIF(%s = 1, N'Sí', N'No')" % p
    if c.kind in ("pct", "pct_points"):
        return "CONVERT(VARCHAR(20), CAST(%s AS FLOAT))" % p
    return "CAST(%s AS VARCHAR(100))" % p


def tabla_apoyo():
    lines = ["-- Tablas de apoyo (catalogos) de la Ola 2 con datos FICTICIOS. GENERADO por tools/generar_sql.py; no editar a mano.",
             "-- Estandar MPP: ADMMPP; TBL_<PLURAL> las generales (TO_096 productos, TO_098 clusters, TO_099 rangos de cluster) y",
             "-- TBL_VIV_<PLURAL> las propias de Vivienda (VIV_003 tipos de tasa, VIV_005 estados de garantia, VIV_006 destinos).",
             "-- Los nombres reales son los de las HU; la estructura es PROPUESTA (el DDL real no esta en Kora). Sus datos reales NO se",
             "-- usan. Sin ejecutar: no hay SQL Server."]
    names = [n for n in CATALOG_TABLES if n not in ("segmentos", "lineas")]
    for n in names:
        table = CATALOG_TABLES[n]
        stem = table.split("TBL_", 1)[1]
        lines += ["-- %s" % SUPPORT_HUS[n],
                  "IF OBJECT_ID('%s', 'U') IS NULL" % table, "    CREATE TABLE %s (" % table,
                  "        NUM_ID_%s INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_%s PRIMARY KEY," % (CATALOG_ID[n], stem),
                  "        STR_NOMBRE VARCHAR(100) NOT NULL CONSTRAINT UQ_%s_NOMBRE UNIQUE," % stem,
                  "        BLN_ACTIVO BIT NOT NULL CONSTRAINT DF_%s_ACTIVO DEFAULT 1" % stem, "    );"]
    lines.append("GO")
    for n in names:
        table = CATALOG_TABLES[n]
        vals = ", ".join("('%s')" % v for v in SEED_CATALOGS[n])
        lines += ["INSERT INTO %s (STR_NOMBRE)" % table,
                  "SELECT v.N FROM (VALUES %s) v(N) WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.STR_NOMBRE = v.N);" % (vals, table)]
    lines += ["-- Plazos de los productos ficticios distintos de VIVIENDA (VIV_012); los de VIVIENDA estan en 01_tablas_apoyo.sql",
              "INSERT INTO ADMMPP.TBL_VIV_PRODUCTO_PLAZOS (STR_PRODUCTO, NUM_PLAZO)",
              "SELECT v.P, v.Z FROM (VALUES %s) v(P, Z)"
              % ", ".join("('%s', %d)" % (p, z) for p, zs in SEED_PLAZOS.items() if p != "VIVIENDA" for z in zs),
              "WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS x WHERE x.STR_PRODUCTO = v.P AND x.NUM_PLAZO = v.Z);",
              "GO"]
    return "\n".join(lines) + "\n"


def tabla(s):
    cols = []
    for c, p in s.columns:
        cols.append("        %-26s %s NOT NULL," % (p, sql_type(c)) + ("   -- fraccion decimal (0.125 = 12,5 %)" if c.kind == "pct" else ""))
    cols += ["        %-26s DATETIME2(0) NOT NULL,   -- UTC (ultimo cargue%s)" % ("DTM_FECHA_CARGUE", " o edicion manual" if s.editable else ""),
             "        %-26s VARCHAR(100) NOT NULL," % "STR_USUARIO_CARGUE"]
    cons = ["        CONSTRAINT %s PRIMARY KEY (%s)" % (constraint("PK", s.param), ", ".join(p for _, p in s.keys))]
    for c, p in s.columns:
        tag = c.attr.upper()
        if c.kind in ("pct", "pct_points") or (c.kind == "int" and c.hi < INT32_MAX):
            cons.append("        CONSTRAINT %s CHECK (%s BETWEEN %s AND %s)" % (constraint("CK", s.param, tag), p, c.lo, c.hi))
        elif c.kind == "int":
            cons.append("        CONSTRAINT %s CHECK (%s >= %s)" % (constraint("CK", s.param, tag), p, c.lo))
    for c, p in s.columns:
        if c.kind == "catalog":
            cons.append("        CONSTRAINT %s FOREIGN KEY (%s) REFERENCES %s (STR_NOMBRE)"
                        % (constraint("FK", s.param, c.attr.upper()), p, CATALOG_TABLES[c.catalog]))
    plazo_note = ("-- El plazo no lleva FK: TBL_VIV_PRODUCTO_PLAZOS tiene como llave STR_PRODUCTO + NUM_PLAZO; se valida en el procedimiento.\n"
                  if any(c.plazo_de_producto or c.plazo_con for c, _ in s.columns) else "")
    return ("IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n%s\n%s\n    );\n%sGO\n"
            % (s.table, s.table, "\n".join(cols), ",\n".join(cons), plazo_note))


def vista(s):
    cols = ", ".join([p for _, p in s.columns] + ["DTM_FECHA_CARGUE", "STR_USUARIO_CARGUE"])
    order = ", ".join("%s %s" % (s.phys(a), "DESC" if a in s.repo.DESC_ATTRS else "ASC") for a in s.repo.ORDER)
    return ("-- Vista de la grilla (%s). Estandar MPP: en ADMMPP_PR, sin TOP ni ORDER BY (sin limite de filas). El orden de la HU\n"
            "-- (%s) lo aplica el repositorio al consultarla. Sin ejecutar.\n"
            "CREATE OR ALTER VIEW %s AS\nSELECT %s\nFROM   %s;\nGO\n" % (s.hu, order, s.view, cols, s.table))


def auditoria(s):
    res = "'EXITOSO', 'RECHAZADO'" + (", 'EDICION'" if s.editable else "")
    abreviado = "RCHZ" in s.sp_reject
    note = ("-- Nombres: AUDITORIA -> AUD (el nombre completo supera 30); RECHAZO -> RCHZ y sin MERGE en el SP de rechazo (solo inserta una fila).\n"
            if abreviado else "")
    return ("%s-- Auditoria de cargues%s. ESTRUCTURA PROPUESTA (el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).\n"
            "IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n"
            "        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT %s PRIMARY KEY,\n"
            "        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC\n"
            "        STR_USUARIO              VARCHAR(100)  NOT NULL,\n"
            "        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT %s CHECK (STR_RESULTADO IN (%s)),\n"
            "        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,\n"
            "        NUM_REGISTROS_NUEVOS     INT           NULL,\n"
            "        NUM_REGISTROS_ANTERIORES INT           NULL,\n"
            "        STR_DETALLE              NVARCHAR(2000) NULL                -- errores (rechazo) o valor anterior y nuevo (edicion)\n"
            "    );\nGO\n"
            "%s\n-- Registra un cargue rechazado en la auditoria (no toca %s). Estructura propuesta. Sin ejecutar.\n"
            "CREATE OR ALTER PROCEDURE %s\n    @USUARIO VARCHAR(100), @NOMBRE_ARCHIVO VARCHAR(260) = NULL, @DETALLE NVARCHAR(2000) = NULL\nAS\nBEGIN\n"
            "    SET NOCOUNT ON;\n    INSERT INTO %s (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, STR_DETALLE)\n"
            "    VALUES (SYSUTCDATETIME(), @USUARIO, 'RECHAZADO', @NOMBRE_ARCHIVO, LEFT(@DETALLE, 2000));\nEND;\nGO\n"
            % (note, " y ediciones" if s.editable else "", s.audit, s.audit, constraint("PK", s.param, aud=True),
               constraint("CK", s.param, "RES", aud=True), res, HEADER_ALIGN, s.table, s.sp_reject, s.audit))


def sp_merge(s):
    n = [50002]

    def nxt():
        n[0] += 1
        return n[0]

    typed = ",\n            ".join("%s %s NOT NULL" % (p, sql_type(c)) for c, p in s.columns)
    names = ", ".join(p for _, p in s.columns)
    withs = ", ".join("%s %s '$.%s'" % (p, sql_type(c), p) for c, p in s.columns)
    key_cols = ", ".join(p for _, p in s.keys)
    concat = ", ' - ', ".join(key_expr(c, p) for c, p in s.keys)
    conds = []
    for c, p in s.columns:
        if c.kind in ("pct", "pct_points", "int"):
            conds.append("%s < %s" % (p, c.lo))
            if c.kind != "int" or c.hi < INT32_MAX:
                conds.append("%s > %s" % (p, c.hi))
    body = ["        IF EXISTS (SELECT 1 FROM #NUEVO WHERE %s)\n            THROW %d, 'Hay valores fuera de rango.', 1;" % (" OR ".join(conds), nxt()),
            "        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ', %s)\n"
            "        FROM #NUEVO GROUP BY %s HAVING COUNT(*) > 1\n        ORDER BY %s;\n"
            "        IF @msg IS NOT NULL THROW %d, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)"
            % (concat, key_cols, key_cols, nxt()),
            "        -- Catalogos contra las tablas (no listas fijas)"]
    joins = []
    for i, (c, p) in enumerate(s.columns):
        if c.kind == "catalog":
            table = CATALOG_TABLES[c.catalog]
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.STR_NOMBRE = n.%s AND x.BLN_ACTIVO = 1))\n"
                        "            THROW %d, 'Hay valores de %s que no existen en %s.', 1;" % (table, p, nxt(), p, table.split(".")[1]))
            joins.append((p, "x%d" % i, table))
        if c.plazo_de_producto:
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS p\n"
                        "                   WHERE p.STR_PRODUCTO = @PRODUCTO AND p.NUM_PLAZO = n.%s AND p.BLN_ACTIVO = 1))\n"
                        "            THROW %d, 'Hay plazos que no existen en TBL_VIV_PRODUCTO_PLAZOS.', 1;" % (p, nxt()))
        if c.plazo_con:
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_PRODUCTO_PLAZOS p\n"
                        "                   WHERE p.STR_PRODUCTO = n.%s AND p.NUM_PLAZO = n.%s AND p.BLN_ACTIVO = 1))\n"
                        "            THROW %d, 'Hay plazos que no existen en TBL_VIV_PRODUCTO_PLAZOS para su producto.', 1;" % (s.phys(c.plazo_con), p, nxt()))
    alias = {p: a for p, a, _ in joins}
    select = ", ".join(("%s.STR_NOMBRE" % alias[p]) if p in alias else "n.%s" % p for _, p in s.columns)
    join_sql = "\n            ".join("JOIN %s %s ON %s.STR_NOMBRE = n.%s" % (t, a, a, p) for p, a, t in joins)
    prod_param = ",\n    @PRODUCTO       VARCHAR(30)  = 'VIVIENDA'" if s.uses_product else ""
    ref = ("-- ESTE es el SP de referencia de la Ola 2: los demas SP_MERGE_VIV_* siguen su patron." if s.hu == "VIV_014" else
           "-- Sigue el patron del SP de referencia SP_MERGE_VIV_FACTOR_AJUSTE_FTP (VIV_014, db/sql/26_viv_014.sql).")
    fmt = ", ".join('"%s":%s' % (p, "1" if c.kind == "bool" else '0.1' if c.kind in ("pct", "pct_points") else '0' if c.kind == "int" else '".."')
                    for c, p in s.columns)
    return """%(align)s
%(ref)s
-- Cargue masivo de %(hu)s con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON).
-- Formato (claves = columnas fisicas): [{%(fmt)s}, ...]
-- Patron de los SP_MERGE_* segun Kora; el codigo real NO esta disponible: este es codigo propio del sandbox. Sin ejecutar.
-- Revalida en la base (catalogos, duplicados, rangos) como defensa; el caso de uso Python ya valido y da los mensajes finales.
CREATE OR ALTER PROCEDURE %(sp)s
    @JSON           NVARCHAR(MAX),
    @USUARIO        VARCHAR(100),
    @NOMBRE_ARCHIVO VARCHAR(260) = NULL%(prod)s
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @msg NVARCHAR(2048), @ahora DATETIME2(0) = SYSUTCDATETIME(), @anteriores INT, @nuevos INT;
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido a cargar no es un JSON valido.', 1;

        CREATE TABLE #NUEVO (
            %(typed)s);
        INSERT INTO #NUEVO
        SELECT %(names)s
        FROM OPENJSON(@JSON) WITH (%(withs)s);
        SET @nuevos = (SELECT COUNT(*) FROM #NUEVO);
        IF @nuevos = 0 THROW 50002, 'El archivo no trae registros.', 1;

%(body)s

        BEGIN TRANSACTION;
            SET @anteriores = (SELECT COUNT(*) FROM %(table)s);
            DELETE FROM %(table)s;
            -- Se guarda la escritura canonica del catalogo (la colacion por defecto no distingue mayusculas)
            INSERT INTO %(table)s
                (%(names)s, DTM_FECHA_CARGUE, STR_USUARIO_CARGUE)
            SELECT %(select)s, @ahora, @USUARIO
            FROM #NUEVO n
            %(joins)s;
            INSERT INTO %(audit)s
                (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, NUM_REGISTROS_NUEVOS, NUM_REGISTROS_ANTERIORES)
            VALUES (@ahora, @USUARIO, 'EXITOSO', @NOMBRE_ARCHIVO, @nuevos, @anteriores);
        COMMIT TRANSACTION;

        SELECT @nuevos AS NUM_REGISTROS_CARGADOS, @anteriores AS NUM_REGISTROS_REEMPLAZADOS, @ahora AS DTM_FECHA_CARGUE;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;   -- todo o nada: la tabla queda como estaba
        THROW;
    END CATCH
END;
GO
""" % dict(align=HEADER_ALIGN, ref=ref, hu=s.hu, fmt=fmt, sp=s.sp_merge, prod=prod_param, typed=typed, names=names, withs=withs,
           body="\n".join(body), table=s.table, select=select, joins=join_sql, audit=s.audit)


def _json_val(c, p, root):
    if c.kind == "bool":
        return "TRY_CAST(CASE JSON_VALUE(@JSON, '$.%s.%s') WHEN 'true' THEN 1 WHEN '1' THEN 1 WHEN 'false' THEN 0 WHEN '0' THEN 0 END AS BIT)" % (root, p)
    return "TRY_CAST(JSON_VALUE(@JSON, '$.%s.%s') AS %s)" % (root, p, sql_type(c))


def sp_update(s):
    """Edicion manual de UN registro existente (VIV_014 CA6, S014-2): no crea ni elimina."""
    ed = [(c, p) for c, p in s.columns if c.attr in s.editable]
    key_decl = ",\n        ".join("@k_%s %s = %s" % (c.attr, sql_type(c), _json_val(c, p, "CLAVE")) for c, p in s.keys)
    new_decl = ",\n        ".join("@n_%s %s = %s" % (c.attr, sql_type(c), _json_val(c, p, "CAMBIOS")) for c, p in ed)
    where = " AND ".join("%s = @k_%s" % (p, c.attr) for c, p in s.keys)
    rng = " OR ".join("@n_%s IS NULL OR @n_%s < %s OR @n_%s > %s" % (c.attr, c.attr, c.lo, c.attr, c.hi) for c, _ in ed)
    sets = ", ".join("%s = @n_%s" % (p, c.attr) for c, p in ed)
    prev = "; ".join("%s: ' + CONVERT(VARCHAR(20), %s) + ' -> ' + CONVERT(VARCHAR(20), @n_%s) + '" % (c.attr, p, c.attr) for c, p in ed)
    return """-- Edicion manual de UN registro existente de %(hu)s (CA6, S014-2: solo actualiza; no crea ni elimina). Campos editables:
-- %(eds)s. La llave identifica el registro y no se modifica. Las mismas validaciones de rango que el cargue.
-- Queda en la auditoria con valor anterior y nuevo (S014-3: un nuevo Excel reemplaza todo, la auditoria conserva el historial).
-- Nombre SP_CRUD_VIV_*: familia SP_CRUD_* del backend real (edicion); aqui solo actualiza.
%(align)s
CREATE OR ALTER PROCEDURE %(sp)s
    @JSON    NVARCHAR(MAX),     -- {"CLAVE": {...llave...}, "CAMBIOS": {...campos editables...}}
    @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @detalle NVARCHAR(2000),
        %(keys)s,
        %(news)s;
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido no es un JSON valido.', 1;
        IF %(rng)s THROW 50003, 'Valor fuera de rango o ausente.', 1;
        BEGIN TRANSACTION;
            SELECT @detalle = '%(prev)s' FROM %(table)s WHERE %(where)s;
            IF @detalle IS NULL THROW 50020, 'El registro no existe: no se crean registros a mano.', 1;
            UPDATE %(table)s SET %(sets)s, DTM_FECHA_CARGUE = @ahora, STR_USUARIO_CARGUE = @USUARIO WHERE %(where)s;
            INSERT INTO %(audit)s (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_DETALLE) VALUES (@ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS DTM_FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
""" % dict(hu=s.hu, align=HEADER_ALIGN, sp=s.sp_update, eds=", ".join(p for c, p in ed), keys=key_decl, news=new_decl,
           rng=rng, prev=prev, table=s.table, where=where, sets=sets, audit=s.audit)


def reinicio(ss):
    lines = ["-- Reinicio del SANDBOX de la Ola 2 (solo datos de los parametros y su auditoria; no toca catalogos). Sin ejecutar.",
             "-- GENERADO por tools/generar_sql.py. NUNCA correr contra una base real."]
    for s in ss:
        lines += ["DELETE FROM %s;" % s.table, "DELETE FROM %s;" % s.audit]
    lines.append("GO")
    return "\n".join(lines) + "\n"


def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("escrito db/sql/" + name)


def generate():
    """-> {nombre de archivo: texto} de todo el SQL generado de la Ola 2."""
    ss = specs()
    out = {"10_tablas_apoyo_ola2.sql": tabla_apoyo()}
    for s in ss:
        text = "-- %s %s (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde las clases del backend; no editar a mano.\n" % (s.hu, s.title)
        text += "-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.\n"
        text += "\n".join([tabla(s), vista(s), auditoria(s), sp_merge(s)] + ([sp_update(s)] if s.editable else []))
        out["%d_%s.sql" % (FILE_NUMBER[s.hu], s.hu.lower())] = text
    out["98_reiniciar_ola2.sql"] = reinicio(ss)
    return out


def main():
    for name, text in generate().items():
        write(name, text)


if __name__ == "__main__":
    main()
