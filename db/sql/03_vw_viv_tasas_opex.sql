-- Vista de la grilla (esquema de programas ADMMPP_PR). Estandar MPP: las vistas NO se limitan a 100 filas ni a TOP.
-- Sin ORDER BY: SQL Server no garantiza el orden de una vista; el repositorio aplica el orden ascendente de la HU
-- (Segmento y Linea alfabetico, Plazo y Monto numerico) y la paginacion al consultarla. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_TASAS_OPEX AS
SELECT STR_SEGMENTO, STR_LINEA, NUM_RANGO_PLAZO_INFERIOR, NUM_RANGO_MONTO_INFERIOR, NUM_OPEX_EA,
       DTM_FECHA_CARGUE, STR_USUARIO_CARGUE
FROM   ADMMPP.TBL_VIV_TASAS_OPEX;
GO
