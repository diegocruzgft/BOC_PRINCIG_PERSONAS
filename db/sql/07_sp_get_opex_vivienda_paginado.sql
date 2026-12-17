-- MPP_002 (S002-3): consulta paginada, ordenada y filtrada EN SQL con OFFSET/FETCH; el total va junto con la pagina.
-- Patron para cualquier SP_GET_* / vista de grilla (en el real: cada vista o SP de consulta recibe los mismos parametros).
-- ESCRITO, NO EJECUTADO (sin SQL Server). Sin SQL dinamico: el orden sale de una lista blanca de CASE, sin inyeccion.
-- Resultado 1: total de registros con el filtro aplicado. Resultado 2: la pagina pedida.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_GET_OPEX_VIVIENDA_PAGINADO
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

    SELECT COUNT(*) AS TOTAL
    FROM ADMMPP.VW_OPEX_VIVIENDA
    WHERE (@SEGMENTO IS NULL OR SEGMENTO LIKE '%' + @SEGMENTO + '%' ESCAPE '\')
      AND (@LINEA    IS NULL OR LINEA    LIKE '%' + @LINEA    + '%' ESCAPE '\')
      AND (@PLAZO IS NULL OR RANGO_PLAZO_INFERIOR = @PLAZO)
      AND (@MONTO IS NULL OR RANGO_MONTO_INFERIOR = @MONTO);

    SELECT SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR, OPEX_EA, FECHA_CARGUE, USUARIO_CARGUE
    FROM ADMMPP.VW_OPEX_VIVIENDA
    WHERE (@SEGMENTO IS NULL OR SEGMENTO LIKE '%' + @SEGMENTO + '%' ESCAPE '\')
      AND (@LINEA    IS NULL OR LINEA    LIKE '%' + @LINEA    + '%' ESCAPE '\')
      AND (@PLAZO IS NULL OR RANGO_PLAZO_INFERIOR = @PLAZO)
      AND (@MONTO IS NULL OR RANGO_MONTO_INFERIOR = @MONTO)
    ORDER BY
        CASE WHEN @DIR = 'asc'  AND @SORT = 'segmento'            THEN SEGMENTO END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'segmento'            THEN SEGMENTO END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'linea'               THEN LINEA END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'linea'               THEN LINEA END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'rango_plazo_inferior' THEN RANGO_PLAZO_INFERIOR END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'rango_plazo_inferior' THEN RANGO_PLAZO_INFERIOR END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'rango_monto_inferior' THEN RANGO_MONTO_INFERIOR END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'rango_monto_inferior' THEN RANGO_MONTO_INFERIOR END DESC,
        CASE WHEN @DIR = 'asc'  AND @SORT = 'opex_ea'             THEN OPEX_EA END ASC,
        CASE WHEN @DIR = 'desc' AND @SORT = 'opex_ea'             THEN OPEX_EA END DESC,
        SEGMENTO ASC, LINEA ASC, RANGO_PLAZO_INFERIOR ASC, RANGO_MONTO_INFERIOR ASC   -- desempate = orden de la HU VIV_018
    OFFSET (@PAGE - 1) * @SIZE ROWS FETCH NEXT @SIZE ROWS ONLY;
END
GO
-- Rendimiento (S002-3, < 3 s por pagina): la llave primaria de TBL_OPEX_VIVIENDA cubre el orden por defecto; los filtros
-- LIKE '%x%' no usan indice. NO MEDIDO: requiere el volumen real del banco.
