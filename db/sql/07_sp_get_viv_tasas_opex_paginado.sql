-- MPP_002 (S002-3): consulta paginada, ordenada y filtrada EN SQL con OFFSET/FETCH; el total va junto con la pagina.
-- Patron para cualquier SP_GET_* / vista de grilla (en el real: cada vista o SP de consulta recibe los mismos parametros).
-- NO es un SP de cargue: es una consulta de grilla (SP_GET_*), por lo que queda fuera del patron de 14 pasos de SP_MERGE_VIV_FACTOR_AJUSTE_FTP
-- (@items_json/@truncate, #src, salida ok/message). El script de un SP_GET_* real del banco NO esta disponible: se conserva el contrato
-- propio de MPP_002 (parametros de paginacion invalidos = THROW 50001) y se declara como propuesta. ESCRITO, NO EJECUTADO (sin SQL Server).
-- La vista NO limita filas (sin TOP): la paginacion va en la consulta parametrizada. Sin SQL dinamico: el orden sale de una lista
-- blanca de CASE, sin inyeccion. Los nombres de @SORT son los nombres logicos del contrato de la API (segmento, linea, ...).
-- Resultado 1: total de registros con el filtro aplicado. Resultado 2: la pagina pedida.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_GET_VIV_TASAS_OPEX_PAGINADO
    @PAGE     INT = 1,
    @SIZE     INT = 10,                -- 10, 30 o 50 (S002-1); se revalida aqui
    @SORT     VARCHAR(30) = 'segmento',-- segmento|linea|rango_plazo_inferior|rango_monto_inferior|opex_ea
    @DIR      VARCHAR(4)  = 'asc',     -- asc|desc
    @SEGMENTO VARCHAR(100) = NULL,     -- texto: contiene (LIKE con comodines escapados por el llamador)
    @LINEA    VARCHAR(100) = NULL,
    @PLAZO    INT = NULL,              -- numericos: igualdad
    @MONTO    BIGINT = NULL
AS
BEGIN
    SET NOCOUNT ON;
    IF @PAGE < 1 OR @SIZE NOT IN (10, 30, 50) OR @DIR NOT IN ('asc', 'desc')
       OR @SORT NOT IN ('segmento', 'linea', 'rango_plazo_inferior', 'rango_monto_inferior', 'opex_ea')
        THROW 50001, 'Parametros de paginacion invalidos', 1;

    SELECT COUNT(*) AS NUM_TOTAL
    FROM ADMMPP_PR.VW_VIV_TASAS_OPEX
    WHERE (@SEGMENTO IS NULL OR STR_SEGMENTO LIKE '%' + @SEGMENTO + '%' ESCAPE '\')
      AND (@LINEA    IS NULL OR STR_LINEA    LIKE '%' + @LINEA    + '%' ESCAPE '\')
      AND (@PLAZO IS NULL OR NUM_RANGO_PLAZO_INFERIOR = @PLAZO)
      AND (@MONTO IS NULL OR NUM_RANGO_MONTO_INFERIOR = @MONTO);

    SELECT STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OPEX_EA,
           DTM_FECHA_CREACION, STR_USUARIO_CREACION
    FROM ADMMPP_PR.VW_VIV_TASAS_OPEX
    WHERE (@SEGMENTO IS NULL OR STR_SEGMENTO LIKE '%' + @SEGMENTO + '%' ESCAPE '\')
      AND (@LINEA    IS NULL OR STR_LINEA    LIKE '%' + @LINEA    + '%' ESCAPE '\')
      AND (@PLAZO IS NULL OR NUM_RANGO_PLAZO_INFERIOR = @PLAZO)
      AND (@MONTO IS NULL OR NUM_RANGO_MONTO_INFERIOR = @MONTO)
    ORDER BY
        CASE WHEN @DIR = 'asc'  AND @SORT = 'segmento'             THEN STR_SEGMENTO END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'segmento'             THEN STR_SEGMENTO END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'linea'                THEN STR_LINEA END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'linea'                THEN STR_LINEA END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'rango_plazo_inferior' THEN NUM_RANGO_PLAZO_INFERIOR END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'rango_plazo_inferior' THEN NUM_RANGO_PLAZO_INFERIOR END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'rango_monto_inferior' THEN NUM_RANGO_MONTO_INFERIOR END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'rango_monto_inferior' THEN NUM_RANGO_MONTO_INFERIOR END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'opex_ea'              THEN NUM_OPEX_EA END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'opex_ea'              THEN NUM_OPEX_EA END DESC,
        STR_SEGMENTO ASC, STR_LINEA ASC, NUM_RANGO_PLAZO_INFERIOR ASC, NUM_RANGO_MONTO_INFERIOR ASC   -- desempate = orden de la HU VIV_018
    OFFSET (@PAGE - 1) * @SIZE ROWS FETCH NEXT @SIZE ROWS ONLY;
END
GO
-- Rendimiento (S002-3, < 3 s por pagina): la llave primaria de TBL_VIV_TASAS_OPEX cubre el orden por defecto; los filtros
-- LIKE '%x%' no usan indice. NO MEDIDO: requiere el volumen real del banco.
