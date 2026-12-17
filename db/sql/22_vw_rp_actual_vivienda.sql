-- HU-VIV_020. Vista de la grilla. CA4: Segmento y Linea alfabetico ascendente, Rango_inferior numerico ascendente
-- (Clúster y Rango_cluster como desempate propio). Real equivalente: VW_TASAS_RENTAB_POND_ACT. Mismo aviso del piloto:
-- el ORDER BY de la vista no se garantiza; el adaptador repite el ORDER BY. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP.VW_RP_ACTUAL_VIVIENDA AS
SELECT TOP (100) PERCENT
       SEGMENTO, LINEA, RANGO_INFERIOR_RP_ACTUAL, CLUSTER_NOMBRE, RANGO_CLUSTER, PISO_RP_ACTUAL, TECHO_RP_ACTUAL,
       POND_ACTUAL, POND_NUEVO, FECHA_CARGUE, USUARIO_CARGUE
FROM   ADMMPP.TBL_RP_ACTUAL_VIVIENDA
ORDER BY SEGMENTO ASC, LINEA ASC, RANGO_INFERIOR_RP_ACTUAL ASC, CLUSTER_NOMBRE ASC, RANGO_CLUSTER ASC;
GO
