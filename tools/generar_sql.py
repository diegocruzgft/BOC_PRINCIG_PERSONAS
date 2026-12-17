"""Genera el SQL (SQL Server) de los parametros de cargue Excel de la Ola 2 desde backend/mpp_opex/specs.py, para que
tabla, vista, procedimiento y codigo Python no se desalineen. Salida en db/sql/ (se versiona). Sin ejecutar: no hay SQL Server.
Uso: python3 tools/generar_sql.py            (regenera todos los parametros de la Ola 2 que esten en specs.py)
Estructura PROPUESTA: los DDL reales (TBL_/VW_/SP_MERGE_ del banco) no estan en Kora ni en este repositorio."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from mpp_opex.specs import CATALOGS, INT32_MAX, INT64_MAX, SPECS  # noqa: E402

OUT = os.path.join(ROOT, "db", "sql")
PILOT_TYPES = ("opex_vivienda",)  # VIV_018: SQL escrito a mano en el piloto, no se regenera
PILOT_CATALOGS = ("segmentos", "lineas")


def sql_type(c):
    if c.kind == "catalog":
        return "VARCHAR(100)"
    if c.kind == "bool":
        return "BIT"
    if c.kind in ("pct", "pct_points"):
        return "DECIMAL(9,4)"
    return "BIGINT" if c.hi >= INT64_MAX else "INT"


def check(spec, c):
    n = "CK_%s_%s" % (spec.hu.replace("_", ""), c.field.upper())[:120]
    if c.kind in ("pct", "pct_points") or (c.kind == "int" and c.hi < INT32_MAX):
        return "CONSTRAINT %s CHECK (%s BETWEEN %s AND %s)" % (n, c.field.upper(), c.lo, c.hi)
    if c.kind == "int":
        return "CONSTRAINT %s CHECK (%s >= %s)" % (n, c.field.upper(), c.lo)
    return None


def key_expr(c, alias=""):
    col = alias + c.field.upper()
    if c.kind == "bool":
        return "IIF(%s = 1, N'Sí', N'No')" % col
    if c.kind in ("pct", "pct_points"):
        return "CONVERT(VARCHAR(20), CAST(%s AS FLOAT))" % col
    return "CAST(%s AS VARCHAR(100))" % col


def tabla_apoyo(names):
    lines = ["-- Tablas de apoyo (catalogos) de la Ola 2 con datos FICTICIOS. GENERADO por tools/generar_sql.py; no editar a mano.",
             "-- Los nombres reales (TO_094, VIV_002/003/005/006/012, TO_096/098/099) son los de las HU; la estructura es PROPUESTA",
             "-- (el DDL real no esta en Kora). Sus datos reales NO se usan. Sin ejecutar: no hay SQL Server."]
    for name in names:
        label, table, seed = CATALOGS[name]
        t = table.split(".")[1]
        lines += ["IF OBJECT_ID('%s', 'U') IS NULL" % table, "    CREATE TABLE %s (" % table,
                  "        ID_%s INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_%s PRIMARY KEY," % (t, t),
                  "        NOMBRE VARCHAR(100) NOT NULL CONSTRAINT UQ_%s_NOMBRE UNIQUE," % t,
                  "        ACTIVO BIT NOT NULL CONSTRAINT DF_%s_ACTIVO DEFAULT 1" % t, "    );"]
    lines.append("GO")
    for name in names:
        label, table, seed = CATALOGS[name]
        vals = ", ".join("('%s')" % v for v in seed)
        lines += ["INSERT INTO %s (NOMBRE)" % table,
                  "SELECT v.N FROM (VALUES %s) v(N) WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.NOMBRE = v.N);" % (vals, table)]
    lines.append("GO")
    return "\n".join(lines) + "\n"


def tabla(spec):
    cols = []
    for c in spec.columns:
        cols.append("        %-24s %s NOT NULL," % (c.field.upper(), sql_type(c)) + ("   -- fraccion decimal (0.125 = 12,5 %)" if c.kind == "pct" else ""))
    cols += ["        FECHA_CARGUE             DATETIME2(0) NOT NULL,   -- UTC (ultimo cargue" + (" o edicion manual)" if spec.editable else ")"),
             "        USUARIO_CARGUE           VARCHAR(100) NOT NULL,"]
    cons = ["        CONSTRAINT PK_TBL_%s PRIMARY KEY (%s)" % (spec.sql, ", ".join(f.upper() for f in spec.key_fields))]
    for c in spec.columns:
        k = check(spec, c)
        if k:
            cons.append("        " + k)
    for c in spec.columns:
        if c.kind == "catalog":
            cons.append("        CONSTRAINT FK_%s_%s FOREIGN KEY (%s) REFERENCES %s (NOMBRE)"
                        % (spec.hu.replace("_", ""), c.field.upper(), c.field.upper(), CATALOGS[c.catalog][1]))
    return ("IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n%s\n%s\n    );\n"
            "-- El plazo no lleva FK: PRODUCTO_PLAZOS tiene como llave PRODUCTO + PLAZO; se valida en el procedimiento.\nGO\n"
            % (spec.table, spec.table, "\n".join(cols), ",\n".join(cons)))


def order_by(spec):
    return ", ".join(f.upper() + (" DESC" if spec.col(f).kind == "bool" else " ASC") for f in spec.sort)


def vista(spec):
    cols = ", ".join([c.field.upper() for c in spec.columns] + ["FECHA_CARGUE", "USUARIO_CARGUE"])
    return ("-- Vista de la grilla (%s). Orden de la HU; OJO: ORDER BY en una vista solo es valido con TOP y SQL Server NO\n"
            "-- garantiza ese orden al consultarla: el adaptador (y cualquier consumidor) repite el ORDER BY. Sin ejecutar.\n"
            "CREATE OR ALTER VIEW %s AS\nSELECT TOP (100) PERCENT\n       %s\nFROM   %s\nORDER BY %s;\nGO\n"
            % (spec.hu, spec.view, cols, spec.table, order_by(spec)))


def auditoria(spec):
    res = "'EXITOSO', 'RECHAZADO'" + (", 'EDICION'" if spec.editable else "")
    return ("-- Auditoria de cargues%s. ESTRUCTURA PROPUESTA (el DDL real de TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).\n"
            "IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n"
            "        ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_AUD_%s PRIMARY KEY,\n"
            "        FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC\n"
            "        USUARIO              VARCHAR(100)  NOT NULL,\n"
            "        RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_AUD_%s_RES CHECK (RESULTADO IN (%s)),\n"
            "        NOMBRE_ARCHIVO       VARCHAR(260)  NULL,\n"
            "        REGISTROS_NUEVOS     INT           NULL,\n"
            "        REGISTROS_ANTERIORES INT           NULL,\n"
            "        DETALLE              NVARCHAR(2000) NULL                -- errores (rechazo) o valor anterior y nuevo (edicion)\n"
            "    );\nGO\n"
            "CREATE OR ALTER PROCEDURE %s\n    @USUARIO VARCHAR(100), @NOMBRE_ARCHIVO VARCHAR(260) = NULL, @DETALLE NVARCHAR(2000) = NULL\nAS\nBEGIN\n"
            "    SET NOCOUNT ON;\n    INSERT INTO %s (FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, DETALLE)\n"
            "    VALUES (SYSUTCDATETIME(), @USUARIO, 'RECHAZADO', @NOMBRE_ARCHIVO, LEFT(@DETALLE, 2000));\nEND;\nGO\n"
            % (" y ediciones" if spec.editable else "", spec.audit_table, spec.audit_table, spec.hu.replace("_", ""),
               spec.hu.replace("_", ""), res, spec.sp_reject, spec.audit_table))


def sp_merge(spec):
    n = [50002]

    def nxt():
        n[0] += 1
        return n[0]

    typed = ",\n            ".join("%s %s NOT NULL" % (c.field.upper(), sql_type(c)) for c in spec.columns)
    names = ", ".join(c.field.upper() for c in spec.columns)
    withs = ", ".join("%s %s '$.%s'" % (c.field.upper(), sql_type(c), c.field.upper()) for c in spec.columns)
    key_cols = ", ".join(f.upper() for f in spec.key_fields)
    concat = ", ' - ', ".join(key_expr(spec.col(f)) for f in spec.key_fields)
    rng = [c for c in spec.columns if c.kind in ("pct", "pct_points") or (c.kind == "int")]
    conds = []
    for c in rng:
        f = c.field.upper()
        conds.append("%s < %s" % (f, c.lo))
        if c.kind != "int" or c.hi < INT32_MAX:
            conds.append("%s > %s" % (f, c.hi))
    body = []
    body.append("        IF EXISTS (SELECT 1 FROM #NUEVO WHERE %s)\n            THROW %d, 'Hay valores fuera de rango.', 1;" % (" OR ".join(conds), nxt()))
    body.append("        SELECT TOP (1) @msg = CONCAT('El registro que intenta cargar ya existe para la llave ', %s)\n"
                "        FROM #NUEVO GROUP BY %s HAVING COUNT(*) > 1\n        ORDER BY %s;\n"
                "        IF @msg IS NOT NULL THROW %d, @msg, 1;   -- mensaje S0 (pendiente de validacion del negocio)"
                % (concat, key_cols, key_cols, nxt()))
    body.append("        -- Catalogos contra las tablas (no listas fijas)")
    joins = []
    for i, c in enumerate(spec.columns):
        if c.kind == "catalog":
            label, table, _ = CATALOGS[c.catalog]
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.NOMBRE = n.%s AND x.ACTIVO = 1))\n"
                        "            THROW %d, 'Hay valores de %s que no existen en %s.', 1;" % (table, c.field.upper(), nxt(), c.field.upper(), label))
            joins.append((c, "x%d" % i, table))
        if c.plazo_de_producto:
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.PRODUCTO_PLAZOS p\n"
                        "                   WHERE p.PRODUCTO = @PRODUCTO AND p.PLAZO = n.%s AND p.ACTIVO = 1))\n"
                        "            THROW %d, 'Hay plazos que no existen en PRODUCTO_PLAZOS.', 1;" % (c.field.upper(), nxt()))
        if c.plazo_con:
            body.append("        IF EXISTS (SELECT 1 FROM #NUEVO n WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.PRODUCTO_PLAZOS p\n"
                        "                   WHERE p.PRODUCTO = n.%s AND p.PLAZO = n.%s AND p.ACTIVO = 1))\n"
                        "            THROW %d, 'Hay plazos que no existen en PRODUCTO_PLAZOS para su producto.', 1;" % (c.plazo_con.upper(), c.field.upper(), nxt()))
    alias = {c.field: a for c, a, _ in joins}
    select = ", ".join(("%s.NOMBRE" % alias[c.field]) if c.field in alias else "n.%s" % c.field.upper() for c in spec.columns)
    join_sql = "\n            ".join("JOIN %s %s ON %s.NOMBRE = n.%s" % (t, a, a, c.field.upper()) for c, a, t in joins)
    prod_param = ",\n    @PRODUCTO       VARCHAR(30)  = 'VIVIENDA'" if spec.uses_fixed_producto else ""
    return """-- Cargue masivo de %(hu)s con REEMPLAZO TOTAL, todo o nada (una transaccion). Entrada: JSON (OPENJSON).
-- Formato: [{%(fmt)s}, ...]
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
                (%(names)s, FECHA_CARGUE, USUARIO_CARGUE)
            SELECT %(select)s, @ahora, @USUARIO
            FROM #NUEVO n
            %(joins)s;
            INSERT INTO %(audit)s
                (FECHA_HORA, USUARIO, RESULTADO, NOMBRE_ARCHIVO, REGISTROS_NUEVOS, REGISTROS_ANTERIORES)
            VALUES (@ahora, @USUARIO, 'EXITOSO', @NOMBRE_ARCHIVO, @nuevos, @anteriores);
        COMMIT TRANSACTION;

        SELECT @nuevos AS REGISTROS_CARGADOS, @anteriores AS REGISTROS_REEMPLAZADOS, @ahora AS FECHA_CARGUE;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;   -- todo o nada: la tabla queda como estaba
        THROW;
    END CATCH
END;
GO
""" % dict(hu=spec.hu, fmt=", ".join('"%s":%s' % (c.field.upper(), "1" if c.kind == "bool" else '0.1' if c.kind in ("pct", "pct_points") else '0' if c.kind == "int" else '".."') for c in spec.columns),
           sp=spec.sp_merge, prod=prod_param, typed=typed, names=names, withs=withs, body="\n".join(body),
           table=spec.table, select=select, joins=join_sql, audit=spec.audit_table)


def sp_update(spec):
    """Edicion manual de UN registro existente (VIV_014 CA6, S014-2): no crea ni elimina."""
    ed = [spec.col(f) for f in spec.editable]
    key_decl = ",\n        ".join("@k_%s %s = %s" % (f, sql_type(spec.col(f)), _json_val(spec.col(f), "CLAVE")) for f in spec.key_fields)
    new_decl = ",\n        ".join("@n_%s %s = %s" % (c.field, sql_type(c), _json_val(c, "CAMBIOS")) for c in ed)
    where = " AND ".join("%s = @k_%s" % (f.upper(), f) for f in spec.key_fields)
    rng = " OR ".join("@n_%s IS NULL OR @n_%s < %s OR @n_%s > %s" % (c.field, c.field, c.lo, c.field, c.hi) for c in ed)
    sets = ", ".join("%s = @n_%s" % (c.field.upper(), c.field) for c in ed)
    prev = "; ".join("%s: ' + CONVERT(VARCHAR(20), %s) + ' -> ' + CONVERT(VARCHAR(20), @n_%s) + '" % (c.field, c.field.upper(), c.field) for c in ed)
    return """-- Edicion manual de UN registro existente de %(hu)s (CA6, S014-2: solo actualiza; no crea ni elimina). Campos editables:
-- %(eds)s. La llave identifica el registro y no se modifica. Las mismas validaciones de rango que el cargue.
-- Queda en la auditoria con valor anterior y nuevo (S014-3: un nuevo Excel reemplaza todo, la auditoria conserva el historial).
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
            UPDATE %(table)s SET %(sets)s, FECHA_CARGUE = @ahora, USUARIO_CARGUE = @USUARIO WHERE %(where)s;
            INSERT INTO %(audit)s (FECHA_HORA, USUARIO, RESULTADO, DETALLE) VALUES (@ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
""" % dict(hu=spec.hu, sp=spec.sp_update, eds=", ".join(f.upper() for f in spec.editable), keys=key_decl, news=new_decl,
           rng=rng, prev=prev, table=spec.table, where=where, sets=sets, audit=spec.audit_table)


def _json_val(c, root):
    t = sql_type(c)
    if c.kind == "bool":
        return "TRY_CAST(CASE JSON_VALUE(@JSON, '$.%s.%s') WHEN 'true' THEN 1 WHEN '1' THEN 1 WHEN 'false' THEN 0 WHEN '0' THEN 0 END AS BIT)" % (root, c.field.upper())
    return "TRY_CAST(JSON_VALUE(@JSON, '$.%s.%s') AS %s)" % (root, c.field.upper(), t)


def reinicio(specs):
    lines = ["-- Reinicio del SANDBOX de la Ola 2 (solo datos de los parametros y su auditoria; no toca catalogos). Sin ejecutar.",
             "-- GENERADO por tools/generar_sql.py. NUNCA correr contra una base real."]
    for s in specs:
        lines += ["DELETE FROM %s;" % s.table, "DELETE FROM %s;" % s.audit_table]
    lines.append("GO")
    return "\n".join(lines) + "\n"


def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("escrito db/sql/" + name)


def main():
    specs = [s for s in SPECS.values() if s.param_type not in PILOT_TYPES]
    used = []
    for s in specs:
        for c in s.columns:
            if c.kind == "catalog" and c.catalog not in PILOT_CATALOGS and c.catalog not in used:
                used.append(c.catalog)
    write("10_tablas_apoyo_ola2.sql", tabla_apoyo(used))
    for i, s in enumerate(specs, start=1):
        text = "-- %s %s (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde backend/mpp_opex/specs.py; no editar a mano.\n" % (s.hu, s.title)
        text += "-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.\n"
        text += "\n".join([tabla(s), vista(s), auditoria(s), sp_merge(s)] + ([sp_update(s)] if s.editable else []))
        write("%d_%s.sql" % (20 + i, s.hu.lower()), text)
    write("98_reiniciar_ola2.sql", reinicio(specs))


if __name__ == "__main__":
    main()
