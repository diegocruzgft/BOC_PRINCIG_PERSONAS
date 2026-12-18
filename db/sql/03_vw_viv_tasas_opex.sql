-- Vista de la grilla (esquema de programas ADMMPP_PR). Estandar MPP: las vistas NO se limitan a 100 filas ni a TOP.
-- Resuelve Segmento y Linea por descripcion y devuelve el OPEX en PORCENTAJE (fraccion x 100, como la vista real de VIV_014).
-- Sin ORDER BY: SQL Server no garantiza el orden de una vista; el repositorio aplica el orden ascendente de la HU
-- (Segmento y Linea alfabetico, Plazo y Monto numerico) y la paginacion al consultarla. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_TASAS_OPEX AS
SELECT s.STR_NOMBRE AS STR_SEGMENTO, l.STR_NOMBRE AS STR_LINEA,
       t.NUM_RANGO_PLAZO_INFERIOR, t.NUM_RANGO_MONTO_INFERIOR,
       CAST(t.NUM_OPEX_EA * 100 AS DECIMAL(9,4)) AS NUM_OPEX_EA,
       t.DTM_FECHA_CREACION, t.STR_USUARIO_CREACION
FROM   ADMMPP.TBL_VIV_TASAS_OPEX t
JOIN   ADMMPP.TBL_SEGMENTOS s ON s.NUM_ID_SEGMENTO = t.NUM_ID_SEGMENTO
JOIN   ADMMPP.TBL_VIV_LINEAS_CREDITO l ON l.NUM_ID_LINEA = t.NUM_ID_PRODUCTOS_TIPO_CREDITO;
GO
