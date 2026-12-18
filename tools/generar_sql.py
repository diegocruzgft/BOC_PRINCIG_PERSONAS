"""Genera el SQL (SQL Server) de los parametros de cargue Excel de la Ola 2 (VIV_022, 016, 015, 019, 021, 014) desde las clases del
backend: el contrato del SP de cada repositorio (SP_SPEC), sus tablas y el mapeo de la vista (_COLUMNS). Asi SP, tabla, vista y el
doble en memoria del backend no se desalinean. Salida en db/sql/ (se versiona). Sin ejecutar: no hay SQL Server.
Uso: python3 tools/generar_sql.py
Estandar MPP: datos en ADMMPP, programas (vistas y SP) en ADMMPP_PR; TBL_VIV_<PARAM>; columnas STR_ NUM_ DTM_ BLN_; nombres <= 30
(tools/nombres_mpp.py); vistas sin TOP ni ORDER BY.
Dos grupos:
  * NUEVOS (VIV_019, VIV_021, VIV_022): tabla, vista, auditoria y SP_MERGE_VIV_<PARAM> propios, con el SP alineado al SP real
    SP_MERGE_VIV_FACTOR_AJUSTE_FTP (14 pasos, @items_json/@truncate, salida ok/message, mensaje de duplicado S0 v2). Se sigue SOLO el
    patron documentado; el script del banco no se copia.
  * REALES (VIV_014, VIV_015, VIV_016): sus tabla, vista y SP_MERGE YA EXISTEN en la BD real. Aqui solo hay REPLICAS DE SANDBOX
    (mismos nombres y columnas de la referencia) para correr el backend; el SP replicado sigue el contrato documentado, NO es el
    script del banco. En la BD real no se crea ni modifica nada de esto."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402
from api.home_loan_params_controller import PARAM_USE_CASES  # noqa: E402
from dependencies import REPOSITORIES  # noqa: E402
from infrastructure.repositories import sp_spec as sp  # noqa: E402
from infrastructure.repositories.in_memory_home_loan_param_repository import SEED_CATALOGS, SEED_PLAZOS  # noqa: E402
from nombres_mpp import constraint  # noqa: E402

OUT = os.path.join(ROOT, "db", "sql")
FILE_NUMBER = {"VIV_022": 21, "VIV_019": 24, "VIV_021": 25}                       # SQL NUEVO por HU
REPLICA_TABLES_FILE = "20_replica_real_tablas_vistas.sql"                          # tablas y vistas REALES de VIV_014/015/016 (replica sandbox)
REPLICA_SP_FILE = {"VIV_014": "27_replica_real_sp_viv_014.sql", "VIV_015": "28_replica_real_sp_viv_015.sql", "VIV_016": "29_replica_real_sp_viv_016.sql"}
EDIT_FILE = "30_propuesta_sp_edicion_viv_014.sql"
SHARED_AUDIT = "ADMMPP.TBL_VIV_AUDITORIA_CARGUES"
REAL_PK = {"VIV_014": ("NUM_ID_FACTOR_AJUSTE_FTP", "PK_VIV_FACTOR_AJUSTE_FTP", "UQ_VIV_FACTOR_AJUSTE_FTP"),
           "VIV_015": ("NUM_ID_COSTO_RIESGO", "PK_VIV_COSTO_RIESGO", "UQ_VIV_COSTO_RIESGO"),
           "VIV_016": ("NUM_ID_COSTO_RIESGO_PI", "PK_VIV_COSTO_RIESGO_PI", "UQ_VIV_COSTO_RIESGO_PI")}
# Columnas de la vista REAL de VIV_014 que cita la referencia ademas de las que lee el backend (_COLUMNS)
VIEW_014_EXTRA = (("CAST(t.NUM_ID_FACTOR_AJUSTE_FTP AS VARCHAR(20))", "STR_ID"), ("t.NUM_ID_PRODUCTO", "numIDProducto"),
                  ("t.NUM_ID_TIPO_TASA", "numIDTipoTasa"), ("CAST(t.NUM_FACTOR_AJUSTE_FTP * 100 AS DECIMAL(9,4))", "numFactorAjusteFtp"))
REAL_CATALOG_ORDER = ("productos", "tipos_tasa", "estados_garantia")  # replicas parciales del DDL real
SANDBOX_CATALOG_ORDER = ("destinos", "clusters", "rangos_cluster")      # propios del sandbox (segmentos y lineas vienen de 01_tablas_apoyo.sql)


class Spec:
    def __init__(self, repo, load, update):
        self.repo, self.load, self.update = repo, load, update
        self.sp = repo.SP_SPEC
        self.hu, self.title = self.sp.hu, load.TITLE
        self.param = repo.SP_MERGE.split("SP_MERGE_VIV_")[1]
        self.table, self.view = repo.TABLE, config.VIEWS_BY_PARAM_TYPE[repo.PARAM_TYPE]
        self.audit, self.sp_name, self.sp_update = repo.AUDIT_TABLE, repo.SP_MERGE, repo.SP_UPDATE
        self.real = self.sp.real
        self.editable = list(update.EDITABLE) if update else []

    @property
    def fields(self):
        return self.sp.fields

    def view_col(self, attr):
        return next(c for c, a in self.repo._COLUMNS if a == attr)


def specs():
    repos = {r.PARAM_TYPE: r for r, _ in REPOSITORIES}
    return [Spec(repos[load.PARAM_TYPE], load, upd) for load, _, upd in PARAM_USE_CASES if repos[load.PARAM_TYPE].SP_SPEC is not None]


def q(text):
    return text.replace("'", "''")


# ------------------------------------------------------------------ tipos y expresiones
def col_type(f, real=False):
    if f.kind == "catalog":
        return "INT"
    if f.kind == "bool":
        return "BIT"
    if f.kind == "pct":
        return "DECIMAL(9,6)"
    if f.hi >= sp.INT64_MAX:
        return "DECIMAL(18,2)" if real else "BIGINT"
    return "INT"


def stg_type(f):
    return {"catalog": "NVARCHAR(100)", "pct": "DECIMAL(20,14)", "bool": "BIT"}.get(f.kind) or ("BIGINT" if f.hi >= sp.INT64_MAX else "INT")


def json_expr(f):
    j = "j.%s" % f.json
    txt = "NULLIF(LTRIM(RTRIM(%s)), '')" % j
    if f.kind == "catalog":
        return txt
    if f.kind == "int":
        return "TRY_CONVERT(%s, %s)" % ("BIGINT" if f.hi >= sp.INT64_MAX else "INT", txt)
    if f.kind == "pct":
        inner = "TRY_CONVERT(DECIMAL(18,12), NULLIF(LTRIM(RTRIM(REPLACE(REPLACE(%s, '%%', ''), ',', '.'))), '')) / 100.0" % j
        return "CAST(%s AS DECIMAL(20,14))" % ("ROUND(%s, 4)" % inner if f.round4 else inner)
    return ("CASE UPPER(LTRIM(RTRIM(%s))) WHEN N'TRUE' THEN 1 WHEN N'1' THEN 1 WHEN N'SI' THEN 1 WHEN N'SÍ' THEN 1 "
            "WHEN N'FALSE' THEN 0 WHEN N'0' THEN 0 WHEN N'NO' THEN 0 END" % j)


def key_expr(f, alias="m"):
    c = "%s.%s" % (alias, f.stg)
    if f.kind == "bool":
        return "IIF(%s = 1, N'Sí', N'No')" % c
    if f.kind == "pct":
        return "CONVERT(VARCHAR(20), CAST(%s AS FLOAT))" % c
    return c


def err_select(msg_sql, ind="        "):
    return ("%sSELECT CAST(0 AS BIT) AS ok, %s AS message,\n"
            "%s       CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;\n"
            "%sRETURN;" % (ind, msg_sql, ind, ind))


def step_if(cond, msg_sql, indent="    "):
    body = err_select(msg_sql, indent + "    ")
    return "%sIF %s\n%sBEGIN\n%s\n%sEND;" % (indent, cond, indent, body, indent)


def cat_match(table, desc, act, a, b):
    return "UPPER(LTRIM(RTRIM(%s.%s))) = UPPER(LTRIM(RTRIM(%s.%s)))%s" % (a, desc, b[0], b[1], (" AND %s.%s = 1" % (a, act)) if act else "")


# ------------------------------------------------------------------ SP de cargue (14 pasos)
def sp_merge(s):
    spc = s.sp
    fields = spc.fields
    src_cols = (["        STR_PRODUCTO             NVARCHAR(100) NULL,"] if spc.uses_product else []) + \
               ["        %-32s %s NULL," % (f.stg, stg_type(f)) for f in fields]
    ins_cols = (["STR_PRODUCTO"] if spc.uses_product else []) + [f.stg for f in fields]
    ins_vals = (["NULLIF(LTRIM(RTRIM(j.Producto)), '')"] if spc.uses_product else []) + [json_expr(f) for f in fields]
    withs = (["        Producto NVARCHAR(100) '$.Producto'"] if spc.uses_product else []) + \
            ["        %s NVARCHAR(100) '$.%s'" % (f.json, f.json) for f in fields] + \
            ["        UserName NVARCHAR(100) '$.UserName'", "        ProcessedDate NVARCHAR(40) '$.ProcessedDate'"]
    out = []
    out.append("""CREATE OR ALTER PROCEDURE %s
    @items_json NVARCHAR(MAX),
    @truncate   BIT = 0   -- 1 = reemplazo total
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @msg NVARCHAR(MAX), @insertados INT = 0;
""" % s.sp_name)
    out.append("    -- 1. Validar JSON\n" + step_if("@items_json IS NULL OR ISJSON(@items_json) <> 1", "N'%s'" % q(sp.MSG_JSON)))
    out.append("""
    -- 2. Staging #src (prefijo de tipo; propiedades JSON en PascalCase). Texto: NULLIF(LTRIM(RTRIM())); numeros: TRY_CONVERT;
    --    porcentajes: se quita %%, la coma pasa a punto y se divide entre 100 (queda como fraccion).
    CREATE TABLE #src (
        NUM_FILA                 INT IDENTITY(1,1) NOT NULL,
%s
        STR_USUARIO              NVARCHAR(100) NOT NULL,
        DTM_FECHA                DATETIME2(3)  NOT NULL
    );
    INSERT INTO #src (%s, STR_USUARIO, DTM_FECHA)
    SELECT %s,
           COALESCE(NULLIF(LTRIM(RTRIM(j.UserName)), ''), SUSER_SNAME()),
           COALESCE(TRY_CONVERT(DATETIME2(3), j.ProcessedDate), SYSDATETIME())
    FROM OPENJSON(@items_json) WITH (
%s
    ) j;
""" % ("\n".join(src_cols), ", ".join(ins_cols), ",\n           ".join(ins_vals), ",\n".join(withs)))
    out.append("    -- 3. Archivo sin registros\n" + step_if("NOT EXISTS (SELECT 1 FROM #src)", "N'%s'" % q(sp.MSG_EMPTY)))
    nulls = ([("STR_PRODUCTO IS NULL")] if spc.uses_product else []) + \
            ["%s IS NULL" % f.stg for f in fields] + ["%s <= 0" % f.stg for f in fields if f.is_plazo]
    out.append("\n    -- 4. Obligatorios y tipos (el plazo debe ser > 0)\n" +
               step_if("EXISTS (SELECT 1 FROM #src WHERE %s)" % "\n                  OR ".join(nulls), "N'%s'" % q(sp.required_message(spc))))
    rules = sp.range_rules(spc)
    rr = ["\n    -- 5. Rangos"]
    for r in rules:
        f = next(x for x in fields if x.attr == r.attr)
        rr.append(step_if("EXISTS (SELECT 1 FROM #src WHERE %s)" % r.sql(f.stg), "N'%s'" % q(r.message)))
    out.append("\n".join(rr))
    # 6. Mapeo
    sel, joins = ["s.NUM_FILA"], []
    if spc.uses_product:
        sel += ["pv.NUM_ID_PRODUCTO", "pv.STR_DESCRIPCION AS STR_PRODUCTO"]
        joins.append("JOIN ADMMPP.TBL_PRODUCTOS pv ON %s" % cat_match("ADMMPP.TBL_PRODUCTOS", "STR_DESCRIPCION", None, "pv", ("s", "STR_PRODUCTO")))
    for i, f in enumerate(fields):
        if f.kind == "catalog":
            table, desc, act, _ = sp.CATALOG_OBJECTS[f.catalog]
            sel += ["c%d.%s AS %s" % (i, sp.CATALOG_ID[f.catalog], f.tcol), "c%d.%s AS %s" % (i, desc, f.stg)]
            joins.append("JOIN %s c%d ON %s" % (table, i, cat_match(table, desc, act, "c%d" % i, ("s", f.stg))))
        else:
            sel.append("s.%s" % f.stg)
    sel += ["s.STR_USUARIO", "s.DTM_FECHA"]
    out.append("""
    -- 6. Mapeo a catalogos (#src_mapped): descripcion -> ID con INNER JOIN comparando UPPER(LTRIM(RTRIM(...))).
    --    Se guarda la descripcion canonica del catalogo (la que se muestra en los mensajes).
    SELECT %s
    INTO #src_mapped
    FROM #src s
    %s;
""" % (",\n           ".join(sel), "\n    ".join(joins)))

    def not_found(stg, catalog):
        table, desc, act, _ = sp.CATALOG_OBJECTS[catalog]
        m = ("SET @msg = (SELECT STRING_AGG(x.%s, N', ') FROM (SELECT DISTINCT s.%s FROM #src s\n"
             "                WHERE NOT EXISTS (SELECT 1 FROM %s c WHERE %s)) x);\n"
             % (stg, stg, table, cat_match(table, desc, act, "c", ("s", stg))))
        return m + step_if("@msg IS NOT NULL", "CONCAT(N'%s', @msg)" % q(sp.NOT_FOUND[catalog]))
    for step, title in ((7, "Catalogos principales no encontrados (lista con STRING_AGG)"), (8, "Demas catalogos no encontrados")):
        parts = []
        if step == 7 and spc.uses_product:
            parts.append(not_found("STR_PRODUCTO", "productos"))
        parts += [not_found(f.stg, f.catalog) for f in spc.catalog_fields(step)]
        if parts:
            out.append("    -- %d. %s\n    %s" % (step, title, "\n    ".join(parts)))
    # 9. Plazos
    pf = next((f for f in fields if f.is_plazo), None)
    if pf is not None:
        if pf.plazo_con:
            pr = next(x for x in fields if x.attr == pf.plazo_con)
            pid, pname = pr.tcol, pr.stg
        else:
            pid, pname = "NUM_ID_PRODUCTO", "STR_PRODUCTO"
        t, idc, plz = sp.PRODUCT_TERMS
        out.append("""    -- 9. Plazo por producto contra %s (NUM_PLAZO concatenado con ';', separado con STRING_SPLIT)
    SET @msg = (SELECT STRING_AGG(CONCAT(x.%s, N' - plazo ', x.%s), N', ')
                FROM (SELECT DISTINCT m.%s, m.%s FROM #src_mapped m
                      WHERE NOT EXISTS (SELECT 1 FROM %s pp
                                        CROSS APPLY STRING_SPLIT(pp.%s, ';') z
                                        WHERE pp.%s = m.%s
                                          AND TRY_CONVERT(INT, LTRIM(RTRIM(z.value))) = m.%s)) x);
%s""" % (t, pname, pf.stg, pname, pf.stg, t, plz, idc, pid, pf.stg, step_if("@msg IS NOT NULL", "CONCAT(N'%s', @msg)" % q(sp.MSG_PLAZOS))))
    # 10 y 11. Duplicados
    keys = spc.keys
    grp = []
    for f in keys:
        if f.kind == "catalog":
            grp += [f.tcol, f.stg]
        else:
            grp.append(f.stg)
    order = ", ".join(f.stg for f in keys)
    if spc.dup_style == "producto":
        pfield = spc.product_field
        msg_file = msg_table = "CONCAT(N'%s', m.%s)" % (q(sp.MSG_DUP_PRODUCTO), pfield.stg)
    elif spc.dup_style == "pi":
        msg_file, msg_table = "N'%s'" % q(sp.MSG_PI_FILE), "N'%s'" % q(sp.MSG_PI_TABLE)
    else:
        concat = ", N', ', ".join("N'%s=', %s" % (q(f.klabel), key_expr(f)) for f in keys)
        msg_file = msg_table = "CONCAT(N'%s', %s)" % (q(sp.MSG_DUP), concat)
    note10 = {"producto": "mensaje del SP real de VIV_014 ('...para el producto <producto>')",
              "pi": "mensaje del SP real de VIV_016 (archivo: duplicados por la llave funcional)",
              "s0v2": "S0 v2: llave completa en el orden de la HU, catalogos por descripcion, booleanos Sí/No, CONCAT sobre el primer duplicado"}[spc.dup_style]
    out.append("""    -- 10. Duplicados dentro del archivo (GROUP BY sobre la llave funcional con HAVING COUNT(*) > 1). Mensaje: %s.
    SELECT TOP (1) @msg = %s
    FROM #src_mapped m
    GROUP BY %s
    HAVING COUNT(*) > 1
    ORDER BY %s;
%s""" % (note10, msg_file, ", ".join("m.%s" % g for g in grp), ", ".join("m.%s" % f.stg for f in keys), step_if("@msg IS NOT NULL", "@msg")))
    on = " AND ".join("t.%s = m.%s" % (f.tcol, f.tcol) for f in keys)
    msg11 = {"producto": "mismo mensaje", "pi": "mensaje del SP real de VIV_016 (contra la tabla)", "s0v2": "mismo mensaje S0 v2"}[spc.dup_style]
    inner = step_if("@msg IS NOT NULL", "@msg", indent="        ")
    out.append("""    -- 11. Duplicados contra la tabla: solo si @truncate = 0 (%s)
    IF ISNULL(@truncate, 0) = 0
    BEGIN
        SELECT TOP (1) @msg = %s
        FROM #src_mapped m
        JOIN %s t ON %s
        ORDER BY %s;
%s
    END;
""" % (msg11, msg_table, spc.table, on, ", ".join("m.%s" % f.stg for f in keys), inner))
    # 12 a 14
    tcols = [f.tcol for f in fields]
    sel_ins = ["CAST(m.%s AS DECIMAL(9,6))" % f.stg if f.kind == "pct" else "m.%s" % f.tcol if f.kind == "catalog" else "m.%s" % f.stg for f in fields]
    out.append("""    -- 12 a 14. Transaccion, insercion y salida
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @truncate = 1 TRUNCATE TABLE %(table)s;   -- solo despues de pasar todas las validaciones

        -- 13. Insertar (NOT EXISTS sobre la misma llave)
        INSERT INTO %(table)s
            (%(cols)s, STR_USUARIO_CREACION, DTM_FECHA_CREACION)
        SELECT %(vals)s, m.STR_USUARIO, m.DTM_FECHA
        FROM #src_mapped m
        WHERE NOT EXISTS (SELECT 1 FROM %(table)s t WHERE %(on)s);
        SET @insertados = @@ROWCOUNT;
        COMMIT TRANSACTION;

        -- 14. Salida de exito
        SELECT CAST(1 AS BIT) AS ok, CAST(NULL AS NVARCHAR(4000)) AS message,
               @insertados AS insertados, 0 AS actualizados, @insertados AS afectados;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        SELECT CAST(0 AS BIT) AS ok, ERROR_MESSAGE() AS message,
               CAST(NULL AS INT) AS insertados, CAST(NULL AS INT) AS actualizados, CAST(NULL AS INT) AS afectados;
    END CATCH
END;
GO
""" % dict(table=spc.table, cols=", ".join(tcols), vals=", ".join(sel_ins), on=on))
    return "\n".join(out)


def sp_header_new(s):
    fmt = ", ".join("%s" % f.json for f in s.fields) + (", Producto" if s.sp.uses_product else "") + ", UserName, ProcessedDate"
    return ("-- Cargue masivo de %s (HU-%s). SP NUEVO alineado a SP_MERGE_VIV_FACTOR_AJUSTE_FTP (BD real MPP): contrato, los 14 pasos en orden\n"
            "-- y mensaje de duplicado S0 v2. Se sigue SOLO el patron documentado; el script del banco no se copia. Sin ejecutar.\n"
            "--  * @items_json: arreglo JSON con propiedades PascalCase: %s.\n"
            "--  * @truncate = 1 -> reemplazo total (lo usa el cargue de la HU); 0 -> solo inserta lo que no existe.\n"
            "--  * Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Error: ok = 0, message y contadores NULL.\n"
            "--    Exito: ok = 1, message NULL. Las validaciones no lanzan errores: SELECT + RETURN.\n"
            "--  * Auditoria: la escribe el repositorio (app-side) con ok/message; este SP no audita.\n"
            "--  * Catalogos: TBL_PRODUCTOS, TBL_PRODUCTO_PLAZOS, TBL_TIPO_TASA_GEN son reales (replica en sandbox, 10_tablas_apoyo_ola2.sql);\n"
            "--    segmentos, lineas, destinos, clusters y rangos de cluster son catalogos del sandbox (sin DDL real conocido).\n"
            "--  * Porcentajes: se quita %%, la coma pasa a punto y se divide entre 100 (fraccion). El backend envia la fraccion de Excel como '12.5%%'.\n"
            % (s.title, s.hu.replace("VIV_", "VIV_"), fmt))


def sp_header_replica(s):
    dup = {"producto": "'El registro que intenta cargar ya existe para el producto <producto>' (documentado en la referencia)",
           "s0v2": "formato S0 v2 documentado en la referencia (Segmento=..., Línea=..., Plazo=..., Monto=..., Score=..., Subrogación=..., Estado=...)",
           "pi": "documentados en la referencia (archivo: 'El archivo contiene registros duplicados por ...'; tabla: 'Uno o más registros ya existen ...')"}[s.sp.dup_style]
    return ("-- RÉPLICA DEL CONTRATO DOCUMENTADO PARA SANDBOX de %s (HU-%s).\n"
            "-- El SP REAL ya existe en la BD del banco y NO se crea ni se modifica: el backend lo llama tal cual. Este script solo existe para que el\n"
            "-- sandbox pueda correr el backend sin la BD real. NO es el script del banco (no se copia; el repositorio es publico): sigue el patron\n"
            "-- documentado de 14 pasos. NUNCA correr contra la BD real (CREATE OR ALTER pisaria el SP real).\n"
            "-- Mensajes de duplicado (reales): %s.\n"
            "-- SUPUESTO: los mensajes de los demas pasos y los nombres de las propiedades JSON que no estan en la referencia son los del patron.\n"
            "-- Salida SIEMPRE una fila: ok, message, insertados, actualizados, afectados. Sin ejecutar.\n"
            "--  * @items_json: propiedades PascalCase: %s, UserName, ProcessedDate.\n"
            % (s.sp_name, s.hu, dup, ", ".join(f.json for f in s.fields)))


# ------------------------------------------------------------------ tablas, vistas, auditoria
def ddl_table(s, real_replica):
    spc = s.sp
    if real_replica:
        pk_col, pk_name, uq_name = REAL_PK[s.hu]
    else:
        pk_col, pk_name, uq_name = "NUM_ID_" + s.param, constraint("PK", s.param), constraint("UQ", s.param)
    cols = ["        %-32s INT IDENTITY(1,1) NOT NULL CONSTRAINT %s PRIMARY KEY," % (pk_col, pk_name)]
    for f in spc.fields:
        c = {"catalog": "   -- FK logica a %s" % sp.CATALOG_OBJECTS[f.catalog][0] if f.kind == "catalog" else "",
             "pct": "   -- fraccion decimal (0.125 = 12,5 %)" if f.kind == "pct" else ""}.get(f.kind, "")
        cols.append("        %-32s %s NOT NULL,%s" % (f.tcol, col_type(f, real_replica), c))
    cols += ["        %-32s VARCHAR(100) NOT NULL," % "STR_USUARIO_CREACION", "        %-32s DATETIME2(3) NOT NULL," % "DTM_FECHA_CREACION"]
    cons = ["        CONSTRAINT %s UNIQUE (%s)" % (uq_name, ", ".join(f.tcol for f in spc.keys))]
    if not real_replica:
        for f in spc.fields:
            tag = f.attr.upper()
            if f.kind == "pct" or (f.kind == "int" and f.hi < sp.INT32_MAX):
                cons.append("        CONSTRAINT %s CHECK (%s BETWEEN %s AND %s)" % (constraint("CK", s.param, tag), f.tcol, f.lo, f.hi))
            elif f.kind == "int":
                cons.append("        CONSTRAINT %s CHECK (%s >= %s)" % (constraint("CK", s.param, tag), f.tcol, f.lo))
    plazo = ("-- El plazo se valida en el procedimiento contra ADMMPP.TBL_PRODUCTO_PLAZOS (no lleva FK).\n" if spc.has_plazo_check else "")
    return ("IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n%s\n%s\n    );\n%sGO\n" % (s.table, s.table, "\n".join(cols), ",\n".join(cons), plazo))


def ddl_view(s, real_replica):
    spc = s.sp
    joins, sel = [], []
    for i, f in enumerate(spc.fields):
        if f.kind == "catalog":
            table, desc, _, _ = sp.CATALOG_OBJECTS[f.catalog]
            joins.append("JOIN   %s c%d ON c%d.%s = t.%s" % (table, i, i, sp.CATALOG_ID[f.catalog], f.tcol))
            sel.append("c%d.%s AS %s" % (i, desc, s.view_col(f.attr)))
        else:
            sel.append("t.%s AS %s" % (f.tcol, s.view_col(f.attr)))
    if real_replica:
        extra = [(e, a) for e, a in VIEW_014_EXTRA if s.hu == "VIV_014"]
        sel += ["%s AS %s" % (e, a) for e, a in extra]
    else:
        for col, attr in s.repo._COLUMNS:
            if attr in ("fecha_cargue", "usuario_cargue"):
                sel.append("t.%s AS %s" % ("DTM_FECHA_CREACION" if attr == "fecha_cargue" else "STR_USUARIO_CREACION", col))
    head = ("-- REPLICA DEL DDL REAL PARA SANDBOX de la vista %s (existe en la BD real; no se crea ni modifica alli).\n"
            "-- Columnas: las que cita la referencia (VIV_014) o las que lee el backend (_COLUMNS)." % s.view if real_replica else "-- Vista de la grilla (%s). Estandar MPP: en ADMMPP_PR, sin TOP ni ORDER BY. El orden de la HU lo aplica el repositorio. Sin ejecutar." % s.hu)
    if real_replica and s.hu != "VIV_014":
        head += "\n-- SUPUESTO: los nombres de las columnas de la vista no estan en la referencia (se usa el estilo camelCase de VW_VIV_FACTOR_AJUSTE_FTP); confirmar."
    if real_replica and s.hu == "VIV_014":
        head += "\n-- SUPUESTO: el nombre numFactorAjusteFtp del valor en porcentaje; la referencia solo dice 'el valor en porcentaje (decimal x 100)'."
    return "%s\nCREATE OR ALTER VIEW %s AS\nSELECT %s\nFROM   %s t\n%s;\nGO\n" % (head, s.view, ",\n       ".join(sel), s.table, "\n".join(joins))


def audit_new(s):
    return ("-- Auditoria de cargues de %s (escrita por el repositorio: el SP de cargue no audita). ESTRUCTURA PROPUESTA (el DDL real de\n"
            "-- TBL_CONFIG_AUDITORIA_PARAMETROS no esta en Kora).\n"
            "IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n"
            "        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT %s PRIMARY KEY,\n"
            "        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC\n"
            "        STR_USUARIO              VARCHAR(100)  NOT NULL,\n"
            "        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT %s CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO')),\n"
            "        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,\n"
            "        NUM_REGISTROS_NUEVOS     INT           NULL,\n"
            "        NUM_REGISTROS_ANTERIORES INT           NULL,\n"
            "        STR_DETALLE              NVARCHAR(2000) NULL                -- mensaje del SP (rechazo)\n"
            "    );\nGO\n" % (s.hu, s.audit, s.audit, constraint("PK", s.param, aud=True), constraint("CK", s.param, "RES", aud=True)))


def audit_shared():
    return ("-- SOLO SANDBOX. Auditoria compartida de cargues de VIV_014, VIV_015 y VIV_016. Esos parametros YA EXISTEN en la BD real y no se crea una\n"
            "-- auditoria propia por parametro; la auditoria real es TBL_CONFIG_AUDITORIA_PARAMETROS (DDL desconocido, por confirmar). Esta tabla no\n"
            "-- existe en la BD real: la escribe el repositorio (y, en la edicion de VIV_014, el SP propuesto) para que el sandbox muestre\n"
            "-- ultimo cargue e historial. ESTRUCTURA PROPUESTA.\n"
            "IF OBJECT_ID('%s', 'U') IS NULL\n    CREATE TABLE %s (\n"
            "        NUM_ID_AUDITORIA         BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_AUDITORIA_CARGUES PRIMARY KEY,\n"
            "        STR_PARAMETRO            VARCHAR(60)   NOT NULL,            -- paramType (p. ej. cor_score_vivienda)\n"
            "        DTM_FECHA_HORA           DATETIME2(0)  NOT NULL,            -- UTC\n"
            "        STR_USUARIO              VARCHAR(100)  NOT NULL,\n"
            "        STR_RESULTADO            VARCHAR(10)   NOT NULL CONSTRAINT CK_VIV_AUD_CARGUES_RES CHECK (STR_RESULTADO IN ('EXITOSO', 'RECHAZADO', 'EDICION')),\n"
            "        STR_NOMBRE_ARCHIVO       VARCHAR(260)  NULL,\n"
            "        NUM_REGISTROS_NUEVOS     INT           NULL,\n"
            "        NUM_REGISTROS_ANTERIORES INT           NULL,\n"
            "        STR_DETALLE              NVARCHAR(2000) NULL                -- mensaje del SP (rechazo) o valor anterior y nuevo (edicion)\n"
            "    );\nGO\n" % (SHARED_AUDIT, SHARED_AUDIT))


# ------------------------------------------------------------------ catalogos de apoyo
def catalogos():
    L = ["-- Tablas de apoyo (catalogos) de la Ola 2 con datos FICTICIOS. GENERADO por tools/generar_sql.py; no editar a mano.",
         "-- (A) REPLICA PARCIAL DEL DDL REAL PARA SANDBOX: objetos que YA EXISTEN en la BD real, creados aqui con el MISMO nombre y solo con las",
         "--     columnas que cita la referencia del SP real. En la BD real NO se crean. Sus datos reales NO se usan.",
         "--       ADMMPP.TBL_PRODUCTOS (NUM_ID_PRODUCTO, STR_DESCRIPCION) | ADMMPP.TBL_PRODUCTO_PLAZOS (NUM_PLAZO concatenado con ';')",
         "--       ADMMPP.TBL_TIPO_TASA_GEN (STR_DSCRP_TIPO) | ADMMPP.TBL_VIV_ESTADOS_GARANTIAS",
         "--     SUPUESTOS: NUM_ID_TIPO_TASA (id de TBL_TIPO_TASA_GEN), NUM_ID_ESTADO_GARANTIA y STR_DESCRIPCION (TBL_VIV_ESTADOS_GARANTIAS) y",
         "--     NUM_ID_PRODUCTO (enlace de TBL_PRODUCTO_PLAZOS con el producto): la referencia no da esos nombres.",
         "-- (B) CATALOGOS PROPIOS DEL SANDBOX (sin DDL real en la referencia; estructura PROPUESTA; TBL_SEGMENTOS y TBL_VIV_LINEAS_CREDITO estan en",
         "--     01_tablas_apoyo.sql): TBL_VIV_DESTINOS (VIV_006), TBL_CLUSTERS (TO_098), TBL_RANGOS_CLUSTER (TO_099).",
         "-- Sin ejecutar: no hay SQL Server.",
         "-- (A) replica del DDL real para sandbox"]
    for n in REAL_CATALOG_ORDER:
        table, desc, _, _ = sp.CATALOG_OBJECTS[n]
        stem = table.split("TBL_", 1)[1]
        L += ["IF OBJECT_ID('%s', 'U') IS NULL" % table, "    CREATE TABLE %s (" % table,
              "        %-24s INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_%s PRIMARY KEY," % (sp.CATALOG_ID[n], stem),
              "        %-24s VARCHAR(100) NOT NULL CONSTRAINT UQ_%s UNIQUE" % (desc, stem[:27]), "    );"]
    t, idc, plz = sp.PRODUCT_TERMS
    L += ["IF OBJECT_ID('%s', 'U') IS NULL" % t, "    CREATE TABLE %s (" % t,
          "        %-24s INT NOT NULL CONSTRAINT PK_PRODUCTO_PLAZOS PRIMARY KEY," % idc,
          "        %-24s VARCHAR(500) NOT NULL   -- plazos concatenados con ';', p. ej. '60;120;180;240'" % plz, "    );",
          "-- (B) catalogos propios del sandbox"]
    for n in SANDBOX_CATALOG_ORDER:
        table = sp.CATALOG_OBJECTS[n][0]
        stem = table.split("TBL_", 1)[1]
        L += ["IF OBJECT_ID('%s', 'U') IS NULL" % table, "    CREATE TABLE %s (" % table,
              "        %s INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_%s PRIMARY KEY," % (sp.CATALOG_ID[n], stem),
              "        STR_NOMBRE VARCHAR(100) NOT NULL CONSTRAINT UQ_%s_NOMBRE UNIQUE," % stem,
              "        BLN_ACTIVO BIT NOT NULL CONSTRAINT DF_%s_ACTIVO DEFAULT 1" % stem, "    );"]
    L.append("GO")
    for n in REAL_CATALOG_ORDER + SANDBOX_CATALOG_ORDER:
        table, desc, _, _ = sp.CATALOG_OBJECTS[n]
        vals = ", ".join("('%s')" % v for v in SEED_CATALOGS[n])
        L += ["INSERT INTO %s (%s)" % (table, desc),
              "SELECT v.N FROM (VALUES %s) v(N) WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.%s = v.N);" % (vals, table, desc)]
    L += ["-- Plazos por producto (VIV_012), concatenados con ';' como en la tabla real",
          "INSERT INTO %s (%s, %s)" % (t, idc, plz),
          "SELECT p.NUM_ID_PRODUCTO, v.Z FROM (VALUES %s) v(P, Z)" % ", ".join("('%s', '%s')" % (p, ";".join(str(z) for z in zs)) for p, zs in SEED_PLAZOS.items()),
          "JOIN ADMMPP.TBL_PRODUCTOS p ON p.STR_DESCRIPCION = v.P",
          "WHERE NOT EXISTS (SELECT 1 FROM %s x WHERE x.%s = p.NUM_ID_PRODUCTO);" % (t, idc), "GO"]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ edicion manual de VIV_014 (PROPUESTA)
def sp_update(s):
    spc = s.sp
    keys = spc.keys
    ed = next(f for f in spc.fields if f.attr in s.editable)
    prod, tipo, plazo = keys
    return """-- PROPUESTA de SP NUEVO (no existe en la BD real, que solo tiene SP_MERGE_VIV_FACTOR_AJUSTE_FTP) para la edicion manual de UN registro
-- existente de %(hu)s (CA6, S014-2: solo actualiza el valor; no crea ni elimina). La llave identifica el registro y no se modifica.
-- Queda en la auditoria compartida del sandbox con valor anterior y nuevo (S014-3). No modifica ningun SP existente. Sin ejecutar.
-- Nombre SP_CRUD_VIV_*: familia SP_CRUD_* del backend real (edicion); aqui solo actualiza. Propiedades JSON PascalCase como el SP de cargue.
CREATE OR ALTER PROCEDURE %(sp)s
    @JSON    NVARCHAR(MAX),     -- {"CLAVE": {"%(p)s": .., "%(t)s": .., "%(z)s": ..}, "CAMBIOS": {"%(e)s": ..}}
    @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @detalle NVARCHAR(2000), @anterior DECIMAL(9,6),
        @id_producto INT, @id_tipo INT, @plazo INT,
        @nuevo DECIMAL(18,12) = TRY_CONVERT(DECIMAL(18,12), JSON_VALUE(@JSON, '$.CAMBIOS.%(e)s'));
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido no es un JSON valido.', 1;
        IF @nuevo IS NULL OR @nuevo < %(lo)s OR @nuevo > %(hi)s THROW 50003, '%(msg)s', 1;
        SELECT @id_producto = p.NUM_ID_PRODUCTO FROM ADMMPP.TBL_PRODUCTOS p
         WHERE UPPER(LTRIM(RTRIM(p.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(JSON_VALUE(@JSON, '$.CLAVE.%(p)s'))));
        SELECT @id_tipo = g.NUM_ID_TIPO_TASA FROM ADMMPP.TBL_TIPO_TASA_GEN g
         WHERE UPPER(LTRIM(RTRIM(g.STR_DSCRP_TIPO))) = UPPER(LTRIM(RTRIM(JSON_VALUE(@JSON, '$.CLAVE.%(t)s'))));
        SET @plazo = TRY_CONVERT(INT, JSON_VALUE(@JSON, '$.CLAVE.%(z)s'));
        BEGIN TRANSACTION;
            SELECT @anterior = NUM_FACTOR_AJUSTE_FTP FROM %(table)s
             WHERE NUM_ID_PRODUCTO = @id_producto AND NUM_ID_TIPO_TASA = @id_tipo AND NUM_PLAZO = @plazo;
            IF @anterior IS NULL THROW 50020, 'El registro no existe: no se crean registros a mano.', 1;
            SET @detalle = CONCAT('%(attr)s: ', CONVERT(VARCHAR(20), CAST(@anterior AS FLOAT)), ' -> ', CONVERT(VARCHAR(20), CAST(@nuevo AS FLOAT)));
            UPDATE %(table)s SET NUM_FACTOR_AJUSTE_FTP = @nuevo
             WHERE NUM_ID_PRODUCTO = @id_producto AND NUM_ID_TIPO_TASA = @id_tipo AND NUM_PLAZO = @plazo;
            INSERT INTO %(audit)s (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_DETALLE)
            VALUES ('%(pt)s', @ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS DTM_FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
""" % dict(hu=s.hu, sp=s.sp_update, p=prod.json, t=tipo.json, z=plazo.json, e=ed.json, lo=ed.lo, hi=ed.hi, table=spc.table, audit=SHARED_AUDIT,
           pt=spc.param_type, attr=ed.attr, msg=ed.range_message)


def reinicio(ss):
    lines = ["-- Reinicio del SANDBOX de la Ola 2 (solo datos de los parametros y su auditoria; no toca catalogos). Sin ejecutar.",
             "-- GENERADO por tools/generar_sql.py. NUNCA correr contra una base real."]
    for s in ss:
        lines.append("DELETE FROM %s;" % s.table)
        lines.append("DELETE FROM %s;" % s.audit if not s.repo.AUDIT_PARAM else "DELETE FROM %s WHERE STR_PARAMETRO = '%s';" % (s.audit, s.repo.AUDIT_PARAM))
    lines.append("GO")
    return "\n".join(lines) + "\n"


def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("escrito db/sql/" + name)


def generate():
    """-> {nombre de archivo: texto} de todo el SQL generado de la Ola 2."""
    ss = specs()
    out = {"10_tablas_apoyo_ola2.sql": catalogos()}
    real = [s for s in ss if s.real]
    head = ("-- REPLICA DEL DDL REAL PARA SANDBOX de las tablas y vistas de VIV_014, VIV_015 y VIV_016. GENERADO por tools/generar_sql.py.\n"
            "-- Esos objetos YA EXISTEN en la BD real (TBL_VIV_FACTOR_AJUSTE_FTP, TBL_VIV_COSTO_RIESGO, TBL_VIV_COSTO_RIESGO_PI y sus vistas VW_*):\n"
            "-- aqui se crean SOLO en el sandbox, con el mismo nombre y las columnas de la referencia (sf216_sp_reference). En la BD real NO se\n"
            "-- crea ni modifica nada de esto. Los tipos y nombres que la referencia no da son SUPUESTOS marcados en cada objeto.\n"
            "-- Esquema: tabla en ADMMPP; vista en ADMMPP (como VW_VIV_FACTOR_AJUSTE_FTP en la referencia).\n")
    parts = [head, audit_shared()]
    for s in real:
        parts += ["-- %s %s" % (s.hu, s.title), "-- Replica del DDL real para sandbox: " + s.table, ddl_table(s, True), ddl_view(s, True)]
    out[REPLICA_TABLES_FILE] = "\n".join(parts)
    for s in real:
        out[REPLICA_SP_FILE[s.hu]] = sp_header_replica(s) + sp_merge(s)
    for s in ss:
        if s.real:
            continue
        text = "-- %s %s (Ola 2, SF-216). GENERADO por tools/generar_sql.py desde las clases del backend; no editar a mano.\n" % (s.hu, s.title)
        text += "-- Tipo de parametro NUEVO (misma decision que el piloto VIV_018; pendiente de confirmar por las personas). Sin ejecutar.\n"
        text += "\n".join(["-- Estilo de las tablas reales VIV_015/016: id identity, catalogos por ID (la Linea en NUM_ID_PRODUCTOS_TIPO_CREDITO),\n"
                           "-- STR_USUARIO_CREACION / DTM_FECHA_CREACION datetime2(3), porcentaje como fraccion DECIMAL(9,6). Estructura PROPUESTA.",
                           ddl_table(s, False), ddl_view(s, False), audit_new(s), sp_header_new(s) + sp_merge(s)])
        out["%d_%s.sql" % (FILE_NUMBER[s.hu], s.hu.lower())] = text
    for s in real:
        if s.sp_update:
            out[EDIT_FILE] = sp_update(s)
    out["98_reiniciar_ola2.sql"] = reinicio(ss)
    return out


def main():
    for name, text in generate().items():
        write(name, text)


if __name__ == "__main__":
    main()
