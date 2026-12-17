-- Vista de la grilla. Orden ascendente de la HU: Segmento y Linea alfabetico, Plazo y Monto numerico.
-- OJO: ORDER BY en una vista solo es valido con TOP; SQL Server NO garantiza ese orden al consultar la vista.
-- Por eso el adaptador (y cualquier consumidor) repite el ORDER BY. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP.VW_OPEX_VIVIENDA AS
SELECT TOP (100) PERCENT
       SEGMENTO, LINEA, RANGO_PLAZO_INFERIOR, RANGO_MONTO_INFERIOR, OPEX_EA, FECHA_CARGUE, USUARIO_CARGUE
FROM   ADMMPP.TBL_OPEX_VIVIENDA
ORDER BY SEGMENTO ASC, LINEA ASC, RANGO_PLAZO_INFERIOR ASC, RANGO_MONTO_INFERIOR ASC;
GO
